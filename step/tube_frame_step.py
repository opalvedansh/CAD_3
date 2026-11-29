"""
Project 3 - STEP export of the machine base in both versions.

Run   python tube_frame_step.py        (pip install cadquery)
Writes
  P3_frame_versionB_self_fixturing.step   laser tab-and-slot / hook / drop-in joints (Phase 2 dimensions)
  P3_frame_versionA_conventional.step     same frame, plain square cuts and butt joints
  P3_interference.txt                     solid-to-solid overlap check of both versions

Units mm, origin = floor, centre of the frame, z up. Tube □75x75x3.2 with outer corner radius 2t = 6.4
(ASSUMPTION, as in the Fusion parameters). Optional back X-brace (round pipe) not included.
Dimensions come from phase1_frame_check.py and phase2_joint_spec.py.
"""
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).parent
B, T = 75.0, 3.2
R_OUT, R_IN = 2 * T, T
LX, LY = 1200.0, 800.0
FOOT_T, PAD_T, CAP_T = 12.0, 12.0, 4.5
Z_TOP = 900.0 - PAD_T            # 888 top of the tubes
Z_LB = 150.0                     # underside of the lower rails
XL, YL = LX / 2 - B / 2, LY / 2 - B / 2          # 562.5, 362.5 leg centrelines
CX, PAD_Y = 300.0, 250.0
# Phase 2 joint values
TAB_W, TAB_OFF = 30.0, 5.0
SLOT_W = 30.4
SLOT_T, SLOT_T_FLOAT = 3.7, 6.1
GAP_TOP, GAP_C = 0.25, 0.5
TAB_HOOK, TAB_CLOSED, TAB_C = 4.0, 3.7, 4.2
C_TAB_TOP, C_TAB_H = 16.5, 30.0

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))

def tube(axis, c1, c2, s0, s1):
    """Square tube along axis 'x' | 'y' | 'z' from s0 to s1; c1, c2 = centre in the other two axes (x,y order)."""
    L = s1 - s0
    t = (cq.Workplane("XY").rect(B, B).extrude(L).edges("|Z").fillet(R_OUT)
         .cut(cq.Workplane("XY").rect(B - 2 * T, B - 2 * T).extrude(L).edges("|Z").fillet(R_IN)))
    if axis == "z":
        return t.translate((c1, c2, s0))
    if axis == "x":                       # +Z -> +X ; c1 = y, c2 = z
        return t.rotate((0, 0, 0), (0, 1, 0), 90).translate((s0, c1, c2))
    return t.rotate((0, 0, 0), (1, 0, 0), -90).translate((c1, s0, c2))   # +Z -> +Y ; c1 = x, c2 = z

def plate(x0, y0, z0, w, d, t, hole=None):
    p = box(x0, x0 + w, y0, y0 + d, z0, z0 + t)
    if hole:
        p = p.cut(cq.Workplane("XY").center(x0 + w / 2, y0 + d / 2).circle(hole / 2).extrude(t).translate((0, 0, z0)))
    return p

