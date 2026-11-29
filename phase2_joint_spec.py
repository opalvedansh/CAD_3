"""
Phase 2 - Joint design for Version B (self-fixturing). Units: mm. Z up, origin floor centre.
Reads nothing; writes joints_phase2.csv and parts_phase2.csv.
Every value marked ASSUMPTION is a starting value to tune with a laser test coupon.
"""
import pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent   # outputs are written next to this script

# ---------------------------------------------------------------- tube and rules
B, T = 75.0, 3.2                 # □75x75x3.2 STKR400
CORNER = 3 * T                   # JIS G 3466 allows corner dimension S up to 3t  -> 9.6
EDGE_MARGIN = 2 * T              # keep cuts >= 2t clear of the corner zone (rule of thumb)
FLAT_START = CORNER + EDGE_MARGIN  # 16.0 from the tube's outer edge
SIDE_TOL = round(round(0.015 * B, 1) + 0.1, 2)  # side length tol +/-1.5 % -> 1.1, plus 0.1 margin = 1.2 per side

CLR_W = 0.20                     # clearance per side across the tab width            (ASSUMPTION)
CLR_T = 0.25                     # clearance per side in the wall-thickness direction (ASSUMPTION)
                                 #   3.2 + 2*0.25 = 3.7 > 3.52 = 3.2 +10 % thickness tolerance
TAB_W = 30.0                     # tab width
TAB_OFF = 5.0                    # tabs and slots shifted 5 mm toward the frame inside (mistake-proofing)
TAB_IN = 0.5                     # tab tip stops 0.5 mm inside the mating wall
GAP_TOP = 0.25                   # end gap per end on drop-in top rails (so they always drop in)
GAP_C = 0.5                      # end gap per end on cross members
TIP_CHAMFER = 0.5                # 0.5 x 45 deg lead-in on tab tips
ROOT_RELIEF = 0.5                # 0.5 mm relief notch at tab roots so the shoulder seats past burrs

slot_w = TAB_W + 2 * CLR_W       # 30.4
slot_t = T + 2 * CLR_T           # 3.7
slot_t_float = round(slot_t + 2 * SIDE_TOL, 2)   # 6.1  (second slot absorbs tube-size tolerance)

# corner-distance check for a 30 mm tab shifted 5 mm off centre
far_edge = TAB_OFF + slot_w / 2  # 20.2 from centreline
dist_edge = B / 2 - far_edge     # 17.3 from the tube's outer edge
assert dist_edge >= FLAT_START, "slot runs into the corner zone"

# C tab height on its side wall, positioned from C's TOP face so C ends up flush with RT
C_TAB_TOP = FLAT_START + 0.5     # 16.5 below C top
C_TAB_H = 30.0
C_TAB_BOT = C_TAB_TOP + C_TAB_H  # 46.5 below C top = slot bottom below RT top (gravity seat)

tab_len_closed = T + TAB_IN                # 3.7 (lower rails: shoulder touches the leg)
tab_len_hook = 4.0                         # 3.2 + 0.25 gap + 0.5 inside = 3.95 -> 4.0
tab_len_C = T + GAP_C + TAB_IN             # 4.2

