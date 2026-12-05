"""BOOK, LIGHT, LOCATE and the 12 REPLAY-OP operators: find which structural operator acted on a host, where, and with
what, by replaying the host from its own snapshot.

    host = TierHost(record)              # any record of the tiered schema below
    B = book(host)                       # BOOK: the host replayed from its own snapshot
    X = host.observe(("fuse", 12))       # an observation (here: produced by one operator at tier 12)
    onset, place = light(host, X)        # LIGHT: the first differing tier and the channels that differ there
    h, replays = locate(host, X)         # LOCATE: the hypothesis whose replay reproduces X exactly

LOCATE solves each operator whose signature fits the place from the observation itself, so it replays a handful of
hypotheses where a search replays every (operator, tier, argument). It returns the first hypothesis whose replay equals
the observation byte for byte; a different hypothesis with the same replay is an exactly equivalent cause.

The 12 operators are statements of the language (grammar.py), each defined on the host's own state:

    operator    statement    register   on a tiered host (tier i)
    transplant  TRANSPLANT   U17 U107   G[i] := G[j]
    contain     WRAP         U33        G[i] := G[i] | G[j]
    fuse        FUSE         U60        V[i] := V[i] | V[i+1]
    inherit     TRANSFER     U85        V[i] := V[i] | V[i-1]
    overlay     OVERLAY      U40        V[i] := V[j]
    select      SELECT       U43        V[i] := V[i] - {w}
    enter       ENTER        U45 U58    V[i] := {w} on an empty tier
    compress    COMPRESS     U8         tier i+1 runs with tier i's content
    pierce      PIERCE       U28-U31    O[i] := (start, g, end)
    beam        BEAM         U2         start of O[i] := end of O[j], relay off
    colour      COLOUR       U4 U55     W[i] toggles one channel
    rehost      REHOST       U18        K[i] := the held K of another epoch

Sealed results (not re-run by these tests): UNIVERSE-121 (cue-framework branch, map-cue/UNIVERSE121_COMPLETE_28NOV.txt)
found each operator exactly on a ledger, a git history (pallets/itsdangerous, 369 commits) and a macro record, with
>= 2,769x / >= 3,000x fewer replays than search. The tests in tests/core/test_replay.py check this implementation on a
generated host. One change from the sealed reader: `contain` is solved against the tier's own G (the sealed line used
the book's G, which differs when the tier carries G from the previous tier); on the sealed ledger the two give identical
results (checked 4 Dec 2026: contain 4 named + 56 equivalent of 60, transplant 8 + 52, boundary 0, both versions).
Standard library only.
"""
from __future__ import annotations

import random
from typing import Optional

OPS = ("transplant", "contain", "fuse", "inherit", "overlay", "select", "enter", "compress", "pierce", "beam",
       "colour", "rehost")
STATEMENT = {"transplant": "TRANSPLANT", "contain": "WRAP", "fuse": "FUSE", "inherit": "TRANSFER",
             "overlay": "OVERLAY", "select": "SELECT", "enter": "ENTER", "compress": "COMPRESS", "pierce": "PIERCE",
             "beam": "BEAM", "colour": "COLOUR", "rehost": "REHOST"}
CHANNELS = ("O", "A", "K", "W", "G", "V")


def _srt(x):
    return tuple(sorted(x))


