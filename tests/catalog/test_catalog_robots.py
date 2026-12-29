"""The catalog checks never request an address that robots.txt disallows (feature 009, R4).

Every test looks at the requests a mocked web received, not only at the recorded result.
"""

from __future__ import annotations

import httpx
import pytest

from mobility_model_zoo.catalog import audit, checks
from mobility_model_zoo.catalog.model import load

EID = "pl-stat-transport-tables"
LANDING = f"https://example.org/{EID}"
EVIDENCE = "https://licence.test/terms"
FILE = "https://files.test/data.zip"
OPEN = "User-agent: *\nAllow: /\n"
CLOSED = "User-agent: *\nDisallow: /\n"
OPT_OUT_FILES = ("/.well-known/tdmrep.json", "/ai.txt")


class Hosts:
    """Robots text, status or exception per host; optional redirects; records every request."""

    def __init__(self, robots=None, redirects=None):
        self.robots, self.redirects, self.seen = robots or {}, redirects or {}, []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        url = str(req.url)
        if req.url.path == "/robots.txt":
            answer = self.robots.get(req.url.host, OPEN)
            if answer is None:
                raise httpx.ConnectError("down", request=req)
            return (
                httpx.Response(answer) if isinstance(answer, int) else httpx.Response(200, text=answer)
            )
        self.seen.append(url)
        if url in self.redirects:
            return httpx.Response(302, headers={"location": self.redirects[url]})
        if req.url.path in OPT_OUT_FILES:
            return httpx.Response(404)
        return httpx.Response(200, text="CC BY 4.0", headers={"content-type": "text/plain"})

    def requested(self, host: str) -> list[str]:
        return [u for u in self.seen if httpx.URL(u).host == host]


def _entry(catalog_dir, **access):
    """The fixture entry with landing page, licence evidence and file on three hosts."""
    cat = load(catalog_dir)
    e = cat.entries[EID]
    e["landing_url"], e["licence"]["evidence_url"] = LANDING, EVIDENCE
    e["access"][0].update({"url": FILE, "download_url": FILE, **access})
    if access.get("download_url", "") is None:
        e["access"][0].pop("download_url")
    cat.write_entry(e)


def _run(catalog_dir, web):
    checks.run(
        load(catalog_dir),
        ids=[EID],
        transport=httpx.MockTransport(web),
        throttle=checks.Throttle(sleep=lambda s: None),
        say=lambda m: None,
    )
    e = load(catalog_dir).entries[EID]
    return e, {c["check"]: c for c in e["checks"]}


def test_allowed_route_is_requested(catalog_dir):
    _entry(catalog_dir)
    web = Hosts()
    e, k = _run(catalog_dir, web)
    assert k["K7"]["result"] == "pass" and k["K7"]["detail"] == f"{FILE}: HTTP 200"
    assert web.requested("files.test") == [FILE] and e["status"]["value"] == "cleared"


@pytest.mark.parametrize(
    "robots",
    [
        CLOSED,
        OPEN + "User-agent: GPTBot\nDisallow: /data\n",
        "User-agent: *\nContent-Signal: ai-train=no\n",
    ],
)
@pytest.mark.parametrize("access", [{}, {"method": "api", "download_url": None}])
def test_disallowed_route_is_never_requested(catalog_dir, robots, access):
    _entry(catalog_dir, **access)
    web = Hosts({"files.test": robots})
    e, k = _run(catalog_dir, web)
    assert web.requested("files.test") == []
    assert k["K7"]["result"] == "warn" and k["K7"]["detail"].startswith("not checked: robots.txt ")
    assert "HTTP" not in k["K7"]["detail"]
    assert e["status"]["value"] == "cleared"  # no failure of the entry


