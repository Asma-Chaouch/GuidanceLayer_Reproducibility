import re
from pathlib import Path
import numpy as np



base_path        = Path(__file__).resolve().parent
recap_refine_path = base_path.parent / "ReCaP+RefINe"
refine_only_path  = base_path.parent / "RefINe"

LOADS = ["NORMAL_LOAD", "HIGH_LOAD", "BURST"]
LOAD_LABELS = {"NORMAL_LOAD": "Normal Load", "HIGH_LOAD": "High Load", "BURST": "Burst"}


def mean(values):
    return sum(values) / len(values) if values else 0.0


def read_recap(load):
    """ReCaP admission latencies: initial pods and AI-edited re-admissions."""
    initial, ai_edited = [], []
    files = sorted(recap_refine_path.glob(f"*{load}*_recap.txt"))

    for path in files:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if "kind=Node" in line or "kind=Pod" not in line:
                    continue
                m = re.search(r"latency=([0-9.]+)ms", line)
                if not m:
                    continue
                (ai_edited if "namespace=ai-edited-pod" in line else initial).append(float(m.group(1)))

    return initial, ai_edited, len(files)


def read_refine_in_recap(load):
    """RefINe latencies inside ReCaP+RefINe."""
    values, files = [], sorted(recap_refine_path.glob(f"*{load}*_refine.txt"))
    pods_per_file = {}

    for path in files:
        count = 0
        pending = None
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("[RF_CLASSIFICATION]"):
                    if pending is not None:
                        values.append(pending); count += 1
                    m = re.search(r"latency=([0-9.]+)", line)
                    pending = float(m.group(1)) if m else None
                elif line.startswith("[TOTAL]"):
                    m = re.search(r"latency=([0-9.]+)ms", line)
                    if m:
                        values.append(float(m.group(1))); count += 1
                        pending = None
        if pending is not None:
            values.append(pending); count += 1
        pods_per_file[path.name] = count

    return values, pods_per_file, len(files)


def read_refine_only(load):
    """RefINe-only latencies."""
    latencies, totals_per_file, counts_per_file = [], [], []
    for path in sorted(refine_only_path.glob(f"*{load}*.txt")):
        file_lat = [float(m.group(1)) for line in open(path, encoding="utf-8")
                    if (m := re.search(r"latency=([0-9.]+)ms", line))]
        if file_lat:
            latencies.extend(file_lat)
            totals_per_file.append(sum(file_lat))
            counts_per_file.append(len(file_lat))
    return latencies, totals_per_file, counts_per_file


def compute(load):
    initial, ai_edited, n_recap_files = read_recap(load)
    rf_values, pods_by_file, n_rf_files  = read_refine_in_recap(load)
    ro_lat, ro_totals, ro_counts         = read_refine_only(load)

    n = max(n_recap_files, n_rf_files, len(ro_totals), 1)

    # ReCaP alone (initial pods only, excluding AI-edited re-admissions)
    recap_pods_per_run  = round(len(initial) / n_recap_files) if n_recap_files else 0
    recap_total_per_run = sum(initial) / n_recap_files / 1000 if n_recap_files else 0
    recap_avg_per_pod   = mean(initial)

    # RefINe inside ReCaP+RefINe
    refine_pods_per_run  = round(len(rf_values) / n_rf_files) if n_rf_files else 0
    refine_total_per_run = sum(rf_values) / n_rf_files / 1000 if n_rf_files else 0
    refine_avg_per_pod   = mean(rf_values)

    # ReCaP+RefINe total
    recap_refine_total_per_run = (sum(initial) + sum(ai_edited) + sum(rf_values)) / n / 1000

    # RefINe-only
    ro_pods_per_run  = round(mean(ro_counts))
    ro_total_per_run = mean(ro_totals) / 1000
    ro_avg_per_pod   = mean(ro_lat)

    recap_refine_total = (sum(initial) + sum(rf_values)) / n / 1000
    reduction = (ro_total_per_run - recap_refine_total) / ro_total_per_run * 100 if ro_total_per_run > 0 else 0.0

    return {
        "load": load,
        # ReCaP alone
        "recap_pods_per_run":   recap_pods_per_run,
        "recap_total_per_run":  recap_total_per_run,
        "recap_avg_per_pod":    recap_avg_per_pod,
        # ReCaP+RefINe
        "rr_recap_pods_per_run":    recap_pods_per_run,
        "rr_refine_pods_per_run":   refine_pods_per_run,
        "recap_refine_total_per_run": recap_refine_total,
        "recap_refine_avg_per_pod":   mean(initial + rf_values),
        # RefINe-only
        "ro_pods_per_run":  ro_pods_per_run,
        "ro_total_per_run": ro_total_per_run,
        "ro_avg_per_pod":   ro_avg_per_pod,
        # Reduction
        "reduction": reduction,
    }


# =========================================================
# PRINT
# =========================================================

def print_results(r):
    print(f"\n{'='*80}")
    print(f"  {LOAD_LABELS[r['load']]}")
    print(f"{'='*80}")
    print(f"  {'':30s}  {'ReCaP pods/run':>14}  {'RefINe pods/run':>15}  {'Total/run':>10}  {'Avg/pod':>10}")
    print(f"  {'-'*83}")
    print(f"  {'ReCaP alone':30s}  {r['recap_pods_per_run']:>14d}  {'—':>15}  {r['recap_total_per_run']:>9.3f}s  {r['recap_avg_per_pod']:>8.3f}ms")
    print(f"  {'ReCaP+RefINe':30s}  {r['rr_recap_pods_per_run']:>14d}  {r['rr_refine_pods_per_run']:>15d}  {r['recap_refine_total_per_run']:>9.3f}s  {r['recap_refine_avg_per_pod']:>8.3f}ms")
    print(f"  {'RefINe-only':30s}  {'—':>14}  {r['ro_pods_per_run']:>15d}  {r['ro_total_per_run']:>9.3f}s  {r['ro_avg_per_pod']:>8.3f}ms")
    sign = '-' if r['reduction'] >= 0 else '+'
    print(f"\n  Reduction (RefINe-only vs ReCaP+RefINe): {sign}{abs(r['reduction']):.1f}%")


all_results = {}
for load in LOADS:
    r = compute(load)
    all_results[load] = r
    print_results(r)
