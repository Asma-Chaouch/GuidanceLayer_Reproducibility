import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


BASE_PATH = "../../"

plt.rcParams["font.family"] = "Times New Roman"

strategies = [
    "ReCaP/Strategy_1_Baseline",
    "ReCaP/Strategy_4_AD",
    "RefINe/RefINe",
    "RefINe/ReCaP+RefINe",
]
strategy_labels = {
    "ReCaP/Strategy_1_Baseline": "Baseline",
    "ReCaP/Strategy_4_AD":       "ReCaP",
    "RefINe/RefINe":             "RefINe",
    "RefINe/ReCaP+RefINe":       "ReCaP+RefINe",
}

loads = ["BURST", "HIGH_LOAD", "NORMAL_LOAD"]
load_labels = {"BURST": "Burst", "HIGH_LOAD": "High Load", "NORMAL_LOAD": "Normal Load"}

csv_cols = ["timestamp", "namespace", "pod", "workload", "cpu_pod", "mem_pod", "node", "status"]

# Colors
C_BLUE   = "#6F8FB8"
C_ORANGE = "#D97A6A"
C_GREEN  = "#7EAD92"

load_colors = {"BURST": C_BLUE, "HIGH_LOAD": C_ORANGE, "NORMAL_LOAD": C_GREEN}
EDGE = "white"
GRID = "#D0DCE8"

node_capacities = {
    "node-gp-1": (32, 128),
    **{f"node-co-{i}": (32, 64)  for i in range(1, 11)},
    **{f"node-co-{i}": (48, 96)  for i in range(11, 21)},
    "node-mo-1": (32, 256),
    "node-mo-2": (48, 384),
    "node-mo-3": (96, 768),
    **{f"node-hpc-{i}": (96, 192) for i in range(1, 6)},
}
total_cpu = sum(v[0] for v in node_capacities.values())
total_mem = sum(v[1] for v in node_capacities.values())



def load_result(strategy, load):
    folder = os.path.join(BASE_PATH, strategy)
    if not os.path.exists(folder):
        return None

    files = [
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.endswith(".csv") and load in f.upper()
    ]
    if not files:
        return None

    records = []
    for path in files:
        try:
            df = pd.read_csv(path, usecols=csv_cols)
        except Exception:
            continue
        if df.empty:
            continue

        df["status"]  = df["status"].astype(str).str.strip().str.upper()
        df["cpu_pod"] = pd.to_numeric(df["cpu_pod"], errors="coerce").fillna(0)
        df["mem_pod"] = pd.to_numeric(df["mem_pod"], errors="coerce").fillna(0)

        n = len(df)
        running = df["status"].eq("RUNNING").sum()
        pending = df["status"].eq("PENDING").sum()

        active = df[df["status"] != "PENDING"]
        node_use = (
            pd.DataFrame(index=node_capacities)
            .join(active.groupby("node")[["cpu_pod", "mem_pod"]].sum())
            .fillna(0)
            .reset_index()
            .rename(columns={"index": "node"})
        )
        node_use["cpu_pct"] = node_use.apply(lambda r: r["cpu_pod"] * 100 / node_capacities[r["node"]][0], axis=1)
        node_use["mem_pct"] = node_use.apply(lambda r: r["mem_pod"] * 100 / node_capacities[r["node"]][1], axis=1)

        lc = node_use.loc[node_use["cpu_pct"].idxmin()]
        lm = node_use.loc[node_use["mem_pct"].idxmin()]

        records.append({
            "cpu_cluster":         active["cpu_pod"].sum() * 100 / total_cpu,
            "mem_cluster":         active["mem_pod"].sum() * 100 / total_mem,
            "least_cpu_node_cpu":  lc["cpu_pct"],
            "least_cpu_node_mem":  lc["mem_pct"],
            "least_mem_node_cpu":  lm["cpu_pct"],
            "least_mem_node_mem":  lm["mem_pct"],
            "running_pct":         running * 100 / n,
            "pending_pct":         pending * 100 / n,
            "running_n":           running,
            "pending_n":           pending,
        })

    if not records:
        return None
    return {k: np.mean([r[k] for r in records]) for k in records[0]}


