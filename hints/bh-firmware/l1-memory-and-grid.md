# L1 Scratch Overlaps, Ping-Pong Buffers, and Worker Joins

**Trigger:** Writing or debugging a custom Blackhole L1 RISC-V MoE kernel when outputs corrupt under multi-row batches or hang on sparse grids.

## Rule
- **Map every live L1 interval per command.** Shared scratch regions often overlap (e.g., wide input staging starting inside the MoE gate/up window). Finish all consumers before reusing an interval.
- **Ping-pong intermediate hidden stages across experts.** For batched `T <= 8` execution (`8 × 4096 × 2 B = 64 KiB`), alternate two `64 KiB` L1 buffers (`buf[i & 1]`) so an early producer on expert `i + 1` cannot overwrite a slow reader finishing expert `i`.
- **Every worker in the 120-tile grid must join global barriers — even zero-work workers.** In narrow outputs (e.g., `768`-wide `W2` = `48` output strips), `72` workers own zero `W2` strips, yet all `120` must still participate in hidden exchange and completion barriers.
- **Audit per-worker stack watermarks before final publication, not just at boot.** Boot-only status checks stay stale after real workloads run.

## Proof
- On `768 → 4096 → 768` non-gated firmware (`120` workers, `48` W2 owners + `72` join-only), dual `64 KiB` ping-pong staging + pre-publish stack audit (`1,008 / 7,168 B`) passed `61,440 / 61,440` finite lanes on both P150a cards (`worst row relL2 = 0.00453`).
- Offline layout invariant check: `checks/test_hardware.py` (`test_nano_grid`).

**Reopen if:** L1 memory map, grid size, or maximum rows per firmware wave changes.
