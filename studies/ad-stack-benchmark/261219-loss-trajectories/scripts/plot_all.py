#!/usr/bin/env python3
"""Loss minus the exact minimum vs minimisation wall time and vs iteration for every ad-stack-benchmark fit.
Two-leg runs (GN leg -> warm exact leg) are drawn as one curve; a dot marks the switch.
"""
import glob, os, re
import wums.plot_tools  # noqa: F401  (import first: CMS style)
import matplotlib.pyplot as plt
from wums import plot_tools

B = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS"
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LMIN = 367.13772179579087
RX = re.compile(
    r"Iteration (\d+): loss ([0-9.eE+-]+)\s+\[dt=[0-9.]+s elapsed=([0-9.]+)s"
)


def leg(path):
    f = sorted(glob.glob(f"{B}/{path}/fit_*.log"))[-1]
    it, lo, t = [], [], []
    for line in open(f, errors="replace"):
        m = RX.search(line)
        if m:
            it.append(int(m.group(1)))
            lo.append(float(m.group(2)))
            t.append(float(m.group(3)))
    return it, lo, t


def chain(*paths):
    I, L, T, sw = [], [], [], []
    i0 = t0 = 0
    for k, p in enumerate(paths):
        it, lo, t = leg(p)
        if k:
            sw.append((t0 / 3600, i0, lo[0] - LMIN))
        I += [i0 + x for x in it]
        L += lo
        T += [t0 + x for x in t]
        i0, t0 = I[-1] + 1, T[-1]
    return I, L, T, sw


T = "261218_timed_fits"
G = "261219_gn_convergence"
W = "261219_c2_walls"
P = "261219_gn_precond"
FIGS = {
    "main": [
        ("E0: F exact", (f"{T}/E0",), "k", "-"),
        ("E1: MPH+!43 exact", (f"{T}/E1",), "tab:blue", "-"),
        ("G1: F + GN", (f"{T}/G1",), "tab:red", ":"),
        ("G3: MPH + GN", (f"{T}/G3",), "tab:green", ":"),
        ("A: G3 -> exact", (f"{T}/G3", f"{G}/A"), "tab:olive", "-"),
        ("A': G3 -> exact + precond", (f"{T}/G3", f"{P}/Ap"), "tab:purple", "-"),
        (
            "A'': GN(200) -> exact + precond",
            (f"{P}/G200", f"{P}/App"),
            "tab:orange",
            "-",
        ),
    ],
    "minimisers": [
        ("E1: trust-constr exact", (f"{T}/E1",), "tab:blue", "-"),
        ("G3: trust-constr GN", (f"{T}/G3",), "tab:green", ":"),
        ("B1: GN, barrier 1e-3", (f"{G}/B1",), "tab:cyan", "--"),
        ("B2: GN, barrier 1e-4", (f"{G}/B2",), "tab:gray", "--"),
        ("CE: krylov exact, no constraints", (f"{G}/CE",), "tab:brown", "-."),
        ("CG: krylov GN, no constraints", (f"{G}/CG",), "tab:pink", "-."),
        ("D-exact: krylov exact, C2 walls", (f"{W}/Dexact",), "tab:red", "-"),
        ("D-GN: krylov GN, C2 walls", (f"{W}/DGN",), "tab:orange", ":"),
    ],
}
for name, runs in FIGS.items():
    for xk, xlab, suf in (
        ("t", "minimisation wall time [h] (shared node; legs summed)", "walltime"),
        ("i", "iteration (legs summed)", "iteration"),
    ):
        fig, ax = plt.subplots(figsize=(10, 6.5))
        for lab, paths, c, ls in runs:
            try:
                I, L, Tt, sw = chain(*paths)
            except (IndexError, FileNotFoundError):
                continue
            x = [v / 3600 for v in Tt] if xk == "t" else I
            y = [max(l - LMIN, 1e-9) for l in L]
            ax.plot(
                x, y, color=c, ls=ls, lw=1.8, label=f"{lab} (end Δ={L[-1]-LMIN:.1e})"
            )
            for ts, its, dl in sw:
                ax.plot(
                    [ts if xk == "t" else its],
                    [max(dl, 1e-9)],
                    "o",
                    color=c,
                    ms=8,
                    mec="k",
                    zorder=5,
                )
        ax.set_yscale("log")
        ax.set_ylim(1e-7, 3e5)
        ax.axhline(1e-4, color="0.6", lw=0.8, ls="--")
        ax.text(
            0.99,
            1.3e-4,
            "converged (Δ < 1e-4)",
            transform=ax.get_yaxis_transform(),
            ha="right",
            fontsize=9,
            color="0.4",
        )
        ax.set_xlabel(xlab)
        ax.set_ylabel("loss − exact minimum (367.13772)")
        ax.set_title(
            f"ad-stack-benchmark: {name} (dot = switch GN → exact)", fontsize=11
        )
        ax.legend(fontsize=8.5, loc="upper right")
        plot_tools.save_pdf_and_png(OUT, f"all_{name}_vs_{suf}", fig)
        plt.close(fig)
print("done")