# Pre-fetch all results
results = {
    s: {l: load_result(s, l) for l in loads}
    for s in strategies
}


# Figures

def style_ax(ax, ylabel, ylim):
    ax.set_ylabel(ylabel, fontweight="bold", fontsize=18, color="black")
    ax.set_ylim(0, ylim)
    ax.set_yticks(np.arange(0, ylim + 1, 20))
    for lbl in ax.get_yticklabels():
        lbl.set_fontweight("bold"); lbl.set_fontsize(14)
    ax.grid(axis="y", linestyle="--", linewidth=0.5, color=GRID, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["left"].set(linewidth=0.5, edgecolor="#BBBBBB")
    ax.spines["bottom"].set(linewidth=1.0, edgecolor="#888888")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def bar_label(ax, x, val):
    if val >= 15:
        ax.text(x, val / 2, f"{val:.1f}%", ha="center", va="center",
                fontsize=12, fontweight="bold", color="black", zorder=4)
    else:
        ax.text(x, val + 2, f"{val:.1f}%", ha="center", va="bottom",
                fontsize=12, fontweight="bold", color="black", zorder=4)


def save(fig, name):
    fig.savefig(f"{name}.png", bbox_inches="tight", dpi=600)
    print(f"Saved: {name}.png")
    plt.close(fig)


def compact_layout(fig, ax, handles, labels, ncol):
    """Common layout for compact (all-strategies) figures."""
    ax.set_xticks([])
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.01),
               ncol=ncol, frameon=True, prop={"weight": "bold", "size": 13})
    fig.subplots_adjust(left=0.08, right=0.98, top=0.90, bottom=0.22)


def add_separators_and_labels(ax, strategy_spacing):
    for i, s in enumerate(strategies):
        cx = i * strategy_spacing
        ax.text(cx, -10, strategy_labels[s], ha="center", va="bottom",
                fontsize=11, fontweight="bold", color="black", clip_on=False)
        if i > 0:
            ax.axvline(cx - strategy_spacing / 2, color="#AAAAAA",
                       linestyle="--", linewidth=0.7, zorder=1)



# FIGURE CPU / MEMORY CLUSTER UTILISATION 


def plot_metric(metric_key, ylabel, ylim, filename):
    BAR_W, LOAD_SP, STRAT_SP = 1.2, 1.3, 5.0
    load_positions = [-LOAD_SP, 0, LOAD_SP]
    fig, ax = plt.subplots(figsize=(10.2, 5.2), dpi=160)
    handles = {}

    for i, s in enumerate(strategies):
        cx = i * STRAT_SP
        for j, l in enumerate(loads):
            r = results[s][l]
            if r is None:
                continue
            val = r[metric_key]
            x   = cx + load_positions[j]
            bar = ax.bar(x, val, width=BAR_W, color=load_colors[l],
                         edgecolor=EDGE, linewidth=0.8, zorder=3)
            handles.setdefault(load_labels[l], bar[0])
            bar_label(ax, x, val)
            ax.text(x, -1.5, load_labels[l], ha="center", va="top",
                    fontsize=6.5, fontweight="bold", color="black", clip_on=False)

    add_separators_and_labels(ax, STRAT_SP)
    style_ax(ax, ylabel, ylim)
    ax.set_xlim(-STRAT_SP / 2, (len(strategies) - 1) * STRAT_SP + STRAT_SP / 2)

    order = ["Burst", "High Load", "Normal Load"]
    compact_layout(fig, ax,
                   [handles[k] for k in order if k in handles],
                   [k for k in order if k in handles], ncol=3)
    save(fig, filename)



# FIGURE RUNNING / PENDING PODS


