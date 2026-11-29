# Self-fixturing machine base: a laser-cut tube frame that holds itself in place for welding

A welded steel machine base (1,200 x 800 x 900 mm, □75x75x3.2 STKR400 tube) designed for a 3D tube laser.
Small laser-cut features (hook notches, tab-and-slot joints, drop-in slots and etched marks) locate every part.
The frame can be tacked square **with no welding jig and no hand layout**.

The project compares two versions of the same frame:

* **Version A (conventional):** square saw cuts, butt joints, measuring and marking by hand, a weld jig.
* **Version B (self-fixturing):** laser-cut joints that locate each part, assembled with a ratchet strap and two magnets.

> **Portfolio study, not for construction.** The 500 kg machine load, all shop time standards and the deposition rate are **ASSUMPTIONS / PLACEHOLDERS**.
> The time comparison is a model with placeholder inputs, not a measured result. The 1:4 scale test in `scale_test/` exists to replace those inputs with measured times.

![General arrangement, version B](docs/P3-001_general_arrangement_B.png)

## The frame

| Item | Value |
| --- | --- |
| Size | 1,200 x 800, pad tops at +900 (tube tops +888, 12 mm machined pads) |
| Tube | □75x75x3.2 STKR400 (JIS G 3466), 11.7 m in 14 pieces; 6 part marks (L, RT, RL, ST, SL, C) |
| Plates | foot plates PL-12, leg caps PL-4.5, pads PL-16 machined to 12 (SS400) |
| Mass | about 91 kg (CAD) |
| Load | 500 kg machine x 1.5 on 4 pads (ASSUMPTION) |
| Checks | max stress ratio 0.14, pad deflection 0.16 mm, leg buckling ratio 0.02. The frame is stiffness-driven, not strength-driven. |

## The joints (version B)

| Joints | Type | How it locates |
| --- | --- | --- |
| J1-J8 top rails | **Hook**: a tab on the rail's top wall drops into an open notch at the leg top | rail top lands flush with the leg top (Z); notch sides fix Y |
| J9-J16 lower rails | **Tab-and-slot**: 2 tabs (top and bottom walls) into closed slots in the leg | 3.7 mm **datum** slot fixes the height; 6.1 mm slot **floats** for the tube tolerance |
| J17-J20 cross members | **Drop-in**: 2 tabs on the side walls into open-top slots cut through the rail's top-inner corner | drop in from above, so no part is trapped |
| J21-J32 plates | foot plates, caps, pads on **etched outlines** | by eye on the laser marks |

Clearances start at 0.2 mm per side (width) and 0.25 mm (thickness), adjusted for kerf and the JIS tube tolerances.
Every tab sits 5 mm off centre toward the inside, so a part can only go in one way (mistake-proofing).
All four legs are the same part, rotated.

![Leg and cross-member details](docs/P3-002_leg_and_cross_member.png)

**Assembly order** (`assembly_phase3.csv`):
1. Build two flat "ladders" (legs + rails) on the table.
2. Stand them up and slide in the short lower rails.
3. Strap the box square.
4. Drop in the top short rails and the cross members.
5. Add caps and pads.
6. Flip the frame and add the foot plates.

Each new part is held by the parts already placed.

## Results (with placeholder time standards)

| | Version A | Version B |
| --- | --- | --- |
| Minutes per frame, batch of 1 | 615 | 405 |
| Minutes per frame, batch of 5 | 423 | 213 |
| Minutes per frame, batch of 20 | 387 | 177 |
| Arc time per frame | 12.4 min | 11.3 min |

* Variable time per frame: A 375 min, B 165 min (**210 min less, -56 %**). The saving is in layout, fit-up and correction, not in welding.
* Welding: 8.1 m of seams in 84 seams; fillet 4 / 3 plus flare-bevel welds on the tube corners (JIS Z 3021 System B symbols in `weld_symbols.csv`).
* Payback: version B pays back from the **first** frame with these inputs. The +-30 % sensitivity table (`timing/sensitivity.csv`) shows the result does not flip.
* Biggest lever: version A's fit-up time per rail joint. That is the first number to measure.

