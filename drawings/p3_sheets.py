"""Project 3 - self-fixturing machine base: drawing sheets (A3, JIS-style). Run: python p3_sheets.py
Writes dxf/P3-001.dxf ... dxf/P3-004.dxf and P3_machine_base_drawings.pdf (next to this script)"""
import sys
from pathlib import Path

import drawkit as dk

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "step"))
import tube_frame_step as tf                                  # noqa: E402

OUT = HERE / "dxf"
OUT.mkdir(parents=True, exist_ok=True)
PROJECT = ("SELF-FIXTURING MACHINE BASE 1200x800x900", "セルフジグ架台")
N_SHEETS = 4
SH = {}
X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)
B_ = dict((n, s) for n, s, _ in tf.build("B"))
A_ = dict((n, s) for n, s, _ in tf.build("A"))

def sheet(no, idx, en, jp, scale):
    s = dk.Sheet(f"P3-{no}", en, jp, scale, *PROJECT, idx, N_SHEETS)
    SH[no] = s
    return s

def frame_of(shape, m=1.0):
    b = shape.BoundingBox()
    return (b.xmin - m, b.xmax + m, b.ymin - m, b.ymax + m, b.zmin - m, b.zmax + m)

PARTS = [  # mark, name, size, members in the model
    ("L", "leg", "□75x75x3.2 L=876", ["L_LF", "L_LB", "L_RF", "L_RB"]),
    ("RT", "top long rail", "□75x75x3.2 L=1049.5 +2 tabs 4.0", ["RT_F", "RT_B"]),
    ("RL", "lower long rail", "□75x75x3.2 L=1050 +4 tabs 3.7", ["RL_F", "RL_B"]),
    ("ST", "top short rail", "□75x75x3.2 L=649.5 +2 tabs 4.0", ["ST_L", "ST_R"]),
    ("SL", "lower short rail", "□75x75x3.2 L=650 +4 tabs 3.7", ["SL_L", "SL_R"]),
    ("C", "cross member", "□75x75x3.2 L=649 +4 tabs 4.2", ["C_L", "C_R"]),
    ("FP", "foot plate", "PL-12x120x120, hole 18", ["FP_LF", "FP_LB", "FP_RF", "FP_RB"]),
    ("CAP", "leg cap", "PL-4.5x75x75", ["CAP_LF", "CAP_LB", "CAP_RF", "CAP_RB"]),
    ("PAD", "machined pad", "PL-16x100x100 -> 12", ["PAD_LF", "PAD_LB", "PAD_RF", "PAD_RB"]),
]
NOTES = ["1. Tube STKR400 □75x75x3.2 (JIS G 3466), corner",
         "   R 6.4 assumed. Plates SS400.",
         "2. All tube cuts, tabs, slots and notches by 3D",
         "   laser; etch the mark on every part.",
         "3. Assemble in the order of the Phase 3 sheet;",
         "   tack with the frame strapped square, then weld.",
         "4. Welds MAG (135); sizes = leg (JIS Z 3021 B).",
         "5. Pads: machine flat after welding (0.1, ASSUMPTION).",
         "6. Load: 500 kg machine on the 4 pads (ASSUMPTION)."]

