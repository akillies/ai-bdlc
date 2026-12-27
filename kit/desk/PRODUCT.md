# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

A person who runs or helps run a business and has never used a command line. They may be a sole owner, or one of a few named people in a larger firm. They know their business well and know little about AI agents. A second kind of user is the technical person who helps them, who reads the command each button runs and may run the same command from a shell.

## Product Purpose

One place on the person's own machine where they set their business up on AI-BDLC and then run it day to day. Success in the first sitting: the business folder exists, the Compass is written in the owner's words and approved under their name, and the owner knows what to do next. Success on an ordinary day: the person opens Brief, sees what waits for them, decides it, and closes the page.

## Positioning

A thin client of the kit. The desk holds no state of its own. The business folder and the decision record stay the source of truth, every change runs a kit command as a separate process, and every action remains available from the command line. The desk supplies no AI model. The business names where its models run, and the assistant runs there.

## Operating Context

- A page in a browser, served on 127.0.0.1 by `bdlc.py desk`, opened by one named person.
- A Program Manager with three groups. Main holds Brief, Setup, Trust, Levers, Record and Check. Accessories holds the AI Terminal and Read Me. Control Panel holds Connections, People and Stop.
- A small helper on the desktop, Needle, that names one next step and takes a question for the assistant.
- Screens from 1024 by 768 upward, and a stacked layout on a narrow screen.

## Capabilities and Constraints

- Writes are a closed table of actions. The server builds each command itself. Nothing runs from free text.
- The assistant has no tools. It may propose a step from a shorter list that holds no approval, and the person runs it by their own click.
- Approvals are made only by the person, on a button that names the act.
- A key is typed once, kept in the machine's credential store or a file only that account can read, and never shown again. No key enters the business folder or the record.
- No external font, script, image or network call from the page. A strict content security policy.
- The rehearsal, wiring and ontology views are GET routes that read only. They run the kit's own read-only commands with fixed arguments, and the seat name is checked against the roster first.
- Standard library Python on the server. No JavaScript framework.

## Brand Commitments

The look of a 1992 desktop, done properly: a Program Manager, overlapping windows, grey bevelled controls, one typeface, sixteen colours. The look is a deliberate choice. It tells a business owner that this is a plain tool they can understand, and it keeps every byte accountable. Name: AI-BDLC Desk. The helper is an original character, a brass compass. No other product's character, name or artwork is used.

## Evidence on Hand

- The page files in this folder and the tests in `kit/tests/test_desk.py`.
- No testimonials, customer names or usage figures exist, and none may be invented.

## Product Principles

1. What waits for a person comes first, on the first icon and with a count.
2. One question on each screen, in the owner's words, with a line on why it matters.
3. Every button that changes something shows the command it will run.
4. The person can read what they are approving in plain words, with the file one click away.
5. Nothing is invented about the business. An empty field stays empty.
6. Every action can be done from the keyboard.

## Accessibility & Inclusion

WCAG 2.2 AA for contrast, focus and target size. Visible focus on every control. `prefers-reduced-motion` is honoured: the helper's needle does not swing. Text is written for a reader with no technical background.
