# Silent Tensix Wedges and the <1 s Active KAT Canary

**Trigger:** Blackhole emits `NaN`/`±Inf` or hangs mid-run while `tt_heartbeat`, `tt_aiclk`, and PCIe AER counters look completely healthy.

## Rule
- **Never trust passive sysfs (`tt_heartbeat`, `tt_aiclk`, `0` AER) to certify a Blackhole card.** A wedged Tensix grid keeps advancing its ARC heartbeat with zero PCIe errors while emitting `±Inf` words on a 5-token prompt.
- **Run a `<1 s` active 8-channel Known-Answer Test (KAT) before loading weights:**
  1. Confirm all `120` workers boot.
  2. Write distinct words to **all 8 GDDR channels before reading any back** (catches channel aliasing), then verify via **both** mapped BAR4 and NoC readback (two complementary passes).
  3. Execute one real DMA MoE call (`5,120` lanes) against an analytic golden vector: require `100%` finite outputs, per-lane error `<= 4%`, `relL2 < 0.02`, post-run workers `== 120`, and explicit clean park ACK.
- **Recover a wedged card manually** (after stopping all openers — never auto-reset):
  ```bash
  echo 1 | sudo tee /sys/bus/pci/devices/<endpoint_bdf>/remove
  echo 1 | sudo tee /sys/bus/pci/devices/<parent_bridge_bdf>/rescan
  ```

## Proof
- A wedged USB4 P150a passed heartbeat/AER checks yet emitted `714 ±Inf` BF16 words on `"hi"`; remove + parent rescan restored it.
- Automated A+B active KAT takes **`0.63–0.66 s`** (`relL2 = 0.00531`) before every startup (`checks/kat_canary.py`).

**Reopen if:** Driver/firmware provides an atomic reset with built-in Tensix DMA self-check.
