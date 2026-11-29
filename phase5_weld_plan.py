"""
Phase 5 - Weld plan, Version A and Version B (same joints, same seams). Units: mm, g, min.
Writes weld_plan.csv (one row per seam type per joint group) and prints the totals.

Weld-metal model:
  fillet, leg z           : area = z^2 / 2
  flare-bevel (tube corner): area = R^2 * (1 - pi/4)   (gap between a corner of radius R and its square corner)
  mass = area x length x 7.85e-3 g/mm3 x 1.15 (reinforcement)          (ASSUMPTION factor 1.15)
  arc time = mass / deposition rate                                       (ASSUMPTION 3 kg/h until datasheet)
"""
import math
import pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent   # outputs are written next to this script

B, T = 75.0, 3.2
R_OUT = 2 * T                        # modelled outer corner radius (ASSUMPTION; JIS allows up to 3t)
FLAT = B - 2 * R_OUT                 # flat length of one tube face = seam length per side (62.2)
RHO = 7.85e-3                        # g/mm3
REINF = 1.15
DEP_KG_H = 3.0                       # ASSUMPTION - replace with your wire's datasheet value
DEP_LOW = 2.0                        # sensitivity: cooler settings likely on a 3.2 mm wall
GAP_FACTOR_A = 1.10                  # PLACEHOLDER: extra metal in Version A for hand-fit gaps

PERIM_TUBE = 4 * FLAT + 2 * math.pi * R_OUT   # 289 mm round a □75 with R6.4 corners
PAD = 100.0                                    # pad 100 x 100 overhangs C (75 wide) by 12.5 each side

area = {
    "fillet z4": 4**2 / 2,
    "fillet z3": 3**2 / 2,
    "flare-bevel": R_OUT**2 * (1 - math.pi / 4),
}

# JIS Z 3021 (ISO 2553 System B) in words. Symbol below the line = arrow side. Tail: 135 = MAG (ISO 4063).
SYM = {
    "W1": "Fillet triangle BELOW the reference line (arrow side), '4' left of it (leg length), no length = full seam, tail '135'",
    "W2": "As W1 plus all-around circle at the arrow/reference-line corner (全周)",
    "W3": "Fillet below the line, '3' left of it, all-around circle, tail '135'",
    "W4": "Flare-bevel symbol (straight leg + arc) BELOW the line, arrow pointing at the member with the corner radius (the leg for J1-J16, the top rail for J17-J20), "
          "flush-contour bar under the symbol (fill flush), tail '135'",
}

rows = [
    # group, joints, n_joints, seam, weld type, symbol, seams per joint, length per seam, position note
    ("J1-J8 top rail ends", 8, "bottom wall on leg face", "fillet z4", "W1", 1, FLAT, "horizontal-overhead upright -> weld with frame inverted"),
    ("J1-J8 top rail ends", 8, "two side seams on the leg's corner radius", "flare-bevel", "W4", 2, FLAT, "vertical"),
    ("J1-J8 top rail ends", 8, "top seam", "(made by cap weld J25-J28)", "-", 0, 0, "covered by cap fillet onto rail top"),
    ("J9-J16 lower rail ends", 8, "top + bottom walls on leg face", "fillet z4", "W1", 2, FLAT, "horizontal / inverted"),
    ("J9-J16 lower rail ends", 8, "two side seams on the leg's corner radius", "flare-bevel", "W4", 2, FLAT, "vertical"),
    ("J17-J20 cross-member ends", 4, "two side walls on rail inner face", "fillet z4", "W1", 2, FLAT, "vertical"),
    ("J17-J20 cross-member ends", 4, "top + bottom walls on rail's corner radius (top one also fills the drop-in bite)", "flare-bevel", "W4", 2, FLAT, "flat (top) / overhead (bottom)"),
    ("J21-J24 foot plates", 4, "leg perimeter on plate", "fillet z4", "W2", 1, PERIM_TUBE, "flat with frame inverted"),
    ("J25-J28 caps", 4, "cap perimeter (R6.4 corners)", "fillet z3", "W3", 1, PERIM_TUBE, "flat"),
    ("J29-J32 pads", 4, "2 transverse fillets on C top + 2 under the overhang onto C side walls", "fillet z4", "W2",
     1, 2 * FLAT + 2 * PAD, "flat + overhead (invert for the overhang fillets)"),
]
df = pd.DataFrame(rows, columns=["group", "n_joints", "seam", "type", "jis", "seams_per_joint", "len_per_seam_mm", "position"])
df["seams_total"] = df.n_joints * df.seams_per_joint
df["length_mm"] = df.seams_total * df.len_per_seam_mm
df["area_mm2"] = df.type.map(area).fillna(0.0)
df["metal_g_B"] = df.area_mm2 * df.length_mm * RHO * REINF
df["metal_g_A"] = df.metal_g_B * GAP_FACTOR_A
df["arc_min_B"] = df.metal_g_B / (DEP_KG_H * 1000) * 60
df["arc_min_A"] = df.metal_g_A / (DEP_KG_H * 1000) * 60

if __name__ == "__main__":
    pd.set_option("display.width", 220, "display.max_colwidth", 60)
    show = df[df.seams_total > 0]
    print(show[["group", "type", "jis", "seams_total", "len_per_seam_mm", "length_mm", "metal_g_B", "arc_min_B"]].round(1).to_string(index=False))
    by_type = show.groupby("type")[["length_mm", "metal_g_B"]].sum()
    print("\nBy weld type:\n", by_type.round(0))
    L = show.length_mm.sum(); mB = show.metal_g_B.sum(); mA = show.metal_g_A.sum()
    print(f"\nTotal weld length {L/1000:.2f} m in {int(show.seams_total.sum())} seams")
    print(f"Weld metal: B {mB:.0f} g, A {mA:.0f} g (A includes PLACEHOLDER gap factor {GAP_FACTOR_A})")
    for dep in (DEP_KG_H, DEP_LOW):
        print(f"Arc time at {dep} kg/h: B {mB/(dep*1000)*60:.1f} min, A {mA/(dep*1000)*60:.1f} min")
    print(f"\nAreas: fillet z4 {area['fillet z4']:.1f}, z3 {area['fillet z3']:.1f}, flare (R={R_OUT}) {area['flare-bevel']:.2f} mm2; "
          f"seam {FLAT:.1f} mm; tube perimeter {PERIM_TUBE:.0f} mm")
    for k, v in SYM.items():
        print(k, ":", v)
    df.to_csv(HERE / "weld_plan.csv", index=False)
    pd.DataFrame(list(SYM.items()), columns=["symbol", "JIS Z 3021 System B, in words"]).to_csv(HERE / "weld_symbols.csv", index=False)
    print("\nWrote weld_plan.csv, weld_symbols.csv")
