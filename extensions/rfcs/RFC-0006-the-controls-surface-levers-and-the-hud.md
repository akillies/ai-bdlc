# RFC-0006: The controls surface: levers and the HUD

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** kit/bdlc.py `levers`, `hud`; kit/README.md

## Problem

The one-page view lists everything at equal weight. A person opening it cannot see in a few seconds what needs them, what is safe, and what is paying. The browser view lacks a language attribute, a viewport setting and a count in its title.

## Proposal

1. Four bands, in this order: needs you, safe, paying, seats.
2. Add direction to the view: mode, constraint, drift flags and the gap to target.
3. Make each control a single action with its consequence stated beside it.
4. Meet basic accessibility in the browser view.

## Alternatives considered

Leave it as a terminal report. Set aside: the advisory team's ask was a hands-on-levers feel.

## Effect on conformance

None.

## Effect on AI-SDLC parity

None.

## Evidence

The experience review in round four supplied a full redesign, kept with the review reports.