@pytest.mark.parametrize("down", [None, 503])
def test_unreachable_robots_means_no_request_and_a_retry_later(catalog_dir, down):
    """Policy: if robots.txt cannot be read because of a server error, do not fetch and try later."""
    _entry(catalog_dir)
    web = Hosts({"files.test": down})
    _, k = _run(catalog_dir, web)
    assert web.requested("files.test") == []
    assert k["K7"]["result"] == "fail"
    assert k["K7"]["detail"].startswith("not checked: robots.txt unreachable; retry later")


def test_missing_robots_allows_and_a_forbidden_one_refuses(catalog_dir):
    _entry(catalog_dir)
    web = Hosts({"files.test": 404})
    assert _run(catalog_dir, web)[1]["K7"]["result"] == "pass" and web.requested("files.test")
    web = Hosts({"files.test": 403})
    k7 = _run(catalog_dir, web)[1]["K7"]
    assert k7["detail"].startswith("not checked: robots.txt answered 403")
    assert web.requested("files.test") == []


def test_redirect_into_a_disallowed_address_is_not_followed(catalog_dir):
    _entry(catalog_dir)
    target = "https://publisher.test/article"
    web = Hosts({"publisher.test": CLOSED}, {LANDING: target, EVIDENCE: target, FILE: target})
    e, k = _run(catalog_dir, web)
    assert web.requested("publisher.test") == []
    assert k["K4"]["result"] == "warn" and "redirect to publisher.test" in k["K4"]["detail"]
    assert k["K7"]["detail"].startswith("not checked: robots.txt disallows")
    # the reservation of the publisher counts like one on the landing host
    assert e["signals"]["robots"] == "deny" and e["usage"]["rule"] == "U1"


def test_disallowed_landing_host_gets_robots_only(catalog_dir):
    _entry(catalog_dir)
    web = Hosts({"example.org": CLOSED})
    e, k = _run(catalog_dir, web)
    assert web.requested("example.org") == []  # neither the page nor tdmrep.json nor ai.txt
    assert k["K4"]["result"] == "warn" and k["K6"]["result"] == "warn"
    assert e["signals"]["robots"] == "deny"


def test_disallowed_evidence_keeps_the_last_reading(catalog_dir):
    _entry(catalog_dir)
    _, k = _run(catalog_dir, Hosts())
    digest = k["K5"]["previous"]["evidence_sha256"]
    for _ in range(2):  # and the carried reading is no change on the run after
        web = Hosts({"licence.test": CLOSED})
        e, k = _run(catalog_dir, web)
        assert web.requested("licence.test") == []
        assert k["K5"]["result"] == "warn" and k["K5"]["detail"].startswith("not checked: robots.txt")
        assert k["K5"]["previous"]["evidence_sha256"] == digest and e["status"]["value"] == "cleared"


def test_disallowed_evidence_that_was_never_read_does_not_clear(catalog_dir):
    _entry(catalog_dir)
    web = Hosts({"licence.test": CLOSED})
    e, k = _run(catalog_dir, web)
    assert web.requested("licence.test") == []
    assert k["K5"]["result"] == "fail" and k["K5"]["detail"].startswith("not checked: robots.txt")
    assert e["status"]["value"] == "verified"


def test_disallowed_evidence_keeps_a_blocking_flag(catalog_dir):
    _entry(catalog_dir)
    _run(catalog_dir, Hosts())
    cat = load(catalog_dir)
    cat.entries[EID]["status"].update({"value": "verified", "flags": ["licence_conflict"]})
    cat.write_entry(cat.entries[EID])
    e, _ = _run(catalog_dir, Hosts({"licence.test": CLOSED}))
    assert "licence_conflict" in e["status"]["flags"] and e["status"]["value"] == "verified"


def test_audit_reports_disallowed_evidence_as_unread(catalog_dir):
    web = Hosts({"example.org": CLOSED})
    rep = audit.run(
        load(catalog_dir),
        transport=httpx.MockTransport(web),
        throttle=audit.Throttle(sleep=lambda s: None),
    )
    assert web.requested("example.org") == [] and rep["unread"]
