# Raise the dist size budget to 2400 KB

Status: accepted (owner, 2026-12-28); built in v0.34.

## Problem

The two v0.34 guard specs (GUARD-SELF, GUARD-SHELL) add about 90 KB of
guard code and tests to the shipped dist. The dist was 2218 KB on the
integration branch before them, against the 2250 KB budget of DIST-SIZE-AC01
(also checked by QUESTIONS-ONCE-AC03). Cutting the same amount of docstrings
would break the code standards (D0013).

## Decision

`DIST_MAX_KB` in `scripts/dist.py` is 2400 KB. The file budget (185) is
unchanged. DIST-SIZE and QUESTIONS-ONCE carry an "Amended by" History line;
their tests name the new value.
