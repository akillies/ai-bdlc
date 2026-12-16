# Implementation paths: what it takes to run

| Status | Version | Date |
|:--|:--|:--|
| Informative | 0.8 | 15 December 2026 |

Products and their status as understood on 2026-12-01, from the vendors' own documentation and announcements listed at the end. This field moves monthly. Check each item before building on it.

## What this repository is, and what it leaves to you

AI-BDLC supplies the content of governance: the Compass, the task categories, the levels each agent seat has earned, the evidence a promotion needs, the limits, the role packs. The reference kit shows that those rules are precise enough to execute, on a folder of files.

It does not supply a running agent, connections to your systems, a place for people to approve from, a scheduler, or identity. Those exist as products, and in 2026 most of the enforcement points this framework needs are sold ready-made. The work of an implementation is to load AI-BDLC's rules into the enforcement points a business already has or can rent. This page maps where.

## The eight hooks and who sells them

| Hook (implementation) | What now exists to carry it |
|---|---|
| 1. Identity for seats | Agent identities in corporate directories (Microsoft Entra Agent ID), per-agent credentials and consent in agent platforms (Amazon Bedrock AgentCore Identity), enterprise-managed authorization, an official extension to the Model Context Protocol |
| 2. Systems of record | Vendor-hosted MCP servers for common business systems: Google Workspace, Slack, QuickBooks, Xero, HubSpot. Data platforms expose governed tables and functions as managed MCP servers (Databricks with Unity Catalog) |
| 3. Event log | A SQL table on any platform; a queue in front of it at scale |
| 4. Knowledge store | Shared drive folders at the small end. A governed catalogue at the large end |
| 5. Decision record | An append-only table, with the platform's audit log beneath it |
| 6. Evaluation harness | Managed evaluation services (AgentCore Evaluations, MLflow on Databricks), or a script |
| 7. Approval surface | Human approval built into agent frameworks (human-in-the-loop approvals in the Cloudflare Agents SDK; per-tool approval in the OpenAI Agents SDK; permission callbacks and pre-tool hooks in the Claude Agent SDK), surfaced in Slack or email |
| 8. Limits and the stop | Policy engines that allow or deny each tool call outside the agent's code (Cedar policies on an AgentCore Gateway; Cedar in MCP gateways), and model gateways that meter and cap spend (Cloudflare AI Gateway, Unity Gateway) |

Hook 8 matters most. A deterministic check on every tool call, running outside the agent, is now a standard product feature. AI-BDLC's gate is the business logic that decides what such a check should say: this seat, in this task category, at this level, with this reach, may or may not proceed.

## Paths by size

Each path names one workable combination. Others are possible at every size.

### Path 0. On paper (any size, no agents yet)

The Compass, the priority list, the weekly meeting and the staff statement, in a word processor or a shared drive. No infrastructure. This is conformance Level 1, and it is where every business should start.

### Path 1. One desk (one person to about fifteen)

| Part | Carried by |
|---|---|
| Company memory | A shared drive folder (Google Drive or the equivalent), holding the business folder |
| Seats | One agent harness on one machine that stays on, connected to the kit's MCP server in seat mode |
| Systems of record | The vendors' hosted MCP connectors, read-only at first |
| The gate and the record | The reference kit, reached over MCP, with the harness's pre-tool hook gating the seat's other tools |
| Approvals | In conversation, from the assistant each person already uses, connected to the kit's MCP server in person mode |
| Schedule | The harness's scheduled tasks, or the operating system's |
| Metering | The model provider's usage console, with a spending cap set there |

Estimated effort: several days of setup by someone technical, then an hour or two a week of technical upkeep, beside the operating time set out in the [primer](../spec/primer.md). The weak point is that everything runs under one account on one machine. This path is what the kit supports today, and it is enough to run a first seat.

### Path 2. A small cloud (about ten to two hundred)

| Part | Carried by |
|---|---|
| Seats | Agents on a serverless platform with per-agent state and built-in pause for approval (for example the Cloudflare Agents SDK on Durable Objects) |
| The gate | A small service the agents must call, holding levels and limits in SQL, the same rules as the kit |
| The record | An append-only SQL table, written only by the gate service |
| Systems of record | Hosted MCP connectors behind an MCP gateway that applies policy to each call |
| Approvals | A chat application with buttons, calling the gate service |
| Metering | A model gateway with per-seat keys and budgets |
| Tenancy | One database per client where the firm runs seats for clients |

This is the first path with real separation between a seat and what governs it, because the gate and the record run as a service the seat can only call.

### Path 3. An enterprise on a hyperscaler (two hundred and up)

| Part | Carried by |
|---|---|
| Identity | Every seat a non-human identity in the directory, with conditional access |
| Seats | The platform's managed agent runtime |
| The gate | The platform's policy engine on its tool gateway, loaded from the kit's policy export and regenerated when a promotion or demotion is recorded |
| Evaluation | The platform's evaluation service runs the sets. The sets, their owners and their pass marks stay as AI-BDLC defines them |
| Registry | The platform's agent registry holds the seats. The role map says which role and accountable person each belongs to |
| The record | The platform's audit trail, plus a decision table that adds the business fields: category, level, evidence, approver |