def ga(no, idx, model, version, title_jp):
    s = sheet(no, idx, f"GENERAL ARRANGEMENT - VERSION {version}", title_jp, "1:10")
    sol = list(model.values())
    k = 10.0
    fr = dk.View(s, sol, (0, -1, 0), X_, k, (42, 76), frame=(-630, 630, -430, 430, -5, 905))
    fr.title("FRONT VIEW", "正面図", "1:10", gap=9)
    pl = dk.View(s, sol, Z_, X_, k, (42, 192), frame=(-630, 630, -430, 430, -5, 905))
    pl.title("PLAN", "平面図", "1:10", gap=7)
    rs = dk.View(s, sol, (1, 0, 0), Y_, k, (174, 76), frame=(-630, 630, -430, 430, -5, 905))
    rs.title("RIGHT SIDE VIEW", "右側面図", "1:10", gap=9)
    s.hdim(fr.w((-600, 0, 0)), fr.w((600, 0, 0)), fr.box[1] - 3, "1200", 2.0)
    for a, b in ((0, 150), (150, 225), (225, 888), (888, 900)):
        s.vdim(fr.w((-600, 0, a)), fr.w((-600, 0, b)), fr.box[0] - 3, f"{b - a:g}", 1.8)
    s.vdim(fr.w((-600, 0, 0)), fr.w((-600, 0, 900)), fr.box[0] - 10, "900", 2.0)
    s.hdim(rs.w((0, -400, 0)), rs.w((0, 400, 0)), rs.box[1] - 3, "800", 2.0)
    s.hdim(pl.w((-300, 430, 0)), pl.w((300, 430, 0)), pl.box[3] + 2, "600 (C centres)", 1.8)
    s.vdim(pl.w((600, -400, 0)), pl.w((600, 400, 0)), pl.box[2] + 3, "800", 2.0)
    s.vdim(pl.w((350, -250, 0)), pl.w((350, 250, 0)), pl.box[2] + 10, "500 (pads)", 1.8)
    # part balloons
    for mark, tip, c in (("L", fr.w((-562, 0, 500)), None), ("RT", fr.w((-150, 0, 850)), None), ("RL", fr.w((150, 0, 187)), None),
                         ("FP", fr.w((562, 0, 6)), None), ("CAP", fr.w((-562, 0, 890)), None), ("PAD", fr.w((300, 0, 894)), None)):
        s.balloon(tip, (tip[0] + 7, tip[1] + (6 if mark not in ("FP", "RL") else -7)), mark, 3.2)
    for mark, tip in (("ST", rs.w((0, -150, 850))), ("SL", rs.w((0, 150, 187)))):
        s.balloon(tip, (tip[0] + 7, tip[1] + (6 if mark == "ST" else -7)), mark, 3.2)
    tip = pl.w((300, 100, 900)); s.balloon(tip, (tip[0] + 7, tip[1] + 6), "C", 3.2)
    # joint numbers (typical)
    for j, P_, v in (("J1", (-525, -400, 850), fr), ("J9", (525, -400, 187), fr), ("J21", (-562, -400, 12), fr),
                     ("J25", (562, -400, 888), fr), ("J17", (300, -325, 900), pl), ("J29", (-300, 250, 900), pl)):
        t = v.w(P_); s.text((t[0] + 1, t[1] + 1), j, 1.8, "DIM")
    # part list
    rows = []
    for mark, name, size, members in PARTS:
        kg = sum(model[m].Volume() for m in members) * 7.85e-6
        sz = size if version == "B" else size.split(" +")[0].replace("1049.5", "1050").replace("649.5", "650").replace("L=649", "L=650")
        rows.append([mark, name, sz, str(len(members)), f"{kg:.1f}"])
    y = s.table(282, 284, [("Mark", 11, "l"), ("Part", 27, "l"), ("Size", 54, "l"), ("Qty", 8, "c"), ("kg", 11, "r")], rows, 1.8, 4.2)
    s.text((282, y - 4.5), f"Total {sum(m.Volume() for m in sol) * 7.85e-6:.1f} kg (without weld metal)", 2.0)
    return s, y - 10

