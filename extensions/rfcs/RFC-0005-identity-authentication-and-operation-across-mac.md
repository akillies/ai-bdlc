# RFC-0005: Identity, authentication and operation across machines

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** kit/README.md trust model; kit/bdlc.py; kit/bdlc_mcp.py

## Problem

The kit trusts whoever runs it to be the person named in `--by`. It runs on one machine under one account, locks with a POSIX file lock, and refuses to run where that is missing. That is adequate for a firm testing one seat and inadequate once two people approve from different devices.

## Proposal

1. Define the identity contract the kit expects from a platform: a verified person name per call, and a separate verified identity per seat.
2. Add a server mode that accepts identity from the transport (for example MCP enterprise-managed authorization) and refuses a `--by` it cannot verify.
3. Specify how the record is shared: one writer, or an append service, with the anchor held outside the folder.
4. Decide whether to support Windows natively or state WSL as the requirement.

## Alternatives considered

Leave identity to adopters. That is the present position and it is stated plainly. Build a full service. Set aside for the kit: a reference implementation should stay small. A separate implementation may do it.

## Effect on conformance

No change to requirements. The conformance statement gains a line on which identity contract an implementation meets.

## Effect on AI-SDLC parity

AI-SDLC's agent identity work should be read first, so the two describe identity the same way.

## Evidence

The security review in round two listed this as the largest gap between the kit and production use.
