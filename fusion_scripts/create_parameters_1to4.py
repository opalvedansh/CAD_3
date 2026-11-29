"""
Fusion script: 1:4 SCALE-MODEL parameters for the tube frame (PLA print). Run it on a COPY:
Save As "TubeFrame_B_1to4" (and "TubeFrame_A_1to4"), then run this script. Clearances assume a typical
FDM printer - print the 2-joint test coupon first and adjust clr_w / clr_t.
Run: Utilities > Add-Ins > Scripts and Add-Ins > Scripts tab > "+" (Create) > Python, paste this file, Run.
Existing parameters with the same name are updated, so you can rerun it after editing a value here.
All lengths in mm. Values marked ASSUMPTION are starting values to tune.
"""
import adsk.core
import adsk.fusion
import traceback

# (name, expression, comment) - order matters: a parameter can only use names defined above it
PARAMS = [
    # Frame envelope (Phase 1)
    ("LX", "300 mm", "frame length, outer faces"),
    ("LY", "200 mm", "frame depth, outer faces"),
    ("H_top", "225 mm", "floor to top of pads"),
    ("foot_t", "3 mm", "foot plate thickness"),
    ("pad_t", "3 mm", "pad thickness after machining"),
    ("z_low", "37.5 mm", "floor to underside of lower rails (ASSUMPTION)"),
    ("c_x", "75 mm", "cross members at x = +/-c_x (ASSUMPTION: foot pattern 600 x 500)"),
    ("pad_y", "62.5 mm", "pads at y = +/-pad_y"),
    # Tube: nominal (used by every slot) and as-built (used only by rail + cross-member profiles)
    ("B", "19 mm", "1:4 MODEL: printed PLA tube, 75/4 rounded up"),
    ("T", "2 mm", "1:4 MODEL: PLA wall (not scaled - 0.8 mm would be too weak)"),
    ("B_act_R", "B", "AS-BUILT size of rails and cross members - sweep 73.9 to 76.1 for the tolerance check"),
    ("T_act", "T", "AS-BUILT wall of every tube - sweep up to 3.52 (+10 %)"),
    ("R_out", "0.5 * T_act", "outer corner radius used in the model (ASSUMPTION; JIS allows corner dimension up to 3t)"),
    # Joint rules (Phase 2)
    ("clr_w", "0.2 mm", "clearance per side across tab width (ASSUMPTION, tune with test coupon)"),
    ("clr_t", "0.2 mm", "clearance per side in wall-thickness direction (ASSUMPTION)"),
    ("tol_B", "0.2 mm", "floating-slot allowance per side for tube size tolerance"),
    ("tab_w", "7.5 mm", "tab width"),
    ("tab_off", "1.25 mm", "tab and slot shift toward frame inside (mistake-proofing)"),
    ("tab_in", "0.3 mm", "tab tip stops this far inside the mating wall"),
    ("gap_top", "0.2 mm", "end gap per end, drop-in top rails"),
    ("gap_c", "0.3 mm", "end gap per end, cross members"),
    ("tip_ch", "0.3 mm", "lead-in chamfer on tab tips"),
    ("root_rel", "0.3 mm", "relief notch at tab roots"),
    ("c_tab_top", "4 mm", "cross-member tab top below its top face"),
    ("c_tab_h", "7.5 mm", "cross-member tab height"),
    ("edge_min", "2 * T", "minimum distance from tube edge to any cut (3t corner + 2t margin)"),
    # Derived sizes
    ("slot_w", "tab_w + 2 * clr_w", "slot length across the tab width (30.4)"),
    ("slot_t", "T + 2 * clr_t", "datum slot gap (3.7)"),
    ("slot_tf", "slot_t + 2 * tol_B", "floating slot gap (6.1)"),
    ("tabL_cl", "T + tab_in", "tab length, lower rails (3.7)"),
    ("tabL_hook", "T + gap_top + tab_in", "tab length, top rails: T + gap_top + tab_in = 3.95, rounded"),
    ("tabL_c", "T + gap_c + tab_in", "tab length, cross members (4.2)"),
    # Body lengths (shoulder to shoulder)
    ("L_leg", "H_top - pad_t - foot_t", "leg length (876)"),
    ("RT_body", "LX - 2 * B - 2 * gap_top", "top long rail body (1049.5)"),
    ("RL_body", "LX - 2 * B", "lower long rail body (1050)"),
    ("ST_body", "LY - 2 * B - 2 * gap_top", "top short rail body (649.5)"),
    ("SL_body", "LY - 2 * B", "lower short rail body (650)"),
    ("C_body", "LY - 2 * B - 2 * gap_c", "cross member body (649)"),
    # Feature positions
    ("zs_datum", "z_low - foot_t + B - T / 2", "leg: datum slot centre above leg bottom end (211.4)"),
    ("zs_float", "z_low - foot_t + T / 2", "leg: floating slot centre above leg bottom end (139.6)"),
    ("c_slot_d", "c_tab_top + c_tab_h", "rail: open-top slot depth below rail top (46.5)"),
    ("c_wall", "B / 2 - T / 2", "cross-member wall centre from its axis (35.9)"),
]


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox("Open the TubeFrame_B design in the DESIGN workspace first.")
            return
        ups = design.userParameters
        added, updated = 0, 0
        for name, expr, comment in PARAMS:
            p = ups.itemByName(name)
            if p:
                p.expression = expr
                p.comment = comment
                updated += 1
            else:
                ups.add(name, adsk.core.ValueInput.createByString(expr), "mm", comment)
                added += 1
        ui.messageBox(f"Parameters added: {added}, updated: {updated}.\n"
                      f"slot_w = {ups.itemByName('slot_w').expression} -> "
                      f"{ups.itemByName('slot_w').value * 10:.2f} mm (Fusion stores cm internally)")
    except Exception:
        if ui:
            ui.messageBox("Failed:\n{}".format(traceback.format_exc()))
