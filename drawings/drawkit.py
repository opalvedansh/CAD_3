"""
drawkit - small 2D drafting kit: one sheet description -> DXF (ezdxf) and PDF (matplotlib), JIS-style A3.

Paper units are mm. Views come from the 3D models by hidden-line removal (OpenCascade HLR via OCP).
Dimensions are drawn as plain geometry (lines, arrows, text) so the DXF and the PDF look the same.
"""
import math
import os

import ezdxf
from OCP.BRep import BRep_Builder
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.GeomAbs import GeomAbs_Line
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Compound

# A font with Japanese glyphs for the PDF (TrueType preferred). Set DRAWKIT_FONT to use another one.
_FONTS = [os.environ.get("DRAWKIT_FONT"), "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
          "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf", "C:/Windows/Fonts/msgothic.ttc",
          "C:/Windows/Fonts/YuGothR.ttc", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"]
FONT = next((f for f in _FONTS if f and os.path.exists(f)), None)
LAYERS = {  # name: (lineweight mm, linetype, ACI colour)
    "OUT": (0.50, "CONTINUOUS", 7), "THIN": (0.25, "CONTINUOUS", 7), "HID": (0.25, "DASHED", 8),
    "CEN": (0.18, "CENTER", 1), "DIM": (0.18, "CONTINUOUS", 3), "TXT": (0.25, "CONTINUOUS", 7),
    "WELD": (0.25, "CONTINUOUS", 6), "BORDER": (0.70, "CONTINUOUS", 7), "TITLE": (0.35, "CONTINUOUS", 7),
    "SECT": (0.70, "CONTINUOUS", 5),
}

# ============================================================== 3D -> 2D
def _compound(solids):
    comp = TopoDS_Compound(); bb = BRep_Builder(); bb.MakeCompound(comp)
    for s in solids:
        bb.Add(comp, s.wrapped if hasattr(s, "wrapped") else s)
    return comp

def crop(solids, box):
    """Cut every solid to an axis box (x0, x1, y0, y1, z0, z1); returns OCP shapes."""
    x0, x1, y0, y1, z0, z1 = box
    bx = BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()
    out = []
    for s in solids:
        bb = s.BoundingBox()
        if bb.xmax < x0 or bb.xmin > x1 or bb.ymax < y0 or bb.ymin > y1 or bb.zmax < z0 or bb.zmin > z1:
            continue
        inside = (bb.xmin >= x0 and bb.xmax <= x1 and bb.ymin >= y0 and bb.ymax <= y1 and bb.zmin >= z0 and bb.zmax <= z1)
        out.append(s.wrapped if inside else BRepAlgoAPI_Common(s.wrapped, bx).Shape())
    return out

def _edges_to_polys(comp, defl):
    polys = []
    if comp is None or comp.IsNull():
        return polys
    ex = TopExp_Explorer(comp, TopAbs_EDGE)
    while ex.More():
        cu = BRepAdaptor_Curve(TopoDS.Edge_s(ex.Current()))
        if cu.GetType() == GeomAbs_Line:
            a, b = cu.Value(cu.FirstParameter()), cu.Value(cu.LastParameter())
            polys.append([(a.X(), a.Y()), (b.X(), b.Y())])
        else:
            d = GCPnts_QuasiUniformDeflection(cu, defl)
            if d.IsDone() and d.NbPoints() > 1:
                polys.append([(d.Value(i).X(), d.Value(i).Y()) for i in range(1, d.NbPoints() + 1)])
        ex.Next()
    return polys

def project(shapes, eye, xdir, hidden=False, defl=0.2):
    """HLR of OCP shapes. eye = direction from the object toward the viewer, xdir = paper right.
    Returns (visible polylines, hidden polylines) in view coordinates u = P.xdir, v = P.(eye x xdir)."""
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*eye), gp_Dir(*xdir))
    algo = HLRBRep_Algo()
    algo.Add(_compound(shapes))
    algo.Projector(HLRAlgo_Projector(ax))
    algo.Update(); algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    vis = _edges_to_polys(h.VCompound(), defl) + _edges_to_polys(h.OutLineVCompound(), defl)
    hid = (_edges_to_polys(h.HCompound(), defl) + _edges_to_polys(h.OutLineHCompound(), defl)) if hidden else []
    return vis, hid

