#!/usr/bin/env python3
"""Loss minus the exact minimum vs wall time / iteration for the L8 timed fits (from the fit logs)."""
import glob, os, re, sys
import wums.plot_tools  # noqa: F401  (import first: it sets the CMS style)
import matplotlib.pyplot as plt
from wums import plot_tools

B = "/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261218_timed_fits"
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LMIN = 367.13772179579087  # E0 converged minimum (E1 agrees)
RX = re.compile(
    r"Iteration (\d+): loss ([0-9.eE+-]+)\s+\[dt=[0-9.]+s elapsed=([0-9.]+)s"
)
STYLE = {
    "E0": ("F exact (E0)", "k", "-"),
    "E1": ("MPH + !43 exact (E1)", "tab:blue", "-"),
    "G1": ("F + GN (G1)", "tab:red", "--"),
    "G2": ("M + GN (G2)", "tab:orange", ":"),
    "G3": ("MPH + GN (G3)", "tab:green", "--"),
}
data = {}
for v in STYLE:
    f = sorted(glob.glob(f"{B}/{v}/fit_{v}_*.log"))
    if not f:
        continue
    it, loss, t = [], [], []
    for line in open(f[0], errors="replace"):
        m = RX.search(line)
        if m:
            it.append(int(m.group(1)))
            loss.append(float(m.group(2)))
            t.append(float(m.group(3)))
    if it:
        data[v] = (it, loss, t)
for xkey, xlab, fn in (
    (2, "minimisation wall time [h]", "loss_vs_walltime"),
    (0, "iteration", "loss_vs_iteration"),
):
    fig, ax = plt.subplots(figsize=(9, 6))
    for v, (it, loss, t) in data.items():
        lab, c, ls = STYLE[v]
        x = [tt / 3600 for tt in t] if xkey == 2 else it
        y = [max(l - LMIN, 1e-9) for l in loss]
        ax.plot(
            x,
            y,
            color=c,
            ls=ls,
            lw=1.8,
            label=f"{lab}: {len(it)} it, end Δ={loss[-1]-LMIN:.1e}",
        )
    ax.set_yscale("log")
    ax.set_ylim(1e-7, 2e5)
    ax.set_xlabel(xlab)
    ax.set_ylabel(r"loss $-$ exact minimum (367.13772)")
    ax.axhline(0.05, color="0.6", lw=0.8)
    ax.text(
        0.98,
        0.06,
        "GN stall (barrier μ = 0.004)",
        transform=ax.get_yaxis_transform(),
        ha="right",
        va="bottom",
        color="0.4",
        fontsize=10,
    )
    ax.legend(fontsize=10, loc="upper right")
    ax.set_title(
        "ad-stack-benchmark L8: cold fits, trust-constr + hard NP constraints",
        fontsize=11,
    )
    plot_tools.save_pdf_and_png(OUT, fn, fig)
    plt.close(fig)
(
    plot_tools.write_index_and_log(
        OUT, "loss_vs_walltime", args=type("A", (), {})(), analysis_meta_info=None
    )
    if hasattr(plot_tools, "write_index_and_log")
    else None
)
print({v: (len(d[0]), d[1][-1] - LMIN, d[2][-1] / 3600) for v, d in data.items()})
