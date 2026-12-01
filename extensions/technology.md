# Technology map

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. How AI-BDLC relates to the technology a business is likely to use, from one person's agent to an enterprise platform. Checked on 2026-12-01. This document will date quickly; the specification does not depend on any product named here.

## 1. What the framework needs from technology

AI-BDLC is technology-neutral. It needs eight things, listed in [../spec/implementation.md](implementation.md): identity for seats, read access to systems of record, an event log, a knowledge store, a decision record, an evaluation harness, an approval surface, and limits with a stop. Any stack that supplies them can run the framework.

## 2. How each part maps to current technology

| AI-BDLC part | One person with a personal agent | Enterprise |
|---|---|---|
| Compass, role packs, playbooks | Instruction files the harness loads at start (the AGENTS.md convention and its equivalents) and skills in the Agent Skills format | The same content, served from the knowledge store through the platform's context and skill mechanisms |
| Company memory | The harness's memory files, kept in a folder or repository the person owns | A governed store with an event log and views |
| Connections to systems of record | Model Context Protocol servers for mail, calendar, accounts and files | The same protocol behind a gateway, with scopes per seat |
| Agents dealing with other agents | Rare | The Agent2Agent protocol, under the rules in [../spec/inter-firm.md](inter-firm.md) |
| Seat identity | A separate account and credentials for the agent | Non-human identities in the corporate directory. Open standards for agent identity are still in draft at the IETF, and NIST has work in progress |
| Decision record | A structured log file | An append-only store, exportable in W3C PROV |
| Telemetry | Optional | OpenTelemetry generative-AI conventions, with the version pinned because they remain in development |
| Evaluation harness | A spreadsheet of cases and a second model or a later blind read as scorer | An evaluation platform or the agent platform's own evaluation service, with a registry of sets |
| Autonomy levels, limits and the stop | Harness permission settings, a spending cap and an off switch | Policy enforced at the platform or gateway, outside the agent |
| Registry of seats | A single file | The agent platform's registry or system of record |

## 3. Notes by layer

**Protocols.** The Model Context Protocol and AGENTS.md are stewarded by the Linux Foundation's Agentic AI Foundation, and Agent2Agent is also a Linux Foundation project. Agent Skills is an open format for packaged instructions. For an adopter this means the formats in which a Compass, a role pack or a playbook are written are portable between harnesses and platforms. Charter P9 depends on that.

**Personal harnesses.** Always-on personal agents load a small set of files describing who they work for, what they may do and what they remember. A Compass, a tiered priority list, a role pack and an agent seat record (see [../templates/](../templates/README.md)) are files of exactly that kind. A person can adopt Level 1 conformance by adding them. See [../spec/scale.md](scale.md) §2.

**Enterprise platforms.** The major platforms now provide an agent registry, identity, policy and observation, and several observe agents built on other vendors' platforms. They answer which agents exist and what they may touch. They do not say what the business should do next, what good work looks like in each function, or when a seat has earned more. AI-BDLC supplies those, and uses the platform to enforce the result.

**Evaluation tools.** Evaluation platforms increasingly let non-engineers review outputs and maintain test sets. AI-BDLC adds the organisational method: which function owns each set, what the set must contain, and what follows from a pass or a failure.

**Trust frameworks and standards.** The CSA Agentic Trust Framework and the Knight-Columbia levels are the nearest relatives of the autonomy model used here and in AI-SDLC. ISO/IEC 42001 and the NIST AI Risk Management Framework operate at the level of the management system; AI-BDLC is designed so its record and controls can serve as evidence under either.

## 4. What is unsettled

- Open standards for agent identity and authorisation are not final.
- Telemetry conventions for agents are still in development.
- No standard format exists yet for an evaluation set, a role pack or a trust record. AI-BDLC describes their contents in prose. Machine-readable schemas are planned, and will follow existing standards where they emerge.