def vdir(eye, xdir):
    e, x = eye, xdir
    return (e[1] * x[2] - e[2] * x[1], e[2] * x[0] - e[0] * x[2], e[0] * x[1] - e[1] * x[0])

class View:
    """A projected view placed on a sheet: paper = origin + (uv - ref) / scale."""
    def __init__(self, sheet, shapes, eye, xdir, scale, origin, ref=None, hidden=False, defl=0.2, layer="OUT", frame=None):
        """frame = world box (x0, x1, y0, y1, z0, z1): fixes the view size and position (lower-left = origin)."""
        self.sheet, self.eye, self.x, self.scale = sheet, eye, xdir, scale
        self.y = vdir(eye, xdir)
        vis, hid = project(shapes, eye, xdir, hidden, defl)
        if frame is not None:
            x0, x1, y0, y1, z0, z1 = frame
            cs = [(a, b, c) for a in (x0, x1) for b in (y0, y1) for c in (z0, z1)]
            us = [sum(p[i] * self.x[i] for i in range(3)) for p in cs]
            vs = [sum(p[i] * self.y[i] for i in range(3)) for p in cs]
            self.umin, self.umax, self.vmin, self.vmax = min(us), max(us), min(vs), max(vs)
        else:
            allp = [p for pl in vis for p in pl] or [(0, 0)]
            self.umin, self.umax = min(p[0] for p in allp), max(p[0] for p in allp)
            self.vmin, self.vmax = min(p[1] for p in allp), max(p[1] for p in allp)
        self.ref = ref if ref is not None else (self.umin, self.vmin)
        self.origin = origin
        for pl in hid:
            sheet.poly([self.uv(*p) for p in pl], "HID")
        for pl in vis:
            sheet.poly([self.uv(*p) for p in pl], layer)

    def uv(self, u, v):
        return (self.origin[0] + (u - self.ref[0]) / self.scale, self.origin[1] + (v - self.ref[1]) / self.scale)

    def w(self, P):
        """World point (x, y, z) -> paper."""
        u = P[0] * self.x[0] + P[1] * self.x[1] + P[2] * self.x[2]
        v = P[0] * self.y[0] + P[1] * self.y[1] + P[2] * self.y[2]
        return self.uv(u, v)

    @property
    def box(self):
        a, b = self.uv(self.umin, self.vmin), self.uv(self.umax, self.vmax)
        return a[0], a[1], b[0], b[1]

    def title(self, en, jp="", scale_txt=None, gap=7):
        x0, y0, x1, y1 = self.box
        cx = (x0 + x1) / 2
        self.sheet.text((cx, y0 - gap), en, 3.0, ha="center", va="top")
        sub = (jp + "   " if jp else "") + (scale_txt or "")
        if sub:
            self.sheet.text((cx, y0 - gap - 4.5), sub, 2.2, ha="center", va="top")
        self.sheet.line((cx - 0.35 * len(en) * 2.0, y0 - gap - 3.6), (cx + 0.35 * len(en) * 2.0, y0 - gap - 3.6), "THIN")

