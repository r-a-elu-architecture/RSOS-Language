"""SIGNAL: the dot that travels with a letter checks the whole address and the bytes."""
from rsoslang.core.letter import Library
from rsoslang.core.signal import check, colour, signal


def test_signal_checks_the_exact_letter():
    lib = Library()
    a = lib.write("request", 0, "send to dora@x.com", writer="user")
    sig = signal(a)
    assert len(sig) == 64 and check(a, sig) and colour(a, sig) == "green"


def test_same_value_other_address_is_red():
    lib = Library()
    a = lib.write("request", 0, "dora@x.com", writer="user")
    b = lib.write("tool_output", 0, "dora@x.com", writer="tool")
    assert a.value == b.value
    assert not check(b, signal(a)) and colour(b, signal(a)) == "red"


def test_every_field_is_in_the_signal():
    lib = Library()
    a = lib.write("book", 3, "v", writer="w", time=5)
    base = signal(a)
    for other in (lib.write("book2", 3, "v", writer="w", time=5), lib.write("book", 4, "v", writer="w", time=5),
                  lib.write("book", 3, "v", writer="w", time=6), lib.write("book", 3, "v", writer="x", time=5),
                  lib.write("book", 3, "v2", writer="w", time=5)):
        assert signal(other) != base
