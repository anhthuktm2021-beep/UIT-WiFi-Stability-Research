
import pandas as pd
import numpy as np
from pathlib import Path

# 1. Duong dan project
BASE_DIR = Path(__file__).resolve().parents[2]
RESULTS_DIR = BASE_DIR / "results" / "tv2_kq"

FILE = RESULTS_DIR / "markov_transition_probabilities.csv"

STATES = ["Good", "Fair", "Weak", "Disconnected"]

# 2. Doc ma tran
df = pd.read_csv(FILE)

results = []

# 3. Kiem tra tung ma tran
for (group_type, group_id), group in df.groupby(
    ["group_type", "group_id"]
):

    group = group.set_index("from_state").reindex(STATES)

    matrix = group[STATES].apply(
        pd.to_numeric, errors="coerce"
    ).to_numpy(dtype=float)

    # Kiem tra tung hang
    row_sums = np.nansum(matrix, axis=1)

    valid_rows = ~np.isnan(matrix).all(axis=1)

    row_errors = np.abs(row_sums[valid_rows] - 1)

    row_ok = (
        np.all(np.isfinite(row_errors))
        and np.all(row_errors < 1e-8)
    )

    # Kiem tra phan phoi dung neu ma tran day du
    stationary_error = np.nan
    stationary_ok = "NOT_AVAILABLE"

    if np.isfinite(matrix).all() and row_ok:

        # Doc phan phoi dung tu ket qua goc
        pi_file = RESULTS_DIR / "markov_stationary_distribution.csv"

        pi_df = pd.read_csv(pi_file)

        pi_group = pi_df[
            (pi_df["group_type"] == group_type)
            & (pi_df["group_id"] == group_id)
        ]

        if not pi_group.empty:

            pi_group = pi_group.set_index("state").reindex(STATES)

            pi = pd.to_numeric(
                pi_group["stationary_probability"],
                errors="coerce"
            ).to_numpy(dtype=float)

            if np.isfinite(pi).all():

                error = np.max(np.abs(pi @ matrix - pi))

                stationary_error = error
                stationary_ok = (
                    "PASS" if error < 1e-7 else "CHECK"
                )

    results.append({
        "group_type": group_type,
        "group_id": group_id,
        "transition_matrix_check": (
            "PASS" if row_ok else "CHECK"
        ),
        "max_row_sum_error": (
            np.max(row_errors) if len(row_errors) else np.nan
        ),
        "stationary_check": stationary_ok,
        "stationary_error": stationary_error
    })

# 4. Xuat bao cao
output = pd.DataFrame(results)

output_path = RESULTS_DIR / "markov_validation_report.csv"

output.to_csv(output_path, index=False, encoding="utf-8-sig")

print("\nMARKOV VALIDATION COMPLETED")
print(output["transition_matrix_check"].value_counts())
print("\nStationary check:")
print(output["stationary_check"].value_counts())
print("\nSaved:", output_path)
