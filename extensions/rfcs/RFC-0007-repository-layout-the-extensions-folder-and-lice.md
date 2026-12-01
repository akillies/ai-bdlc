# RFC-0007: Repository layout, the extensions folder and licensing

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** repository root; extensions/; LICENSE

## Problem

The root lists governance files beside the documents a reader came for. The `extensions/` folder holds about 37,000 words of earlier, fuller treatments whose standing a reader has to work out. The bridge and glossary are longer than they need to be. All content is under Apache 2.0, which suits code and is an unusual choice for prose.

## Proposal

1. Move governance files under `.github/` where the host supports it.
2. Rename `extensions/` to make its standing plain, and move proposals to their own folder.
3. Cut the bridge to about 1,500 words and the glossary to the terms the core uses.
4. Decide between one licence and a split: Apache 2.0 for the kit and CC BY 4.0 for the text.

## Alternatives considered

Leave the layout. It works and costs nothing. Delete the extensions. Set aside: several are cited by adopters' questions and contain material the core will draw on.

## Effect on conformance

None.

## Effect on AI-SDLC parity

AI-SDLC's layout is the nearest model and should be followed where it fits.

## Evidence

The experience review counted 22 root entries, 11 of them governance files.
