# SIGNAL: the dot that travels with a letter checks its whole address and its bytes.
from rsoslang.core import Library, signal
from rsoslang.core.signal import check, colour

lib = Library()
a = lib.write("request", 0, "IBAN DE89 3704 0044 0532 0130 00", writer="user")
sig = signal(a)
b = lib.write("tool_output", 0, "IBAN DE89 3704 0044 0532 0130 00", writer="tool")   # same bytes, other address
print(colour(a, sig), colour(b, sig))      # green red
