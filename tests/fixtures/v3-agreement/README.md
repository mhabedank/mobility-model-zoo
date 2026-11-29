# v3-agreement: hand-computed agreement fixture (feature 025, T021)

Two reference label sets (`a.json`, `b.json`) on invented texts (`texts.json`), with the samples as `jtbd v3 sample` writes them (`samples.json`). `scripts/fixtures/make_v3_agreement.py` writes these four files. It only turns quotes and pointers into offsets.

`expected.json` was worked out by hand, below. It was not produced by the code it tests (SC-002). Values are rounded to three decimals.

The rules applied are those of `pilot_thresholds.definitions` in the approved brief:

- **Tokens:** text is split at white space, and punctuation at the edges of a token is stripped.
- **Matching:** items are matched one to one at a token IoU of at least 0.5. The any-overlap F1 uses an IoU above 0.
- **Units:** an item or link counts as a unit when at least one reference filled it.
- **Agreement figures:** MASI alpha counts two empty sets as agreement. Pointer token F1 compares the pointed strings, as the mean over pairs where both references filled the pointer.
- **Links:** scored only where both ends are matched items, the direction is the same and the relation is the same.
- **Samples:** items and attributes are scored on the random pilot. Links are scored on the pilot plus the enriched sub-sample. Prevalence is counted on the pilot only. A chunk without output from one reference is excluded.
- **Reporting:** κ of a sample where both references agree on every unit is reported as 1.0, the convention of `metrics.kappa`.

Kappa: κ = (p_o − p_e) / (1 − p_e). Linear weighted kappa: κ_w = 1 − Σ|i−j|·o_ij / Σ|i−j|·e_ij, with e_ij = A_i·B_j / n. Gwet's AC1: p_e = (1/(q−1)) Σ π_k(1−π_k), with π_k the mean of both references' shares and q the number of categories. Krippendorff's alpha for two coders: D_o = mean over units of d(a, b); D_e = Σ_{i<j} d(v_i, v_j) / C(2N, 2) over all 2N values; α = 1 − D_o/D_e. MASI: d = 1 − J·M, where J is the Jaccard index and M is 1 (equal sets), 2/3 (one a subset of the other), 1/3 (overlap) or 0 (disjoint).

## German (pilot ch-201 … ch-205, no enriched chunks)

**Relevance** (5 chunks): A = T T F F T, B = T T T F T. The raw agreement is p_o = 4/5 = 0.8. With A(T) = 0.6 and B(T) = 0.8:

- p_e = 0.6·0.8 + 0.4·0.2 = 0.56, so κ = 0.24/0.44 = **0.545**.
- AC1: π_T = 0.7, p_e = 2·0.7·0.3 = 0.42, so AC1 = 0.38/0.58 = **0.655**.

**Matching** (token IoU):

| Chunk | Pair | IoU | Result |
|---|---|---|---|
| ch-201 | a0/b0 | 5/6 | matched |
| ch-201 | a1/b1 | 6/8 | matched |
| ch-201 | a2/b2 | 3/5 | matched |
| ch-202 | a0/b0 | 6/10 | matched |
| ch-202 | a1/b1 | 4/11 = 0.364 | unmatched; matched only at any overlap |
| ch-203 | b0 | none | B only (A says not relevant) |
| ch-205 | a0/b0 | 5/10 = 0.5 | matched; the boundary is inclusive |
| ch-205 | a1/b1 | 3/5 | matched |
| ch-205 | a2/b2 | 4/6 | matched |

TP = 7, FP = 1, FN = 2, so F1 = 14/17 = **0.824** on 10 units. At any overlap TP = 8, FP = 0, FN = 1, so F1 = 16/17 = **0.941**.

Matched pairs P1…P7 = 201a0, 201a1, 201a2, 202a0, 205a0, 205a1, 205a2.

**Kind** (A/B per pair): pain/pain ×4 (P1, P2, P4, P5), job/job (P3, P7) and pain/gain (P6).

- p_o = 6/7.
- p_e = (5/7)(4/7) + (2/7)(2/7) = 24/49.
- κ = (42 − 24)/(49 − 24) = 18/25 = **0.72**.

**Actor type:** P7 is worker/individual, all others agree. A has individual 5 and worker 2; B has individual 6 and worker 1.

- p_e = 30/49 + 2/49 = 32/49.
- κ = (42 − 32)/(49 − 32) = 10/17 = **0.588**.
- The per-class κ for worker against the rest has the same table: **0.588**.

**Evidence scope:** P2 is multiple/single and P5 is multiple/quantified; the rest are single/single.

- κ: p_o = 5/7, p_e = (5/7)(6/7) = 30/49, so κ = 5/19 = **0.263**.
- AC1: π = (11/14, 2/14, 1/14), and Σπ(1−π) = (33 + 24 + 13)/196 = 70/196. Then p_e = 35/196 and AC1 = (140 − 35)/(196 − 35) = 105/161 = **0.652**.

