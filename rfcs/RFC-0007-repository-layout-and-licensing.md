# RFC-0007: Repository layout and licensing

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** repository root; LICENSE

## Problem

The root lists governance files beside the documents a reader came for. All content is under Apache 2.0, which suits code and is an unusual choice for prose.

Before the first release, an `extensions/` folder of about 37,000 words of earlier, fuller treatments was cut to five practical guides in `docs/guides/` and a second worked example, and the proposals moved to `rfcs/`. Subjects the cut removed from view, and which may return as guides or RFCs once reviewed: regulated work, dealings between firms, profiles by size, the human interface, and positioning against neighbouring work.

## Proposal

1. Move governance files under `.github/` where the host supports it.
2. Decide between one licence and a split: Apache 2.0 for the kit and CC BY 4.0 for the text.
3. Bring back a removed subject only as a reviewed guide or as an RFC with a test or an attestation behind each requirement.

## Alternatives considered

Leave the layout. It works and costs nothing. Publish the earlier documents as they were. Set aside: they had not had the review the core had, and some described rules the core later tightened.

## Effect on conformance

None.

## Effect on AI-SDLC parity

AI-SDLC's layout is the nearest model and should be followed where it fits.

## Evidence

The first-screen listing fell from 22 entries to 17 with the cut.
