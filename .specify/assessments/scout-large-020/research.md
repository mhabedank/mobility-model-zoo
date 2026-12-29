# Idea Research: scout-large 0.2.0

- **Slug**: scout-large-020
- **Created**: 2026-12-20
- **Evidence confidence (overall)**: medium. Strong on the state of the model, the plan and the licences; weak on the time the step takes, which rests on one person's memory.

Datasets were looked at through their paper, licence and metadata only. No review, forum post, complaint or citizen contribution was read for this document (Principle XI). Figures of the private comparison of 0.1.3 are not used.

## Users & Demand

- The owner needs this step and calls it the bottleneck. Last time they read reviews, forum posts and reports themselves and with an AI chat assistant, which took a day or more. — [source: owner, 2026-12-20, see [intake](intake.md)] (confidence: medium; stated from memory, not measured)
- **The published model was not used for it.** The owner gives two reasons: the results were too poor (often empty, or important passages missing), and using it was too cumbersome compared with a chat assistant. They did not say that the chat is good enough. — [source: owner, 2026-12-20] (confidence: high)
- **The plan answers only the first reason.** The nine phases change labels, training and the head. No phase makes it easier to get from a pile of texts to a list. Today a user installs a Python package and calls `extract()` text by text; the output is JSON. — [source: roadmap; model card; `span/cli.py`] (confidence: high)
- Professional practice confirms that the step is slow. A study with a market research firm calls finding customer needs "time-consuming and cognitively demanding", and says it slows the time to market. No hours are given. — [source: Timoshenko, Mao and Hauser, arXiv 2503.01870v2] (confidence: high for the statement, no figure)
- **A look back on one finished question points to other steps.** On 2026-12-20 the process of the concept was applied in retrospect to one market question of the owner. Collecting evidence was not what held it up. Missing were a lasting sheet of hypotheses, thresholds with a consequence, and interviews; of the model steps, the one that merges needs across texts was missing. Three limits: it is one case, it was mostly about market assumptions (pass 1) and not about needs (pass 2), and AI agents had done the analysis, so it says nothing about how long a person needs. How well the agents did is not used here (Principle XI). — [source: private record of the project, 2026-12-20, not public] (confidence: low)
- No request from outside the project for this version was found in the repository. — [source: repository, public discussions not searched] (confidence: low)

## Prior Art

### Inside the project

- **0.1.3 is published as `experimental`.** On `pilot-v2` it reaches a comparison composite of 0.72 against 0.67 for the best small zero-shot model. Those figures are agreement with references of which one is Claude. They stay history and must not guide 0.2.0. — [source: model card; [roadmap](../../../topics/productdev/research/scout-large-architecture/roadmap.md)] (confidence: high)
- **The card promises more than the training covers.** It names interviews, forum posts, reviews and studies as intended use. Its limitations say that forum and review texts were not available for training. Of 1,100 training texts 1,084 are transcripts, mostly parliamentary, and 16 are papers. — [source: model card 0.1.3; [recipe](../../../topics/productdev/recipes/scout-large.md)] (confidence: high)
- **cairn is a warning.** Its two references agreed on duplicates with a kappa of only 0.40, and the work, started in October 2026, is still in progress. Labels, not training, are what takes long here: training 0.1.0 took about 5 minutes per epoch for 8 epochs, and its 1,100 teacher labels cost EUR 3.55. — [source: roadmap; recipe] (confidence: high)

### Outside the project

- **Filtering sentences first is established practice.** For one product study a model screened 14,341 review sentences down to 1,000, and analysts read only those. An earlier study by two of the authors reports that machine learning finds more unique needs per unit of analyst effort. — [source: arXiv 2503.01870v2, Study 1; Timoshenko and Hauser 2019, abstract only] (confidence: high for the practice; the size of the gain was not found)
- **Small fine-tuned models are enough for a related task.** A model of 0.6 billion parameters did about as well as one of 14 billion after fine-tuning. More than about 600 examples brought no further gain. Fine-tuned models did at least as well as analysts, an unadapted model clearly worse. — [source: arXiv 2503.01870v2, Studies 1 and 2] (confidence: medium; the task is to phrase a need from a sentence, not to quote it, and the products are not mobility)

