"""
Phase 1 - Self-fixturing machine base: layout, member list, loads and quick checks.
Units: N, mm, N/mm2 (MPa). Z is up. Origin = floor, centre of frame.

Run:  python phase1_frame_check.py
Needs: pip install PyNiteFEA pandas
Writes: members_phase1.csv (member list for later phases)
"""
import math
import pandas as pd
from Pynite import FEModel3D
from pathlib import Path
HERE = Path(__file__).resolve().parent   # outputs are written next to this script

# ---------------------------------------------------------------- inputs
# Envelope (outer faces of tubes; pads on top)
LX, LY, H_TOP = 1200.0, 800.0, 900.0     # mm, frame length, depth, height to top of pads
B = 75.0                                   # square tube size  [□75x75x3.2 STKR400]
T = 3.2                                    # wall thickness
FOOT_T = 12.0                              # foot plate thickness (SS400)
PAD_T = 12.0                               # top pad thickness after machining (SS400)
Z_TUBE_TOP = H_TOP - PAD_T                 # 888: top face of top rails
Z_LOWER_BOT = 150.0                        # underside of lower rails above floor (ASSUMPTION: cleaning/jack clearance)
C_X = 300.0                                # top cross members at x = +/-300 (ASSUMPTION: machine foot pattern 600 x 500)
PAD_Y = 250.0                              # pads at y = +/-250

# Section properties of □75x75x3.2 (Nippon Steel handbook): 7.01 kg/m, A = 8.927 cm2, I = 75.5 cm4
A_SQ = 892.7            # mm2
I_SQ = 75.5e4           # mm4
Z_SQ = I_SQ / (B / 2)   # mm3  (= 20.1 cm3)
r_SQ = math.sqrt(I_SQ / A_SQ)
bm = B - T              # mean side for torsion constant (thin-walled, Bredt)
J_SQ = 4 * (bm**2)**2 * T / (4 * bm)
MASS_SQ = 7.01          # kg/m

# Optional back X-brace: round pipe 27.2 x 2.3 (STK400, JIS G 3444) - properties from geometry
D_BR, T_BR = 27.2, 2.3
A_BR = math.pi * (D_BR - T_BR) * T_BR
I_BR = math.pi / 64 * (D_BR**4 - (D_BR - 2 * T_BR)**4)
MASS_BR = A_BR * 7.85e-3          # kg/m  (7.85 g/cm3)

E, G, NU = 205000.0, 79000.0, 0.3
F = 235.0                         # design strength F for STKR400 / SS400 (N/mm2)
fb_LT = F / 1.5                   # long-term allowable bending / tension

# Loads (all ASSUMPTIONS until the machine's data sheet is known)
M_MACH = 500.0                    # kg, machine on 4 pads
DYN = 1.5                         # dynamic factor for a machine with moving parts
H_FRAC = 0.10                     # horizontal load = 10 % of machine weight, at top
g = 9.807

# ---------------------------------------------------------------- geometry (centrelines)
xl = LX / 2 - B / 2               # 562.5 leg centreline x
yl = LY / 2 - B / 2               # 362.5 leg centreline y
z_top = Z_TUBE_TOP - B / 2        # 850.5 top rail centreline
z_low = Z_LOWER_BOT + B / 2       # 187.5 lower rail centreline

members = [  # id, description, section, qty, body length between faces (mm) - tabs added in Phase 2
    ("L1-L4",  "Leg (one part no., 4 off)",                     "□75x75x3.2", 4, Z_TUBE_TOP - FOOT_T),
    ("RT1-RT2", "Top long rail, front/back (one part no.)",     "□75x75x3.2", 2, LX - 2 * B),
    ("RL1-RL2", "Lower long rail, front/back (one part no.)",   "□75x75x3.2", 2, LX - 2 * B),
    ("S1-S4",  "Short rail, top + lower (one part no., 4 off)", "□75x75x3.2", 4, LY - 2 * B),
    ("C1-C2",  "Top cross member at x=-/+300 (one part no.)",   "□75x75x3.2", 2, LY - 2 * B),
]
brace_panel_w = LX - 2 * B                          # 1050
brace_panel_h = (Z_TUBE_TOP - B) - (Z_LOWER_BOT + B)  # 813 - 225 = 588
brace_diag = math.hypot(brace_panel_w, brace_panel_h)
members += [
    ("D1",  "Back X-brace, continuous (optional)", "○27.2x2.3", 1, brace_diag),
    ("D2",  "Back X-brace, half, saddle-cut onto D1 (2 identical, optional)", "○27.2x2.3", 2, brace_diag / 2),
]
df = pd.DataFrame(members, columns=["id", "description", "section", "qty", "length_mm"])
df["kg_each"] = df.apply(lambda r: r.length_mm / 1000 * (MASS_SQ if r.section.startswith("□") else MASS_BR), axis=1)
df["kg_total"] = df.kg_each * df.qty
plates = pd.DataFrame([
    ("FP", "Foot plate PL-12 x 120 x 120, M16 levelling nut", 4, 0.120 * 0.120 * 0.012 * 7850),
    ("CAP", "Leg cap PL-4.5 x 75 x 75", 4, 0.075 * 0.075 * 0.0045 * 7850),
    ("PAD", "Top pad PL-16 x 100 x 100, machined to 12", 4, 0.100 * 0.100 * 0.016 * 7850),
], columns=["id", "description", "qty", "kg_each"])
plates["kg_total"] = plates.qty * plates.kg_each

