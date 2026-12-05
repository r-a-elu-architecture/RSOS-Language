# BOOK, LIGHT, LOCATE: which operator changed a host, where, and with what, found by replaying the host.
import random
from rsoslang.core import TierHost, book, light, locate

rng = random.Random(1)
tiers = [{"O": (("a", "b"),), "V": tuple(sorted(rng.sample("pqrstuvw", 2))), "G": (f"m{t}",), "A": (),
          "K": ("K",), "W": ("A",), "relay": False, "src": 1, "own_start": None,
          "holdK": False, "holdW": False, "carryG": False, "adv": None} for t in range(12)]
host = TierHost({"tiers": tiers, "mode": {(0, "K"): ("K",), (0, "W"): ("A",), (1, "K"): ("J",), (1, "W"): ()},
                 "epochs": [t // 6 for t in range(12)]})
X = host.observe(("transplant", 5, 9))     # something moved module G of tier 9 into tier 5
print(light(host, X))                       # (5, {'G'}): where it differs
print(locate(host, X))                      # (('transplant', 5, 9), 1): what happened, after 1 replay
assert book(host) == host.book
