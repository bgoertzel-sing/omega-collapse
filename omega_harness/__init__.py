"""omega-collapse S0a harness around the vendored Kong et al. scaffold.

vendor/ is never edited. Everything here works by installing hooks into the
vendored modules at run time (see patch.py). With every hook left at its
default the scaffold's behaviour is byte-identical (tests/test_noop.py).
"""