class TierHost:
    """A host whose state is a sequence of tiers run through its own grammar (relay, advance, holds, carry).

    record = {"tiers": [tier, ...], "mode": {(epoch, "K"): tuple, (epoch, "W"): tuple}, "epochs": [epoch per tier]}
    tier   = {"O": ((start, ..., end), ...) or (), "V": tuple, "K": tuple, "W": tuple, "G": tuple, "A": tuple,
              "relay": bool, "src": int, "own_start": glyph or None, "holdK": bool, "holdW": bool, "carryG": bool,
              "adv": "own" | "next" | None}
    """

    def __init__(self, record: dict):
        self.snapshot = {"tiers": record["tiers"], "mode": record["mode"]}
        self.EP = list(record["epochs"])
        self.N = len(self.EP)
        self.S0 = self.snapshot["tiers"]
        self.words = sorted({v for s in self.S0 for v in s["V"]})
        self.epochs = sorted(set(self.EP))
        self.glyphs = sorted({g for s in self.S0 for p in s["O"] for g in p})
        self.book = self.run(self.snapshot)

    # ---- the host's own grammar -----------------------------------------------------------------------------
    def run(self, snap: dict, order=None) -> list:
        S, N, EP = snap["tiers"], self.N, self.EP
        idx = order or list(range(N))
        out = []
        for pos, j in enumerate(idx):
            s = S[j]
            O = s["O"]
            if O:
                st = O[0][0]
                if s["relay"]:
                    src = pos - s["src"]
                    if src >= 0 and out[src]["O"]:
                        st = out[src]["O"][0][-1]
                elif s["own_start"] is not None and pos > 0 and out[pos - 1]["O"] and O[0][0] == out[pos - 1]["O"][0][-1]:
                    st = s["own_start"]
                O = ((st,) + tuple(O[0][1:]),) + tuple(O[1:])
            r = {"O": O, "V": s["V"], "epoch": EP[pos]}
            r["K"] = snap["mode"][(EP[pos], "K")] if s["holdK"] else s["K"]
            r["W"] = snap["mode"][(EP[pos], "W")] if s["holdW"] else s["W"]
            r["G"] = out[pos - 1]["G"] if s["carryG"] and pos > 0 else s["G"]
            out.append(r)
        for pos, j in enumerate(idx):
            s, r = S[j], out[pos]
            r["A"] = r["O"] if s["adv"] == "own" else (out[pos + 1]["O"] if s["adv"] == "next" and pos + 1 < N else s["A"])
        return out

    def diff(self, X: list, Y: list) -> list:
        return [(i, c) for i in range(self.N) for c in CHANNELS if X[i][c] != Y[i][c]]

    # ---- the 12 operators -------------------------------------------------------------------------------------
    def apply(self, h: tuple) -> dict:
        op, i = h[0], h[1]
        S0 = self.S0
        S = list(S0)
        s = dict(S[i])
        S[i] = s
        if op == "transplant":
            s["G"] = S0[h[2]]["G"]; s["carryG"] = False
        elif op == "contain":
            s["G"] = _srt(set(s["G"]) | set(S0[h[2]]["G"])); s["carryG"] = False
        elif op == "fuse":
            s["V"] = _srt(set(s["V"]) | set(S0[i + 1]["V"]))
        elif op == "inherit":
            s["V"] = _srt(set(s["V"]) | set(S0[i - 1]["V"]))
        elif op == "overlay":
            s["V"] = S0[h[2]]["V"]
        elif op == "select":
            s["V"] = _srt(set(s["V"]) - {h[2]})
        elif op == "enter":
            s["V"] = (h[2],)
        elif op == "compress":
            n = dict(S0[i + 1]); S[i + 1] = n; S[i] = S0[i]
            for c in ("V", "K", "W", "G"):
                n[c] = S0[i][c]
            n["holdK"] = n["holdW"] = n["carryG"] = False
        elif op == "pierce":
            O = s["O"]; s["O"] = ((O[0][0], h[2], O[0][-1]),) + tuple(O[1:])
        elif op == "beam":
            O = s["O"]; s["O"] = ((S0[h[2]]["O"][0][-1],) + tuple(O[0][1:]),) + tuple(O[1:])
            s["relay"] = False; s["own_start"] = None
        elif op == "colour":
            s["W"] = _srt(set(s["W"]) ^ {h[2]}); s["holdW"] = False
        elif op == "rehost":
            s["K"] = self.snapshot["mode"][(h[2], "K")]; s["holdK"] = False
        else:
            raise ValueError(f"unknown operator {op!r}; operators: {', '.join(OPS)}")
        return {"tiers": S, "mode": self.snapshot["mode"]}

    def observe(self, h: tuple) -> list:
        return self.run(self.apply(h))

    def draw(self, rng: random.Random, op: str, window=None):
        """One case of `op` that changes the observation, inside window (a, b) of tiers; (None, None) if none fits."""
        N, S0 = self.N, self.S0
        a, b = window or (1, N - 1)
        for _ in range(5000):
            i = rng.randrange(max(a, 1), min(b, N - 2))
            s = S0[i]
            if op in ("transplant", "contain", "overlay"):
                h = (op, i, rng.randrange(N))
            elif op == "select":
                h = (op, i, rng.choice(s["V"])) if s["V"] else None
            elif op == "enter":
                h = (op, i, rng.choice(self.words)) if not s["V"] else None
            elif op == "pierce":
                h = (op, i, rng.choice(self.glyphs)) if s["O"] else None
            elif op == "beam":
                src = [j for j in range(N) if S0[j]["O"] and j not in (i, i - 1)]
                h = (op, i, rng.choice(src)) if s["O"] else None
            elif op == "colour":
                h = (op, i, rng.choice("AKV"))
            elif op == "rehost":
                h = (op, i, rng.choice([e for e in self.epochs if e != self.EP[i]]))
            else:
                h = (op, i)
            if h is None:
                continue
            X = self.observe(h)
            if self.diff(X, self.book):
                return h, X
        return None, None

    # ---- LIGHT: each operator solved from the observation at the onset ----------------------------------------
    def candidates(self, X: list):
        N, S0, B = self.N, self.S0, self.book
        D = self.diff(X, B)
        if not D:
            return [], None
        i = D[0][0]
        place = {c for t, c in D if t == i}
        if place <= {"A"} and any(t == i + 1 for t, _ in D):     # an advanced A is an effect: read on to its cause
            i += 1
            place = {c for t, c in D if t == i}
        x, b = X[i], B[i]
        C = []
        if "G" in place:
            C += [("transplant", i, j) for j in range(N) if S0[j]["G"] == _srt(x["G"])]
            extra = set(x["G"]) - set(S0[i]["G"])         # against the tier's own G (the book's differs when G is carried)
            C += [("contain", i, j) for j in range(N)
                  if extra and extra <= set(S0[j]["G"]) and _srt(set(S0[i]["G"]) | set(S0[j]["G"])) == _srt(x["G"])]
        if "V" in place:
            xv, bv = set(x["V"]), set(S0[i]["V"])
            if i + 1 < N and xv == bv | set(S0[i + 1]["V"]):
                C.append(("fuse", i))
            if i > 0 and xv == bv | set(S0[i - 1]["V"]):
                C.append(("inherit", i))
            C += [("overlay", i, j) for j in range(N) if S0[j]["V"] == _srt(xv)]
            if xv < bv and len(bv - xv) == 1:
                C.append(("select", i, next(iter(bv - xv))))
            if not bv and len(xv) == 1:
                C.append(("enter", i, next(iter(xv))))
        if i > 0:
            C.append(("compress", i - 1))
        if "O" in place and x["O"] and len(x["O"][0]) == 3 and S0[i]["O"] and len(S0[i]["O"][0]) == 2:
            C.append(("pierce", i, x["O"][0][1]))
        if "O" in place and x["O"] and S0[i]["O"]:
            C += [("beam", i, j) for j in range(N)
                  if S0[j]["O"] and S0[j]["O"][0][-1] == x["O"][0][0] and j not in (i, i - 1)]
        if "W" in place:
            d = set(x["W"]) ^ set(b["W"])
            if len(d) == 1:
                C.append(("colour", i, next(iter(d))))
        if "K" in place:
            C += [("rehost", i, e) for e in self.epochs
                  if e != self.EP[i] and self.snapshot["mode"][(e, "K")] == _srt(x["K"])]
        return C, i


