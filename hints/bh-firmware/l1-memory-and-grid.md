# L1 Scratch Overlaps, Ping-Pong Buffers, and Worker Joins

**Trigger:** Writing or debugging a custom Blackhole L1 RISC-V MoE kernel when outputs corrupt under multi-row batches or hang on sparse grids.

## Rule
- **Map every live L1 interval per command.** Shared scratch regions often overlap (e.g., wide input staging starting inside the MoE gate/up window). Finish all consumers before reusing an interval.
- **Ping-pong intermediate hidden stages across experts.** For batched `T <= 8` execution (`8 × 4096 × 2 B = 64 KiB`), alternate two `64 KiB` L1 buffers (`buf[i & 1]`) so an early producer on expert `i + 1` cannot overwrite a slow reader finishing expert `i`.
- **Every worker in the 120-tile grid must join global barriers — even workers without `W2` strips.** On `768`-wide `W2` (`48` output strips), all `120` workers compute `W1` and join, while only `48` own `W2` strips (`72` skip `W2` compute yet still participate in hidden exchange and completion barriers).
- **Check each worker's stack guard before final publication, not just at boot.** Boot-only checks stay stale after real workloads run.

## Proof
- On `768 → 4096 → 768` non-gated firmware (`120` W1+join workers, `48` W2 owners), dual `64 KiB` ping-pong staging + per-worker `64 B` pre-publish stack guard (plus static build-time call-chain audit `1,008 / 7,168 B` on the legacy MoE slave) passed `61,440 / 61,440` finite lanes on both P150a cards (`worst row relL2 = 0.00453`).
- Offline layout invariant check: `checks/test_hardware.py` (`test_nano_grid_and_ping_pong`).

**Reopen if:** L1 memory map, grid size, or maximum rows per firmware wave changes.
