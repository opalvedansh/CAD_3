"""
Fusion script: export one STEP file per unique part (component) plus a part list CSV.
- One file per component, not per instance: the 4 legs give one file, "L_x4.step".
- Skips components with no bodies (sub-assembly containers) and any component whose
  name starts with "Temp" (temporary aids such as the 138 mm blocks).
- The STEP holds the component's own geometry, so slots, tabs and debossed marks go to the laser CAM.
Run: Utilities > Add-Ins > Scripts and Add-Ins > Scripts tab > "+" (Create) > Python, paste, Run.
"""
import adsk.core
import adsk.fusion
import traceback
import csv
import os
import re

SKIP_PREFIXES = ("Temp",)


def safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_\-]+", "_", name).strip("_")


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox("Open the TubeFrame_B design in the DESIGN workspace first.")
            return

        dlg = ui.createFolderDialog()
        dlg.title = "Choose the folder for the STEP files"
        if dlg.showDialog() != adsk.core.DialogResults.DialogOK:
            return
        folder = dlg.folder

        root = design.rootComponent
        exp = design.exportManager
        seen, rows = set(), []

        for occ in root.allOccurrences:
            comp = occ.component
            if comp.id in seen:
                continue
            seen.add(comp.id)
            if comp.bRepBodies.count == 0 or comp.name.startswith(SKIP_PREFIXES):
                continue

            qty = root.allOccurrencesByComponent(comp).count
            bb = comp.boundingBox                      # internal units: cm
            dims_mm = sorted([(bb.maxPoint.x - bb.minPoint.x) * 10,
                              (bb.maxPoint.y - bb.minPoint.y) * 10,
                              (bb.maxPoint.z - bb.minPoint.z) * 10], reverse=True)
            mass_kg = comp.physicalProperties.mass     # kg

            fname = f"{safe(comp.name)}_x{qty}.step"
            path = os.path.join(folder, fname)
            opts = exp.createSTEPExportOptions(path, comp)
            ok = exp.execute(opts)
            rows.append([comp.name, qty, round(dims_mm[0], 1), round(dims_mm[1], 1),
                         round(dims_mm[2], 1), round(mass_kg, 2), fname, "OK" if ok else "FAILED"])

        with open(os.path.join(folder, "part_list.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["part", "qty", "length_mm", "width_mm", "height_mm", "mass_kg_each", "step_file", "export"])
            w.writerows(rows)

        failed = [r[0] for r in rows if r[-1] != "OK"]
        ui.messageBox(f"Exported {len(rows) - len(failed)} STEP files to:\n{folder}\n"
                      f"Part list: part_list.csv" + (f"\nFAILED: {', '.join(failed)}" if failed else ""))
    except Exception:
        if ui:
            ui.messageBox("Failed:\n{}".format(traceback.format_exc()))
