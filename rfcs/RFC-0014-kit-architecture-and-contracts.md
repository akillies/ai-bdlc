# RFC-0014: Kit architecture and stable contracts

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** kit/; kit/schemas/; conformance/; GOVERNANCE.md

## Problem

The kit will be extended, by its maintainer and by others. At the time of writing most of it was one file of about three thousand lines, and nothing said which parts a builder may rely on. The MCP server calls the command line and reads its text output, so a change in wording can break a tool. A business folder made by one version carries no marker that a later version can use to bring it forward. Someone who builds a connector, a new layer or a second implementation has no stable surface to build against.

## Proposal

1. **Name the contracts.** Three things are stable within a major version: the file schemas, the record entry format, and the names and arguments of the commands and MCP tools. Everything else is internal and may change.
2. **Version the folder.** Every business folder states the specification version it was made under. A `migrate` command brings an older folder forward and records that it did.
3. **Structured output everywhere.** Every command offers `--json` with a schema, and the MCP server reads that. Text output is for people and carries no guarantee.
4. **Split the kit along its seams.** Record, documents, gate, autonomy, learning and controls become modules, each loaded the way the direction layer already is: a module registers its commands, its validation and its checks.
5. **Three ways to extend, documented.** A pack adds roles, kinds of task and vocabulary. An adapter connects the kit to another system. A layer adds resources, rules and commands. Each has a template and a test.
6. **A deprecation rule.** A contract is changed only by RFC, announced one minor version before it takes effect.

## Progress

As of 1 December 2026, items 1, 2, 4 and 5 are in the kit. The core is a package of modules, each registering its own commands ([architecture](../kit/ARCHITECTURE.md)); the names a layer may call are listed in [Extending the kit](../kit/EXTENDING.md) and held by a test. Items 3 and 6 remain: the MCP server still reads the command line's text output, and no contract has yet been changed under the deprecation rule. Two further points came from review: no function carries type annotations, so the object a layer receives is described only by a table, and importing the core loads every layer, which each hooked tool call pays for.

## Alternatives considered

Leave the kit as a reference implementation that nobody is meant to build on. Set aside: people will build on it regardless, and unstated contracts break silently. Rewrite it as a service first. Set aside: the single-folder, no-dependency form is what lets a small firm run it, and a service can be a second implementation against the same contracts.

## Effect on conformance

None on requirements. The conformance fixtures become the test of the contracts, which ties this to RFC-0008.

## Effect on AI-SDLC parity

AI-SDLC versions its resources with an API version and a kind. Adopting the same form for the folder marker would let one tool read both.

## Evidence

The direction layer was added as a separate module with a registration hook and no change to the core's tests, which shows the seam works. The MCP server's reliance on text output has already required one test to be rewritten when a message changed.
