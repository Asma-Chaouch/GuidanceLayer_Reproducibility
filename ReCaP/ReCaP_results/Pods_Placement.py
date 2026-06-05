import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


# =========================================================
# 1. CONFIGURATION GENERALE
# =========================================================

BASE_PATH = "../"

strategies = [
    "Strategy_1_Baseline",
    "Strategy_2_RD",
    "Strategy_3_TD",
    "Strategy_4_AD"
]

strategy_labels = {
    "Strategy_1_Baseline": "Baseline",
    "Strategy_2_RD": "RD",
    "Strategy_3_TD": "TD",
    "Strategy_4_AD": "AD"
}

loads = ["BURST", "HIGH_LOAD", "NORMAL_LOAD"]

load_labels = {
    "BURST": "Burst",
    "HIGH_LOAD": "High Load",
    "NORMAL_LOAD": "Normal Load"
}

feasible_color = "#7EAD92"
infeasible_color = "#D97A6A"
pending_color = "#6F8FB8"

edge_color = "white"
grid_color = "#D0DCE8"

load_spacing = 1.3
strategy_spacing = 5.0
load_positions = [-load_spacing, 0, load_spacing]
bar_width = 1.2


# =========================================================
# 2. CALCULS
# =========================================================

results = {}

for strategy in strategies:

    strategy_folder = os.path.join(BASE_PATH, strategy)
    results[strategy] = {}

    if not os.path.exists(strategy_folder):
        print("Missing folder:", strategy_folder)
        continue

    for load in loads:

        files = []

        for file_name in os.listdir(strategy_folder):
            if file_name.endswith(".csv") and load in file_name.upper():
                files.append(os.path.join(strategy_folder, file_name))

        if len(files) == 0:
            print("No files for:", strategy, load)
            continue

        feasible_list = []
        infeasible_list = []
        pending_list = []
        total_pods = 0

        for file in files:

            df = pd.read_csv(file)
            df.columns = df.columns.str.strip()

            total_pods = len(df)

            if total_pods == 0:
                continue

            status = df["status"].astype(str).str.strip().str.upper()

            if "valid" in df.columns:
                df["valid"] = pd.to_numeric(df["valid"], errors="coerce")
                feasible = (df["valid"] == 1).sum()
            else:
                feasible = status.eq("RUNNING").sum()

            pending = status.eq("PENDING").sum()
            infeasible = total_pods - feasible - pending

            feasible_list.append(feasible)
            infeasible_list.append(max(infeasible, 0))
            pending_list.append(pending)

        if len(feasible_list) == 0:
            continue

        feasible_number = np.mean(feasible_list)
        infeasible_number = np.mean(infeasible_list)
        pending_number = np.mean(pending_list)

        results[strategy][load] = {
            "feasible_number": feasible_number,
            "infeasible_number": infeasible_number,
            "pending_number": pending_number,

            "feasible_percent": feasible_number * 100 / total_pods,
            "infeasible_percent": infeasible_number * 100 / total_pods,
            "pending_percent": pending_number * 100 / total_pods,
        }


plt.rcParams["font.family"] = "Times New Roman"

fig, ax = plt.subplots(figsize=(10.2, 5.2), dpi=160)

legend_handles = {}