def weld_legend(s, x, y):
    s.text((x, y), "WELDS / 溶接 (JIS Z 3021 System B)", 2.6)
    items = [("W1", dict(side="arrow", size="4"), "fillet 4, arrow side: rail / C walls on the face"),
             ("W2", dict(side="arrow", size="4", all_around=True), "fillet 4 all round: foot plates, pads"),
             ("W3", dict(side="arrow", size="3", all_around=True), "fillet 3 all round: leg caps"),
             ("W4", dict(side="arrow", size="", kind="flare", flush=True), "flare-bevel, flush: seams on a corner R")]
    yy = y - 9
    for name, kw, txt in items:
        s.text((x, yy - 1), name, 2.2)
        s.weld((x + 9, yy - 3.5), (x + 13, yy), ref=16, **kw)
        s.text((x + 38, yy - 1), txt, 1.7)
        yy -= 10
    s.text((x, yy), "J1-J8 rail top ends: W1 bottom + W4 sides (top = cap)", 1.7)
    s.text((x, yy - 3.4), "J9-J16 lower rail ends: W1 top/bottom + W4 sides", 1.7)
    s.text((x, yy - 6.8), "J17-J20 C ends: W1 side walls + W4 top/bottom", 1.7)
    s.text((x, yy - 10.2), "J21-J24 W2 | J25-J28 W3 | J29-J32 W2", 1.7)
    return yy - 14

def parts1():
    s = sheet("002", 2, "SINGLE PARTS: LEG L, CROSS MEMBER C", "単品図: 脚・横材", "as shown")
    leg = B_["L_RF"]
    fa = dk.View(s, [leg], (-1, 0, 0), (0, -1, 0), 5.0, (40, 70), frame=frame_of(leg))
    fa.title("L face A", "脚 A面", "1:5", gap=8)
    fb = dk.View(s, [leg], (0, 1, 0), (-1, 0, 0), 5.0, (82, 70), frame=frame_of(leg))
    fb.title("L face B", "脚 B面", "1:5", gap=8)
    s.vdim(fa.w((525, -400, 12)), fa.w((525, -400, 888)), fa.box[0] - 3, "876", 2.0)
    s.hdim(fa.w((525, -325, 12)), fa.w((525, -400, 12)), fa.box[1] - 3, "75", 1.8)
    # detail: top notch on face A (1:1)
    dn = dk.View(s, [dk.crop([leg], (520, 535, -405, -320, 860, 890))[0]], (-1, 0, 0), (0, -1, 0), 1.0, (110, 205),
                 frame=(520, 535, -405, -320, 860, 890))
    dn.title("DETAIL X: hook notch (face A)", "詳細 X", "1:1", gap=6)
    s.hdim(dn.w((525, -342.3, 888)), dn.w((525, -372.7, 888)), dn.box[3] + 3, "30.4", 1.8)
    s.hdim(dn.w((525, -325, 888)), dn.w((525, -342.3, 888)), dn.box[3] + 3, "17.3", 1.6)
    s.vdim(dn.w((525, -372.7, 884.8)), dn.w((525, -372.7, 888)), dn.box[2] + 3, "3.2", 1.6)
    s.text((dn.box[0], dn.box[1] - 16), "notch centre 5 off the leg centre, toward the inside", 1.6)
    # detail: lower slots on face A (1:1)
    ds = dk.View(s, [dk.crop([leg], (520, 535, -405, -320, 140, 232))[0]], (-1, 0, 0), (0, -1, 0), 1.0, (110, 84),
                 frame=(520, 535, -405, -320, 140, 232))
    ds.title("DETAIL Y: lower-rail slots (face A)", "詳細 Y", "1:1", gap=6)
    s.hdim(ds.w((525, -342.3, 225.25)), ds.w((525, -372.7, 225.25)), ds.box[3] + 3, "30.4", 1.8)
    s.vdim(ds.w((525, -372.7, 221.55)), ds.w((525, -372.7, 225.25)), ds.box[2] + 3, "3.7 datum", 1.6)
    s.vdim(ds.w((525, -372.7, 148.55)), ds.w((525, -372.7, 154.65)), ds.box[2] + 3, "6.1 float", 1.6)
    s.vdim(ds.w((525, -400, 148.55)), ds.w((525, -400, 225.25)), ds.box[0] - 3, "76.7", 1.6)
    s.text((ds.box[0], ds.box[1] - 16), "same slots and notch on face B (rotated part: one mark L)", 1.6)
    # cross member C
    c = B_["C_R"]
    cs = dk.View(s, [c], (1, 0, 0), Y_, 5.0, (215, 230), frame=frame_of(c))
    cs.title("C - SIDE", "横材 側面", "1:5", gap=8)
    s.hdim(cs.w((337.5, -324.5, 813)), cs.w((337.5, 324.5, 813)), cs.box[1] - 3, "649", 1.8)
    s.hdim(cs.w((337.5, -328.7, 888)), cs.w((337.5, 328.7, 888)), cs.box[3] + 3, "657.4 over tabs", 1.8)
    cd = dk.View(s, [dk.crop([c], (255, 345, 300, 332, 810, 890))[0]], (1, 0, 0), Y_, 1.0, (215, 120),
                 frame=(255, 345, 300, 332, 810, 890))
    cd.title("DETAIL Z: C end tab (side wall)", "詳細 Z", "1:1", gap=6)
    s.hdim(cd.w((337.5, 324.5, 888)), cd.w((337.5, 328.7, 888)), cd.box[3] + 3, "4.2", 1.6)
    s.vdim(cd.w((337.5, 328.7, 871.5)), cd.w((337.5, 328.7, 888)), cd.box[2] + 3, "16.5", 1.6)
    s.vdim(cd.w((337.5, 328.7, 841.5)), cd.w((337.5, 328.7, 871.5)), cd.box[2] + 3, "30", 1.6)
    cp = dk.View(s, [dk.crop([c], (255, 345, 300, 332, 810, 890))[0]], Z_, X_, 1.0, (290, 120),
                 frame=(255, 345, 300, 332, 810, 890))
    cp.title("C end, plan", "平面", "1:1", gap=6)
    s.hdim(cp.w((262.5, 332, 0)), cp.w((337.5, 332, 0)), cp.box[3] + 3, "75", 1.6)
    s.notes(["1. One mark L for all four legs (features",
             "   symmetric about the inner-corner diagonal).",
             "2. Datum slot 3.7 locates the rail; 6.1 slot",
             "   floats +-1.2 for the tube height tolerance.",
             "3. C tabs on both side walls, both ends;",
             "   drop into the open-top slots of RT."], x=300, y=104, h=1.8)

