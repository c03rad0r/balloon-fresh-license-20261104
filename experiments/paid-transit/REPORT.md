# Paid-transit arithmetic experiment report

## Scope and authorization

The operator authorized this small standalone implementation and draft publication.
It computes recursive inclusive quotes in illustrative integer units, with an
optional exit fee. This is mock arithmetic, NOT Cashu settlement, real FIPS,
packet delivery, hardware readiness, or completion of the balloon checklist.
No firmware or production payment path is changed.

## Executed evidence (2026-12-04)

From the repository root:

```sh
PYTHONPATH=experiments/paid-transit COVERAGE_FILE=experiments/paid-transit/.coverage python3 -m coverage run --branch --source=quotes -m unittest discover -s experiments/paid-transit
COVERAGE_FILE=experiments/paid-transit/.coverage python3 -m coverage report --fail-under=80
```

Both commands exited 0 in the recovery run. Unittest ran 4 test methods in
0.001s: OK. Coverage reported quotes.py: 12 statements, 0 missed, 6 branches,
0 partial branches, 100%; the 80% threshold passed. Coverage is confined to this
small arithmetic module, not the repository or integrations.

Tests exercise 1/3/5-hop paths, zero costs, mesh-only versus optional exit fee,
recursive [2,3,1] quotes, invalid values, arbitrary-size integers and unchanged
input. Assertions check per-hop balance and arithmetic conservation.

The parent reported an earlier RED ModuleNotFoundError before quotes.py existed;
that historical RED was not independently replayed during ship-only recovery.
The current GREEN and coverage were independently rerun.

## Missing gates / remaining work

- Parent/independent code review is pending; this is a draft, not merge-ready.
- No real Cashu mint, distinct-neighbor payment proofs, settlement or FIPS run.
- No delivery accounting, retries/duplicates, consent/expiry/repricing, bounded
  credit/loss, reverse traffic, reboot durability or refund integration.
- No repository-wide regression suite, hardware tests, radio/legal validation,
  or deployment was performed.
- All 20 source checklist items and five planned illustrations remain pending;
  the copied inventory preserves source wording and dependencies. Its historical
  inventory-only authorization is superseded only for this arithmetic slice.

No new model features were added during recovery. README reproduction commands
were corrected, caches ignored locally, and inventory/report added in scope.