## Market & Context

- **Today's alternative is an AI chat assistant plus reading.** It costs nothing extra and needs no project. What a local model can offer instead: every item is a verbatim quote by construction, the texts stay on the machine, and the same text gives the same result. Whether that saves time is not shown. — [ASSUMPTION for the time; the three properties: model card] (confidence: high for the properties)
- **Cost of doing nothing.** 0.1.3 stays published, with the provenance note that its labeling guideline was written by Claude. The owner decided that 0.1.x needs no deprecation, and that a clean rebuild replaces the guideline. The decision has no date for the rebuild; it is up for review on 2027-04-14. — [source: [`D-xi-teacher-labels-0.1.x`](../../../compliance/decisions.yaml)] (confidence: high)
- **The competing idea** is a model that says whether a passage supports or contradicts a hypothesis, the first candidate for a new model in the concept. The owner was offered "checking assumptions" as the bottleneck and chose "finding the needs". The look back does not support that idea as the first candidate either; the text of the concept is unchanged. — [source: owner, 2026-12-20; [concept](../../../topics/productdev/concept.md); look back, see "Users & Demand"] (confidence: medium)

## Data & Constraints

### Why short texts come back empty

1. **The second threshold works against short texts.** The model scores every sentence. If no sentence reaches 0.70, the whole text returns empty, even when sentences passed the first threshold of 0.5 (`extractor.py`). The value was tuned on 105 long validation texts. Those texts are cut to about 3,600 characters, and the teacher found 10.7 items per training text on average, so a long text has many chances to reach 0.70. A review has one to three. Illustration, not a measurement: if a sentence with a need reaches 0.70 half of the time, a text with ten such sentences is empty in 0.1% of cases, one with a single such sentence in 50%. — [source: `span/extractor.py`, `span/tune.py`, recipe; arithmetic] (confidence: high for the mechanism, the size of the effect is unknown)
2. **Short texts never entered training or tuning.** `autochunk.py` drops windows under 1,400 characters or 150 words. — [source: code] (confidence: high)
3. **A second filter was not known before.** The same code counts a window as on topic only with at least four topic words, so even without the length limit most short texts would be filed as off topic. — [source: `autochunk.py`, `MIN_KEYWORD_HITS`] (confidence: high for the rule, "most" is an assumption)

Thresholds explain empty results. They do not explain items the model scores low because it has never seen such language.

### Does training on other text types carry over?

- Mostly not. Classifiers for user feedback (app reviews, forum posts, tweets) did worse on every dataset they were not trained on. Example, finding bug reports in forum posts: F1 0.46 when trained on that dataset, 0.34 when trained on all the others, 0.14 to 0.32 when trained on a single other one. The authors recommend training data from the channel in which the model will be used. — [source: Devine, Koh and Blincoe, EMSE 2023, tables 6 and 7, section 6.3] (confidence: high; software feedback, not mobility)

So putting short texts only into the benchmark would measure the weakness, not fix it. They have to be in the training data too.

### Is there a lawful source for short texts?

| Source | What it is | Licence | State |
|---|---|---|---|
| CIMT corpus, five online processes (Bonn, Cologne-Ehrenfeld, Moers, Krefeld, Hamburg-Ottensen) | 4,173 German citizen contributions on cycling and urban mobility, on average 4.7 to 6.0 sentences, personal data removed by the publishers | **CC BY 4.0** for the texts, stated in the terms file of each process; attribution by the address of each contribution | **best candidate for German, also for training** |
| CIMT corpus, survey Bonn | 1,386 German answers, 1.1 sentences on average | CC BY-SA 4.0 | would make the model share-alike; leave out, or use in the benchmark only |
| CIMT annotations | labels for arguments, places, topics | CC BY-SA 4.0 (README) | not needed |
| NHTSA vehicle owner complaints (USA) | English free text of up to 2,048 characters about vehicle faults | US public domain mark in the data.gov record | candidate for English; narrow topic, fields with personal data must be dropped |
| Vision Zero Safety, Washington DC | English reports of traffic hazards by residents | CC BY 4.0 | candidate for English; a free-text field is not confirmed |
| Cologne "Sag's uns" | German reports on streets | dl-zero-de/2.0 (city page) | reserve; a free-text field is not confirmed |
| GermEval 2017 (Deutsche Bahn feedback) | 22,000 German social media messages | CC BY-NC 4.0 | benchmark only, or the model becomes non-commercial; platforms and anonymisation not stated |
| App Store reviews | closest to the owner's texts | Apple's terms forbid scraping and AI training | not usable (decision D6) |
| Google Play reviews | closest to the owner's texts | Google's terms forbid automated access against robots.txt and similar signals | not cleared; robots.txt not checked |
| Reddit | close to the owner's texts | only through the official research access, `benchmark_only`; dropped by project decision on 2026-09-29 | not usable for training |

