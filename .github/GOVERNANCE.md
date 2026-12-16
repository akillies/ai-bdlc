# Governance

| Status | Version | Date |
|:--|:--|:--|
| Policy | 0.8 | 15 December 2026 |

How AI-BDLC is maintained and changed.

- **Maintainer:** Alexander Kline.
- **Changes:** proposed as numbered RFCs under `rfcs/` (see [CONTRIBUTING.md](CONTRIBUTING.md)), each stating the problem, the proposal, alternatives considered and the effect on conformance. A change to a normative requirement needs maintainer sign-off and an entry in [CHANGELOG.md](../CHANGELOG.md).
- **Versioning:** the specification is versioned as a whole. Breaking changes to normative requirements increment the major version.
- **Relationship to AI-SDLC:** shared concepts (autonomy levels and routing strategies, enforcement levels, company memory, provenance, the chain of command) are kept aligned as [spec/ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) describes. A change to any of them in AI-SDLC opens a matching proposal here. AI-BDLC places no requirement on AI-SDLC; proposals for that project go through its own RFC process. Proposals to align or merge the two go through both projects' change processes.
- **Stability:** from version 1.0, a normative requirement will not be removed or weakened without a deprecation period of at least one minor version. Before 1.0, changes are listed in the changelog with their effect on conformance.
- **Security reports:** acknowledged within seven days ([SECURITY.md](SECURITY.md)).
- **Maintainers:** one today. A second maintainer will be named as soon as an outside contributor has sustained involvement, and the project is open to moving under a neutral steward if it is adopted beyond its author.
- **Interests:** the maintainer contributes to AI-SDLC and wrote some of the RFCs this work builds on (0005, 0009, 0029). The maintainer also advises businesses, including on work of this kind. Neither gives any claim over the framework beyond the licence, and a conforming implementation needs nobody's permission.
- **What stays open:** every requirement of the specification, the schemas, the conformance tests and the reference kit are published under the licence, and none of them will be offered only to those who pay. What the maintainer or anyone else charges for is service: implementing, maintaining and advising.
- **Conformance:** self-declared against the levels in the specification (§14). No certification is offered. The kit's tests are a starting point for an independent suite.
