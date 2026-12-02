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
