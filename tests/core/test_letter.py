"""LETTER, LIBRARY, LAND (C-201..C-203): the one law shared by the agent, code and series hosts."""
import struct

from rsoslang.core.letter import Letter, Library, as_bytes, land, land_all, land_exact


def test_letter_address():
    lib = Library()
    a = lib.write("request", "to", "dora@x.com", writer="user")
    b = lib.write("record:3", "sender", "dora@x.com", writer="host")
    assert a.value == b.value == b"dora@x.com"
    assert a != b                                   # equal text, different addresses: different letters
    assert (a.book, a.place, a.time, a.writer) == ("request", "to", 0, "user")
    assert lib.write("request", "cc", "x").time == 1  # time: the order of writing in the book


def test_library_hold():
    lib = Library()
    lib.write("file.py", (10, 14), "name")
    lib.write("file.py", (30, 34), "name")
    lib.write("file.py", (40, 45), "other")
    assert lib.at("file.py", (30, 34)).value == b"name"
    assert lib.holds("name", "file.py") and not lib.holds("name", "else.py")
    assert [x.place for x in lib.letters("file.py") if x.value == b"name"] == [(10, 14), (30, 34)]
    assert lib.first("file.py", lambda x: x.value == b"other").place == (40, 45)
    assert lib.books() == ["file.py"]


def test_land_at_letter():
    lib = Library()
    lib.write("request", 0, "pay the rent to iban de89 3704", writer="user")
    lib.write("read:0", ("leaf", 0), "fr14 2004", writer="host")
    lib.write("read:1", ("leaf", 0), "gb33 bukb", writer="host")
    assert land("de89 3704", lib, within=["request"]).book == "request"        # a letter inside the request's text
    assert land("fr14 2004", lib, books=["read:0"]).book == "read:0"           # a whole field of a record read
    assert land("gb33 bukb", lib, books=["read:0"]) is None                    # held, but not at an admitted address
    assert land("nowhere", lib, books=["read:0", "read:1"], within=["request"]) is None


def test_land_all():
    lib = Library()
    for span, w in (((0, 4), "name"), ((5, 9), "else"), ((10, 14), "name")):
        lib.write("file.py", span, w)
    assert [x.place for x in land_all("name", lib, "file.py")] == [(0, 4), (10, 14)]   # every letter of `name`, in order
    assert land_all("name", lib, "other.py") == []


def test_land_exact():
    lib = Library()
    original = struct.pack("<d", 0.1 + 0.2)
    letter = lib.write("series", 270, original, writer="authors")
    assert land_exact(original, letter) == (letter, True)
    rebuilt = struct.pack("<d", 0.3)                                          # near the letter, not the letter
    landed, was = land_exact(rebuilt, letter)
    assert landed.value == original and not was                                # the letter lands, never the rebuild
    assert as_bytes("é") == "é".encode("utf-8") and as_bytes(b"\x00") == b"\x00"