Amazon Bedrock AgentCore and Microsoft Agent 365 with Entra Agent ID each cover most of this column. What neither supplies is the business content: which categories exist, what evidence earns a level, who answers for a seat, and how the list is ranked.

### Path 4. A data platform at the centre (any size with a lakehouse)

Where the business already runs on a governed data platform, the company memory belongs there. On Databricks, for example: the event log as tables, views built from it, Unity Catalog as the permission layer and the place data classes are enforced, managed MCP servers as the way seats read governed data, the platform's gateway for metering, and MLflow for evaluation runs. This path combines with Path 2 or Path 3, which carry the seats and the gate.

## What the kit carries today

| Hook | Specified | In the reference kit | For an enterprise |
|---|---|---|---|
| 1. Identity | Yes | Names in a role map, taken on trust | The adopter's directory. Not built |
| 2. Systems of record | Yes | None. Vendor MCP connectors, gated by the hook | The adopter's connectors |
| 3. Event log | Yes | One append-only file | The adopter's store |
| 4. Knowledge store | Yes | Folders of versioned, signed documents | The adopter's catalogue |
| 5. Decision record | Yes | Hash-chained, with an external anchor, and an export in AI-SDLC's audit format | An append-only store and a log pipeline. Not built |
| 6. Evaluation harness | Yes | Evaluation sets, recorded results, promotion criteria | The platform's evaluation service, fed the same sets |
| 7. Approval surface | Yes | The brief and approvals over MCP, in a person's own assistant | Chat with sign-in. Not built |
| 8. Limits and the stop | Yes | The gate, a pre-tool hook, and a policy export as a decision table and illustrative Cedar | The platform's policy engine, loaded from the export |

Three integration surfaces exist: the MCP server ([kit README](../kit/README.md)), the policy export ([adapters/policy](../kit/adapters/policy/README.md)), and the AI-SDLC adapter ([adapters/ai-sdlc](../kit/adapters/ai-sdlc/README.md)). Worth building next: the gate as a hosted service over HTTP with the protocol's enterprise-managed authorization, with the record in SQL and approvals in chat; and a loop that reads a gateway's log back into the record, so evidence gathered on a platform decides promotions in the folder.

## Fitting an existing estate

An enterprise already has an authoritative system for most of what this framework touches. The framework should be loaded into them, and should not stand beside them as a second control plane.

| Concern | Authoritative system | What AI-BDLC adds |
|---|---|---|
| Who a person or a seat is | The directory, single sign-on, group membership | Which role and accountable person each seat belongs to |
| Whether a tool call is allowed | The gateway's policy engine | The content of the policy: categories, levels, limits, regenerated on each change |
| A change to production | The change management system | A promotion is a change. Record it there, with the evidence |
| Audit and monitoring | The log pipeline and its retention | Business fields on each entry: category, level, evidence, approver |
| Data protection | Data loss prevention and the data catalogue | Data classes named per task category |
| Records | Retention schedules and legal hold | Which entries are decisions of record |
| Environments | Development, test and production | Evaluation sets and shadow runs belong in test; levels are earned in production |
| Continuity | Region, residency and recovery plans | The business folder is plain files and moves with them |

## What stays hard at every size

- Writing the Compass, the standards and the role packs. No platform does this, and it is most of the value.
- Deciding the first task categories, and collecting real cases for them.
- The work with people in [change](guides/change.md).
- Keeping one source of truth when policy lives in a platform. Policy export exists to solve that.

## Sources, as read on 2026-12-01

- Cloudflare, Agents Week 2026 recap and Agents documentation: https://blog.cloudflare.com/agents-week-in-review and https://developers.cloudflare.com/agents/
- Amazon Bedrock AgentCore developer guide and release notes: https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/release-notes.html
- AWS Security Blog on Cedar in AgentCore Policy: https://aws.amazon.com/blogs/security/why-policy-in-amazon-bedrock-agentcore-chose-cedar-for-securing-agentic-workflows/
- Databricks, MCPs and agent tools: https://docs.databricks.com/aws/en/agents/mcp-tools
- Google Workspace, configuring the Workspace MCP servers: https://developers.google.com/workspace/guides/configure-mcp-servers
- Microsoft Entra Agent ID, what's new: https://learn.microsoft.com/en-us/entra/agent-id/whats-new-agent-id
- Claude Agent SDK, hooks and permissions: https://code.claude.com/docs/en/agent-sdk/hooks
- OpenAI, guardrails and human review: https://developers.openai.com/api/docs/guides/agents/guardrails-approvals
- Model Context Protocol specification, 2026-07-28: https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Docker, MCP policy reference: https://docs.docker.com/ai/governance/reference/mcp-policy/

Hosted connectors for Slack, QuickBooks, Xero and HubSpot are reported by secondary sources and were not checked against each vendor's own documentation.
