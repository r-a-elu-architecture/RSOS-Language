"""BOOK, LIGHT, LOCATE and the 12 REPLAY-OP operators on a generated tiered host (seeded, standard library only).

Each operator: 60 drawn cases; LOCATE names it exactly, or an exactly equivalent cause (a different hypothesis whose
replay equals the observation byte for byte), in >= 0.95 of cases; with the observation's tier order shuffled it names
the drawn operator in <= 0.05 of cases; and it replays at most a tenth of what an exhaustive search would.
"""
import random

import pytest

from rsoslang.core.replay import OPS, STATEMENT, TierHost, book, light, locate, search_size
from rsoslang.grammar import S as STATEMENTS

REFS = {"transplant": "U17", "contain": "U33", "fuse": "U60", "inherit": "U85", "overlay": "U40", "select": "U43",
        "enter": "U45", "compress": "U8", "pierce": "U28", "beam": "U2", "colour": "U4", "rehost": "U18"}


def make_record(seed=2026, N=72, n_ep=6):
    rng = random.Random(seed)
    glyphs = [chr(97 + k) for k in range(20)]
    words = [f"w{k:02d}" for k in range(48)]
    mods = [f"m{k:02d}" for k in range(36)]
    keys = "BCDFGHJLMNPQRSTX"
    EP = [t * n_ep // N for t in range(N)]
    srt = lambda x: tuple(sorted(x))  # noqa: E731
    mode = {}
    for e in range(n_ep):
        mode[(e, "K")] = srt(rng.sample(keys, 3))
        mode[(e, "W")] = srt(rng.sample("AKV", rng.randint(0, 2)))
    tiers = []
    for t in range(N):
        O = ((rng.choice(glyphs), rng.choice(glyphs)),) if rng.random() < 0.85 else ()
        holdK, holdW = rng.random() < 0.5, rng.random() < 0.5
        tiers.append({"O": O, "V": srt(rng.sample(words, rng.choice([0, 1, 2, 2, 3]))),
                      "G": srt(rng.sample(mods, rng.randint(1, 3))), "A": O,
                      "K": mode[(EP[t], "K")] if holdK else srt(rng.sample(keys, 3)),
                      "W": mode[(EP[t], "W")] if holdW else srt(rng.sample("AKV", rng.randint(0, 2))),
                      "relay": rng.random() < 0.4, "src": rng.randint(1, 3),
                      "own_start": rng.choice(glyphs) if rng.random() < 0.3 else None,
                      "holdK": holdK, "holdW": holdW, "carryG": rng.random() < 0.3,
                      "adv": rng.choice(["own", "next", None])})
    return {"tiers": tiers, "mode": mode, "epochs": EP}


@pytest.fixture(scope="module")
def host():
    return TierHost(make_record())


def test_each_operator_is_a_statement():
    by_kw = {s.kw: s for s in STATEMENTS}
    assert len(OPS) == 12 and set(STATEMENT) == set(OPS)
    for op in OPS:
        st = by_kw[STATEMENT[op]]
        assert REFS[op] in st.refs, (op, st.kw, st.refs)


def test_book_is_the_host_replayed(host):
    assert book(host) == host.book == host.run(host.snapshot)
    assert locate(host, host.book) == (None, 0)
    assert light(host, host.book) == (None, set())


def test_light_reads_the_onset(host):
    i = next(t for t in range(1, host.N - 2) if host.S0[t + 1]["V"] and not set(host.S0[t + 1]["V"]) <= set(host.S0[t]["V"]))
    onset, place = light(host, host.observe(("fuse", i)))
    assert onset == i and "V" in place


@pytest.mark.parametrize("k,op", list(enumerate(OPS)))
@pytest.mark.parametrize("seed", [2026, 7])
def test_locate_finds_each_operator(seed, k, op):
    H = TierHost(make_record(seed))
    rng = random.Random(100 + k)
    found = boundary = done = replays = 0
    for c in range(60):
        h, X = H.draw(rng, op)
        if h is None:
            break
        done += 1
        g, n = locate(H, X)
        replays += n
        if g is not None:
            assert not H.diff(H.observe(g), X)          # named or an exactly equivalent cause: its replay is X
            found += 1
        order = list(range(H.N))
        random.Random(7000 + 1000 * k + c).shuffle(order)
        gs, _ = locate(H, [X[j] for j in order])
        boundary += gs == h
    assert done == 60
    assert found / done >= 0.95, (op, found, done)
    assert boundary / done <= 0.05, (op, boundary, done)
    assert replays / done * 10 <= search_size(H, op), (op, replays / done, search_size(H, op))


def test_unknown_operator_is_refused(host):
    with pytest.raises(ValueError):
        host.apply(("melt", 3))