def build(version):
    parts = []
    z_rt0, z_rl0 = Z_TOP - B, Z_LB                        # 813, 150
    legs = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            legs[(sx, sy)] = tube("z", sx * XL, sy * YL, FOOT_T, Z_TOP)
    # ---------------- version B features in the legs (notches and slots) and on the rails (tabs)
    if version == "B":
        for (sx, sy), leg in list(legs.items()):
            xin, yin = sx * (LX / 2 - B), sy * (LY / 2 - B)  # inner wall faces: x = +-525, y = +-325
            # long rails arrive in the leg's inner x wall; tabs offset 5 toward the inside (-sy)
            yc = sy * YL - sy * TAB_OFF
            xw0, xw1 = sorted((xin, xin + sx * T))
            cut = box(xw0 - 0.1, xw1 + 0.1, yc - SLOT_W / 2, yc + SLOT_W / 2, Z_TOP - T, Z_TOP + 1)     # hook notch RT
            cut = cut.union(box(xw0 - 0.1, xw1 + 0.1, yc - SLOT_W / 2, yc + SLOT_W / 2,
                                z_rl0 + B - T - (SLOT_T - T) / 2, z_rl0 + B - (T - SLOT_T) / 2))       # RL top slot (datum)
            zc = z_rl0 + T / 2
            cut = cut.union(box(xw0 - 0.1, xw1 + 0.1, yc - SLOT_W / 2, yc + SLOT_W / 2,
                                zc - SLOT_T_FLOAT / 2, zc + SLOT_T_FLOAT / 2))                       # RL bottom slot (floating)
            # short rails arrive in the leg's inner y wall; tabs offset 5 toward the inside (-sx)
            xc = sx * XL - sx * TAB_OFF
            yw0, yw1 = sorted((yin, yin + sy * T))
            cut = cut.union(box(xc - SLOT_W / 2, xc + SLOT_W / 2, yw0 - 0.1, yw1 + 0.1, Z_TOP - T, Z_TOP + 1))
            cut = cut.union(box(xc - SLOT_W / 2, xc + SLOT_W / 2, yw0 - 0.1, yw1 + 0.1,
                                z_rl0 + B - T - (SLOT_T - T) / 2, z_rl0 + B - (T - SLOT_T) / 2))
            cut = cut.union(box(xc - SLOT_W / 2, xc + SLOT_W / 2, yw0 - 0.1, yw1 + 0.1,
                                zc - SLOT_T_FLOAT / 2, zc + SLOT_T_FLOAT / 2))
            legs[(sx, sy)] = leg.cut(cut)
    for (sx, sy), leg in legs.items():
        parts.append((f"L_{'R' if sx > 0 else 'L'}{'B' if sy > 0 else 'F'}", leg, "steelblue"))

    for sy in (-1, 1):                                   # long rails RT (top) and RL (lower), along x
        name = "B" if sy > 0 else "F"
        if version == "B":
            rt = tube("x", sy * YL, Z_TOP - B / 2, -(LX / 2 - B) + GAP_TOP, (LX / 2 - B) - GAP_TOP)
            yc = sy * YL - sy * TAB_OFF
            for sx in (-1, 1):
                x0 = sx * ((LX / 2 - B) - GAP_TOP)
                x1 = x0 + sx * TAB_HOOK
                rt = rt.union(box(min(x0, x1), max(x0, x1), yc - TAB_W / 2, yc + TAB_W / 2, Z_TOP - T, Z_TOP))
            # open-top slots for the C tabs, through the inner wall and the top-inner corner
            yi = sy * (LY / 2 - B)                        # inner face of RT
            y_a, y_b = sorted((yi - sy * 0.4, yi + sy * (T + 1.1)))       # from the 0.5 end gap, through the wall
            for cxs in (-1, 1):
                cx = cxs * CX
                for wall, w in ((-1, SLOT_T), (1, SLOT_T_FLOAT)):   # datum slot on the wall toward x = 0 side
                    wx = cx + wall * cxs * (B / 2 - T / 2)
                    rt = rt.cut(box(wx - w / 2, wx + w / 2, y_a, y_b, Z_TOP - C_TAB_TOP - C_TAB_H, Z_TOP + 1))
            rl = tube("x", sy * YL, Z_LB + B / 2, -(LX / 2 - B), LX / 2 - B)
            for sx in (-1, 1):
                x0 = sx * (LX / 2 - B); x1 = x0 + sx * TAB_CLOSED
                for z0 in (Z_LB, Z_LB + B - T):
                    rl = rl.union(box(min(x0, x1), max(x0, x1), yc - TAB_W / 2, yc + TAB_W / 2, z0, z0 + T))
        else:
            rt = tube("x", sy * YL, Z_TOP - B / 2, -(LX / 2 - B), LX / 2 - B)
            rl = tube("x", sy * YL, Z_LB + B / 2, -(LX / 2 - B), LX / 2 - B)
        parts += [(f"RT_{name}", rt, "royalblue"), (f"RL_{name}", rl, "royalblue")]

    for sx in (-1, 1):                                   # short rails ST (top) and SL (lower), along y
        name = "R" if sx > 0 else "L"
        if version == "B":
            st = tube("y", sx * XL, Z_TOP - B / 2, -(LY / 2 - B) + GAP_TOP, (LY / 2 - B) - GAP_TOP)
            sl = tube("y", sx * XL, Z_LB + B / 2, -(LY / 2 - B), LY / 2 - B)
            xc = sx * XL - sx * TAB_OFF
            for sy in (-1, 1):
                y0 = sy * ((LY / 2 - B) - GAP_TOP); y1 = y0 + sy * TAB_HOOK
                st = st.union(box(xc - TAB_W / 2, xc + TAB_W / 2, min(y0, y1), max(y0, y1), Z_TOP - T, Z_TOP))
                y0 = sy * (LY / 2 - B); y1 = y0 + sy * TAB_CLOSED
                for z0 in (Z_LB, Z_LB + B - T):
                    sl = sl.union(box(xc - TAB_W / 2, xc + TAB_W / 2, min(y0, y1), max(y0, y1), z0, z0 + T))
        else:
            st = tube("y", sx * XL, Z_TOP - B / 2, -(LY / 2 - B), LY / 2 - B)
            sl = tube("y", sx * XL, Z_LB + B / 2, -(LY / 2 - B), LY / 2 - B)
        parts += [(f"ST_{name}", st, "lightskyblue"), (f"SL_{name}", sl, "lightskyblue")]

    for cxs in (-1, 1):                                  # top cross members C at x = +-300
        cx = cxs * CX
        if version == "B":
            c = tube("y", cx, Z_TOP - B / 2, -(LY / 2 - B) + GAP_C, (LY / 2 - B) - GAP_C)
            for sy in (-1, 1):
                y0 = sy * ((LY / 2 - B) - GAP_C); y1 = y0 + sy * TAB_C
                for wall in (-1, 1):
                    wx = cx + wall * (B / 2 - T / 2)
                    c = c.union(box(wx - T / 2, wx + T / 2, min(y0, y1), max(y0, y1),
                                    Z_TOP - C_TAB_TOP - C_TAB_H, Z_TOP - C_TAB_TOP))
        else:
            c = tube("y", cx, Z_TOP - B / 2, -(LY / 2 - B), LY / 2 - B)
        parts.append((f"C_{'R' if cxs > 0 else 'L'}", c, "blue"))

    for sx in (-1, 1):                                   # foot plates, caps
        for sy in (-1, 1):
            tag = f"{'R' if sx > 0 else 'L'}{'B' if sy > 0 else 'F'}"
            parts.append((f"FP_{tag}", plate(sx * XL - 60, sy * YL - 60, 0, 120, 120, FOOT_T, hole=18), "orange"))
            parts.append((f"CAP_{tag}", plate(sx * XL - B / 2, sy * YL - B / 2, Z_TOP, B, B, CAP_T), "orange"))
    for cxs in (-1, 1):                                  # machined pads on the cross members
        for sy in (-1, 1):
            parts.append((f"PAD_{'R' if cxs > 0 else 'L'}{'B' if sy > 0 else 'F'}",
                          plate(cxs * CX - 50, sy * PAD_Y - 50, Z_TOP, 100, 100, PAD_T), "gold"))
    return [(n, w.val(), col) for n, w, col in parts]

