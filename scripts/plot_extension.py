"""Plot Figure R1 from retained observations (requires matplotlib).

Run from any directory: python scripts/plot_extension.py
This reads results only; it does not rerun or alter the experiments.
"""
import csv
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]


def main():
    with (ROOT / "results/extension/noise/raw_results.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 144:
        raise ValueError("Expected the recorded 144-execution matrix")
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
        "font.size": 11, "axes.labelsize": 11, "svg.fonttype": "none",
        "pdf.fonttype": 42, "hatch.linewidth": 0.6,
    })
    fig, ax = plt.subplots(figsize=(6.6, 3.35), layout="constrained")
    width = 0.31
    for mode, shift, color, hatch, label in [
        ("A", -width / 2, "#0072B2", "", "A (natural)"),
        ("B", width / 2, "#E69F00", "///", "B (forced main block)"),
    ]:
        means, deviations = [], []
        for noise in ("none", "blocked", "runnable"):
            rates = []
            for run in ("1", "2", "3"):
                cell = [r for r in rows if
                        (r["mode"], r["noise"], r["run"]) == (mode, noise, run)]
                if len(cell) != 8 or len({r["case"] for r in cell}) != 8:
                    raise ValueError(f"Incomplete repetition: {mode}/{noise}/{run}")
                rates.append(100 * sum(r["verdict"] == "detected" for r in cell) / 8)
            means.append(statistics.mean(rates))
            deviations.append(statistics.stdev(rates))
            print(f"{mode}/{noise}: {means[-1]:.2f}% +/- {deviations[-1]:.2f} pp")
        bars = ax.bar([x + shift for x in range(3)], means, width,
                      yerr=deviations, capsize=3, color=color, hatch=hatch,
                      edgecolor="#252525", linewidth=0.65, label=label, zorder=3)
        for bar, mean in zip(bars, means):
            ax.annotate(f"{mean:.1f}%", (bar.get_x() + width / 2, mean),
                        xytext=(0, 5), textcoords="offset points",
                        ha="center", va="bottom", fontsize=10)
    ax.set_ylim(0, 105)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.set_ylabel("Detected cases (%)")
    ax.set_xlabel("Background-goroutine condition")
    ax.set_xticks(range(3), ["none\n(no added goroutines)",
                               "blocked\n(8 added goroutines)",
                               "runnable\n(8 added goroutines)"])
    ax.grid(axis="y", color="#dddddd", linewidth=0.6, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.19), ncols=2,
              frameon=False, fontsize=10)
    dest = ROOT / "report/figures"
    dest.mkdir(parents=True, exist_ok=True)
    for extension in ("svg", "pdf", "png"):
        fig.savefig(dest / f"extension_noise.{extension}", dpi=240,
                    metadata={"Creator": "scripts/plot_extension.py"}
                    if extension == "pdf" else None)
    plt.close(fig)


if __name__ == "__main__":
    main()
