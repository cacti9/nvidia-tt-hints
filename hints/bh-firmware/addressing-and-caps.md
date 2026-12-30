# >2 GiB Bank Addressing, 500-Entry Command Cap, and Q=4 Splitting

**Trigger:** Scaling resident expert banks past 2 GiB per GDDR channel, or packing >500 experts into a single prefill command.

## Rule
- **Compute channel offsets in `uint64` before narrowing to `uint32`.** A `1,500`-expert BFP4 bank (`2.49 MiB/slot/channel`) puts its last relative offset at `3.73 GB > 2³¹`, which silently wraps if calculated in signed 32-bit math:
  ```cpp
  uint64_t end = uint64_t(base) + uint64_t(delta) + uint64_t(size);
  assert(delta < (1ULL << 32) && end <= channel_limit);
  ```
- **Respect the 16 KiB prefill command envelope (`<= 500` entries).** With a `64 B` header and `32 B` per entry, `64 + 500 × 32 = 16,064 B` fits; `512` entries (`16,448 B`) overflows. Split `512` into `500 + 12` (`init` on chunk 1, `accumulate` on chunk 2).
- **Split wide experts (`Q = 4`) cleanly.** When breaking a large expert into four narrow quarters (`4 × 576`), pass the **same** routing weight on every quarter and **sum** the four partials — never average them.

## Proof
- `Q = 4` vs `Q = 1` BFP4 decode overhead was `<= 4.4%` median on P150a silicon while reusing identical banks across prefill (`T = 512`) and decode (`T = 6`).
- Both `> 2 GiB` unsigned deltas (`7,168` Nano slots up to `3,536 MiB/channel`) and `500 + 12` chunking are verified in `checks/test_hardware.py` (`test_layout`) and `checks/test_witnesses.py` (`test_prefill_envelope`).

**Reopen if:** Command header size, ABI entry struct, or per-channel GDDR pool ceiling (`4,080 MiB`) changes.
