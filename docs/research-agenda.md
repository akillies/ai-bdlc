# Research agenda

| Status | Version | Date |
|:--|:--|:--|
| Informative | 0.8 | 15 December 2026 |

What AI-BDLC must show with evidence, and how.

The framework makes design choices that evidence should confirm or correct. This agenda states each claim, the evidence that would support or refute it, and how to gather it. Results, including negative ones, will be published. The first round is exploratory: its purpose is to estimate effect sizes, so that later studies can be sized properly.

| # | Question | Method | Measures |
|---|---|---|---|
| 1 | Do small businesses have the data the framework needs? | Survey of 300 to 500 owners of 5 to 50 person firms across services, product and regulated sectors | Share tracking time, invoices, win rates and outcomes; owner hours available; current AI use |
| 2 | How much of a small firm's time is routine coordination? | Two-week task diaries in 15 to 20 firms | Share of hours by category; handoffs; cycle times |
| 3 | Does the framework improve results against a fair comparison? | Staggered pilot in 12 to 20 firms with a wait-list control; metrics registered before the start; 90 days minimum, six months preferred | Cash collected; days to payment; hours; client complaints and reversals as paired trust outcomes |
| 4 | Is a Compass-fit judgment by a model reliable? | Blind scoring of 200 to 500 real work items by a model, a second model and people, repeated across model versions | Agreement statistics (for example Cohen's kappa); run-to-run variance |
| 5 | Does the priority method beat simpler options? | Compare the full method, a tiered list, a plain list and owner judgment on the same items, scored on later outcomes | Realized contribution; reversals; owner time |
| 6 | Do reviewers read what they approve? | Seeded test items in approval queues | Catch rate; time per approval; edit rate |
| 7 | Does a Compass that can refuse revenue help or hurt? | Within the pilot, compare firms that apply the "what we will not do" box strictly with those that do not | Cash; margin; client retention |
| 8 | Is a seat that looks for revenue the business is missing worth running? | Observe-only quarter in 5 to 10 firms | Predicted against realized revenue; opt-outs; complaints; cost against the cap |
| 9 | What does running the framework cost? | Time logs for owners, operators and reviewers in the pilot | Hours per week by role against the hours the primer states |
| 10 | Do staff and clients accept it? | Interviews and short surveys in pilot firms | Perceived fairness, transparency, job security; client comfort with agent-assisted work |
| 11 | Do evaluations predict outcomes, and what do they cost? | In pilot firms, compare each seat's evaluation pass rate with later complaints and reversals in the same category; log hours spent building and maintaining sets | Correlation between pass rate and outcomes; errors prevented per hour of upkeep; share of cases handed to people over time |
| 12 | Do the business and engineering frameworks work better together than apart? | Among software-building pilot firms, compare those running AI-BDLC with AI-SDLC against those running either alone | Conflicts escalated and time to resolve them; rework from priorities that changed mid-build; cash and quality outcomes |
| 13 | How much of a business can run on a modest model when the structure is complete? | A paired comparison on the same held-back cases, with the same role packs and equal tuning effort for a small open weight model and a frontier model, against a margin set before testing, with hardware counted in the small model's cost | Evaluation pass rate by task category and model tier; cost per run; share of routines that pass on the smaller model |
| 14 | What does a change of model cost a firm in earned autonomy? | In pilot firms, record each change of model, the levels held before and after, and the time to regain them | Days at a lower level; whether rerunning the held-back cases and a short shadow run is enough to keep a level |

On question 13, the hypothesis in full: for a task category with a written standard, an evaluation set and fixed-rule checks, an open weight model on the firm's own hardware can match a frontier model within a margin chosen before testing, at a lower cost per accepted output. We expect that to hold for classification, extraction and templated drafting, and to fail for open-ended synthesis and for handling untrusted input.

Depth case studies (four to six firms, including at least one that stopped and one in a regulated sector) will report real numbers with the firms' consent, alongside interviews with owners, staff and a sample of clients.