for i, strategy in enumerate(strategies):

    strategy_center = i * strategy_spacing

    for j, load in enumerate(loads):

        if load not in results[strategy]:
            continue

        result = results[strategy][load]

        x = strategy_center + load_positions[j]
        bottom = 0

        if result["infeasible_percent"] > 0:

            infeasible_percent = result["infeasible_percent"]
            infeasible_number = result["infeasible_number"]

            bar = ax.bar(
                x,
                infeasible_percent,
                width=bar_width,
                bottom=bottom,
                color=infeasible_color,
                edgecolor=edge_color,
                linewidth=0.8,
                label="Infeasible",
                zorder=3
            )

            if "Infeasible" not in legend_handles:
                legend_handles["Infeasible"] = bar[0]

            ax.text(
                x,
                bottom + infeasible_percent / 2,
                f"{infeasible_percent:.1f}%\n{int(round(infeasible_number))} pods",
                ha="center",
                va="center",
                fontsize=10.5,
                fontweight='bold',
                color="black",
                zorder=4
            )

            bottom += infeasible_percent

        if result["pending_percent"] > 0:

            pending_percent = result["pending_percent"]
            pending_number = result["pending_number"]

            bar = ax.bar(
                x,
                pending_percent,
                width=bar_width,
                bottom=bottom,
                color=pending_color,
                edgecolor=edge_color,
                linewidth=0.8,
                label="Pending",
                zorder=3
            )

            if "Pending" not in legend_handles:
                legend_handles["Pending"] = bar[0]

            ax.text(
                x,
                bottom + pending_percent / 2,
                f"{pending_percent:.1f}%\n{int(round(pending_number))} pods",
                ha="center",
                va="center",
                fontsize=10.5,
                fontweight='bold',
                color="black",
                zorder=4
            )

            bottom += pending_percent

        if result["feasible_percent"] > 0:

            feasible_percent = result["feasible_percent"]
            feasible_number = result["feasible_number"]

            bar = ax.bar(
                x,
                feasible_percent,
                width=bar_width,
                bottom=bottom,
                color=feasible_color,
                edgecolor=edge_color,
                linewidth=0.8,
                label="Feasible",
                zorder=3
            )

            if "Feasible" not in legend_handles:
                legend_handles["Feasible"] = bar[0]

            ax.text(
                x,
                bottom + feasible_percent / 2,
                f"{feasible_percent:.1f}%\n{int(round(feasible_number))} pods",
                ha="center",
                fontsize=10.5,
                fontweight='bold',
                color="black",
                zorder=4
            )

            bottom += feasible_percent

        # Load label
        ax.text(
            x,
            -1.5,
            load_labels[load],
            ha="center",
            va="top",
            fontsize=6.5,
            fontweight="bold",
            color="black",
            clip_on=False
        )

    # Strategy label
    ax.text(
        strategy_center,
        -10,
        strategy_labels[strategy],
        ha="center",
        va="bottom",
        fontsize=11,
        fontweight="bold",
        color="black",
        clip_on=False
    )

    # Separator between strategies
    if i > 0:
        separator_x = strategy_center - strategy_spacing / 2

        ax.axvline(
            separator_x,
            color="#AAAAAA",
            linestyle="--",
            linewidth=0.7,
            zorder=1
        )


# =========================================================
# 5. STYLE FINAL ET SAUVEGARDE
# =========================================================

ax.set_ylabel(
    "Pod placement outcome (%)",
    fontweight="bold",
    fontsize=12,
    color="black"
)

ax.set_ylim(0, 105)
ax.set_xticks([])
ax.set_yticks(np.arange(0, 101, 20))
for label in ax.get_yticklabels():
    label.set_fontweight("bold")
ax.grid(
    axis="y",
    linestyle="--",
    linewidth=0.5,
    color=grid_color,
    zorder=0
)



ax.spines["left"].set_linewidth(0.5)

ax.spines["left"].set_edgecolor("#BBBBBB")

ax.spines["bottom"].set_linewidth(1.0)

ax.spines["bottom"].set_edgecolor("#888888")

ax.spines["top"].set_visible(False)

ax.spines["right"].set_visible(False)

x_min = -strategy_spacing / 2
x_max = (len(strategies) - 1) * strategy_spacing + strategy_spacing / 2

ax.set_xlim(x_min, x_max)


# =========================================================
# LEGEND SANS PATCH
# =========================================================

legend_order = ["Feasible", "Infeasible", "Pending"]

legend_handles_ordered = [
    legend_handles[label]
    for label in legend_order
    if label in legend_handles
]

legend_labels_ordered = [
    label
    for label in legend_order
    if label in legend_handles
]

fig.legend(
    legend_handles_ordered,
    legend_labels_ordered,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.01),
    ncol=3,
    frameon=True
)



# SAVE FIGURE


fig.subplots_adjust(
    left=0.08,
    right=0.98,
    top=0.90,
    bottom=0.22
)


plt.savefig("Pods_Placement.png", bbox_inches="tight", dpi=600)

plt.close()

print("Figure saved: Pods_Placement.png")