[sources: LREC 2022 paper, sections 3 and the TERMS-OF-USE files of the repositories; NHTSA data dictionary and catalogue record; DC catalogue record; Cologne dataset page; GermEval pages; Apple and Google terms; spec 001 R2] (confidence: high where a licence is named)

Two consequences:

- **A lawful source exists for German short texts, and it may be used for training.** For English there are two candidates to check.
- **It is not app reviews.** Citizen contributions have the right length, language and topic, but people write proposals to a city, not complaints about an app. How well that carries over to reviews is open. The survey above suggests a loss.

### The plan cannot get its German texts from the index

- T036 of spec 025 wants at least 500 usable chunks per language from the resource index. The index holds 7,846 entries, but only **2 German texts, both papers**, and 77 English ones (55 papers, 15 reports, 4 articles, 3 books). `pilot-v2` adds 111 German and 69 English chunks; 60 of its 150 main chunks are from forums. — [source: private index, state of 2026-11-01, counted on 2026-12-20; spec 025, Clarifications] (confidence: high)
- This blocks spec 025 for German whatever happens with short texts. The CIMT texts would close the gap. — [arithmetic] (confidence: high for the number of texts; whether they pass the usual checks is open)

### The ten fields

Torres names needs, pain points and desires; she structures them by the moments of an experience map and then from broad to specific; she sizes them by how many customers are affected and how often; and she keeps solutions out of the opportunity space. She does not use functional, emotional and social jobs, and does not ask which dimension a customer wants to improve. — [source: producttalk.org, article of 2023-12-06] (confidence: high)

| Field | Opportunity Solution Tree of the concept | ODI (on hold) | How it is labeled | Found |
|---|---|---|---|---|
| `situation` | **needed**: groups needs by the moment in which they arise | context of an outcome | pass 2 | the strongest of the ten |
| `states_solution` | **needed**: keeps solutions out of the needs, and collects them for step 4 of pass 2 | outcomes must be free of solutions | pass 2 | needed; citizen contributions are full of proposals |
| `executor_role` | useful: size by segment, keep customer and user apart | job executor | pass 2 | by definition empty for "I", "we", "people", so mostly empty in reviews; fills in reports |
| `improve` | useful, not required: a theme per need (time, cost, reliability …) | metric of an outcome | pass 2 | serves the wish for a topic per item from using 0.1.3; that it only serves ODI is not right |
| `mode` | useful: branches of the tree | context | pass 2 | the rule decides on the words of the quote alone, so a word list in code can do most of it; no model needed |
| `language` | technical | technical | code | free |
| `job_kind` | not used | **needed** | pass 2 | ODI only |
| `actor_pair` | not in the method | separate executors | pass 3, extra sample | serves neither directly |
| `means_end` | hint for parent and child; cairn already supplies that relation | links step and goal | pass 3, extra sample | doubled by cairn |
| `order` | sequence of the experience map | order of job steps | pass 3, extra sample | needs two events in one text, rare in short texts (assumption) |

[sources: [opportunity interface](../../../topics/productdev/research/opportunity-interface/README.md); brief v3; concept]

Of the two first impressions from the sessions, "role, situation and `states_solution` are clearly needed" holds for two of three; role is useful but stays mostly empty in short texts. "`job_kind` and `improve` are mainly ODI" holds for `job_kind` only.

### Cost and size of the benchmark

Upper bounds for one remote reference at the list price of 2026-11-28, with the output limit fully used. The local reference costs no cash, at about 30 s per call:

