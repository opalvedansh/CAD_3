"""
Phase 7 - turn scale-model timings into measured inputs for the Phase 6 time model.

Reads   timing_log.csv  (filled copy of timing_log_template.csv)
        ../timing/time_inputs.csv
Writes  scale_summary.csv               median seconds per item, per version / element / joint group
        ../timing/time_inputs_measured.csv  copy of the inputs with measured rows replaced
Then run: python ../timing/time_model.py ../timing/time_inputs_measured.csv

Rules (state them in your report):
- LAYOUT is scale-independent work (measure + mark one position): model seconds are used directly.
- FIT-UP depends on part size and weight, so model times are NOT used directly. The measured B/A ratio
  per joint group is applied to the full-size A value: B_full = A_full x (B_model / A_model).
- CORRECT + INSPECT: same ratio method, per frame.
- TACK is the same work in both versions and is not changed.
"""
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).parent
log = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else HERE / "timing_log.csv")
inp_path = HERE.parent / "timing" / "time_inputs.csv"
inp = pd.read_csv(inp_path)

# per run: total seconds and items per (version, element, group) -> seconds per item; then median of runs
per_run = log.groupby(["version", "run_no", "element", "joint_group"], as_index=False)[["duration_s", "n_items"]].sum()
per_run["s_per_item"] = per_run.duration_s / per_run.n_items.clip(lower=1)
summary = per_run.groupby(["version", "element", "joint_group"]).s_per_item.agg(["median", "min", "max", "count"]).reset_index()
summary.to_csv(HERE / "scale_summary.csv", index=False)

def med(version, element, group):
    s = summary[(summary.version == version) & (summary.element == element) & (summary.joint_group == group)]
    return None if s.empty else float(s["median"].iloc[0])

out = inp.copy()
changes = []
for i, r in out.iterrows():
    item, grp, v = r["item"], r["group"], r["version"]
    if r["kind"] == "per_joint" and item == "layout" and v in ("A", "B"):
        m = med(v, "layout", grp)
        if m is not None:
            out.loc[i, ["minutes", "status"]] = [round(m / 60, 2), "MEASURED-SCALE (direct)"]
            changes.append((v, grp, item, r.minutes, round(m / 60, 2)))
    if r["kind"] == "per_joint" and item == "fit" and v == "B":
        a_m, b_m = med("A", "fit", grp), med("B", "fit", grp)
        a_full = inp[(inp.version == "A") & (inp.group == grp) & (inp["item"] == "fit")].minutes
        if a_m and b_m is not None and not a_full.empty:
            new = round(float(a_full.iloc[0]) * b_m / a_m, 2)
            out.loc[i, ["minutes", "status"]] = [new, f"MEASURED-SCALE (ratio {b_m/a_m:.2f} x A full-size)"]
            changes.append((v, grp, item, r.minutes, new))
    if r["kind"] == "per_frame" and v == "B" and item in ("correct", "inspect"):
        a_m, b_m = med("A", item, "frame"), med("B", item, "frame")
        a_full = inp[(inp.version == "A") & (inp["item"] == item)].minutes
        if a_m and b_m is not None and not a_full.empty:
            new = round(float(a_full.iloc[0]) * b_m / a_m, 2)
            out.loc[i, ["minutes", "status"]] = [new, f"MEASURED-SCALE (ratio {b_m/a_m:.2f} x A full-size)"]
            changes.append((v, "frame", item, r.minutes, new))

out.to_csv(HERE.parent / "timing" / "time_inputs_measured.csv", index=False)
print(summary.round(1).to_string(index=False))
print("\nChanged inputs (version, group, item, old min, new min):")
for c in changes:
    print("  ", c)
print("\nWrote scale_summary.csv and ../timing/time_inputs_measured.csv")