**Evidence type** (linear weights, order opinion 0 … measurement 4):

- Disagreements: P2 routine/anecdote (1), P4 opinion/anecdote (1), P5 routine/observation (1) and P7 routine/measurement (2). So Σw·o = 5.
- Marginals: A has opinion 4 and routine 3. B has opinion 3, anecdote 2, observation 1 and measurement 1.
- Σ A_i·B_j·|i−j|:
  - from opinion: 4·(2 + 3 + 4) = 36;
  - from routine: 3·(6 + 2 + 1 + 2) = 33.
- Σw·e = 69/7, so κ_w = 1 − 35/69 = 34/69 = **0.493**.

**States solution:** P3 is F/T, P5 is T/T, P7 is T/F, and the rest are F/F.

- κ: p_e = 4/49 + 25/49 = 29/49, so κ = 6/20 = **0.3**.
- True F1 = 2·1/(2 + 1 + 1) = **0.5**, on 3 units.

**Job kind** (pairs both call job): P3 is functional/functional and P7 is functional/emotional. p_o = 1/2 and p_e = 1·(1/2), so κ = **0.0** on 2 units. Collapsed to functional against other, the table is the same: **0.0**.

**Mode** (MASI):

| Pair | A | B | d |
|---|---|---|---|
| P1 | {bus} | {bus} | 0 |
| P2 | {bus} | {bus, train} | 1 − (1/2)(2/3) = 2/3 |
| P3 | {} | {} | 0 |
| P4 | {} | {} | 0 |
| P5 | {car} | {truck_van} | 1 |
| P6 | {bicycle} | {bicycle} | 0 |
| P7 | {car} | {} | 1 |

- D_o = (8/3)/7 = 8/21.
- The 14 values are {bus}×3, {bus,train}, {}×5, {car}×2, {truck_van} and {bicycle}×2.
- Of the 91 pairs, 15 fall within one type (d = 0). Of the 76 cross pairs, 3 are {bus}–{bus,train} (d = 2/3) and 73 have d = 1. So Σd = 75 and D_e = 75/91.
- α = 1 − (8·91)/(21·75) = 847/1575 = **0.538**, on 5 units.

**Improve** (MASI):

| Pair | A | B | d |
|---|---|---|---|
| P1 | {time} | {time} | 0 |
| P2 | {time, comfort} | {time, cost} | 1 − (1/3)(1/3) = 8/9 |
| P3 | {time} | {} | 1 |
| P4 | {cost} | {cost} | 0 |
| P5 | {access} | {access} | 0 |
| P6 | {safety} | {comfort} | 1 |
| P7 | {time} | {time} | 0 |

- D_o = (26/9)/7 = 26/63.
- The 14 values are {time}×5, {time,comfort}, {time,cost}, {}, {cost}×2, {access}×2, {safety} and {comfort}.
- 12 pairs fall within one type. Of the 79 cross pairs, 14 have d < 1:
  - {time}–{time,comfort}: 5 pairs at 2/3;
  - {time}–{time,cost}: 5 pairs at 2/3;
  - {time,comfort}–{time,cost}: 1 pair at 8/9;
  - {time,comfort}–{comfort}: 1 pair at 2/3;
  - {time,cost}–{cost}: 2 pairs at 2/3.
- Those 14 sum to 86/9. The other 65 have d = 1. So Σd = 671/9 and D_e = 671/819.
- α = 1 − 26·13/671 = 333/671 = **0.496**, on 7 units.

Kappa per improve value (presence on P1…P7):

| Value | A | B | Result | κ |
|---|---|---|---|---|
| time | P1, P2, P3, P7 | P1, P2, P7 | | 18/25 = 0.72 |
| cost | P4 | P2, P4 | | 10/17 = 0.588 |
| comfort | P2 | P6 | p_e = 37/49 | −2/12 = −0.167 |
| safety | P6 | none | p_e = 42/49 | 0 |
| access | P5 | P5 | | 1.0 |

**Executor role:**

| Pair | A | B |
|---|---|---|
| P5 | Paketbote | Paketbote |
| P6 | Radfahrer | Die Radfahrer |
| P7 | Paketbote | empty |

- Filled κ: p_o = 6/7 and p_e = 6/49 + 20/49 = 26/49, so κ = 16/23 = **0.696**.
- Token F1: (1 + 2/3)/2 = **0.833**.
- Units: 3.

**Situation:**

| Pair | A | B |
|---|---|---|
| P1 | abends | abends |
| P2 | am Bahnhof | Minuten am Bahnhof |
| P4 | empty | mit Kindern |
| P5 | in zweiter Reihe | empty |

- Filled κ: p_o = 5/7 and p_e = 9/49 + 16/49 = 25/49, so κ = 10/24 = **0.417**.
- Token F1: (1 + 2·2/(2 + 3))/2 = (1 + 0.8)/2 = **0.9**.
- Units: 4.