def plot_running_pending():
    BAR_W, LOAD_SP, STRAT_SP = 1.2, 1.3, 5.0
    load_positions = [-LOAD_SP, 0, LOAD_SP]
    fig, ax = plt.subplots(figsize=(10.2, 5.2), dpi=160)
    handles = {}

    for i, s in enumerate(strategies):
        cx = i * STRAT_SP
        for j, l in enumerate(loads):
            r = results[s][l]
            if r is None:
                continue
            x      = cx + load_positions[j]
            bottom = 0

            for key, n_key, color, label in [
                ("running_pct", "running_n", C_GREEN,  "Running"),
                ("pending_pct", "pending_n", C_ORANGE, "Pending"),
            ]:
                pct = r[key]
                if pct <= 0:
                    continue
                bar = ax.bar(x, pct, width=BAR_W, bottom=bottom,
                             color=color, edgecolor=EDGE, linewidth=0.8, zorder=3)
                handles.setdefault(label, bar[0])
                ax.text(x, bottom + pct / 2,
                        f"{pct:.1f}%\n{int(round(r[n_key]))} pods",
                        ha="center", va="center", fontsize=10.5,
                        fontweight="bold", color="black", zorder=4)
                bottom += pct

            ax.text(x, -1.5, load_labels[l], ha="center", va="top",
                    fontsize=6.5, fontweight="bold", color="black", clip_on=False)

    add_separators_and_labels(ax, STRAT_SP)
    style_ax(ax, "Pod Status (%)", 120)
    ax.set_xlim(-STRAT_SP / 2, (len(strategies) - 1) * STRAT_SP + STRAT_SP / 2)

    order = ["Running", "Pending"]
    compact_layout(fig, ax,
                   [handles[k] for k in order if k in handles],
                   [k for k in order if k in handles], ncol=2)
    save(fig, "Running_Pending")



# FIGURES LEAST-USED NODE (1 fig per load)


def plot_least_node_by_load(cpu_key, mem_key, ylabel, ylim, prefix):
    for load in loads:
        fig, ax = plt.subplots(figsize=(6.9, 4.3), dpi=160)

        cpu_vals = [results[s][load][cpu_key] if results[s][load] else np.nan for s in strategies]
        mem_vals = [results[s][load][mem_key] if results[s][load] else np.nan for s in strategies]

        xs = np.arange(len(strategies))
        b_cpu = ax.bar(xs - 0.21, cpu_vals, width=0.38, color=C_BLUE,
                       edgecolor=EDGE, linewidth=0.8, label="CPU", zorder=3)
        b_mem = ax.bar(xs + 0.21, mem_vals, width=0.38, color=C_ORANGE,
                       edgecolor=EDGE, linewidth=0.8, label="Memory", zorder=3)

        for x, v in zip(xs - 0.21, cpu_vals):
            if not np.isnan(v): bar_label(ax, x, v)
        for x, v in zip(xs + 0.21, mem_vals):
            if not np.isnan(v): bar_label(ax, x, v)

        ax.set_xticks(xs)
        ax.set_xticklabels([strategy_labels[s] for s in strategies],
                           fontsize=13, fontweight="bold", color="black")
        style_ax(ax, ylabel, ylim)
        fig.legend([b_cpu[0], b_mem[0]], ["CPU", "Memory"],
                   loc="lower center", bbox_to_anchor=(0.5, 0.01),
                   ncol=2, frameon=True, prop={"weight": "bold", "size": 12})
        fig.subplots_adjust(left=0.12, right=0.98, top=0.94, bottom=0.22)
        save(fig, f"{prefix}_{load}")


# Fig 1 — CPU cluster utilisation
plot_metric("cpu_cluster", "CPU Utilisation (%)", 120, "CPU_Utilisation")

# Fig 2 — Memory cluster utilisation
plot_metric("mem_cluster", "Memory Utilisation (%)", 120, "Memory_Utilisation")

# Fig 3 — Running / Pending pods (stacked)
plot_running_pending()

# Figs 4-6 — Least-CPU node (one per load)
plot_least_node_by_load("least_cpu_node_cpu", "least_cpu_node_mem",
                        "Least-CPU Node Utilisation (%)", 140, "Least_CPU_Node")

# Figs 7-9 — Least-Memory node (one per load)
plot_least_node_by_load("least_mem_node_cpu", "least_mem_node_mem",
                        "Least-Memory Node Utilisation (%)", 140, "Least_MEM_Node")