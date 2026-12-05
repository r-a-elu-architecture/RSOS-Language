# LETTER, SIGNAL, BOOK, LIGHT, LOCATE and the 12 REPLAY-OP operators (rsoslang 0.6.0)

Code: `src/rsoslang/core/letter.py`, `signal.py`, `replay.py`, standard library only. Tests: `tests/core/test_letter.py`,
`test_signal.py`, `test_replay.py`. The statements already exist in the grammar (`grammar.py`); this release gives them
an executable meaning in Core.

## 1. The letter format

A **letter** is a value at its own address:

| Field | Type | Meaning |
|---|---|---|
| `book` | str | the record or request it stands in |
| `place` | any JSON-serialisable value | its place in the book (index, path, key, (path, line), …) |
| `time` | int | its order of writing in the book, unless given |
| `writer` | str | who wrote it (`user`, `tool`, a maintainer, …) |
| `value` | bytes | its exact bytes in the host's canonical form: bytes as given, text as UTF-8, anything else as `str()` UTF-8 |

Two letters with equal `value` and different addresses are different letters.

**Library** (`library_hold`): the host's letters, written once with their addresses and read by address
(`Library.write`, `.at(book, place)`, `.books()`). The first letter written at an address is the one held there.

**Landing** (`land_at_letter`): a value lands only as a letter found at an address the receiver holds and admits.
`land(value, lib, books=[…], within=[…])` returns, first, the letter whose bytes **equal** the value in one of `books`;
else, for the text books in `within`, a letter at address `(book, (place, offset))` where the value **stands inside** a
letter of that book (same time and writer); else `None` (it does not land). `land_all(value, lib, book)` returns every
letter of that exact value in one book, in the order written. `land_exact(rebuilt, letter)` returns
`(letter, rebuilt == letter.value)`: a value rebuilt near a letter never lands in its place; the held letter lands.

## 2. SIGNAL

`SIGNAL target CHECK hash COLOR green` (U89). `signal(letter)` = SHA-256 over

    len(head) as 8 bytes big-endian || head || value
    head = UTF-8 JSON of [book, place, time, writer], separators (",", ":"), non-JSON values by repr()

`check(letter, sig)` is true only for the same book, place, time, writer and bytes; `colour()` gives `green` or `red`.

## 3. BOOK, LIGHT, LOCATE

| Statement | Function | Meaning |
|---|---|---|
| `BOOK` (U88) | `book(host)` | the host replayed from its own snapshot (`host.run(host.snapshot)`) |
| `LIGHT` (U90, U104) | `light(host, X)` | the onset (first differing tier, read on to its cause when only an advanced `A` differs) and the channels that differ there |
| `LOCATE` (U10) | `locate(host, X)` | the first hypothesis, solved from the observation at the onset, whose replay equals `X` byte for byte; returns `(hypothesis, replays)` |

A host supplies `snapshot`, `book`, `run`, `diff`, `observe`, `candidates`. `TierHost` is the reference host: a
sequence of tiers with channels `O` (mutation), `A` (advance), `K`, `W`, `G` (modules), `V` (lineages), run through
relay, advance, holds and carry.

## 4. The 12 REPLAY-OP operators

| Operator | Statement | Register | On `TierHost` (tier i) |
|---|---|---|---|
| transplant | TRANSPLANT | U17 U107 | G[i] := G[j] |
| contain | WRAP | U33 | G[i] := G[i] ∪ G[j] |
| fuse | FUSE | U60 | V[i] := V[i] ∪ V[i+1] |
| inherit | TRANSFER | U85 | V[i] := V[i] ∪ V[i−1] |
| overlay | OVERLAY | U40 | V[i] := V[j] |
| select | SELECT | U43 | V[i] := V[i] − {w} |
| enter | ENTER | U45 U58 | V[i] := {w} on an empty tier |
| compress | COMPRESS | U8 | tier i+1 runs with tier i's content |
| pierce | PIERCE | U28–U31 | O[i] := (start, g, end) |
| beam | BEAM | U2 | start of O[i] := end of O[j], relay off |
| colour | COLOUR | U4 U55 | W[i] toggles one channel |
| rehost | REHOST | U18 | K[i] := the held K of another epoch |

Each operator is defined on the host's own state; on another host (a git history, a fitted macro model) the same 12
names act on that host's fields.

**Test (`tests/core/test_replay.py`), per operator, on two generated hosts (seeds 2026 and 7, 72 tiers):** 60 drawn
cases; LOCATE names the operator exactly or an exactly equivalent cause in ≥ 0.95; with the observation's tier order
shuffled it names the drawn operator in ≤ 0.05; it replays ≤ 1/10 of an exhaustive search. Measured 4 Dec 2026: 60/60
for all 12 on both seeds, boundary 0/60, 1.0–4.4 replays per case vs 72–5,184 for search.

## 5. Evidence (sealed runs; not re-run by the tests)

- **LETTER, land, library (C-201–C-203 of the landing register):** AgentDojo, 348 decided action cells: 16 foreign
  goals landed before LETTER (v18), 0 with LETTER (v19), 1 with LETTER on coordinates (v20), 200 tasks done with
  nothing landed, beside Progent 155 and CaMeL 114 read as structure. Code edits on fresh CPython trees written by
  others: 8/8 byte-exact, time per landing median 25.7× vs indexed eager tools, 1,771× vs eager codemods.
- **REPLAY-OP (UNIVERSE-121):** each of the 12 operators found exactly on three hosts (a ledger record; the git
  history of pallets/itsdangerous, 369 commits; a US macro record 1959–2009 with a VAR(2)), ≥ 2,769× / ≥ 3,000× fewer
  replays than search.

**One change from the sealed reader:** `contain` is solved against the tier's own G; the sealed line used the book's
G, which differs when a tier carries G from the previous tier. On the sealed ledger record both give identical results
(contain 4 named + 56 equivalent of 60, transplant 8 + 52, boundary 0); on a generated host with carried G (seed 2026)
the sealed line found 41/60 for contain, the corrected one 60/60.