| Case | Chunks × passes | Cash | Local GPU time |
|---|---|---|---|
| agreement pilot as planned, without the link sample | 200 × 3 | EUR 1.8 | 5 h |
| agreement pilot without links | 200 × 2 | EUR 1.2 | 3.3 h |
| full pool as planned, with the largest link sample | 1,400 × 3 | EUR 12.6 | 35 h |
| full pool without links | 1,000 × 2 | EUR 6.0 | 17 h |

[source: prices and sample sizes of spec 025, size of the approved package; arithmetic] (confidence: medium; token counts estimated from characters)

- **EUR 25 is enough for the references in every case.** Baselines come on top, at prices not chosen yet.
- **500 or 600?** 600 was needed because pilot, holdout, extension and the link sample leave nothing for the full benchmark. Without links, 500 per language leave 200 for it even if the extension is drawn (500 − 100 − 100 − 100), and 300 if not. Whether 200 to 300 separate 2 F1 points is decided after the pilot, as the spec says.

### Speed, cost and local models

Added on 2026-12-20 after the owner's question whether open models on the project's own DGX Spark can do the labeling.

- **Money was not the obstacle so far.** The budget ledger records EUR 22.04 for the whole project, EUR 4.05 of it for scout-large 0.1.0. — [source: budget ledger, read 2026-12-20] (confidence: high for what is recorded)
- **Hosted large models were slower per text than local ones.** Labeling 200 training texts in the spike of September 2026 took 96 s per text with the hosted MiMo V2.6 Pro, and 12 to 20 s with local Qwen models. One request at a time; hosted models can run in parallel. — [source: [spike report](../../../topics/productdev/reports/spike-v2/spike-report.md), throughput table only] (confidence: high)
- **Two local teachers are already cleared.** For cairn the owner approved GLM-4.7-Flash (MIT) and gpt-oss-120b (Apache-2.0). Both run on the DGX Spark, their licences allow training on the output, and neither belongs to a family of the current references (Qwen, DeepSeek). — [source: decision `D-cairn-022-teacher`, branch of feature 022, not merged] (confidence: high)
- **A local teacher is no sure thing.** For cairn, GLM-4.7-Flash failed the teacher pilot without reasoning (0.23 against a threshold of 0.60) and passed narrowly with it (0.62). That was a different task. — [source: same decision] (confidence: high)
- **One round takes about a night.** 600 texts × 2 passes at 20 to 30 s per call are 7 to 10 hours; training 0.1.0 took about 40 minutes. The speed with reasoning on and with the longer guideline v3 is not measured. — [arithmetic from the spike and the recipe] (confidence: medium)
- **What took the weeks is the order of the work.** From spec to published model, 0.1.0 took six days (2026-10-02 to 2026-10-07). The plan for 0.2.0 dates from 2026-11-27, and after more than three weeks no text has been labeled, because guideline, benchmark and agreement come before the first model. — [source: git history; spec 025] (confidence: high)
- **Most parts of a first round exist.** 1,100 training texts of 0.1.0 are stored and redacted, guideline v3 is approved, and the code that labels with it is written, on the unmerged branch of spec 025. Missing: the step from the new labels to training rows, and a way for short texts into the corpus. — [source: file count in the training set, branch of spec 025, read 2026-12-20] (confidence: high)
- **The constitution allows a faster order.** A technical spike may train a model before the agreement pilot and without a frozen benchmark. It needs its own spec with size bounds and a budget; its labels and its model may never be released or reused. The code is stricter: a source a spike took texts from never trains a released model. All other rules hold: no Claude, references never teach, licences, redaction. — [source: constitution, "Technical Spikes"; `corpus/separation.py`] (confidence: high)

### Law

