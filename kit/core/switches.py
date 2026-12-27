# SPDX-License-Identifier: Apache-2.0
"""How the kit reads a switch: a true or false setting in a file a person edits, or a word on the command line.

In a file, a switch is on only when it is the JSON boolean true. A switch that restricts something (a seat
stopped, a category that moves money or reaches outside) is read as on unless it is exactly false or absent, so
a value in the wrong form can only make the answer more cautious. `validate` reports the wrong form against the
schema, naming the file and the field. On the command line a switch is one documented word, read after
trimming and lower-casing."""


def restricts(obj, key):
    """Whether a restricting switch is on. Only the JSON boolean false, or no entry, reads as off."""
    return isinstance(obj, dict) and obj.get(key, False) is not False


def seat_is_stopped(seat):
    """Whether a seat file says the seat is stopped. A value that is not a boolean reads as stopped."""
    return restricts(seat, "stopped")


def switch_word(text, words):
    """The documented word a command-line value stands for, or None. Case and surrounding space are ignored."""
    word = text.strip().lower() if isinstance(text, str) else None
    return word if word in words else None
