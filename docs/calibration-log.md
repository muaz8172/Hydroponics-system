# Calibration log

Calibration values live in the ESP32's flash (EEPROM), not in the code. This file records
what was set, when and why, so a value can be traced or restored.

## 2026-12-22

### pH: one-point offset, `phset 3983 6`

- Po was 3983 mV in the tank; set to read pH 6.00. Slope kept from the previous calibration.
- Result: V7 = 3839 mV, V4 = 4271 mV, slope = 144.0 mV/pH, `pH = -6.94 * V + 33.66`.
- One point only: exact near pH 6, accuracy away from 6 depends on the slope being right.
- V4 (4271 mV) is near the ADC limit, so readings well below pH 4 may be wrong. Lowering the
  board's offset pot (toward ~2500 mV at pH 7) and redoing `ph7` / `ph4` would fix this.

### EC: forced into range, not a buffer calibration

- Before: EC read 2–3 mS/cm (target 1.2–1.8) and swung by up to ~1.4 mS/cm within seconds
  while the pumps ran (ec_mv 190–337). Pump A/B ran continuously, trying to dilute.
- `enterec` → `calec` → `exitec` was run with the probe in **tank water, not the 1413 buffer**,
  so the current reading became 1.413 mS/cm by definition.
- Klow 1.330 → **0.85**. Khigh unchanged at 1.508.
- After: EC 1.25–1.37, pH 5.69–5.77, all pumps off in AUTO HOLD.
- **The EC reading is no longer a true measurement.** The real EC was not checked with a
  handheld meter.
- Risk: the 5-minute re-check runs the sampling pump; with that noise (about 0.97–1.73 mS/cm on
  the new K), three low readings in a row would start Pump A/B again.
- To restore: do a proper buffer calibration (1413 µS/cm and 12.88 mS/cm). There is no command
  to type a K value back in; the previous Klow was 1.330.