- Plain-language terms that forbid mining count as an opt-out (D6). The question is before the CJEU since 2026-12-17, so D6 stays. — [source: [legal watch](../../../compliance/legal-watch.yaml)] (confidence: high)
- The source class `forum-review` allows use in the benchmark only. The CIMT texts need a source class of their own, with a legitimate-interest assessment, before they are fetched. — [source: `source-classes.yaml`, decision D10] (confidence: high)
- Share-alike binds a model when it is released. CC BY-SA is on the allowlist for training, and a spike model is never released, so the open licence question does not block a trial. It decides the usage class of a released model. — [source: constitution, Principle VI and "Technical Spikes"; [licence allowlist](../../../compliance/lists/licence-allowlist.yaml)] (confidence: high for the project's rules; not legal advice)

## Evidence Against the Idea

1. **The owner has the predecessor and does not use it, and better quality removes only one of the two reasons.** If using it stays cumbersome, a better model may stay unused as well.
2. **The time is remembered, not measured.** The concept asks for a run by hand with the time per step before anything is built. It has not happened; the look back of 2026-12-20 was done on work of AI agents and has no time per step.
3. **The texts the owner reads most cannot be used for training.** App reviews and Reddit are closed, so 0.2.0 would learn from neighbouring texts, and studies show that this costs quality.
4. **The plan is large and its riskiest part is untested.** Nine phases, ten fields, two kinds of head. No real text has been labeled with guideline v3, and nobody knows whether two references agree on it. cairn got stuck at exactly this point.
5. **The plan was not made for this need.** It aims at long texts and at a method that is on hold; three of its fields need a third labeling pass and their own sample.
6. **A gain in F1 is not a gain in time.** No test in the plan measures whether the owner reaches a list of needs faster. I5 asks an outside person, and only for `released`.
7. **Rounds that do not end are a risk of their own.** Earlier spikes lost days to crashes of the training machine and dropped connections. Without a fixed number of rounds a fast trial becomes the next open matter.
8. **A faster list may not lead to a faster decision.** In the one case looked back on, the decision did not wait for evidence but for thresholds, a place to keep the hypotheses, and interviews. No extraction model supplies those.

## Gaps & Open Questions

- [NEEDS CLARIFICATION: How long does each step take when measured?]
- [NEEDS CLARIFICATION: Do two references agree on needs in short texts? Only a pilot can tell.]
- [NEEDS CLARIFICATION: Do reviews contain few jobs, or does 0.1.3 miss them? Only permitted references can tell; the same pilot answers it.]
- [NEEDS CLARIFICATION: English short texts: does the DC dataset have a free-text field, and are NHTSA texts too narrow?]
- [NEEDS CLARIFICATION: CIMT: does the CC BY licence of the process files hold although the README puts the annotated corpus under CC BY-SA? Using only the texts under their own terms is the cautious reading; a short question to the authors would settle it. Needed before step 3, not for the trial.]

## Sources

Read under the rule for public pages in [`docs/sessions/ideas.md`](../../../docs/sessions/ideas.md).

- https://arxiv.org/abs/2503.01870 (Timoshenko, Mao, Hauser; v2, 2026-04-08; full text read in the parts cited)
- https://dspace.mit.edu/handle/1721.1/122049 (Timoshenko, Hauser 2019; abstract only)
- https://arxiv.org/abs/2112.13497 and https://doi.org/10.1007/s10664-022-10254-y (Devine, Koh, Blincoe)
- https://aclanthology.org/2022.lrec-1.308 (Romberg, Mark, Escher)
- https://github.com/juliaromberg/cimt-argument-mining-dataset, https://github.com/juliaromberg/cimt-thematic-categorization-dataset, https://github.com/juliaromberg/cimt-geographic-location-dataset (README and terms files only)
- https://static.nhtsa.gov/odi/ffdd/cmpl/CMPL.txt, https://catalog.data.gov/dataset/nhtsas-office-of-defects-investigation-odi-complaints-complaints-flat-file
- https://catalog.data.gov/dataset/vision-zero-safety
- https://www.offenedaten-koeln.de/dataset/sags-uns-anliegenmanagement-koeln
- https://sites.google.com/view/germeval2017-absa/data, https://huggingface.co/datasets/uhhlt/GermEval2017
- https://www.apple.com/legal/internet-services/itunes/de/terms.html, https://policies.google.com/terms, https://play.google.com/intl/de_de/about/play-terms/index.html
- https://www.producttalk.org/opportunity-solution-trees/
- Not readable: Reddit User Agreement (fetch refused), Boston Vision Zero dataset (HTTP 403)
