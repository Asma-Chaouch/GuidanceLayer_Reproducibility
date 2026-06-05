import re
from pathlib import Path

# Dossier contenant les fichiers
folder_path = Path(".")

LOADS = ["NORMAL_LOAD", "HIGH_LOAD", "BURST"]


def mean(values):
    return sum(values) / len(values) if values else 0.0


def read_recap_files(load_name):
    """
    Lit tous les fichiers ReCaP pour une condition de charge donnée.
    Exemple: *NORMAL_LOAD*_recap.txt

    Règles:
    - ignore les nodes
    - garde seulement les Pods
    - sépare les pods initiaux des pods ai-edited
    - ReCaP seul = pods initiaux uniquement
    - ai-edited = pods recréés par RefINe, ajoutés au temps RefINe
    """
    initial_recap_values = []
    ai_edited_values = []
    files_read = []

    pattern = f"*{load_name}*_recap.txt"

    for file_path in sorted(folder_path.glob(pattern)):
        files_read.append(file_path.name)

        with open(file_path, "r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()

                # Ignorer les nodes
                if "kind=Node" in line:
                    continue

                # Garder seulement les pods
                if "kind=Pod" not in line:
                    continue

                match = re.search(r"latency=([0-9.]+)ms", line)
                if not match:
                    continue

                latency = float(match.group(1))

                # Pods recréés par RefINe
                if "namespace=ai-edited-pod" in line:
                    ai_edited_values.append(latency)

                # Pods soumis initialement par le client
                else:
                    initial_recap_values.append(latency)

    return initial_recap_values, ai_edited_values, files_read


def read_rf_files(load_name):
    """
    Lit tous les fichiers RefINe pour une condition de charge donnée.
    Exemple: *NORMAL_LOAD*_refine.txt

    Règles:
    - Si [RF_CLASSIFICATION] est suivi par [TOTAL], on prend TOTAL.
    - Si [RF_CLASSIFICATION] n'a pas de TOTAL, on prend RF_CLASSIFICATION.
    """
    selected_values = []
    total_values = []
    rf_only_values = []

    pods_processed_by_file = {}
    files_read = []

    pattern = f"*{load_name}*_refine.txt"

    for file_path in sorted(folder_path.glob(pattern)):
        files_read.append(file_path.name)
        file_selected_count = 0

        with open(file_path, "r", encoding="utf-8") as file:
            pending_rf_latency = None

            for line in file:
                line = line.strip()

                if line.startswith("[RF_CLASSIFICATION]"):
                    # Si le RF précédent n'a pas eu de TOTAL,
                    # on le compte comme RF only / no valid node
                    if pending_rf_latency is not None:
                        selected_values.append(pending_rf_latency)
                        rf_only_values.append(pending_rf_latency)
                        file_selected_count += 1

                    match = re.search(r"latency=([0-9.]+)", line)
                    if match:
                        pending_rf_latency = float(match.group(1))

                elif line.startswith("[TOTAL]"):
                    match = re.search(r"latency=([0-9.]+)ms", line)
                    if match:
                        total_latency = float(match.group(1))

                        selected_values.append(total_latency)
                        total_values.append(total_latency)
                        file_selected_count += 1

                        pending_rf_latency = None

            # Fin du fichier : dernier RF sans TOTAL
            if pending_rf_latency is not None:
                selected_values.append(pending_rf_latency)
                rf_only_values.append(pending_rf_latency)
                file_selected_count += 1

        pods_processed_by_file[file_path.name] = file_selected_count

    return selected_values, total_values, rf_only_values, pods_processed_by_file, files_read


def print_load_results(load_name):
    print("\n" + "=" * 90)
    print(f"RESULTATS POUR {load_name}")
    print("=" * 90)

    # =========================================================
    # ReCaP initial only + AI-edited separated
    # =========================================================

    initial_recap_values, ai_edited_values, recap_files = read_recap_files(load_name)

    number_recap_files = len(recap_files)

    initial_recap_total = sum(initial_recap_values)
    initial_recap_avg = mean(initial_recap_values)
    initial_recap_pods_per_run = (
        len(initial_recap_values) / number_recap_files
        if number_recap_files > 0
        else 0.0
    )
    initial_recap_total_per_run = (
        initial_recap_total / number_recap_files
        if number_recap_files > 0
        else 0.0
    )

    ai_edited_total = sum(ai_edited_values)
    ai_edited_avg = mean(ai_edited_values)
    ai_edited_pods_per_run = (
        len(ai_edited_values) / number_recap_files
        if number_recap_files > 0
        else 0.0
    )
    ai_edited_total_per_run = (
        ai_edited_total / number_recap_files
        if number_recap_files > 0
        else 0.0
    )

    print("\n--- ReCaP initial only ---")
    print(f"Fichiers ReCaP lus : {number_recap_files}")
    print(f"Nombre total de pods initiaux traités par ReCaP : {len(initial_recap_values)}")
    print(f"Moyenne pods initiaux/run : {initial_recap_pods_per_run:.2f}")
    print(f"Total Initial ReCaP processing time all runs : {initial_recap_total:.3f} ms")
    print(f"Average Initial ReCaP processing time/run : {initial_recap_total_per_run:.3f} ms")
    print(f"Average Initial ReCaP processing time/run : {initial_recap_total_per_run / 1000:.3f} s")
    print(f"Moyenne Initial ReCaP processing time/pod : {initial_recap_avg:.3f} ms")

    print("\n--- AI-edited pods added to RefINe ---")
    print(f"Nombre total de pods ai-edited : {len(ai_edited_values)}")
    print(f"Moyenne pods ai-edited/run : {ai_edited_pods_per_run:.2f}")
    print(f"Total AI-edited processing time all runs : {ai_edited_total:.3f} ms")
    print(f"Average AI-edited processing time/run : {ai_edited_total_per_run:.3f} ms")
    print(f"Average AI-edited processing time/run : {ai_edited_total_per_run / 1000:.3f} s")
    print(f"Moyenne AI-edited processing time/pod : {ai_edited_avg:.3f} ms")

    # =========================================================
    # RefINe RF/TOTAL
    # =========================================================

    rf_values, rf_total_values, rf_only_values, pods_by_file, rf_files = read_rf_files(load_name)

    number_rf_files = len(rf_files)

    rf_total_processing = sum(rf_values)
    rf_avg_processing = mean(rf_values)
    rf_total_per_run = (
        rf_total_processing / number_rf_files
        if number_rf_files > 0
        else 0.0
    )
    avg_pods_rf_per_file = (
        mean(list(pods_by_file.values()))
        if pods_by_file
        else 0.0
    )

    # RefINe final = RF/TOTAL + ai-edited re-admission
    refine_with_ai_total = rf_total_processing + ai_edited_total
    refine_with_ai_total_per_run = (
        refine_with_ai_total / max(number_rf_files, number_recap_files, 1)
    )

    refine_with_ai_avg_per_refined_pod = (
        refine_with_ai_total / len(rf_values)
        if rf_values
        else 0.0
    )

    print("\n--- RefINe RF/TOTAL only ---")
    print(f"Fichiers RefINe lus : {number_rf_files}")
    print(f"Nombre total de pods traités par RefINe : {len(rf_values)}")
    print(f"Moyenne du nombre de pods traités par RefINe/run : {avg_pods_rf_per_file:.2f}")
    print(f"Nombre de pods avec TOTAL : {len(rf_total_values)}")
    print(f"Nombre de pods RF only / no valid node : {len(rf_only_values)}")
    print(f"Total RefINe RF/TOTAL processing time all runs : {rf_total_processing:.3f} ms")
    print(f"Average RefINe RF/TOTAL processing time/run : {rf_total_per_run:.3f} ms")
    print(f"Average RefINe RF/TOTAL processing time/run : {rf_total_per_run / 1000:.3f} s")
    print(f"Moyenne RefINe RF/TOTAL processing time/pod : {rf_avg_processing:.3f} ms")

    if rf_total_values:
        print(f"Moyenne des pods avec TOTAL : {mean(rf_total_values):.3f} ms")

    if rf_only_values:
        print(f"Moyenne RF only / no valid node : {mean(rf_only_values):.3f} ms")

    print("\n--- RefINe including AI-edited re-admission ---")
    print(f"Total RefINe + AI-edited processing time all runs : {refine_with_ai_total:.3f} ms")
    print(f"Average RefINe + AI-edited processing time/run : {refine_with_ai_total_per_run:.3f} ms")
    print(f"Average RefINe + AI-edited processing time/run : {refine_with_ai_total_per_run / 1000:.3f} s")
    print(f"Average RefINe + AI-edited time/refined pod : {refine_with_ai_avg_per_refined_pod:.3f} ms")

    # =========================================================
    # ReCaP + RefINe combined
    # ReCaP initial only + RefINe RF/TOTAL + AI-edited
    # =========================================================

    combined_total = initial_recap_total + rf_total_processing + ai_edited_total
    number_runs = max(number_recap_files, number_rf_files, 1)
    combined_total_per_run = combined_total / number_runs

    print("\n--- ReCaP + RefINe combined ---")
    print(f"Total ReCaP+RefINe processing time all runs : {combined_total:.3f} ms")
    print(f"Total ReCaP+RefINe processing time all runs : {combined_total / 1000:.3f} s")
    print(f"Average ReCaP+RefINe processing time/run : {combined_total_per_run:.3f} ms")
    print(f"Average ReCaP+RefINe processing time/run : {combined_total_per_run / 1000:.3f} s")

    if initial_recap_pods_per_run > 0:
        refine_percentage_initial = (avg_pods_rf_per_file / initial_recap_pods_per_run) * 100
        print(f"Pourcentage de pods initiaux traités par RefINe : {refine_percentage_initial:.2f}%")

    # =========================================================
    # Summary for LaTeX
    # =========================================================

    print("\n--- Ligne résumé pour tableau LaTeX ---")
    print(f"{load_name}")
    print(f"Initial ReCaP pods/run = {initial_recap_pods_per_run:.1f}")
    print(f"AI-edited pods/run = {ai_edited_pods_per_run:.1f}")
    print(f"RefINe processed pods/run = {avg_pods_rf_per_file:.1f}")
    print(f"Initial ReCaP avg time/pod = {initial_recap_avg:.3f} ms")
    print(f"AI-edited avg time/pod = {ai_edited_avg:.3f} ms")
    print(f"RefINe RF/TOTAL avg time/pod = {rf_avg_processing:.3f} ms")
    print(f"RefINe + AI-edited avg time/refined pod = {refine_with_ai_avg_per_refined_pod:.3f} ms")
    print(f"Initial ReCaP time/run = {initial_recap_total_per_run / 1000:.3f} s")
    print(f"AI-edited time/run = {ai_edited_total_per_run / 1000:.3f} s")
    print(f"RefINe RF/TOTAL time/run = {rf_total_per_run / 1000:.3f} s")
    print(f"RefINe + AI-edited time/run = {refine_with_ai_total_per_run / 1000:.3f} s")
    print(f"ReCaP+RefINe total time/run = {combined_total_per_run / 1000:.3f} s")


for load in LOADS:
    print_load_results(load)