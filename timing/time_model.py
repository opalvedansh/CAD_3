"""
Phase 6 - Welding-time model, Version A (ordinary) vs Version B (self-fixturing).

  T_frame(n) = T_one_off / n                                   fixture (+ B's extra CAD and test coupon)
             + sum over joints (t_layout + t_fit + t_tack)
             + arc time (weld metal / deposition rate)  + seams x t_seam
             + t_correct + t_inspect

Inputs:  time_inputs.csv (every minute value; mark a row MEASURED once you replace a placeholder)
         ../weld_plan.csv from Phase 5 (weld metal per version, seam count) - falls back to Phase 5 totals
Outputs: results_by_element.csv, sensitivity.csv, time_per_frame.png, printed summary
Run:     python time_model.py [inputs.csv]      (needs pandas, matplotlib; default time_inputs.csv)
"""
import math
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
BATCHES = [1, 5, 20]
SENS = 0.30

# ---------------------------------------------------------------- inputs
def load_inputs(path=HERE / "time_inputs.csv"):
    df = pd.read_csv(path)
    df["minutes"] = df["minutes"].astype(float)
    return df


def weld_metal_g():
    """Weld metal per version from Phase 5; fall back to its printed totals."""
    wp = HERE.parent / "weld_plan.csv"
    if wp.exists():
        w = pd.read_csv(wp)
        return {"A": w.metal_g_A.sum(), "B": w.metal_g_B.sum()}
    return {"A": 622.0, "B": 565.0}


ELEMENTS = ["Fixture + one-off engineering", "Layout", "Fit-up", "Tack", "Welding (arc + seam handling)",
            "Correction + inspection"]


def per_frame_elements(df, version, n, metal):
    d = df[df.version.isin([version])]
    dep = float(df.loc[df["item"] == "dep_rate_kg_h", "minutes"].iloc[0])
    one_off = (d[d.kind == "one_off"].count_ * d[d.kind == "one_off"].minutes).sum() if "count_" in d else \
              (d[d.kind == "one_off"]["count"] * d[d.kind == "one_off"].minutes).sum()
    pj = d[d.kind == "per_joint"]
    lay = (pj[pj["item"] == "layout"]["count"] * pj[pj["item"] == "layout"].minutes).sum()
    fit = (pj[pj["item"] == "fit"]["count"] * pj[pj["item"] == "fit"].minutes).sum()
    tack = (pj[pj["item"] == "tack"]["count"] * pj[pj["item"] == "tack"].minutes).sum()
    ps = d[d.kind == "per_seam"]
    seam = (ps["count"] * ps.minutes).sum()
    arc = metal[version] / (dep * 1000) * 60
    pf = d[d.kind == "per_frame"]
    fin = (pf["count"] * pf.minutes).sum()
    return {"Fixture + one-off engineering": one_off / n, "Layout": lay, "Fit-up": fit, "Tack": tack,
            "Welding (arc + seam handling)": arc + seam, "Correction + inspection": fin,
            "_one_off": one_off, "_arc": arc}


def summarise(df, metal):
    out = {}
    for v in ["A", "B"]:
        e = per_frame_elements(df, v, 1, metal)
        out[v] = {"one_off": e["_one_off"],
                  "per_frame": sum(e[k] for k in ELEMENTS[1:]),
                  "arc": e["_arc"]}
    return out


def payback(s):
    """Smallest batch n where total B time <= total A time; None if B never catches up."""
    save = s["A"]["per_frame"] - s["B"]["per_frame"]
    extra = s["B"]["one_off"] - s["A"]["one_off"]
    if extra <= 0:
        return 1
    if save <= 0:
        return None
    return max(1, math.ceil(extra / save))


# ---------------------------------------------------------------- outputs
def results_table(df, metal):
    rows = []
    for n in BATCHES:
        for v in ["A", "B"]:
            e = per_frame_elements(df, v, n, metal)
            rows.append({"batch": n, "version": v, **{k: round(e[k], 1) for k in ELEMENTS},
                         "total_min_per_frame": round(sum(e[k] for k in ELEMENTS), 1)})
    return pd.DataFrame(rows)


def sensitivity(df, metal, n_ref=5):
    base = summarise(df, metal)
    base_save = (base["A"]["one_off"] / n_ref + base["A"]["per_frame"]) - \
                (base["B"]["one_off"] / n_ref + base["B"]["per_frame"])
    # Levers: an item that is the same physical work in both versions (equal minutes, e.g. tacks,
    # seam handling) is varied in A and B together; everything else is varied on its own.
    levers = []
    for (g, it), sub in df[df.minutes > 0].groupby(["group", "item"], sort=False):
        if len(sub) == 2 and sub.minutes.nunique() == 1:
            levers.append((f"A+B {g} {it}", list(sub.index), sub.minutes.iloc[0]))
        else:
            for idx, r in sub.iterrows():
                levers.append((f"{r.version} {g} {it}", [idx], r.minutes))
    rows = []
    for name, idxs, base_val in levers:
        res = {"input": name, "base": base_val}
        for f, tag in [(1 - SENS, "-30%"), (1 + SENS, "+30%")]:
            d2 = df.copy()
            d2.loc[idxs, "minutes"] = d2.loc[idxs, "minutes"] * f
            s = summarise(d2, metal)
            save = (s["A"]["one_off"] / n_ref + s["A"]["per_frame"]) - (s["B"]["one_off"] / n_ref + s["B"]["per_frame"])
            res[f"saving {tag} (min/frame @{n_ref})"] = round(save, 1)
            res[f"payback {tag}"] = payback(s)
        res["swing"] = abs(res[f"saving +30% (min/frame @{n_ref})"] - res[f"saving -30% (min/frame @{n_ref})"])
        rows.append(res)
    t = pd.DataFrame(rows).sort_values("swing", ascending=False)
    return t, round(base_save, 1)