# ---------------------------------------------------------------- frame model
def build(with_brace: bool) -> FEModel3D:
    m = FEModel3D()
    m.add_material("STKR400", E, G, NU, 7.85e-9)
    m.add_section("SQ75", A_SQ, I_SQ, I_SQ, J_SQ)
    m.add_section("CHS27", A_BR, I_BR, I_BR, 2 * I_BR)
    sx, sy = [-1, 1], [-1, 1]
    for i in sx:
        for j in sy:
            n = f"{'R' if i > 0 else 'L'}{'B' if j > 0 else 'F'}"
            m.add_node(n + "0", i * xl, j * yl, 0.0)
            m.add_node(n + "1", i * xl, j * yl, z_low)
            m.add_node(n + "2", i * xl, j * yl, z_top)
            m.def_support(n + "0", True, True, True, False, False, False)   # pinned on the floor
            m.add_member("leg" + n + "a", n + "0", n + "1", "STKR400", "SQ75")
            m.add_member("leg" + n + "b", n + "1", n + "2", "STKR400", "SQ75")
    # nodes on top long rails where the cross members land
    for j, s in [(-1, "F"), (1, "B")]:
        m.add_node(f"T{s}m", -C_X, j * yl, z_top)
        m.add_node(f"T{s}p", C_X, j * yl, z_top)
        m.add_member(f"RT{s}1", f"L{s}2", f"T{s}m", "STKR400", "SQ75")
        m.add_member(f"RT{s}2", f"T{s}m", f"T{s}p", "STKR400", "SQ75")
        m.add_member(f"RT{s}3", f"T{s}p", f"R{s}2", "STKR400", "SQ75")
        m.add_member(f"RL{s}", f"L{s}1", f"R{s}1", "STKR400", "SQ75")
    for side in ["L", "R"]:
        m.add_member(f"ST{side}", f"{side}F2", f"{side}B2", "STKR400", "SQ75")
        m.add_member(f"SL{side}", f"{side}F1", f"{side}B1", "STKR400", "SQ75")
    # cross members with pad nodes
    for c, xs in [("m", -C_X), ("p", C_X)]:
        m.add_node(f"P{c}F", xs, -PAD_Y, z_top)
        m.add_node(f"P{c}B", xs, PAD_Y, z_top)
        m.add_member(f"C{c}1", f"TF{c}", f"P{c}F", "STKR400", "SQ75")
        m.add_member(f"C{c}2", f"P{c}F", f"P{c}B", "STKR400", "SQ75")
        m.add_member(f"C{c}3", f"P{c}B", f"TB{c}", "STKR400", "SQ75")
    if with_brace:
        m.add_node("XB", 0.0, yl, (z_low + z_top) / 2)
        for nm, a, b in [("D1a", "LB1", "XB"), ("D1b", "XB", "RB2"), ("D2a", "RB1", "XB"), ("D2b", "XB", "LB2")]:
            m.add_member(nm, a, b, "STKR400", "CHS27")
    # self-weight of tubes (case D)
    for name, mem in m.members.items():
        w = -(MASS_BR if mem.section.name == "CHS27" else MASS_SQ) * g / 1000  # N/mm
        m.add_member_dist_load(name, "FZ", w, w, case="D")
    # machine on 4 pads, static (case M)
    P = M_MACH * g / 4
    for n in ["PmF", "PmB", "PpF", "PpB"]:
        m.add_node_load(n, "FZ", -P, case="M")
    # horizontal 10 % of machine weight shared by the 4 top corners (cases HX, HY)
    Hn = H_FRAC * M_MACH * g / 4
    for n in ["LF2", "LB2", "RF2", "RB2"]:
        m.add_node_load(n, "FX", Hn, case="HX")
        m.add_node_load(n, "FY", Hn, case="HY")
    m.add_load_combo("D+1.5M", {"D": 1.0, "M": DYN})
    m.add_load_combo("D+1.5M+HX", {"D": 1.0, "M": DYN, "HX": 1.0})
    m.add_load_combo("D+1.5M+HY", {"D": 1.0, "M": DYN, "HY": 1.0})
    m.add_load_combo("HX only", {"HX": 1.0})
    m.add_load_combo("HY only", {"HY": 1.0})
    m.analyze_linear(check_statics=False)   # statics were checked once: reactions balance the loads
    return m


