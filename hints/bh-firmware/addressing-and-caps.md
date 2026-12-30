# >2 GiB Bank Addressing, 500-Entry Command Cap, and Q=4 Splitting

**Trigger:** Scaling resident expert banks past 2 GiB per GDDR channel, or packing >500 experts into a single prefill command.

## Rule
- **Widen offsets to `uint64` *before* multiply and range-check before narrowing to `uint32`.** A `1,500`-expert bank (`2,488,320 B = 2.373 MiB`/expert/channel, four `622,080 B` quarters) reaches `3.73 GB > 2³¹`, where signed 32-bit math is UB:
  ```cpp
  uint64_t delta = uint64_t(slot) * stride;
  if (delta >= (1ULL << 32) || uint64_t(base) + delta + size > channel_limit) return false;
  ```
- **Respect the 16 KiB prefill cap (`<= 500` ABI entries).** With a `48 B` `BhPrefillMoeHeader` (entries at offset `64`) and `32 B`/entry, `500` fit (`16,064 B`; `510` physical); `512` entries (`16,448 B`) split `500 + 12` (`init`, then `accumulate`) in lower-level prefill.
- **Split wide experts (`Q = 4`) cleanly.** Pass the **same** routing weight on all four `4 × 576` quarters and **sum** the partials — never average.

## Proof
- `Q = 4` vs `Q = 1` BFP4 decode overhead was `<= 4.4%` median on silicon while sharing one bank across prefill (`T = 512`) and decode (`T = 6`).
- Verified in `checks/test_hardware.py` (`test_addressing_and_command_cap`, `test_nano_grid_and_ping_pong`) and `checks/test_witnesses.py` (`test_prefill_envelope`).

**Reopen if:** Command header size, ABI entry struct, or per-channel GDDR pool ceiling (`4,080 MiB`) changes.
