# RFC-0028: Shared skills, and a first one for output load

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/glossary.md (Skill); new `community/skills/` (informative). No requirement changes.

## Problem

Every approval in this framework rests on a person reading what a seat wrote and judging it. The specification governs who may approve and records what was signed. It says nothing about the state of the reader.

That state is narrow and it moves. Human behaviour runs at about ten bits a second (Zheng and Meister, 2025). A model writes text many times faster than a person reads it: the average adult reads non-fiction at about 238 words a minute (Brysbaert, 2019). Alertness is not flat across a day: there is a dip after lunch that shows up even without lunch (Monk, 2005), and across 21,867 clinic visits antibiotic prescribing rose hour by hour through each session (Linder et al., 2014).

For example, a seat at the Supervised level asks its accountable person to approve moving a launch date. At 9am it sends 200 words with three options and the person weighs them. At 4:30pm it sends the same 200 words and gets a signature. Whether it got a judgment is another matter, and the record cannot tell the two apart.

There is a second, smaller problem. A skill belongs to one role pack, and a routine calls only the skills its own pack holds (R-ROL-8). Some skills are the same for every role, and how a seat talks to its person is one of them. There is no place to publish such a skill for others to copy.

## Proposal

**1. Shared skills.** Add `community/skills/`, one folder for each skill, holding a `SKILL.md` in prose and a role pack entry (`id`, `does`, `needs`, `steps`) that validates against `kit/schemas/role-pack.schema.json`. A shared skill is a template. It has no effect until a person copies its entry into a role pack and that pack is approved as it stands, as R-ROL-8 already requires. Nothing in `community/skills/` is normative.

**2. A first shared skill, the Dimmer** (`community/skills/dimmer/`). It shapes what a seat says to a person by the hour of that person's working day.

| Gear | Hours into the day | Words before any fold | Sentences | Choices offered |
|---|---|---|---|---|
| 1, full beam | 0 to 2 | up to 200 | average under 20 words | two or three, the pick first |
| 2, working light | 2 to 4, and 6 to 7 | up to 140 | under 17 words | a pick and one alternative |
| 3, low | 4 to 6 | up to 90 | under 14 words | one recommendation |
| 4, night light | 7 onward | up to 60 | under 12 words | one, shaped as a yes or no |

What never dims: facts, figures, units, names and dates stay exact; uncertainty is stated; a warning about safety, money or anything that cannot be undone is never folded away; and the one thing most worth checking is named, more prominently as the gears drop. In gear 3 or 4 a decision that is high stakes and can wait is flagged as able to wait, with its due date. The person still decides.

The gears apply only to what a seat says to its person. Work written for someone else is written for that reader.

**3. Glossary.** Add to the entry for Skill: "A shared skill is a published template for one. It takes effect only inside an approved role pack."

**Not proposed here, but worth a later RFC if the evidence holds:** a requirement that anything put in front of a person for approval SHOULD name the one thing most worth checking.

## Alternatives considered

- **No change.** Leave the length and shape of output to each model's defaults. Set aside because those defaults lean long (Saito et al., 2023) and take no account of the reader's hour.
- **A normative requirement now.** Set aside because there is no field evidence yet. A template that adopters can try is the cheaper way to get some.
- **One short format at every hour.** Set aside because it wastes the morning, when a person can weigh options and usually wants the reasoning.
- **A place under `kit/domains/`.** Set aside because the skill is not tied to a line of business.

## Effect on conformance

None. No level changes and no requirement is added. An adopter who wants the skill copies its entry into a role pack and has that pack approved again.

## Effect on AI-SDLC parity

None. Nothing in `spec/ai-sdlc-bridge.md` is touched.

## Evidence

- Zheng, J. and Meister, M. (2025). The unbearable slowness of being: Why do we live at 10 bits/s? Neuron, 113(2). https://pubmed.ncbi.nlm.nih.gov/39694032/
- Monk, T. H. (2005). The post-lunch dip in performance. Clinics in Sports Medicine, 24(2). https://pubmed.ncbi.nlm.nih.gov/15892914/
- Linder, J. A. et al. (2014). Time of day and the decision to prescribe antibiotics. JAMA Internal Medicine, 174(12). https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/1910546
- Saito, K. et al. (2023). Verbosity bias in preference labeling by large language models. https://arxiv.org/abs/2310.10076
- Brysbaert, M. (2019). How many words do we read per minute? A review and meta-analysis of reading rate. Journal of Memory and Language, 109, 104047.

The skill is version 0.1 and has not yet been run across a real working day. It would be a mistake if any of these showed up in an adopter's record: approvals given in gear 3 or 4 are corrected or overturned more often than those given in gear 1; a figure or a warning is traced as dropped to fit a word budget; or people turn it off within a week.