def parts2():
    s = sheet("003", 3, "SINGLE PARTS: RAILS AND PLATES", "単品図: 梁・プレート", "as shown")
    rt = B_["RT_B"]
    a = dk.View(s, [rt], (0, -1, 0), X_, 5.0, (42, 236), frame=frame_of(rt))
    a.title("RT - INNER FACE (C slots)", "上部長辺梁 内面", "1:5", gap=8)
    s.hdim(a.w((-524.75, 0, 813)), a.w((524.75, 0, 813)), a.box[1] - 3, "1049.5", 1.8)
    s.hdim(a.w((-528.75, 0, 888)), a.w((528.75, 0, 888)), a.box[3] + 3, "1057.5 over tabs", 1.8)
    p = dk.View(s, [rt], Z_, X_, 5.0, (42, 196), frame=frame_of(rt))
    p.title("RT - TOP", "上面", "1:5", gap=8)
    d1 = dk.View(s, [dk.crop([rt], (490, 532, 320, 405, 805, 890))[0]], Z_, X_, 1.0, (262, 196),
                 frame=(490, 532, 320, 405, 805, 890))
    d1.title("DETAIL: hook tab (top)", "フック", "1:1", gap=6)
    s.hdim(d1.w((524.75, 405, 0)), d1.w((528.75, 405, 0)), d1.box[3] + 3, "4.0", 1.6)
    s.vdim(d1.w((532, 342.5, 0)), d1.w((532, 372.5, 0)), d1.box[2] + 3, "30", 1.6)
    d2 = dk.View(s, [dk.crop([rt], (255, 345, 320, 332, 835, 890))[0]], (0, -1, 0), X_, 1.0, (312, 196),
                 frame=(255, 345, 320, 332, 835, 890))
    d2.title("DETAIL: C slots", "スロット", "1:1", gap=6)
    s.hdim(d2.w((262.25, 0, 890)), d2.w((265.95, 0, 890)), d2.box[3] + 3, "3.7", 1.6)
    s.hdim(d2.w((332.85, 0, 890)), d2.w((338.95, 0, 890)), d2.box[3] + 3, "6.1", 1.6)
    s.vdim(d2.w((345, 0, 841.5)), d2.w((345, 0, 888)), d2.box[2] - 6, "46.5", 1.6)
    rl = B_["RL_B"]
    b = dk.View(s, [rl], (0, -1, 0), X_, 5.0, (42, 140), frame=frame_of(rl))
    b.title("RL - SIDE (4 tabs 3.7)", "下部長辺梁", "1:5", gap=8)
    s.hdim(b.w((-525, 0, 150)), b.w((525, 0, 150)), b.box[1] - 3, "1050", 1.8)
    st = B_["ST_R"]
    c = dk.View(s, [st], (1, 0, 0), Y_, 5.0, (42, 82), frame=frame_of(st))
    c.title("ST - SIDE", "上部短辺梁", "1:5", gap=8)
    s.hdim(c.w((0, -324.75, 813)), c.w((0, 324.75, 813)), c.box[1] - 3, "649.5", 1.8)
    sl = B_["SL_R"]
    d = dk.View(s, [sl], (1, 0, 0), Y_, 5.0, (200, 82), frame=frame_of(sl))
    d.title("SL - SIDE", "下部短辺梁", "1:5", gap=8)
    s.hdim(d.w((0, -325, 150)), d.w((0, 325, 150)), d.box[1] - 3, "650", 1.8)
    # plates
    for i, (nm, w, h, t, hole) in enumerate((("FP", 120, 120, 12, 18), ("CAP", 75, 75, 4.5, 0), ("PAD", 100, 100, 16, 0))):
        x0, y0 = [264, 312, 352][i], 128
        k = 5.0
        s.rect(x0, y0, x0 + w / k, y0 + h / k, "OUT")
        if hole:
            s.circle((x0 + w / 2 / k, y0 + h / 2 / k), hole / 2 / k, "OUT")
        s.hdim((x0, y0), (x0 + w / k, y0), y0 - 3, f"{w:g}", 1.6)
        s.vdim((x0, y0), (x0, y0 + h / k), x0 - 3, f"{h:g}", 1.6)
        extra = {"FP": "x4, hole 18 (levelling M16)", "CAP": "x4", "PAD": "x4, machine to 12"}[nm]
        s.text((x0, y0 - 9), f"{nm}  PL-{t:g}", 2.1)
        s.text((x0, y0 - 12.5), extra, 1.6)

def ga_b():
    s, y = ga("001", 1, B_, "B", "一般図 (セルフジグ版)")
    yy = weld_legend(s, 282, y - 4)
    s.notes(NOTES, x=282, y=yy - 2, h=1.7)

def ga_a():
    s, y = ga("004", 4, A_, "A", "一般図 (従来版)")
    s.notes(["Version A = the same frame made the ordinary way:",
             "square saw cuts, butt joints, hand layout and a",
             "weld jig. Lengths: L 876, RT/RL 1050, ST/SL/C 650.",
             "Same weld seams as version B (W1 / W4 at the",
             "rail ends, W2 feet and pads, W3 caps); the jig",
             "holds the squareness instead of the tabs.",
             "Used as the baseline in the Phase 6 time model."], x=282, y=y - 4, h=1.8, title="VERSION A / 従来版")

if __name__ == "__main__":
    ga_b(); parts1(); parts2(); ga_a()
    for k_ in sorted(SH):
        dk.to_dxf(SH[k_], str(OUT / f"P3-{k_}.dxf"))
    dk.to_pdf([SH[k_] for k_ in sorted(SH)], str(HERE / "P3_machine_base_drawings.pdf"))
    print("sheets:", sorted(SH))
