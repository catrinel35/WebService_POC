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

COLORS = {
    "XMLRPC":      "#E07B39",
    "SOAP_Secure": "#1A5276",  # SOAP Secure - albastru inchis
    "SOAP":        "#5B8DB8",  # SOAP simplu - albastru deschis
    "REST":        "#4CAF7D",
    "GraphQL":     "#9B59B6",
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
    fig, ax = plt.subplots(figsize=(14, 6))
    protocols = df["protocol"].unique()
    x      = np.arange(len(protocols))
    means  = df.groupby("protocol")["latency_ms"].mean()
    stds   = df.groupby("protocol")["latency_ms"].std()
    colors = [get_color(p) for p in protocols]

    bars = ax.bar(x, means[protocols], yerr=stds[protocols],
                  color=colors, capsize=4, edgecolor="white", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(protocols, rotation=35, ha="right", fontsize=8)
    ax.set_ylabel("Latenta medie (ms)", fontsize=11)
    ax.set_title("Latenta medie per protocol si operatie", fontsize=13, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    for bar, val in zip(bars, means[protocols]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f"{val:.1f}", ha="center", va="bottom", fontsize=7)

    legend_patches = [mpatches.Patch(color=c, label=k) for k, c in COLORS.items()]
    ax.legend(handles=legend_patches, title="Protocol", loc="upper left")
    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "01_latency_avg.png")
    plt.savefig(path, dpi=150)
    print(f"Salvat: {path}")
    plt.close()

def plot_soap_security_overhead(df):
    """Grafic special: SOAP vs SOAP_Secure per test — overhead-ul securitatii."""
    fig, ax = plt.subplots(figsize=(10, 6))

    tests = ["add", "products", "echo"]
    x = np.arange(len(tests))
    width = 0.35

    soap_means = []
    sec_means  = []
    for t in tests:
        soap_data = df[df["protocol"] == f"SOAP_{t}"]["latency_ms"]
        sec_data  = df[df["protocol"] == f"SOAP_Secure_{t}"]["latency_ms"]
        soap_means.append(soap_data.mean() if not soap_data.empty else 0)
        sec_means.append(sec_data.mean()   if not sec_data.empty  else 0)

    bars1 = ax.bar(x - width/2, soap_means, width, label="SOAP (fara securitate)",
                   color=COLORS["SOAP"], edgecolor="white")
    bars2 = ax.bar(x + width/2, sec_means,  width, label="SOAP + WS-Security",
                   color=COLORS["SOAP_Secure"], edgecolor="white")

    # overhead % deasupra barelor secure
    for b1, b2, s, se in zip(bars1, bars2, soap_means, sec_means):
        if s > 0:
            overhead = ((se - s) / s) * 100
            ax.text(b2.get_x() + b2.get_width()/2, b2.get_height() + 0.2,
                    f"+{overhead:.0f}%", ha="center", va="bottom",
                    fontsize=9, color=COLORS["SOAP_Secure"], fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(["ADD", "GET_PRODUCTS", "ECHO"], fontsize=11)
    ax.set_ylabel("Latenta medie (ms)", fontsize=11)
    ax.set_title("Overhead WS-Security: SOAP vs SOAP + Securitate\n(% = crestere latenta datorata securitatii)",
                 fontsize=12, fontweight="bold")
    ax.legend(fontsize=10)
    ax.yaxis.grid(True, linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "02_soap_security_overhead.png")
    plt.savefig(path, dpi=150)
    print(f"Salvat: {path}")
    plt.close()

def plot_latency_boxplot(df):
    tests = {
        "ADD":      [p for p in df["protocol"].unique() if p.endswith("_add")],
        "PRODUCTS": [p for p in df["protocol"].unique() if p.endswith("_products")],
        "ECHO":     [p for p in df["protocol"].unique() if p.endswith("_echo")],
    }
    fig, axes = plt.subplots(1, 3, figsize=(16, 6), sharey=False)
    for ax, (test_name, protos) in zip(axes, tests.items()):
        data   = [df[df["protocol"] == p]["latency_ms"].values for p in protos]
        colors = [get_color(p) for p in protos]
        bp = ax.boxplot(data, patch_artist=True, labels=protos)
        for patch, color in zip(bp["boxes"], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)
        ax.set_title(f"Test: {test_name}", fontsize=11, fontweight="bold")
        ax.set_ylabel("Latenta (ms)" if ax == axes[0] else "")
        ax.set_xticklabels(protos, rotation=25, ha="right", fontsize=7)
        ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    fig.suptitle("Distributia latentei per test", fontsize=13, fontweight="bold")
    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "03_latency_boxplot.png")
    plt.savefig(path, dpi=150)
    print(f"Salvat: {path}")
    plt.close()

def plot_throughput(df):
    fig, ax = plt.subplots(figsize=(14, 5))
    protocols = df["protocol"].unique()
    means     = df.groupby("protocol")["latency_ms"].mean()
    throughput = (1000 / means).round(2)
    colors     = [get_color(p) for p in protocols]
    x = np.arange(len(protocols))
    bars = ax.bar(x, throughput[protocols], color=colors, edgecolor="white")
    ax.set_xticks(x)
    ax.set_xticklabels(protocols, rotation=35, ha="right", fontsize=8)
    ax.set_ylabel("Throughput estimat (req/s)", fontsize=11)
    ax.set_title("Throughput estimat per protocol", fontsize=13, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)
    for bar, val in zip(bars, throughput[protocols]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f"{val:.0f}", ha="center", va="bottom", fontsize=7)
    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "04_throughput.png")
    plt.savefig(path, dpi=150)
    print(f"Salvat: {path}")
    plt.close()

def plot_cpu_usage(df):
    fig, ax = plt.subplots(figsize=(14, 5))
    protocols = df["protocol"].unique()
    means  = df.groupby("protocol")["cpu_pct"].mean()
    colors = [get_color(p) for p in protocols]
    x = np.arange(len(protocols))
    ax.bar(x, means[protocols], color=colors, edgecolor="white")
    ax.set_xticks(x)
    ax.set_xticklabels(protocols, rotation=35, ha="right", fontsize=8)
    ax.set_ylabel("CPU medie (%)", fontsize=11)
    ax.set_title("Utilizare CPU medie per protocol", fontsize=13, fontweight="bold")
    ax.yaxis.grid(True, linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)
    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "05_cpu_usage.png")
    plt.savefig(path, dpi=150)
    print(f"Salvat: {path}")
    plt.close()

def print_summary_table(df):
    print("\n" + "="*72)
    print(f"{'Protocol':<25} {'Avg lat':>9} {'Std':>7} {'Min':>7} {'Max':>7} {'CPU%':>7}")
    print("="*72)
    for proto in sorted(df["protocol"].unique()):
        sub = df[df["protocol"] == proto]
        lat = sub["latency_ms"]
        cpu = sub["cpu_pct"]
        print(f"{proto:<25} {lat.mean():>9.2f} {lat.std():>7.2f} {lat.min():>7.2f} {lat.max():>7.2f} {cpu.mean():>7.2f}")
    print("="*72)

if __name__ == "__main__":
    print("Generez grafice...\n")
    df = load_data()
    plot_avg_latency(df)
    plot_soap_security_overhead(df)
    plot_latency_boxplot(df)
    plot_throughput(df)
    plot_cpu_usage(df)
    print_summary_table(df)
    print("\nToate graficele salvate in results/")