def results(m: FEModel3D, tag: str) -> dict:
    out = {"model": tag}
    # pad deflection (vertical) under D + 1.5M
    out["pad_defl_mm"] = min(m.nodes[n].DZ["D+1.5M"] for n in ["PmF", "PmB", "PpF", "PpB"])
    out["sway_X_mm (HX only)"] = max(m.nodes[n].DX["HX only"] for n in ["LF2", "LB2", "RF2", "RB2"])
    out["sway_Y_mm (HY only)"] = max(m.nodes[n].DY["HY only"] for n in ["LF2", "LB2", "RF2", "RB2"])
    worst = (0, "", "")
    for combo in ["D+1.5M", "D+1.5M+HX", "D+1.5M+HY"]:
        for name, mem in m.members.items():
            if mem.section.name != "SQ75":
                continue
            Mmax = max(abs(mem.max_moment("Mz", combo)), abs(mem.min_moment("Mz", combo))) + \
                   max(abs(mem.max_moment("My", combo)), abs(mem.min_moment("My", combo)))
            Nmax = max(abs(mem.max_axial(combo)), abs(mem.min_axial(combo)))
            s = Nmax / A_SQ + Mmax / Z_SQ
            if s > worst[0]:
                worst = (s, name, combo)
    out["max_stress_MPa"], out["at_member"], out["combo"] = worst
    out["stress_ratio (vs F/1.5)"] = worst[0] / fb_LT
    R = sum(m.nodes[n].RxnFZ["D+1.5M"] for n in ["LF0", "LB0", "RF0", "RB0"])
    out["total_reaction_kN"] = R / 1000
    out["max_leg_reaction_kN"] = max(m.nodes[n].RxnFZ["D+1.5M"] for n in ["LF0", "LB0", "RF0", "RB0"]) / 1000
    return out


# ---------------------------------------------------------------- hand checks
P_d = M_MACH * g * DYN / 4                 # design load per pad (N)
# Cross member C, simply supported between rail centrelines (conservative: ignores weld end fixity)
Lc = 2 * yl                                # 725
a_c = yl - PAD_Y                           # 112.5 from support to pad
M_c = P_d * a_c
d_c = P_d * a_c * (3 * Lc**2 - 4 * a_c**2) / (24 * E * I_SQ)
# Top long rail, simply supported between leg centrelines, cross-member reactions P_d at x = +/-300
Lr = 2 * xl                                # 1125
a_r = xl - C_X                             # 262.5
M_r = P_d * a_r
d_r_mid = P_d * a_r * (3 * Lr**2 - 4 * a_r**2) / (24 * E * I_SQ)
d_r_load = P_d * a_r**2 * (3 * Lr - 4 * a_r) / (6 * E * I_SQ) * 1  # under each load (two symmetric loads)
# Leg buckling (AIJ allowable compressive stress), conservative K = 2.0 on the full leg length
L_leg = Z_TUBE_TOP - FOOT_T
lam = 2.0 * L_leg / r_SQ
Lam = math.sqrt(math.pi**2 * E / (0.6 * F))
nu_ = 1.5 + 2 / 3 * (lam / Lam) ** 2
fc = F * (1 - 0.4 * (lam / Lam) ** 2) / nu_ if lam <= Lam else 0.277 * F / (lam / Lam) ** 2
N_leg = P_d + (df.kg_total.sum() + plates.kg_total.sum()) * g / 4
P_euler = math.pi**2 * E * I_SQ / (2.0 * L_leg) ** 2

