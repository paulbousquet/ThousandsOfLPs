"""Figure 1 of Oyegoke and Willems (2026): local projections over every control set.

y_{t+h} - y_{t-1} = a + b e_t + 12 lags of (dy, dr, dX) + u,   h = 0..24
  e : Bauer-Swanson orthogonalised surprise (MPS_ORTH); IRF = 0.25 * b (25bp)
  r : fed funds rate (Wu-Xia shadow rate when negative), always included
  X : every subset of size 0-5 of the pool: the other outcomes plus 10 controls
      (12 candidates, 1,586 sets; 13 and 2,380 sets for the fed funds rate)
Data 1992m1-2025m12, so t runs 1993m2-2023m12 (the shock ends 2023m12). All series are
missing in 2020m3-2020m12, so any row that touches that window drops.
"""
import argparse
import itertools
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent
L, H, SCALE = 12, 24, 0.25
OUTCOMES = ["pce", "gdp", "ur"]
POLICY = "ffr"
PURE = ["ip", "oil", "sp500", "house", "gs1", "gs5", "mort15", "ebp", "baa_spread", "mich"]
PANELS = [("pce", "Headline PCE"), ("gdp", "Real GDP"), ("ur", "Unemployment rate"), ("ffr", "Fed funds rate")]

_G = {}


def _init(lhs, base, lags, always):
    _G.update(lhs=lhs, base=base, lags=lags, always=always)


def _one_spec(spec):
    X = np.column_stack(_G["base"] + [_G["lags"][v] for v in _G["always"] + list(spec)])
    okX = ~np.isnan(X).any(axis=1)
    irf = np.empty(H + 1)
    for h in range(H + 1):
        ok = okX & ~np.isnan(_G["lhs"][h])
        Xo, yo = X[ok], _G["lhs"][h][ok]
        irf[h] = SCALE * np.linalg.solve(Xo.T @ Xo, Xo.T @ yo)[1]
    return irf


def run_outcome(d, y, procs):
    pool = [o for o in OUTCOMES if o != y] + PURE
    always = [y] if y == POLICY else [y, POLICY]
    lhs = [(d[y].shift(-h) - d[y].shift(1)).to_numpy() for h in range(H + 1)]
    base = [np.ones(len(d)), d["shock"].to_numpy()]
    lags = {v: np.column_stack([d[v].diff().shift(j).to_numpy() for j in range(1, L + 1)]) for v in pool + always}
    specs = [s for k in range(6) for s in itertools.combinations(pool, k)]
    with Pool(procs, _init, (lhs, base, lags, always)) as p:
        return np.array(p.map(_one_spec, specs, chunksize=16))


def plot(q):
    plt.rcParams.update({"font.family": "serif", "font.size": 9})
    fig, axes = plt.subplots(2, 2, figsize=(7.5, 5.6))
    for ax, (v, title) in zip(axes.flat, PANELS):
        s = q[q.outcome == v].sort_values("h")
        ax.fill_between(s.h, s.p01, s.p99, color="#c6dbef", lw=0)
        ax.fill_between(s.h, s.p05, s.p95, color="#6baed6", lw=0)
        ax.plot(s.h, s.p50, color="#08306b", lw=2)
        ax.axhline(0, color="black", lw=0.6)
        ax.set_title(title, fontsize=10)
        ax.set_xlim(0, 24)
        ax.set_xticks([0, 6, 12, 18, 24])
        ax.spines[["top", "right"]].set_visible(False)
    for ax in axes[:, 0]:
        ax.set_ylabel("Response")
    for ax in axes[1, :]:
        ax.set_xlabel("Horizon (months)")
    handles = [Line2D([], [], color="#08306b", lw=2), Patch(color="#6baed6"), Patch(color="#c6dbef")]
    fig.legend(handles, ["Median", "5th–95th percentile", "1st–99th percentile"], loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    for ext in ("pdf", "png"):
        fig.savefig(ROOT / "output" / f"figure1.{ext}", dpi=200)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=2)
    args = ap.parse_args()

    d = pd.read_csv(ROOT / "data" / "monthly.csv", index_col=0)
    d.index = pd.PeriodIndex(d.index, freq="M")
    d.loc["2020-03":"2020-12", :] = np.nan

    rows = []
    for y in OUTCOMES + [POLICY]:
        irf = run_outcome(d, y, args.procs)
        rows.append(pd.DataFrame({"outcome": y, "h": np.tile(np.arange(H + 1), len(irf)), "irf": irf.ravel()}))
    q = (pd.concat(rows).groupby(["outcome", "h"])["irf"].quantile([0.01, 0.05, 0.5, 0.95, 0.99]).unstack()
         .rename(columns=lambda p: f"p{round(100 * p):02d}").reset_index())
    (ROOT / "output").mkdir(exist_ok=True)
    q.to_csv(ROOT / "output" / "irf_bands.csv", index=False)
    plot(q)


if __name__ == "__main__":
    main()
