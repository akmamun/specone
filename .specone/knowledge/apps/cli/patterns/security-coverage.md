## SECURITY-COVERAGE: Adding a security problem class

A new class the security reviewer checks needs three parts: a checklist line in `plugin/agents/reviewer-security.md` (then `make skills` copies it to the two portable `references/reviewer-security.md` files, which a test keeps identical), a class in `evals/security-bench/ground-truth-more.json` (`id`, `name`, `cwe` list, `slug` regex), and one planted seed file under `evals/seeds/security-bench-more/app/` listed in `planted`. `scripts/security_bench.py` maps a finding by CWE first, then by the first class whose slug regex matches, so a broad slug regex (such as `log`) belongs after narrower ones (SECURITY-COVERAGE-AC01, AC02).

- Paths: `plugin/agents/reviewer-security.md`, `evals/security-bench/ground-truth-more.json`, `scripts/security_bench.py`
<!-- source: evals/security-bench/ground-truth-more.json:15, updated: 2026-12-26 -->
