"""SIGNAL: the dot that travels with a letter (grammar: SIGNAL target CHECK hash COLOR green; register U89).

A letter's signal is the SHA-256 of its whole address and its bytes, so a receiver can check, without asking the sender,
that the letter it holds is the letter that was signalled: same book, place, time, writer and value.

    sig = signal(letter)                 # 64 hex digits
    check(letter, sig)                   # True only for that exact letter
    colour(letter, sig)                  # "green" if it checks, "red" if not

Standard library only.
"""
from __future__ import annotations

import hashlib
import json

from rsoslang.core.letter import Letter


def _canonical(letter: Letter) -> bytes:
    head = json.dumps([letter.book, letter.place, letter.time, letter.writer], ensure_ascii=False,
                      separators=(",", ":"), default=repr).encode("utf-8")
    return len(head).to_bytes(8, "big") + head + letter.value


def signal(letter: Letter) -> str:
    """SIGNAL ... CHECK hash: SHA-256 over the letter's canonical address and its exact bytes."""
    return hashlib.sha256(_canonical(letter)).hexdigest()


def check(letter: Letter, sig: str) -> bool:
    return signal(letter) == sig


def colour(letter: Letter, sig: str) -> str:
    """SIGNAL ... COLOR: green when the held letter is the signalled one, red otherwise."""
    return "green" if check(letter, sig) else "red"
