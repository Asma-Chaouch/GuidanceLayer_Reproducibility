import pandas as pd
import matplotlib.pyplot as plt
import sys

# Get command line arguments
input_file = sys.argv[1]   # Input CSV file (e.g., pod_export_result.csv)
output_file = sys.argv[2]  # Output CSV file to save feasibility results (e.g., feasibility_result.csv)


# Load the input CSV into a pandas DataFrame
df = pd.read_csv(input_file)

# Function to evaluate if the pod placement is feasible
def evaluate_row(row):
    pod_name = row['pod']
    node_name = row['node']
    status = row['status']

    # Pod is not placed if status is PENDING, node is "NONE", or node is NaN
    if status == "PENDING" or node_name == "NONE" or pd.isna(node_name):
        return "NONE"

    # Extract prefixes from pod and node names for comparison
    pod_prefix = pod_name.split("-")[1]
    node_prefix = node_name.split("-")[1]

    # Feasible placement if pod prefix matches node prefix
    # This aligns the scheduling decision with workload compatibility
    if pod_prefix == node_prefix:
        return 1  # Feasible
    else:
        return 0  # Infeasible

df['valid'] = df.apply(evaluate_row, axis=1)

df.to_csv(output_file, index=False)

print("Feasibility evaluation completed")
print("Results saved to:", output_file)