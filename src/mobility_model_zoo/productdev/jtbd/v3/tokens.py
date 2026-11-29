"""White-space tokens with character offsets, and token IoU (feature 025, research R5).

The brief matches items at token IoU >= 0.5: "Tokens are split at white space", after stripping
punctuation at the edges. A token is a run of non-space characters with its leading and trailing
non-word characters removed; a run of punctuation only is no token. The result does not depend on any
model's tokenizer.
"""

from __future__ import annotations

import re
from functools import lru_cache

RUN = re.compile(r"\S+")
EDGE = re.compile(r"^\W*(.*?)\W*$", re.S)

Span = tuple[int, int]


@lru_cache(maxsize=4096)
def tokenize(text: str) -> tuple[Span, ...]:
    out = []
    for m in RUN.finditer(text):
        inner = EDGE.match(m.group())
        if inner and inner.group(1):
            out.append((m.start() + inner.start(1), m.start() + inner.end(1)))
    return tuple(out)


def token_set(tokens: tuple[Span, ...], span: Span) -> frozenset[int]:
    """Indices of the tokens that overlap the character span `[start, end)`."""
    start, end = span
    return frozenset(i for i, (s, e) in enumerate(tokens) if s < end and e > start)


def iou(a: frozenset[int], b: frozenset[int]) -> float:
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def span_iou(text: str, a: Span, b: Span) -> float:
    toks = tokenize(text)
    return iou(token_set(toks, a), token_set(toks, b))