![Time per frame](timing/time_per_frame.png)

## Repository layout

```
phase1_frame_check.py   Phase 1  layout, members, joints, hand checks + PyNite 3D check -> members_phase1.csv, joints_phase1.csv
phase2_joint_spec.py    Phase 2  tab / slot / clearance rules for every joint            -> joints_phase2.csv, parts_phase2.csv
assembly_phase3.csv     Phase 3  assembly order for both versions
fusion_scripts/         Phase 4  Fusion user parameters (full size and 1:4), STEP export per tube
phase5_weld_plan.py     Phase 5  weld per joint, weld metal, arc time                    -> weld_plan.csv, weld_symbols.csv
timing/                 Phase 6  time model (inputs in time_inputs.csv), chart, sensitivity
scale_test/             Phase 7  1:4 scale-model timing protocol, log templates, results importer
step/                   STEP models of both versions (CadQuery) + interference check
drawings/               JIS-style A3 drawings: P3_machine_base_drawings.pdf and dxf/ (4 sheets)
docs/                   images for this README
```

## How to run

Python 3.11+ (tested on 3.13).

```bash
pip install -r requirements.txt

python phase1_frame_check.py
python phase2_joint_spec.py
python phase5_weld_plan.py
python timing/time_model.py                       # or: python timing/time_model.py my_inputs.csv
python scale_test/apply_scale_results.py scale_test/timing_log.csv   # after the scale test

python step/tube_frame_step.py                    # STEP of versions A and B + overlap check
python drawings/p3_sheets.py                      # 4 PDF pages + 4 DXF files
```

Every script writes its outputs next to itself, so you can run it from any folder.
The PDF needs a font with Japanese glyphs (IPA Gothic, MS Gothic or Yu Gothic are found automatically; or set `DRAWKIT_FONT`).

## CAD

* **Fusion**:
  * `fusion_scripts/create_parameters.py` sets the user parameters (clearances, tab sizes, wall thickness), so the tabs and slots update with them.
  * `export_tubes_step.py` writes one STEP file per tube for the laser.
  * `create_parameters_1to4.py` scales the model for the 1:4 test.
* **SolidWorks**: open `step/P3_frame_versionA_conventional.step` or `step/P3_frame_versionB_self_fixturing.step` (mm, named parts).
  * For a strength study, use version A with bonded contacts (that stands in for the welds); load the pads, fix the foot plates.
  * Version B has 0.2-0.25 mm clearances in the slots. It is meant for fit and assembly-order checks.

Both STEP models: 26 parts, **0 overlaps**, and every tab seated on its notch or slot bottom.

## Drawing set (`drawings/`)

| Sheet | Content |
| --- | --- |
| P3-001 | General arrangement, version B, 1:10, with parts list, joint numbers and a weld-symbol legend |
| P3-002 | Leg L and cross member C, with 1:1 details of the hook notch, lower-rail slots and C tabs |
| P3-003 | Rails RT, RL, ST, SL with 1:1 details of the hook tab and C slots; foot plate, cap, pad |
| P3-004 | General arrangement, version A (comparison baseline) |

Third-angle projection, JIS Z 3021 System B weld symbols, bilingual title blocks.

## Open points a welding foreman would raise

* Flare-bevel seams on the 6.4 mm corner radius: check fusion with a macro section on a test piece.
* Tabs left inside the joint: confirm they don't hide lack of fusion at the root.
* The 0.25 mm hook gap: check the top-rail ends with a feeler gauge before tacking.
* Squareness depends on the ratchet strap: measure both diagonals before the first tack.

## Author

Vedansh Sahay, portfolio project for a CAD / process design / cost estimation internship application.
