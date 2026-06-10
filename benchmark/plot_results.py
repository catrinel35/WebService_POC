"""
Genereaza grafice din rezultatele benchmark-ului.
Rulare: python benchmark/plot_results.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

RESULTS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results", "results.csv")
PLOTS_DIR    = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")

# Culori per protocol (bazat pe prefix)
COLORS = {
    "XMLRPC":  "#E07B39",
    "SOAP":    "#5B8DB8",
    "REST":    "#4CAF7D",
    "GraphQL": "#9B59B6",
}

def get_color(proto_name):
    for key, color in COLORS.items():
        if proto_name.startswith(key):
            return color
    return "#888888"

def load_data():
    if not os.path.exists(RESULTS_FILE):
        print(f"Fisierul {RESULTS_FILE} nu exista. Ruleaza runner.py mai intai.")
        sys.exit(1)
    return pd.read_csv(RESULTS_FILE)

def plot_avg_latency(df):
    """Grafic 1: Latenta medie per protocol si test."""
    fig, ax = plt.subplots(figsize=(12, 6))

    protocols = df["protocol"].unique()
    x      = np.arange(len(protocols))
    means  = df.groupby("protocol")["latency_ms"].mean()
    stds   = df.groupby("protocol")["latency_ms"].std()

    colors = [get_color(p) for p in protocols]
    bars   = ax.bar(x, means[protocols], yerr=stds[protocols],
                    color=colors, capsize=4, edgecolor="white", linewidth=0.8)

    ax.set_xticks(x)
    ax.set_xticklabels(protocols, rotation=30, ha="right", fontsize=9)
    ax.set_ylabel("Latenta medie (ms)", fontsize=11)
    ax.set_title("Latenta medie per protocol si operatie", fontsize=13, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    # valori deasupra barelor
    for bar, mean_val in zip(bars, means[protocols]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                f"{mean_val:.1f}", ha="center", va="bottom", fontsize=8)

    # legenda protocol
    legend_patches = [mpatches.Patch(color=c, label=k) for k, c in COLORS.items()]
    ax.legend(handles=legend_patches, title="Protocol", loc="upper left")

    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "01_latency_avg.png")
    plt.savefig(path, dpi=150)
    print(f"Salvat: {path}")
    plt.close()

def plot_latency_boxplot(df):
    """Grafic 2: Distributia latentei (boxplot)."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 6), sharey=False)

    tests = {
        "ADD":      [p for p in df["protocol"].unique() if "add"      in p.lower()],
        "PRODUCTS": [p for p in df["protocol"].unique() if "products" in p.lower()],
        "ECHO":     [p for p in df["protocol"].unique() if "echo"     in p.lower()],
    }

    for ax, (test_name, protos) in zip(axes, tests.items()):
        data   = [df[df["protocol"] == p]["latency_ms"].values for p in protos]
        colors = [get_color(p) for p in protos]
        bp = ax.boxplot(data, patch_artist=True, labels=protos)
        for patch, color in zip(bp["boxes"], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)
        ax.set_title(f"Test: {test_name}", fontsize=11, fontweight="bold")
        ax.set_ylabel("Latenta (ms)" if ax == axes[0] else "")
        ax.set_xticklabels(protos, rotation=20, ha="right", fontsize=8)
        ax.yaxis.grid(True, linestyle="--", alpha=0.4)

    fig.suptitle("Distributia latentei per test", fontsize=13, fontweight="bold")
    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "02_latency_boxplot.png")
    plt.savefig(path, dpi=150)
    print(f"Salvat: {path}")
    plt.close()

def plot_cpu_usage(df):
    """Grafic 3: Utilizarea CPU medie."""
    fig, ax = plt.subplots(figsize=(12, 5))

    protocols = df["protocol"].unique()
    means  = df.groupby("protocol")["cpu_pct"].mean()
    colors = [get_color(p) for p in protocols]

    x = np.arange(len(protocols))
    ax.bar(x, means[protocols], color=colors, edgecolor="white")
    ax.set_xticks(x)
    ax.set_xticklabels(protocols, rotation=30, ha="right", fontsize=9)
    ax.set_ylabel("CPU medie (%)", fontsize=11)
    ax.set_title("Utilizare CPU medie per protocol", fontsize=13, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "03_cpu_usage.png")
    plt.savefig(path, dpi=150)
    print(f"Salvat: {path}")
    plt.close()

def plot_throughput(df):
    """Grafic 4: Throughput estimat (req/s) per protocol."""
    fig, ax = plt.subplots(figsize=(12, 5))

    protocols = df["protocol"].unique()
    # throughput = 1000 / avg_latency_ms
    means = df.groupby("protocol")["latency_ms"].mean()
    throughput = (1000 / means).round(2)
    colors = [get_color(p) for p in protocols]

    x = np.arange(len(protocols))
    bars = ax.bar(x, throughput[protocols], color=colors, edgecolor="white")
    ax.set_xticks(x)
    ax.set_xticklabels(protocols, rotation=30, ha="right", fontsize=9)
    ax.set_ylabel("Throughput estimat (req/s)", fontsize=11)
    ax.set_title("Throughput estimat per protocol", fontsize=13, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    for bar, val in zip(bars, throughput[protocols]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f"{val:.0f}", ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "04_throughput.png")
    plt.savefig(path, dpi=150)
    print(f"Salvat: {path}")
    plt.close()

def print_summary_table(df):
    print("\n" + "="*70)
    print(f"{'Protocol':<22} {'Avg lat (ms)':>12} {'Std':>8} {'Min':>8} {'Max':>8} {'Avg CPU%':>9}")
    print("="*70)
    for proto in sorted(df["protocol"].unique()):
        sub = df[df["protocol"] == proto]
        lat = sub["latency_ms"]
        cpu = sub["cpu_pct"]
        print(f"{proto:<22} {lat.mean():>12.2f} {lat.std():>8.2f} {lat.min():>8.2f} {lat.max():>8.2f} {cpu.mean():>9.2f}")
    print("="*70)

if __name__ == "__main__":
    print("Generez grafice din rezultate...\n")
    df = load_data()
    plot_avg_latency(df)
    plot_latency_boxplot(df)
    plot_cpu_usage(df)
    plot_throughput(df)
    print_summary_table(df)
    print("\nToate graficele au fost salvate in folderul results/")