**Links:**

| Chunk | A | B |
|---|---|---|
| ch-201 | 0→1 before | 0→1 during; 1→2 in_order_to |
| ch-202 | 0→1 before | 0→1 before |
| ch-205 | 0→1 causes; 0→2 in_order_to; 0→2 before | 0→1 causes; 0→2 before |

Both ch-202 links have an unmatched end (a1, b1), so they are left out of the matched-pair F1.

| Field | TP | FP | FN | F1 | Units |
|---|---|---|---|---|---|
| actor_pair | 1 | 0 | 0 | **1.0** | 1 |
| means_end | 0 | 1 | 1 | **0.0** | 2 |
| order | 1 | 1 | 1 | **0.5** | 3 |

- In the order row, the ch-201 pair before/during disagrees on the relation.
- End to end, the ch-202 links count as FP and FN: order = 2·1/(2 + 2 + 2) = **0.333**, while actor_pair and means_end do not change.
- The order-relation κ over links both found is computed on two pairs: ch-201 (before/during) and ch-205 (before/before). A is constant, so κ = **0.0**.

**Prevalence** on 5 pilot chunks: A has actor_pair 1, means_end 1 and order 3, and B the same.

**Invalid pointers:** A has situation 1.

## English (pilot ch-211, ch-212, ch-214, ch-215; enriched ch-213)

**Exclusions:** B has no output for ch-215, so ch-215 is excluded everywhere. ch-213 is enriched and counts for links only.

**Relevance** (ch-211, ch-212, ch-214): A = T T F and B = T T T.

- Raw agreement p_o = 2/3 = **0.667**, p_e = (2/3)·1 = 2/3, so κ = **0.0**.
- AC1: π_T = 5/6, so p_e = 2·(5/6)(1/6) = 5/18. AC1 = (12 − 5)/(18 − 5) = 7/13 = **0.538**.

**Matching:**

| Chunk | Pair | IoU | Result |
|---|---|---|---|
| ch-211 | a0/b0 | 5/13 = 0.385 | unmatched; matched only at any overlap |
| ch-211 | a1/b1 | 1 | matched |
| ch-212 | a0/b0 | 5/6 | matched |
| ch-212 | a1/b1 | 1 | matched |
| ch-214 | b0 | none | B only |

TP = 3, FP = 1, FN = 2, so F1 = 6/9 = **0.667** on 6 units. At any overlap F1 = 8/9 = **0.889**.

Pairs Q1 = 211a1, Q2 = 212a0, Q3 = 212a1.

- **Kind and actor type:** all agree, κ = **1.0**. The per-class κ for worker is **1.0**.
- **Evidence scope** (Q3 is multiple/quantified):
  - κ: p_e = (2/3)² = 4/9, so κ = (6 − 4)/(9 − 4) = **0.4**.
  - AC1: π = (2/3, 1/6, 1/6), Σπ(1−π) = 2/9 + 10/36 = 1/2, so p_e = 1/4 and AC1 = (2/3 − 1/4)/(3/4) = 5/9 = **0.556**.
- **Evidence type:** Q2 is observation/measurement (w = 1), so Σw·o = 1. Σ A_i·B_j·|i−j| = 1·(3 + 4) + 2·(3 + 1) = 15, so Σw·e = 5 and κ_w = 1 − 1/5 = **0.8**.
- **States solution:** all agree, κ = **1.0**. True F1 = **1.0** on 1 unit.
- **Job kind:** Q1 is functional/emotional, so κ = **0.0** on 1 unit. The collapsed κ is also 0.0.
- **Mode:** D_o = 0, so α = **1.0** on 2 units.
- **Improve:**
  - The pairs are Q1 {safety}/{safety}, Q2 {cost}/{cost} and Q3 {}/{environment} (d = 1).
  - D_o = 1/3. Of the 15 pairs, 2 fall within one type and 13 have d = 1, so D_e = 13/15.
  - α = 1 − 5/13 = 8/13 = **0.615** on 3 units.
  - Per value: safety 1.0, cost 1.0, environment (A none, B on Q3) p_e = 2/3, so κ = 0.0.
- **Executor role:** Q2 is company/Our company and Q3 is Employees/Employees.
  - Filled κ = **1.0**.
  - Token F1 = (2/3 + 1)/2 = **0.833**, on 2 units.
- **Situation:** never filled. The filled κ is 1.0 by convention, on 0 units, and the token F1 is not computable (null).
- **Links** on ch-211, ch-212, ch-214 and the enriched ch-213:
  - A and B both have 212 0→1 before and 213 0→1 causes.
  - actor_pair = **1.0** (1 unit) and order = **1.0** (1 unit). means_end has no units (null).
  - End to end the result is the same. The order-relation κ is **1.0**.
- **Prevalence** on the pilot chunks only (ch-211, ch-212, ch-214): order 1 for each reference and actor_pair 0. The causes link of the enriched ch-213 is not counted.
