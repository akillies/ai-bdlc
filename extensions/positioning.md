# Positioning and prior art

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. What AI-BDLC builds on, what sits beside it, and what it adds. Facts about other projects and products were checked on 2026-12-01; sources are in [references.md](../docs/references.md).

## Where AI-BDLC sits

| Layer | Examples | What it governs |
|---|---|---|
| Open protocols and formats | Model Context Protocol, Agent2Agent, AGENTS.md and Agent Skills (all hosted by the Linux Foundation's Agentic AI Foundation); OpenTelemetry generative-AI conventions (in development); W3C PROV | How agents connect, talk to each other, receive instructions and report |
| Agent harnesses | Personal and coding agents that load instruction files, skills and memory, such as OpenClaw, Hermes Agent, Pi, Claude Code, Codex, Gemini CLI and goose | How one agent runs for one person or team |
| Enterprise agent platforms | For example Microsoft Agent 365 with Entra Agent ID, ServiceNow AI Control Tower, Workday Agent System of Record, Salesforce Agentforce 360, Google Gemini Enterprise Agent Platform, Amazon Bedrock AgentCore, IBM watsonx Orchestrate | Agent identity, registry, permissions, observation and revocation. Most also ship agents for particular functions |
| Evaluation and observability tools | Platforms for test sets, expert review and tracing | Whether one agent or prompt performs to a test set |
| Trust and risk frameworks | CSA Agentic Trust Framework, Knight-Columbia levels of autonomy, NIST AI Risk Management Framework, ISO/IEC 42001 | How far an agent should be trusted, and how AI risk is managed |
| Engineering governance | AI-SDLC | How software is built when agents do much of the building |
| **Business operating layer** | **AI-BDLC** | **Purpose, priorities across functions, economics, evaluations by function, roles and handoffs, and the path to get there** |
| Management systems | EOS, Scaling Up, OKRs, Balanced Scorecard | Human operating rhythm and goals |

AI-BDLC sits above agent harnesses and platforms and beside management systems. It runs on any of the former and feeds any of the latter. See [technology.md](technology.md) for how it applies at each layer.

## What it builds on

| Source | What AI-BDLC takes from it |
|---|---|
| AI-SDLC | Autonomy levels, routing strategies, promotion and demotion, enforcement levels, the multiplicative priority structure, core and evolving identity. See [../spec/ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) |
| CSA Agentic Trust Framework (2026) | Trust earned through demonstrated behaviour, with promotion gates and demotion on incident |
| Knight-Columbia levels of autonomy (2025) | Autonomy as a design decision separate from capability, defined by the person's role |
| Theory of Constraints | Attention to the binding constraint, here usually delivery capacity or cash |
| Cost of delay and weighted shortest job first | Ranking by value and urgency |
| PESTEL and Porter's five forces | A structured reading of the environment |
| EOS, Scaling Up, OKRs | The weekly rhythm and scorecard discipline. AI-BDLC feeds these and does not replace them |
| Model risk management in financial services | Independent validation, inventory and monitoring for anything that influences a decision |
| Occupational benchmarks such as GDPval and APEX | Tasks written and graded by practising professionals, the model for evaluation sets owned by function heads |
| Polanyi on tacit knowledge; Ashby on requisite variety; Beer on viable systems | The argument in the [thesis](../THESIS.md) |

## Closest work

| Work | What it offers | How AI-BDLC differs |
|---|---|---|
| McKinsey, "The agentic organization" | A conceptual model of the agent-era enterprise | AI-BDLC is an open specification with normative requirements |
| California Management Review, "Governing the agentic enterprise" (2026) | A conceptual operating model for autonomous AI at scale | The same |
| Alvarez & Marsal, operating models for agentic AI (2026) | Dimensions and tiers; notes that business and technology leaders must co-own the boundary | AI-BDLC specifies that boundary: see the chain of command |
| Block, "From hierarchy to intelligence" (2026); Miessler, "The AI-native company" (2026) | A thesis and a practitioner's account | AI-BDLC is a method others can adopt and test |
| Paperclip (open-source software, 2026) | Software that models a company with an organisation chart, goals, budgets and governance | AI-BDLC is a specification any software could implement |
| Enterprise agent platforms | Registry, identity and control for agents | AI-BDLC governs the business those agents serve |

## Relation to established practice

Most of the building blocks are older than agents, and are used here on purpose.

| In AI-BDLC | Established practice it follows |
|---|---|
| Contribution, the capacity shadow price, ranking by yield per unit of the binding constraint | Throughput accounting and the Theory of Constraints (Goldratt) |
| Urgency as a cost of delay | Cost of delay divided by duration, as in weighted shortest job first |
| The tiered list for a business without data | MoSCoW prioritisation |
| Paired counter-measures | Paired indicators (Grove) and the balanced scorecard |
| The weekly meeting over a list and a scoreboard | The weekly operating meeting of systems such as EOS and scaling-up practice. It can replace the scorecard part of that meeting, or sit inside it |
| Handoff contracts | Supplier-input-process-output-customer mapping and the definition of done |
| The role map, who owns and who proposes | Responsibility assignment (RACI) |
| Overrides with a reason, an owner and an expiry; approvals by stakes | Delegation of authority matrices |
| Two approvers; the proposer does not score | Segregation of duties |
| Three lines in the enterprise | The three lines model of risk governance |
| Evaluation sets, held-back cases, shadow runs | Machine learning evaluation practice and clinical shadow-mode validation |
| The adoption work in spec/change.md | Established change practice (Kotter, ADKAR) |
| Facts with time; ontology by approval | Records management and knowledge organisation practice |

What is added is their combination into one operating model that agents can be held to, the function-by-function evaluation discipline, and the join with AI-SDLC.

## What it adds

Stated as claims. Searches on 2026-12-01 found no earlier work that covers them; an absence cannot be proven by search, and corrections are welcome as issues.

1. **An open, vendor-neutral specification for the business layer.**
2. **One priority method across every function, with business economics in the ranking:** contribution in dollars, capacity at its shadow price, runway bands, and a trust account. Its building blocks are established; the combination and its safeguards are the contribution.
3. **Evaluations organised by business function and owned by the person accountable for that function,** with a coverage boundary that marks where people decide.
4. **Autonomy earned per task category, on evaluation and shadow evidence, in business work.** Earned and revocable autonomy has clear prior art, cited above. The addition is the evidence required (held-back cases, a shadow run on the current model, a confidence bound, scored outcomes) and a ladder modelled on AI-SDLC's, so a company that builds software can keep the two in step.
5. **A stated bridge and chain of command between business and engineering governance.**
6. **A role map with handoff contracts for the non-engineering functions,** and tribal knowledge treated as an asset with named holders.

## What it does not claim

- Fully autonomous companies.
- Certification or compliance with any standard. It is designed so that an adopter can map it to ISO/IEC 42001 and the NIST AI Risk Management Framework; that mapping is not yet published.
- Proven returns. The evidence it needs is listed in [research-agenda.md](../docs/research-agenda.md).
- That its building blocks are new.

## Why now

Surveys keep reporting the same gap. McKinsey's 2026 State of AI survey reported that most respondents see productivity gains for individuals while a minority see a positive effect on operating profit. Gartner predicted in June 2025 that more than 40 percent of agentic AI projects would be cancelled by the end of 2027, citing rising costs, unclear business value and inadequate risk controls. Meanwhile the open protocols for agents have matured and moved under neutral governance. The plumbing is settling. Whether the business layer can be specified once, in the open, and not rebuilt by each firm, is what this work sets out to find.
