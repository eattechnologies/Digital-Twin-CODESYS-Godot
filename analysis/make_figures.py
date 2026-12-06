"""Figures for the article from the run CSVs.

Usage: python -I analysis/make_figures.py data/runs data/results/figuras

RX columns: f1..f6 joints, f7 state, f8 echo seq, f9 RTT ms, f10..f15 joint error, f16 echo count.
RTT and error use one sample per processed echo (f16 changes), same rule as analyze_experiments.py.
"""
import csv
import glob
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE = "#257de0", "#f47230"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight",
})


def read_run(path):
    """Return (rtt samples [(t_s, ms)], error samples [(t_s, [6 errs], state)], fps [(t_s, fps)])."""
    t0 = None
    last_count = None
    rtt, err, fps = [], [], []
    with open(path, newline="") as fh:
        for r in csv.reader(fh):
            if r[1] == "MARK":
                if r[4].startswith("run_start"):
                    t0 = int(r[0])
                elif r[4].startswith("fps=") and t0 is not None:
                    fps.append(((int(r[0]) - t0) / 1e6, float(r[4][4:])))
            elif r[1] == "RX" and t0 is not None:
                try:
                    count = r[20]
                    if count == last_count:
                        continue
                    last_count = count
                    t = (int(r[0]) - t0) / 1e6
                    rtt.append((t, float(r[13])))
                    err.append((t, [float(x) for x in r[14:20]], int(float(r[11]))))
                except (ValueError, IndexError):
                    continue
    return rtt, err, fps


def fig_rtt_boxplot(runs_dir, out):
    periods = [10, 20, 50, 100]
    data = {}
    for t in (1, 2):
        for p in periods:
            vals = []
            for f in glob.glob(os.path.join(runs_dir, f"T{t}_P{p}_R*.csv")):
                vals += [v for _, v in read_run(f)[0]]
            data[(t, p)] = vals
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    w = 0.34
    for i, (t, color, name) in enumerate([(1, BLUE, "T1 (pick and place)"), (2, ORANGE, "T2 (varredura de juntas)")]):
        pos = [k + (i - 0.5) * (w + 0.04) for k in range(len(periods))]
        ax.boxplot([data[(t, p)] for p in periods], positions=pos, widths=w, whis=(1, 99), showfliers=False,
                   patch_artist=True, medianprops=dict(color=INK, linewidth=1.2),
                   boxprops=dict(facecolor=color, edgecolor=color, alpha=0.85),
                   whiskerprops=dict(color=color, linewidth=1.2), capprops=dict(color=color, linewidth=1.2))
        ax.plot([], [], color=color, linewidth=6, label=name)
    ax.set_xticks(range(len(periods)), [str(p) for p in periods])
    ax.set_xlabel("Período de envio (ms)")
    ax.set_ylabel("RTT (ms)")
    ax.set_ylim(bottom=0)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    fig.savefig(out)
    plt.close(fig)


def fig_long(runs_dir, out):
    path = sorted(glob.glob(os.path.join(runs_dir, "LONG_*.csv")))[-1]
    rtt, _, fps = read_run(path)
    win = 60.0
    buckets = {}
    for t, v in rtt:
        buckets.setdefault(int(t // win), []).append(v)
    xs, med, p99 = [], [], []
    for k in sorted(buckets):
        s = sorted(buckets[k])
        xs.append((k + 0.5) * win / 60)
        med.append(s[len(s) // 2])
        p99.append(s[min(len(s) - 1, int(0.99 * len(s)))])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.3, 3.4), sharex=True, gridspec_kw=dict(height_ratios=[1.4, 1]))
    a1.plot(xs, p99, color=ORANGE, linewidth=1.2, label="P99")
    a1.plot(xs, med, color=BLUE, linewidth=1.6, label="Mediana")
    a1.set_ylabel("RTT por minuto (ms)")
    a1.set_ylim(bottom=0)
    a1.legend(loc="upper left", ncol=2)
    a2.plot([t / 60 for t, _ in fps], [f for _, f in fps], color=INK2, linewidth=0.6)
    a2.set_ylabel("FPS do Godot")
    a2.set_xlabel("Tempo de execução (min)")
    a2.set_ylim(bottom=0)
    fig.align_ylabels()
    fig.savefig(out)
    plt.close(fig)


def fig_joint_error(runs_dir, out, pattern="T2_P20_R01_*.csv", t_max=40.0):
    path = sorted(glob.glob(os.path.join(runs_dir, pattern)))[0]
    _, err, _ = read_run(path)
    err = [e for e in err if e[0] <= t_max]
    fig, axes = plt.subplots(6, 1, figsize=(6.3, 3.8), sharex=True, sharey=True)
    for j, ax in enumerate(axes):
        ax.plot([e[0] for e in err], [e[1][j] for e in err], color=BLUE, linewidth=0.9)
        ax.text(1.0, 0.5, f"A{j + 1}", transform=ax.transAxes, ha="left", va="center", color=INK)
        ax.tick_params(labelsize=7)
    axes[3].set_ylabel("Erro angular CLP - Godot (graus)")
    axes[-1].set_xlabel("Tempo (s)")
    fig.savefig(out)
    plt.close(fig)
    return os.path.basename(path)


def main():
    runs_dir, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    fig_rtt_boxplot(runs_dir, os.path.join(out_dir, "fig_rtt_periodo.png"))
    fig_long(runs_dir, os.path.join(out_dir, "fig_execucao_longa.png"))
    used = fig_joint_error(runs_dir, os.path.join(out_dir, "fig_erro_juntas.png"))
    print("ok; erro por junta de", used)


if __name__ == "__main__":
    main()