# ============================================================== sheet
class Sheet:
    W, H = 420.0, 297.0

    def __init__(self, number, title_en, title_jp, scale, project_en, project_jp, sheet_no, sheets,
                 drawn="V. Sahay", date="2026-11-29", rev="0", notes=None):
        self.ents = []
        self.meta = dict(number=number, title_en=title_en, title_jp=title_jp, scale=scale, project_en=project_en,
                         project_jp=project_jp, sheet_no=sheet_no, sheets=sheets, drawn=drawn, date=date, rev=rev)
        self._frame()
        if notes:
            self.notes(notes)

    # ---- primitives
    def line(self, a, b, layer="OUT"):
        self.ents.append(("line", a, b, layer))

    def poly(self, pts, layer="OUT", closed=False, fill=False):
        if len(pts) >= 2:
            self.ents.append(("poly", list(pts), layer, closed, fill))

    def rect(self, x0, y0, x1, y1, layer="THIN", fill=False):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer, True, fill)

    def circle(self, c, r, layer="OUT"):
        self.ents.append(("circle", c, r, layer))

    def text(self, p, s, h=2.5, layer="TXT", ha="left", va="bottom", rot=0.0):
        self.ents.append(("text", p, str(s), h, layer, ha, va, rot))

    def arrow(self, tip, d, size=2.2, layer="DIM"):
        n = math.hypot(*d); d = (d[0] / n, d[1] / n); w = size * 0.18
        b = (tip[0] - d[0] * size, tip[1] - d[1] * size)
        self.poly([tip, (b[0] - d[1] * w, b[1] + d[0] * w), (b[0] + d[1] * w, b[1] - d[0] * w)], layer, True, True)

    # ---- annotation
    def dim(self, p1, p2, off, txt=None, h=2.5, layer="DIM", ext=1.5, gap=1.0):
        """Aligned dimension between paper points p1, p2; off = signed offset (mm, left of p1->p2 is +)."""
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        L = math.hypot(dx, dy)
        if L < 1e-6:
            return
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux
        a = (p1[0] + nx * off, p1[1] + ny * off); b = (p2[0] + nx * off, p2[1] + ny * off)
        s = 1 if off >= 0 else -1
        self.line((p1[0] + nx * gap * s, p1[1] + ny * gap * s), (a[0] + nx * ext * s, a[1] + ny * ext * s), layer)
        self.line((p2[0] + nx * gap * s, p2[1] + ny * gap * s), (b[0] + nx * ext * s, b[1] + ny * ext * s), layer)
        self.line(a, b, layer)
        if L > 7:
            self.arrow(a, (-ux, -uy), layer=layer); self.arrow(b, (ux, uy), layer=layer)
        else:                                       # small: arrows outside
            self.arrow(a, (ux, uy), layer=layer); self.arrow(b, (-ux, -uy), layer=layer)
        ang = math.degrees(math.atan2(uy, ux))
        if ang > 90.01 or ang < -89.99:
            ang += 180
        m = ((a[0] + b[0]) / 2 + nx * 0.8 * s, (a[1] + b[1]) / 2 + ny * 0.8 * s)
        self.text(m, txt if txt is not None else "", h, "DIM", "center", "bottom" if s > 0 or True else "top", ang)

    def hdim(self, p1, p2, y, txt, h=2.5):
        """Horizontal dimension at paper height y."""
        a, b = (min(p1[0], p2[0]), 0), (max(p1[0], p2[0]), 0)
        pa = p1 if p1[0] <= p2[0] else p2; pb = p2 if p1[0] <= p2[0] else p1
        self.dim((pa[0], y), (pb[0], y), 0, txt, h)
        for p in (pa, pb):
            self.line((p[0], p[1] + (0.8 if y > p[1] else -0.8)), (p[0], y + (1.5 if y > p[1] else -1.5)), "DIM")

    def vdim(self, p1, p2, x, txt, h=2.5):
        """Vertical dimension at paper x (text reads from the right)."""
        pa = p1 if p1[1] <= p2[1] else p2; pb = p2 if p1[1] <= p2[1] else p1
        self.dim((x, pa[1]), (x, pb[1]), 0, txt, h)
        for p in (pa, pb):
            self.line((p[0] + (0.8 if x > p[0] else -0.8), p[1]), (x + (1.5 if x > p[0] else -1.5), p[1]), "DIM")

    def leader(self, tip, knee, txt, h=2.5, right=True, layer="DIM"):
        self.line(tip, knee, layer)
        self.arrow(tip, (tip[0] - knee[0], tip[1] - knee[1]), 2.0, layer)
        L = max(6.0, 0.62 * h * len(txt) * 0.9)
        end = (knee[0] + (L if right else -L), knee[1])
        self.line(knee, end, layer)
        self.text((knee[0] + (0.5 if right else -0.5), knee[1] + 0.6), txt, h, "TXT", "left" if right else "right", "bottom")

    def balloon(self, tip, c, txt, r=3.5):
        self.line(tip, c, "DIM"); self.circle(c, r, "THIN")
        self.text((c[0], c[1] - 1.1), txt, 2.4, "TXT", "center", "bottom")

    def level(self, p, txt, left=True):
        """Level mark: small triangle + text, e.g. +3925."""
        x, y = p
        self.poly([(x, y), (x - 1.6, y + 2.2), (x + 1.6, y + 2.2)], "DIM", True, False)
        self.text((x + (-2.5 if left else 2.5), y + 0.6), txt, 2.2, "TXT", "right" if left else "left", "bottom")

    def weld(self, tip, knee, side="arrow", size="6", length=None, all_around=False, field=False, tail="135",
             kind="fillet", ref=18.0, right=True, flush=False):
        """JIS Z 3021 / ISO 2553 System B: one solid reference line; symbol below = arrow side, above = other side."""
        self.line(tip, knee, "WELD")
        self.arrow(tip, (tip[0] - knee[0], tip[1] - knee[1]), 2.2, "WELD")
        s = 1 if right else -1
        end = (knee[0] + s * ref, knee[1])
        self.line(knee, end, "WELD")
        x0 = knee[0] + s * ref * 0.45
        def tri(below):
            k = -1 if below else 1
            if kind == "fillet":
                self.poly([(x0 - 1.6, knee[1]), (x0 - 1.6, knee[1] + k * 3.2), (x0 + 1.6, knee[1])], "WELD", True)
            else:                                   # flare-bevel: straight leg + arc
                self.line((x0 - 1.6, knee[1]), (x0 - 1.6, knee[1] + k * 3.2), "WELD")
                pts = [(x0 - 1.6 + 3.2 * (1 - math.cos(t)), knee[1] + k * 3.2 * math.sin(t)) for t in
                       [i * math.pi / 2 / 8 for i in range(9)]]
                self.poly(pts, "WELD")
            if flush:
                self.line((x0 - 2.0, knee[1] + k * 4.0), (x0 + 2.0, knee[1] + k * 4.0), "WELD")
            self.text((x0 - 2.4, knee[1] + k * 0.6), size, 2.2, "TXT", "right", "top" if below else "bottom")
            if length:
                self.text((x0 + 2.4, knee[1] + k * 0.6), length, 2.2, "TXT", "left", "top" if below else "bottom")
        if side in ("arrow", "both"):
            tri(True)
        if side in ("other", "both"):
            tri(False)
        if all_around:
            self.circle(knee, 1.4, "WELD")
        if field:
            self.line(knee, (knee[0], knee[1] + 4.5), "WELD")
            self.poly([(knee[0], knee[1] + 4.5), (knee[0] + s * 3.0, knee[1] + 3.6), (knee[0], knee[1] + 2.7)], "WELD", True, True)
        if tail:
            self.line(end, (end[0] + s * 2.2, end[1] + 2.2), "WELD")
            self.line(end, (end[0] + s * 2.2, end[1] - 2.2), "WELD")
            self.text((end[0] + s * 2.8, end[1] - 1.0), tail, 2.0, "TXT", "left" if right else "right", "bottom")

    def table(self, x, y_top, cols, rows, h=2.2, row_h=4.6, head_fill=True):
        """cols = [(header, width, align)], rows = list of lists. Returns bottom y."""
        W = sum(c[1] for c in cols)
        y = y_top
        self.rect(x, y - row_h, x + W, y, "THIN")
        cx = x
        for name, w, al in cols:
            self.text((cx + w / 2, y - row_h + 1.2), name, h, "TXT", "center", "bottom")
            cx += w
        y -= row_h
        for r in rows:
            cx = x
            self.rect(x, y - row_h, x + W, y, "THIN")
            for (name, w, al), v in zip(cols, r):
                tx = cx + (1.0 if al == "l" else (w - 1.0 if al == "r" else w / 2))
                self.text((tx, y - row_h + 1.2), v, h, "TXT", {"l": "left", "r": "right", "c": "center"}[al], "bottom")
                cx += w
            y -= row_h
        cx = x
        for name, w, al in cols[:-1]:
            cx += w
            self.line((cx, y_top), (cx, y), "THIN")
        return y

    def notes(self, lines, x=None, y=None, h=2.2, title="NOTES / 注記"):
        x = x if x is not None else 262.0
        y = y if y is not None else 118.0
        self.text((x, y), title, 2.8)
        yy = y - 4.5
        for ln in lines:
            self.text((x, yy), ln, h)
            yy -= h * 1.75
        return yy

    # ---- frame and title block (JIS-like, bilingual)
    def _frame(self):
        m = self.meta
        self.rect(0, 0, self.W, self.H, "THIN")
        self.rect(20, 10, self.W - 10, self.H - 10, "BORDER")
        for i in range(1, 8):                            # zone marks
            x = 20 + i * (self.W - 30) / 8
            self.line((x, self.H - 10), (x, self.H - 6), "THIN"); self.line((x, 10), (x, 6), "THIN")
        x0, y0, x1, y1 = self.W - 190, 10, self.W - 10, 58
        self.rect(x0, y0, x1, y1, "TITLE")
        rows = [y0 + 8, y0 + 16, y0 + 26, y0 + 38]
        for y in rows:
            self.line((x0, y), (x1, y), "TITLE")
        T = lambda x, y, s, h=2.0, ha="left": self.text((x, y), s, h, "TXT", ha, "bottom")
        # bottom row: names
        for i, (lab, val) in enumerate((("作成 Drawn", m["drawn"]), ("検図 Checked", ""), ("承認 Approved", ""), ("日付 Date", m["date"]))):
            xx = x0 + i * 45
            if i:
                self.line((xx, y0), (xx, y0 + 8), "TITLE")
            T(xx + 1, y0 + 4.6, lab, 1.8); T(xx + 1, y0 + 0.8, val, 2.4)
        # row 2: scale, projection, unit, rev
        for i, (lab, val) in enumerate((("尺度 Scale", m["scale"]), ("投影法 Projection", "第三角法 Third angle"),
                                        ("単位 Unit", "mm"), ("改訂 Rev.", m["rev"]))):
            xx = x0 + [0, 45, 115, 145][i]
            if i:
                self.line((xx, y0 + 8), (xx, y0 + 16), "TITLE")
            T(xx + 1, y0 + 12.6, lab, 1.8); T(xx + 1, y0 + 8.8, val, 2.4 if i != 1 else 2.0)
        self._third_angle(x0 + 99, y0 + 12)
        # row 3: drawing number and sheet
        T(x0 + 1, y0 + 22.4, "図番 Drawing No.", 1.8); T(x0 + 1, y0 + 17.2, m["number"], 3.5)
        self.line((x0 + 120, y0 + 16), (x0 + 120, y0 + 26), "TITLE")
        T(x0 + 121, y0 + 22.4, "シート Sheet", 1.8); T(x0 + 121, y0 + 17.2, f"{m['sheet_no']} / {m['sheets']}", 3.5)
        # row 4: title
        T(x0 + 1, y0 + 34.4, "図名 Title", 1.8)
        T(x0 + 1, y0 + 30.0, m["title_en"], 3.2); T(x0 + 1, y0 + 26.8, m["title_jp"], 2.4)
        # row 5: project
        T(x0 + 1, y0 + 44.6, "件名 Project", 1.8)
        T(x0 + 1, y0 + 39.6, m["project_en"] + "   " + m["project_jp"], 2.6)
        # stamp
        self.text((self.W - 188, 60.5), "PORTFOLIO STUDY - NOT FOR CONSTRUCTION / 学習用・施工不可", 2.2)

    def _third_angle(self, cx, cy):
        # truncated cone: trapezoid (left), two circles (right) = third-angle projection
        self.poly([(cx - 9, cy - 2.6), (cx - 2, cy - 1.4), (cx - 2, cy + 1.4), (cx - 9, cy + 2.6)], "THIN", True)
        self.line((cx - 10, cy), (cx - 1, cy), "CEN")
        self.circle((cx + 4, cy), 2.6, "THIN"); self.circle((cx + 4, cy), 1.4, "THIN")