# ---- the three statements, host-agnostic (any host with run/diff/observe/candidates and a held book) ---------------
def book(host) -> list:
    """BOOK: the host replayed from its own snapshot."""
    return host.run(host.snapshot)


def light(host, X: list):
    """LIGHT: (onset tier, channels that differ there) of an observation against the book, the onset read to its cause
    (a tier whose only difference is an advanced A is an effect of the next tier); (None, set()) if X equals the book."""
    _, i = host.candidates(X)
    if i is None:
        return None, set()
    return i, {c for t, c in host.diff(X, host.book) if t == i}


def locate(host, X: list):
    """LOCATE: (hypothesis, replays) for the first solved hypothesis whose replay equals X exactly; (None, replays)."""
    C, _ = host.candidates(X)
    n = 0
    for h in C:
        n += 1
        try:
            if not host.diff(host.observe(h), X):
                return h, n
        except (IndexError, KeyError):
            pass
    return None, n


def search_size(host, op: Optional[str] = None) -> int:
    """Hypotheses an exhaustive search would replay (every operator, tier and argument): the comparator for LOCATE."""
    N, S0 = host.N, host.S0
    per = {"transplant": N * N, "contain": N * N, "overlay": N * N, "fuse": N, "inherit": N, "compress": N,
           "select": sum(len(s["V"]) for s in S0), "enter": N * len(host.words), "pierce": N * len(host.glyphs),
           "beam": N * N, "colour": N * 3, "rehost": N * len(host.epochs)}
    return per[op] if op else sum(per.values())
