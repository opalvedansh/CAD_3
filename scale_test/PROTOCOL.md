# 1:4 scale-model timing test: Version A vs Version B

Purpose: replace the placeholder layout and fit-up times in `timing/time_inputs.csv` with measured values.
The model gives **ratios** (B / A), not full-size minutes. Report it that way.

## Parts

| Item | Spec |
|---|---|
| Tubes | PLA, □19 x 2 wall (lengths 1:4, wall NOT scaled), 0.2 mm layers, 3 walls, 20 % infill |
| Version B tubes | From `TubeFrame_B_1to4` (run `create_parameters_1to4.py` on a copy of the B model) |
| Version A tubes | From `TubeFrame_A_1to4`: square-cut ends, no tabs, slots or marks |
| Plates | Feet, caps, pads: 3 mm MDF/acrylic (laser) or PLA |
| Spacer blocks (B) | 2 x 34.5 mm tall (= 138 / 4) |
| Test coupon | Print one hook joint and one 2-tab joint first. Adjust `clr_w` / `clr_t` until the tab slides in by hand with no play you can feel |

Longest part is 266.6 mm (top rail with tabs). If your bed is smaller, print it diagonally or on its end.
If it still does not fit, use 1:5 (change LX, LY, H_top, z_low, c_x, pad_y, foot_t, pad_t).

## Tools allowed

| Version A | Version B |
|---|---|
| 300 mm steel rule, pencil | Hands only (no rule, no pencil) |
| Small engineer's square | Rubber mallet (light taps) |
| 4 spring clamps | 2 rubber bands (stand-in for the ratchet strap) |
| Low-temp hot-glue gun (2 dots = 1 tack) | 4 small blocks (props) + 2 spacer blocks |
| (Optional A-jig runs: MDF jig board with stop blocks, built and timed once as "fixture") | Low-temp hot-glue gun (2 dots = 1 tack) |

Both versions: rule and calipers for INSPECTION only.

## Run order and rules

1. One unrecorded practice run of each version.
2. Recorded order: **A1, B1, B2, A2, A3, B3**. This balances the learning effect.
3. Same person, same table, same lighting. Lay out (kit) all parts in fixed positions before the clock starts.
   Kitting, glue-gun warm-up and reading instructions are not timed.
4. Film every run with a phone and read the times off the video afterwards. It's more accurate than a stopwatch.
5. Between runs, peel the glue off and inspect the parts for damage. Reprint anything that has worn loose.
6. Assembly order: A follows its Phase 3 list (mark, clamp, square, tack). B follows the 20-step Version B order.

## What counts as start and stop

| Element | Start | Stop |
|---|---|---|
| layout | Hand picks up rule or pencil for that group | Pencil down after the last mark of that group |
| fit | Hand touches the first part of the block | Every part of the block is in position and checked, ready to tack (includes clamping, squaring, tapping, rubber band) |
| tack | Glue gun touches the first joint of the block | Last dot of the block placed |
| inspect | Pick up the rule after the last tack | Last reading written down: 2 diagonals top, 2 lower, plumb on 4 legs, top flushness |
| correct | First action to fix an out-of-tolerance reading (diagonal difference > 1.0 mm at model scale) | Re-measured inside tolerance, or 3 minutes passed (then note "not corrected") |
| fixture | (A-jig only) First mark or cut on the jig board | Jig ready to use |

Time in blocks, not single joints: for example "fit, rail_leg, front ladder, n_items = 4".
`apply_scale_results.py` sums the blocks per run and divides by `n_items`.

## Logs

- `timing_log.csv` (copy `timing_log_template.csv`): one row per timed block.
  - `version`: A, A-jig or B. `element`: layout, fit, tack, inspect, correct or fixture.
  - `joint_group`: rail_leg, c_rail, pads, caps_feet, or frame (for inspect and correct).
- `quality_log.csv` (copy `quality_log_template.csv`): one row per run.
  - Diagonal differences, worst plumb, worst top step.
  - Wrong-orientation attempts. This tests the mistake-proof tabs.
  - Any joint that bound.

## Using the results

```
python apply_scale_results.py timing_log.csv
python ../timing/time_model.py ../timing/time_inputs_measured.csv
```

- **Layout** times are used directly. Marking one position takes about the same time at any scale.
- **Fit-up, inspect, correct:** the measured B/A ratio is applied to the full-size A value.
- **Tack** is unchanged; it's the same work in both versions.

## Limitations to state in the report

- PLA parts are light, so gravity seats the hooks and drop-in parts less firmly than steel would.
- Glue dots are not tack welds. There is no weld distortion, so correction time is under-represented.
- Three runs by one person is a small sample. Report the median and the range, not just the mean.
- Printed tubes are more accurate than steel tubes. The floating slots are hardly tested at 1:4.
