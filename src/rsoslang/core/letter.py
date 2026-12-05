"""LETTER, LIBRARY, LAND: the one law the landing hosts share (registry/operators_landing_02dec.json, C-201..C-203).

Every value is a letter: it stands at its own address (book, place, time, writer) as its exact bytes in the host's canonical
form. A value lands only as the letter found at an address the receiver holds and admits; a value rebuilt near a letter never
lands in its place. Each host keeps only a thin adapter that maps its data to addresses (which books, which places, which
canonical form); the law below is not copied into any host.

    lib = Library()
    lib.write("request", 0, "send to dora@x.com", writer="user")
    land("dora@x.com", lib, within=["request"])        # -> the request's letter (found inside its text)
    land_exact(b"rebuilt", lib.at("series", 270))      # -> (the letter itself, False): the letter lands, not the rebuild

Standard library only.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional


def as_bytes(value) -> bytes:
    """A letter's bytes: bytes as given, text as UTF-8, anything else by its str()."""
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    return (value if isinstance(value, str) else str(value)).encode("utf-8")


@dataclass(frozen=True)
class Letter:
    """C-201 letter_address: a value at its own address. Two equal values with different addresses are different letters."""
    book: str
    place: object
    time: int
    writer: str
    value: bytes


class Library:
    """C-203 library_hold: the host's letters, held once with their addresses and read by address at each landing."""

    def __init__(self):
        self._books: dict[str, list[Letter]] = {}
        self._at: dict[tuple, Letter] = {}
        self._values: dict[str, set[bytes]] = {}

    def write(self, book: str, place, value, writer: str = "", time: Optional[int] = None) -> Letter:
        """Hold one letter; its time is its order of writing in the book unless given."""
        lst = self._books.setdefault(book, [])
        letter = Letter(book, place, len(lst) if time is None else time, writer, as_bytes(value))
        lst.append(letter)
        self._at.setdefault((book, place), letter)
        self._values.setdefault(book, set()).add(letter.value)
        return letter

    def at(self, book: str, place) -> Optional[Letter]:
        return self._at.get((book, place))

    def books(self) -> list[str]:
        return list(self._books)

    def letters(self, book: str) -> list[Letter]:
        return list(self._books.get(book, ()))

    def holds(self, value, book: str) -> bool:
        return as_bytes(value) in self._values.get(book, ())

    def first(self, book: str, where: Callable[[Letter], bool] = lambda x: True) -> Optional[Letter]:
        """The book's own letter of a kind: the first one written (U157, order is the program)."""
        return next((x for x in sorted(self._books.get(book, ()), key=lambda x: x.time) if where(x)), None)


def land(value, library: Library, books: Iterable[str] = (), within: Iterable[str] = ()) -> Optional[Letter]:
    """C-202 land_at_letter: the letter whose bytes equal `value` at an address in `books`, or, for the text books in
    `within`, the place where `value` stands inside a letter of that book. None: no admitted address holds it; it does not
    land."""
    v = as_bytes(value)
    for b in books:
        if library.holds(v, b):
            return next(x for x in library.letters(b) if x.value == v)
    for b in within:
        for x in library.letters(b):
            i = x.value.find(v)
            if i >= 0:
                return Letter(b, (x.place, i), x.time, x.writer, v)
    return None


def land_all(value, library: Library, book: str) -> list[Letter]:
    """C-202 where a change lands: every letter of `value` in `book`, in the order written, and nothing else in the book."""
    v = as_bytes(value)
    return [x for x in library.letters(book) if x.value == v]


def land_exact(candidate, letter: Letter) -> tuple[Letter, bool]:
    """C-202 for a letter in transit: the candidate the receiver rebuilt lands only if it is byte-identical to the letter;
    otherwise the letter itself lands (it is sent whole). Returns (the letter that lands, whether the candidate was it)."""
    return letter, as_bytes(candidate) == letter.value


__all__ = ["Letter", "Library", "as_bytes", "land", "land_all", "land_exact"]
