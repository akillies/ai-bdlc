# RFC-0015: Operating at a few hundred people

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** kit/; docs/implementation-paths.md; spec/spec.md §6, §9, §13

## Problem

AI-SDLC can govern hundreds of engineers because it stands on what engineering already has: a shared repository, verified identities, permissions, review and continuous checks. The business side of a company has no such substrate. The kit therefore runs for one person or a small team on one machine, and a department of two hundred has no way to use it together. The method does not change with size. The plumbing does.

## Proposal

Reach a few hundred people in three steps, each usable on its own.

1. **The business folder as a repository.** Keep the folder in a hosted git repository. Identity, permissions, history and review then come from the host. A change to a governed document is a pull request, approval is a review by a listed person, and the scheduled check runs as a workflow. The decision record stays append-only and is anchored outside the repository.
2. **People work from where they already are.** The MCP server runs over HTTP behind the organization's sign-on, so each person reaches their brief and decisions from their own assistant. Approvals can also arrive in chat or email, with the reply recorded under the verified name. Nobody outside the operators needs a command line.
3. **One folder per unit, one view above.** Each business unit keeps its own Compass section, list, seats and record. A parent folder holds the company Compass, position and plan, and reads each unit's signals, drift and return. A unit's goals name the company goals they serve.

Requirements to add: a person's identity is verified by the platform and never asserted by the caller; two units cannot write to one record; a company-level view never exposes one unit's client data to another.

## Alternatives considered

Build a hosted service first. Set aside for the open kit: it would put the standard behind a product. A service can follow as a second implementation. Leave scale to adopters. Set aside: every adopter above about twenty people would rebuild the same three things.

## Effect on conformance

Adds a conformance profile for multi-person operation. Single-machine use is unchanged.

## Effect on AI-SDLC parity

Step 1 puts the business record on the same substrate as the engineering record, which makes joining them (bridge §5) a matter of two repositories and one identity provider.

## Evidence

None from use. Depends on RFC-0005 for identity, RFC-0002 for figures from systems of record and RFC-0014 for stable contracts.

Measured on 1 December 2026 on one laptop: with 20,000 record entries a gate decision takes 0.26 seconds, and with 200,000 it takes 2.15 seconds, because every command reads and verifies the whole record under one lock on the folder. The time grows in step with the record, so near three million entries the pre-tool hook's 30-second limit would fail every call. A kept head of the chain, verification from a checkpoint, and a shared lock for commands that only read are the first changes this proposal needs. An entry interrupted between the record and its anchor also blocks the gate until a person anchors again, which wants a recovery step of its own.