if __name__ == "__main__":
    pd.set_option("display.width", 160)
    print("=== Members (body length between faces; tabs are added in Phase 2) ===")
    print(df.round(2).to_string(index=False))
    print("\n=== Plates ===")
    print(plates.round(2).to_string(index=False))
    tube_len = (df.qty * df.length_mm)[df.section.str.startswith("□")].sum()
    print(f"\n□75 total length {tube_len/1000:.2f} m, frame mass {df.kg_total.sum()+plates.kg_total.sum():.1f} kg "
          f"(tubes {df.kg_total.sum():.1f}, plates {plates.kg_total.sum():.1f})")
    print(f"Section □75x75x3.2: A={A_SQ} mm2, I={I_SQ:.0f} mm4, Z={Z_SQ:.0f} mm3, i={r_SQ:.1f} mm, J={J_SQ:.0f} mm4")
    print(f"Brace ○27.2x2.3: A={A_BR:.1f} mm2, I={I_BR:.0f} mm4, {MASS_BR:.2f} kg/m, panel diagonal {brace_diag:.0f} mm")

    print("\n=== Hand checks (design load per pad = %.0f N = 500 kg x 1.5 / 4) ===" % P_d)
    print(f"C  : M = {M_c/1e6:.3f} kNm, stress {M_c/Z_SQ:.1f} MPa (allow {fb_LT:.0f}), deflection {d_c:.3f} mm (L/1000 = {Lc/1000:.2f})")
    print(f"Rail: M = {M_r/1e6:.3f} kNm, stress {M_r/Z_SQ:.1f} MPa, midspan deflection {d_r_mid:.3f} mm (L/1000 = {Lr/1000:.2f})")
    print(f"Leg : N = {N_leg/1000:.2f} kN, slenderness {lam:.0f} (K=2.0), fc = {fc:.0f} MPa, "
          f"stress {N_leg/A_SQ:.1f} MPa, ratio {N_leg/A_SQ/fc:.3f}; Euler load {P_euler/1000:.0f} kN")

    rows = [results(build(False), "no brace"), results(build(True), "with back X-brace")]
    print("\n=== 3D frame model (PyNite, pinned feet, welded joints) ===")
    print(pd.DataFrame(rows).round(3).T.to_string(header=False))
    df.to_csv(HERE / "members_phase1.csv", index=False)

    # Joint list (same topology for Version A and B). L1 front-left, L2 front-right, L3 back-right, L4 back-left.
    J = []
    for k, (rail, leg) in enumerate([("RT1", "L1"), ("RT1", "L2"), ("RT2", "L3"), ("RT2", "L4"),
                                     ("S1", "L1"), ("S1", "L4"), ("S2", "L2"), ("S2", "L3")], start=1):
        J.append((f"J{k}", rail, leg, "top rail end -> leg face (leg top)"))
    for k, (rail, leg) in enumerate([("RL1", "L1"), ("RL1", "L2"), ("RL2", "L3"), ("RL2", "L4"),
                                     ("S3", "L1"), ("S3", "L4"), ("S4", "L2"), ("S4", "L3")], start=9):
        J.append((f"J{k}", rail, leg, "lower rail end -> leg face"))
    for k, (c, rail) in enumerate([("C1", "RT1"), ("C1", "RT2"), ("C2", "RT1"), ("C2", "RT2")], start=17):
        J.append((f"J{k}", c, rail, "cross member end -> top rail inner face"))
    for k, leg in enumerate(["L1", "L2", "L3", "L4"]):
        J.append((f"J{21+k}", f"FP{k+1}", leg, "foot plate -> leg bottom"))
        J.append((f"J{25+k}", f"CAP{k+1}", leg, "cap plate -> leg top"))
    for k, (pad, c) in enumerate([("PAD1", "C1"), ("PAD2", "C1"), ("PAD3", "C2"), ("PAD4", "C2")]):
        J.append((f"J{29+k}", pad, c, "pad -> cross member top"))
    for k, (a, b, d) in enumerate([("D1", "RL2", "brace end -> lower rail (optional)"),
                                   ("D1", "RT2", "brace end -> top rail (optional)"),
                                   ("D2a", "RL2", "brace end -> lower rail (optional)"),
                                   ("D2b", "RT2", "brace end -> top rail (optional)"),
                                   ("D2a", "D1", "saddle joint at crossing (optional)"),
                                   ("D2b", "D1", "saddle joint at crossing (optional)")]):
        J.append((f"J{33+k}", a, b, d))
    jdf = pd.DataFrame(J, columns=["joint", "part_a", "part_b", "description"]).sort_values(
        "joint", key=lambda s: s.str[1:].astype(int))
    jdf.to_csv(HERE / "joints_phase1.csv", index=False)
    print(f"\nWrote members_phase1.csv and joints_phase1.csv ({len(jdf)} joints, 32 without the optional brace)")