def chart(res, path=HERE / "time_per_frame.png"):
    # Reference palette slots 1-6 (validated: adjacent CVD dE >= 11.8 light). Contrast WARN -> labelled totals + CSV table.
    colors = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
    ink, ink2, grid = "#191919", "#666666", "#e6e6e6"
    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=200)
    xs, labels = [], []
    pos = 0.0
    for n in BATCHES:
        for v in ["A", "B"]:
            xs.append(pos); labels.append(f"{v}")
            pos += 0.9
        pos += 0.7
    for i, (_, r) in enumerate(res.iterrows()):
        bottom = 0.0
        for k, c in zip(ELEMENTS, colors):
            h = r[k]
            if h <= 0:
                continue
            ax.bar(xs[i], h, width=0.78, bottom=bottom, color=c, edgecolor="white", linewidth=1.5,
                   label=k if i == 0 else None, zorder=3)
            bottom += h
        ax.text(xs[i], bottom + 8, f"{r.total_min_per_frame:.0f}", ha="center", va="bottom",
                fontsize=9, color=ink, fontweight="bold")
    # batch group labels
    for j, n in enumerate(BATCHES):
        mid = (xs[2 * j] + xs[2 * j + 1]) / 2
        ax.text(mid, -0.09, f"batch of {n}", transform=ax.get_xaxis_transform(), ha="center",
                va="top", fontsize=10, color=ink)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels, fontsize=9, color=ink2)
    ax.set_ylabel("minutes per frame", color=ink2, fontsize=9)
    ax.tick_params(axis="y", colors=ink2, labelsize=8, length=0)
    ax.tick_params(axis="x", length=0)
    ax.grid(axis="y", color=grid, linewidth=0.8, zorder=0)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    ymax = res.total_min_per_frame.max()
    ax.set_ylim(0, ymax * 1.12)
    a1 = res[(res.batch == 5) & (res.version == "A")].total_min_per_frame.iloc[0]
    b1 = res[(res.batch == 5) & (res.version == "B")].total_min_per_frame.iloc[0]
    ax.set_title(f"Self-fixturing (B) cuts shop time per frame by {100*(1-b1/a1):.0f}% at a batch of 5\n"
                 "A = saw-cut + weld jig, B = laser tab-and-slot.  PLACEHOLDER times - replace with measured values",
                 loc="left", fontsize=10.5, color=ink)
    h, l = ax.get_legend_handles_labels()          # legend top-to-bottom matches the stack
    leg = ax.legend(h[::-1], l[::-1], loc="upper right", fontsize=8, frameon=False, ncol=1)
    for t in leg.get_texts():
        t.set_color(ink)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.14)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path


if __name__ == "__main__":
    import sys
    df = load_inputs(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "time_inputs.csv")
    metal = weld_metal_g()
    s = summarise(df, metal)
    res = results_table(df, metal)
    sens, base_save5 = sensitivity(df, metal)
    pb = payback(s)
    save = s["A"]["per_frame"] - s["B"]["per_frame"]
    # how much extra one-off engineering B can absorb and still pay back within n frames
    other_B = s["B"]["one_off"] - float(df[(df.version == "B") & (df["item"] == "extra_cad")].minutes.sum())
    max_cad = {n: round(s["A"]["one_off"] - other_B + n * save) for n in BATCHES}

    pd.set_option("display.width", 200)
    print(res.to_string(index=False))
    print(f"\nOne-off: A {s['A']['one_off']:.0f} min, B {s['B']['one_off']:.0f} min | "
          f"per frame: A {s['A']['per_frame']:.1f}, B {s['B']['per_frame']:.1f} (saving {save:.1f} min, "
          f"{100*save/s['A']['per_frame']:.0f}%) | arc A {s['A']['arc']:.1f}, B {s['B']['arc']:.1f} min")
    print(f"Payback batch size: {pb}")
    print("B's extra CAD time could grow to " + ", ".join(f"{v} min (pays back by frame {n})" for n, v in max_cad.items()))
    print(f"\nSensitivity (+/-30 % one input at a time), saving at batch 5 = {base_save5} min/frame:")
    print(sens.head(10).to_string(index=False))
    res.to_csv(HERE / "results_by_element.csv", index=False)
    sens.to_csv(HERE / "sensitivity.csv", index=False)
    print("\nWrote", chart(res).name, "results_by_element.csv sensitivity.csv")