def interference(parts, limit=0.5):
    hits = []
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            a, b = parts[i][1], parts[j][1]
            A, Bb = a.BoundingBox(), b.BoundingBox()
            if A.xmax < Bb.xmin or Bb.xmax < A.xmin or A.ymax < Bb.ymin or Bb.ymax < A.ymin or A.zmax < Bb.zmin or Bb.zmax < A.zmin:
                continue
            v = a.intersect(b).Volume()
            if v > limit:
                hits.append((parts[i][0], parts[j][0], round(v, 2)))
    return hits

if __name__ == "__main__":
    report = []
    for version, fname in (("B", "P3_frame_versionB_self_fixturing.step"), ("A", "P3_frame_versionA_conventional.step")):
        parts = build(version)
        hits = interference(parts)
        kg = sum(s.Volume() for _, s, _ in parts) * 7.85e-6
        report.append(f"Version {version}: {len(parts)} parts, {kg:.1f} kg, overlaps > 0.5 mm3: {len(hits)}")
        report += [f"  {a} x {b}: {v} mm3" for a, b, v in hits]
        assy = cq.Assembly(name=f"P3_machine_base_version{version}")
        for n, s, col in parts:
            assy.add(cq.Workplane().add(s), name=n, color=cq.Color(col))
        assy.save(str(HERE / fname))
    (HERE / "P3_interference.txt").write_text("\n".join(report) + "\n")
    print("\n".join(report))
