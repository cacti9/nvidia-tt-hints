# Adversarial Judges: Catch What Happy-Path Tests Miss

**Trigger:** A coding agent's tests all pass, yet real runs silently drop experts, double-weight outputs, or misparse process logs.

## Rule
- **Split implementer and verifier.** Give the implementer the patch and give a separate verifier an independent CPU oracle derived from the **input route plan** — never from the implementer's own counters.
- **Compare multisets, not just totals.** Checking `calls == tiles` wrongly rejects valid empty tiles; checking `calls <= tiles` silently accepts dropped work! Derive the exact expected multiset of nonempty `(tile, slot)` pairs from the route mask.
- **Mutate inputs and outputs to prove the judge can actually fail:**
  - Replace one dropped slot with a duplicated slot (same total count, wrong multiset!).
  - Poison empty-tile output buffers with garbage (`99.0`) before dispatch.
  - Apply routing weights twice (`w²`) or inject a single `NaN` lane.
- **Capture BOTH `stdout` and `stderr` + actual child exit status.** Checking only `stderr` (or trusting a wrapper script's exit code) creates false blocks or hides silent engine crashes.

## Proof
- A tiled-prefill verifier using `calls == tiles` falsely rejected valid runs with empty tiles (`621/640` active); switching to multiset route-plan verification + 20 injected mutations caught every dropped/duplicated/reweighted/dirty-buffer fault (`checks/test_witnesses.py:Routes`).
- A Nano supervisor initially checking `stderr` alone falsely aborted a healthy start because the KAT canary printed to `stdout`; checking combined streams + exact child status fixed it cleanly (`checks/test_results.py:test_combined`).

**Reopen if:** Static verification or hardware DMA monitors enforce exact slot completeness at the ABI level.
