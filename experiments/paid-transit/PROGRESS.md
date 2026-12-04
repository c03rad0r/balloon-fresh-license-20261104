# Durable offline ledger progress

- Base: github/master `91376acf`; own worktree `paid-transit-durable`.
- Draft #678 opened at RED commit `2dfa8383`; no merge requested or performed.
- SQLite alternative and deterministic real-file process tests implemented.
- Existing quote, consent and in-memory ledger APIs unchanged.
- Scoped result: 30 tests OK; all four modules 100% branch-inclusive coverage.
- Workflow includes durable_ledger and retains the 80% floor.
- Compileall and diff whitespace check passed.
- REPORT.md records exact evidence and limitations; README records decisions.
- Remaining: independent cross-family review and physical storage fault testing
  if stronger durability claims are desired. Process kill is not power failure.
- Test credit only: no Cashu, funds, authentication, RF, or delivery claims.
