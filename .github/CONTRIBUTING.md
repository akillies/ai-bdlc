# Contributing

| Status | Version | Date |
|:--|:--|:--|
| Policy | 0.8 | 15 December 2026 |

This project has one maintainer. Issues and proposals are read weekly. Questions about using the framework go to Discussions, where others can answer them too.

AI-BDLC is an open specification. Contributions are welcome from owners, operators, implementers, researchers and people who work alongside agents.

## Ways to contribute

| Contribution | How |
|---|---|
| A question, or a report that something is unclear or wrong | Open an issue |
| A correction to wording, a link or a fact | Open a pull request. Dated facts need a source |
| Field evidence: what happened when you applied a part of the framework | Open an issue labelled `evidence`. Results that contradict the framework are as useful as results that support it |
| A pack for a line of business, or a note for a sector or jurisdiction | Open a pull request under `kit/domains/` or `docs/guides/`, naming the jurisdiction, the date checked and the sources |
| A role pack, an evaluation set or a worked example | Open a pull request under `examples/` or `templates/`. Use fictional firms and data |
| A change to a normative requirement | Write an RFC (see below) |

## RFCs

A change to anything marked MUST, SHOULD or MAY, or to a part shared with AI-SDLC, goes through an RFC.

1. Copy [the RFC template](../rfcs/RFC-0000-template.md) to a new numbered file.
2. State the problem, the proposal, the alternatives considered, the effect on conformance, and the effect on [spec/ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) if any.
3. Open a pull request. Discussion happens there.
4. The maintainer accepts, asks for changes or declines, with reasons recorded on the pull request.

## Style

- Plain business English. A business owner with no technical background should be able to read the primer and the examples.
- State what a thing is. Avoid hype, filler and jargon.
- Canadian spelling (organization, authorize, licence as a noun, judgment, catalogue).
- Normative statements use MUST, SHOULD and MAY.
- No real client, employer or personal data, anywhere.
- Name third-party products only where needed, with the date checked.

## Code

The kit uses the standard library only; a change that needs a dependency to run is declined. Before proposing a change to the kit:

```
python3 -m unittest discover kit/tests
ruff format kit && ruff check kit
```

`ruff` is a contributor's tool and is not needed to run the kit. Its settings are in `kit/ruff.toml`. A new module of the core imports only from modules beneath it ([architecture](../kit/ARCHITECTURE.md)).

## Conduct

Be direct about ideas and courteous to people. Critique the work and say what would improve it. Harassment and personal attacks are not accepted.

## Licence

By contributing you agree that your contribution is licensed under the Apache License 2.0, as the rest of the repository is, and you confirm that you have the right to submit it. You keep the copyright in what you contribute.

Do not submit confidential material, or anything belonging to a client or an employer that you are not free to share. Field evidence should be anonymized unless the business has agreed to be named.