rows = [
    dict(group="J1-J8", joints="J1 RT1-L1, J2 RT1-L2, J3 RT2-L3, J4 RT2-L4, J5 ST1-L1, J6 ST1-L4, J7 ST2-L2, J8 ST2-L3",
         type="Hook (drop-in): one tab on the rail TOP wall into an open notch at the leg top",
         tab=f"{TAB_W:.0f} W x {round(tab_len_hook,1)} L x {T} t, offset {TAB_OFF:.0f} toward inside",
         slot=f"Open notch {slot_w} W x {T} deep from leg top (notch bottom = Z datum)",
         corner_mm=dist_edge,
         X="Rail end shoulder vs leg face (0.25 end gap: rail always drops in)",
         Y="Notch sides +/-0.2", Z="Gravity: tab rests on notch bottom -> rail top flush with leg top",
         insert="Vertical drop from above, after the lower ring is closed"),
    dict(group="J9-J16", joints="J9 RL1-L1, J10 RL1-L2, J11 RL2-L3, J12 RL2-L4, J13 SL1-L1, J14 SL1-L4, J15 SL2-L2, J16 SL2-L3",
         type="Tab-and-slot, 2 tabs (top + bottom walls) into closed slots; top = datum, bottom = floating",
         tab=f"{TAB_W:.0f} W x {tab_len_closed} L x {T} t, both offset {TAB_OFF:.0f} toward inside",
         slot=f"Top: {slot_w} x {slot_t} (datum). Bottom: {slot_w} x {slot_t_float} (floats +/-{SIDE_TOL} for tube height tolerance)",
         corner_mm=dist_edge,
         X="Rail end shoulder vs leg face (strap keeps it seated)",
         Y="Both slots +/-0.2 across the tab width", Z="Top slot +/-0.25; bottom slot floats",
         insert="Horizontal, along the rail axis; the second leg/ladder slides on last"),
    dict(group="J17-J20", joints="J17 C1-RT1, J18 C1-RT2, J19 C2-RT1, J20 C2-RT2",
         type="Drop-in: 2 vertical tabs on C's SIDE walls into open-top slots in the rail's inner face (cut through the top-inner corner)",
         tab=f"{C_TAB_H:.0f} H x {tab_len_C} L x {T} t, top of tab {C_TAB_TOP} below C top",
         slot=f"Open-top slot {slot_t} wide (datum side) / {slot_t_float} wide (other side), bottom {C_TAB_BOT} below rail top",
         corner_mm=C_TAB_TOP,
         X="Datum slot +/-0.25; other slot floats for C width tolerance",
         Y="Push C against RT1 (front shoulder = datum); 0.5 gap each end",
         Z="Gravity: tab bottoms rest on slot bottoms -> C top flush with RT top",
         insert="Vertical drop from above, last tube part in"),
    dict(group="J21-J24", joints="Foot plates FP1-FP4 under L1-L4", type="Butt, plate located by eye / scribed lines (non-critical +/-2)",
         tab="-", slot="-", corner_mm=None, X="+/-2 by eye", Y="+/-2 by eye", Z="Frame weight", insert="Frame upside down, plates on leg ends"),
    dict(group="J25-J28", joints="Caps CAP1-CAP4 on L1-L4", type="Cap plate on leg top, edges flush with leg (covers the hook notches)",
         tab="-", slot="-", corner_mm=None, X="Edges flush +/-0.5", Y="Edges flush +/-0.5", Z="Gravity", insert="Placed from above"),
    dict(group="J29-J32", joints="Pads PAD1-PAD4 on C1, C2", type="Pad on laser-ETCHED 100x100 outline + centre cross on C top face",
         tab="-", slot="-", corner_mm=None, X="Etched outline +/-0.5", Y="Etched outline +/-0.5", Z="Gravity; tops milled co-planar after welding",
         insert="Placed from above"),
]
joints = pd.DataFrame(rows)

parts = pd.DataFrame([
    ("L", "Leg", 4, 876.0, 0, 0, "2 hook notches at top, 4 closed slots (2 datum, 2 floating), etched 'TOP' + part no."),
    ("RT", "Top long rail (hook)", 2, 1050 - 2 * GAP_TOP, 4.0, 1, "4 open-top C slots in inner face, etched 'IN' arrow"),
    ("ST", "Top short rail (hook)", 2, 650 - 2 * GAP_TOP, 4.0, 1, "etched 'IN' arrow"),
    ("RL", "Lower long rail", 2, 1050.0, tab_len_closed, 2, "etched 'IN' arrow"),
    ("SL", "Lower short rail", 2, 650.0, tab_len_closed, 2, "etched 'IN' arrow"),
    ("C", "Top cross member (drop-in)", 2, 650 - 2 * GAP_C, tab_len_C, 2, "etched pad outlines + centre crosses on top face"),
], columns=["part", "name", "qty", "body_mm", "tab_len_mm", "tabs_per_end", "laser features"])
parts["overall_mm"] = parts.body_mm + 2 * parts.tab_len_mm
parts["kg_each"] = parts.overall_mm / 1000 * 7.01

if __name__ == "__main__":
    pd.set_option("display.width", 200, "display.max_colwidth", 120)
    print(f"Flat zone starts {FLAT_START} mm from each tube edge; 30 mm tab with 5 mm offset sits {dist_edge:.1f} mm from the edge")
    print(f"Slots: {slot_w} x {slot_t} (datum), {slot_w} x {slot_t_float} (floating); thickness check 3.2 x 1.10 = {3.2*1.1:.2f} < {slot_t}")
    print(parts.round(2).to_string(index=False))
    print(f"\n□75 total cut length {(parts.qty*parts.overall_mm).sum()/1000:.2f} m")
    joints.to_csv(HERE / "joints_phase2.csv", index=False)
    parts.to_csv(HERE / "parts_phase2.csv", index=False)
    print("Wrote joints_phase2.csv, parts_phase2.csv")
