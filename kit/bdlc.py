#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""bdlc: reference tool for the AI-BDLC specification.

Standard library only. Works on a folder of plain JSON and Markdown files
(the "business folder"). Every command reads the folder, applies the rules
in the specification, and writes its result to an append-only decision
record. The rules live in the modules of core/; optional modules live in
layers/. Section references in comments point to files in ../spec/.

Exit codes for `gate`: 0 allow, 2 hold for a person, 3 deny.

Trust model. The tool applies the rules; it does not authenticate anyone. A
name given with --by is taken on trust, and anyone who can write to the folder
can change it. Separation between a seat and the people who govern it comes
from the platform: run each seat under an account that can write only to its
workspace, keep the record and the seat files out of its reach, and anchor the
head of the record somewhere the seat cannot write (BDLC_ANCHOR). Inside those
conditions the tool refuses what the specification forbids.
"""

from core.cli import main

if __name__ == "__main__":
    main()