# ============================================================== output
def to_dxf(sheet, path):
    doc = ezdxf.new("R2010", setup=True)
    doc.styles.new("JIS", dxfattribs={"font": "msgothic.ttc"})
    for name, (lw, lt, col) in LAYERS.items():
        doc.layers.add(name, color=col, linetype=lt, lineweight=int(round(lw * 100)))
    msp = doc.modelspace()
    from ezdxf.enums import TextEntityAlignment as TA
    amap = {("left", "bottom"): TA.BOTTOM_LEFT, ("center", "bottom"): TA.BOTTOM_CENTER, ("right", "bottom"): TA.BOTTOM_RIGHT,
            ("left", "top"): TA.TOP_LEFT, ("center", "top"): TA.TOP_CENTER, ("right", "top"): TA.TOP_RIGHT,
            ("left", "center"): TA.MIDDLE_LEFT, ("center", "center"): TA.MIDDLE_CENTER, ("right", "center"): TA.MIDDLE_RIGHT}
    for e in sheet.ents:
        k = e[0]
        if k == "line":
            msp.add_line(e[1], e[2], dxfattribs={"layer": e[3]})
        elif k == "poly":
            pts, layer, closed, fill = e[1], e[2], e[3], e[4]
            if fill and len(pts) == 3:
                msp.add_solid(pts, dxfattribs={"layer": layer})
            else:
                msp.add_lwpolyline(pts, close=closed, dxfattribs={"layer": layer})
        elif k == "circle":
            msp.add_circle(e[1], e[2], dxfattribs={"layer": e[3]})
        elif k == "text":
            p, s, h, layer, ha, va, rot = e[1:]
            t = msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": layer, "style": "JIS"})
            t.set_placement(p, align=amap[(ha, va)])
    doc.saveas(path)

def to_pdf(sheets, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import Circle, Polygon
    matplotlib.rcParams["pdf.fonttype"] = 42
    fp = font_manager.FontProperties(fname=FONT) if FONT else font_manager.FontProperties()
    PT = 72 / 25.4
    with PdfPages(path) as pdf:
        for sh in sheets:
            fig = plt.figure(figsize=(sh.W / 25.4, sh.H / 25.4))
            ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, sh.W); ax.set_ylim(0, sh.H); ax.set_aspect("equal"); ax.axis("off")
            for e in sh.ents:
                k = e[0]
                layer = e[3] if k in ("line", "circle") else (e[2] if k == "poly" else e[4])
                lw, lt, col = LAYERS[layer]
                ls = {"CONTINUOUS": "-", "DASHED": (0, (4, 2)), "CENTER": (0, (8, 2, 1.5, 2))}[lt]
                color = {"DIM": "#1a6b1a", "WELD": "#7a1f7a", "HID": "#555555", "CEN": "#b03030", "SECT": "#1f3f9f"}.get(layer, "black")
                if k == "line":
                    ax.plot([e[1][0], e[2][0]], [e[1][1], e[2][1]], color=color, lw=lw * PT, ls=ls, solid_capstyle="round")
                elif k == "poly":
                    pts, closed, fill = e[1], e[3], e[4]
                    if fill:
                        ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor=color, lw=0.1))
                    else:
                        xs = [p[0] for p in pts] + ([pts[0][0]] if closed else [])
                        ys = [p[1] for p in pts] + ([pts[0][1]] if closed else [])
                        ax.plot(xs, ys, color=color, lw=lw * PT, ls=ls, solid_joinstyle="round")
                elif k == "circle":
                    ax.add_patch(Circle(e[1], e[2], fill=False, edgecolor=color, lw=lw * PT, ls=ls))
                elif k == "text":
                    p, s, h, _, ha, va, rot = e[1:]
                    ax.text(p[0], p[1], s, fontproperties=fp, fontsize=h * PT * 1.32, ha=ha,
                            va={"bottom": "baseline", "top": "top", "center": "center"}[va], rotation=rot,
                            rotation_mode="anchor", color="black" if layer != "DIM" else "#1a6b1a")
            pdf.savefig(fig); plt.close(fig)
