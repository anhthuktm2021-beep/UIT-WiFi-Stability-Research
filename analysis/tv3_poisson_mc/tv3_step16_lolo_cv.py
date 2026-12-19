
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.optimize import minimize
from scipy.special import gammaln


# ============================================================
# STEP 16 - LEAVE-ONE-LOCATION-OUT CROSS-VALIDATION FOR NB2
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = BASE_DIR / "data" / "processed" / "wifi_poisson_5min.csv"
OUTPUT_DIR = BASE_DIR / "results" / "tv3_step16_lolo_cv"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_SEED = 42
MAX_ITER = 3000

np.random.seed(RANDOM_SEED)
warnings.filterwarnings("ignore", category=RuntimeWarning)


# ------------------------------------------------------------
# 1. LOAD DATA
# ------------------------------------------------------------

df = pd.read_csv(DATA_PATH)

required_columns = [
    "location_id",
    "session_id",
    "disconnect_events",
    "time_slot",
    "crowd_level",
    "environment",
]

missing = [c for c in required_columns if c not in df.columns]
if missing:
    raise ValueError(f"Missing required columns: {missing}")

df = df[required_columns].copy()

df["location_id"] = df["location_id"].astype(str).str.strip()
df["session_id"] = df["session_id"].astype(str).str.strip()

for col in ["time_slot", "crowd_level", "environment"]:
    df[col] = df[col].astype(str).str.strip()

df["disconnect_events"] = pd.to_numeric(
    df["disconnect_events"], errors="raise"
).astype(int)

if (df["disconnect_events"] < 0).any():
    raise ValueError("disconnect_events must be non-negative.")

if df["location_id"].nunique() < 3:
    raise ValueError("Not enough locations for LOLO-CV.")

print("=" * 70)
print("STEP 16 - LEAVE-ONE-LOCATION-OUT CROSS-VALIDATION")
print("=" * 70)
print(f"Number of sessions: {len(df)}")
print(f"Number of locations: {df['location_id'].nunique()}")
print(f"Total disconnect events: {df['disconnect_events'].sum()}")
print(f"Overall mean: {df['disconnect_events'].mean():.4f}")
print(f"Overall variance: {df['disconnect_events'].var(ddof=1):.4f}")

print("\nObservations by environment:")
print(df.groupby("environment")["session_id"].count())


# ------------------------------------------------------------
# 2. MODEL SPECIFICATIONS
# ------------------------------------------------------------

MODEL_SPECS = {
    "NB2_Baseline": [],
    "NB2_Time_Crowd": ["time_slot", "crowd_level"],
    "NB2_Time_Crowd_Environment": [
        "time_slot",
        "crowd_level",
        "environment",
    ],
}

# Reference levels follow the Step 14 coding:
# Time: Afternoon
# Crowd: High
# Environment: Indoor

DUMMY_MAP = {
    "time_slot": {
        "Morning": "time_slot_Morning",
    },
    "crowd_level": {
        "Low": "crowd_level_Low",
        "Medium": "crowd_level_Medium",
    },
    "environment": {
        "Basement": "environment_Basement",
        "Outdoor": "environment_Outdoor",
    },
}


# ------------------------------------------------------------
# 3. DESIGN MATRIX
# ------------------------------------------------------------

def make_design_matrix(data, features):
    result = pd.DataFrame(index=data.index)
    result["Intercept"] = 1.0

    for feature in features:
        for level, column_name in DUMMY_MAP[feature].items():
            result[column_name] = (
                data[feature].astype(str) == level
            ).astype(float)

    return result.astype(float)


def check_unseen_categories(train, test, features):
    """
    A category present in the test location but absent in training
    cannot have its effect estimated from the training data.
    """
    unseen = []

    for feature in features:
        train_levels = set(train[feature].astype(str))
        test_levels = set(test[feature].astype(str))

        missing_levels = test_levels - train_levels

        if missing_levels:
            unseen.append(
                f"{feature}: {sorted(missing_levels)}"
            )

    return unseen


# ------------------------------------------------------------
# 4. NB2 LOG-LIKELIHOOD
# ------------------------------------------------------------

def nb2_log_likelihood(params, X, y):
    beta = params[:-1]
    log_alpha = params[-1]

    alpha = np.exp(np.clip(log_alpha, -12, 5))
    log_mu = np.clip(X @ beta, -15, 15)

    # NB2 parameterization:
    # Var(Y) = mu + alpha * mu^2

    log_alpha_mu = log_alpha + log_mu
    log_one_plus = np.logaddexp(0.0, log_alpha_mu)

    inv_alpha = 1.0 / alpha

    ll = (
        gammaln(y + inv_alpha)
        - gammaln(inv_alpha)
        - gammaln(y + 1)
        - inv_alpha * log_one_plus
        + y * (log_alpha_mu - log_one_plus)
    )

    return float(np.sum(ll))


def fit_nb2(X, y):
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)

    initial_beta = np.zeros(X.shape[1])
    initial_beta[0] = np.log(max(y.mean(), 0.1))

    initial_params = np.append(initial_beta, np.log(0.2))

    bounds = (
        [(-15, 15)] * X.shape[1]
        + [(-12, 5)]
    )

    def objective(params):
        ll = nb2_log_likelihood(params, X, y)

        if not np.isfinite(ll):
            return 1e100

        return -ll

    result = minimize(
        objective,
        initial_params,
        method="L-BFGS-B",
        bounds=bounds,
        options={
            "maxiter": MAX_ITER,
            "ftol": 1e-11,
            "gtol": 1e-7,
            "maxls": 50,
        },
    )

    if not result.success or not np.isfinite(result.fun):
        raise RuntimeError(
            f"NB2 optimization did not converge: {result.message}"
        )

    beta = result.x[:-1]
    alpha = float(np.exp(result.x[-1]))
    log_likelihood = -float(result.fun)

    return beta, alpha, log_likelihood


def predict_mean(X, beta):
    log_mu = np.clip(np.asarray(X) @ beta, -15, 15)
    return np.exp(log_mu)


# ------------------------------------------------------------
# 5. METRICS
# ------------------------------------------------------------

def calculate_metrics(y_true, y_pred, alpha):
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)

    errors = y_true - y_pred

    mae = float(np.mean(np.abs(errors)))
    rmse = float(np.sqrt(np.mean(errors ** 2)))

    # NB2 predictive log-likelihood
    inv_alpha = 1.0 / alpha
    log_alpha = np.log(alpha)
    log_mu = np.log(np.maximum(y_pred, 1e-12))

    log_alpha_mu = log_alpha + log_mu
    log_one_plus = np.logaddexp(0.0, log_alpha_mu)

    ll = (
        gammaln(y_true + inv_alpha)
        - gammaln(inv_alpha)
        - gammaln(y_true + 1)
        - inv_alpha * log_one_plus
        + y_true * (log_alpha_mu - log_one_plus)
    )

    mean_log_score = float(np.mean(ll))

    return mae, rmse, mean_log_score


# ------------------------------------------------------------
# 6. LEAVE-ONE-LOCATION-OUT CV
# ------------------------------------------------------------

fold_results = []
prediction_results = []
skipped_results = []

locations = sorted(df["location_id"].unique())

for fold_number, held_out_location in enumerate(locations, start=1):

    train = df[df["location_id"] != held_out_location].copy()
    test = df[df["location_id"] == held_out_location].copy()

    print("\n" + "-" * 70)
    print(
        f"FOLD {fold_number}/{len(locations)}"
        f" | Held-out location: {held_out_location}"
    )
    print(f"Train sessions: {len(train)}")
    print(f"Test sessions: {len(test)}")

    for model_name, features in MODEL_SPECS.items():

        try:
            # Check whether test categories were observed in training.
            unseen = check_unseen_categories(
                train, test, features
            )

            if unseen:
                reason = (
                    "Unseen category in held-out location: "
                    + "; ".join(unseen)
                )

                print(f"  {model_name}: SKIPPED - {reason}")

                skipped_results.append({
                    "fold": fold_number,
                    "held_out_location": held_out_location,
                    "model": model_name,
                    "reason": reason,
                })
                continue

            X_train_full = make_design_matrix(train, features)
            X_test_full = make_design_matrix(test, features)

            # Remove predictors that are constant in training.
            # Keep the intercept.
            keep_columns = ["Intercept"]

            for column in X_train_full.columns:
                if column == "Intercept":
                    continue

                if X_train_full[column].nunique() > 1:
                    keep_columns.append(column)

            X_train_df = X_train_full[keep_columns]
            X_test_df = X_test_full[keep_columns]

            X_train = X_train_df.to_numpy(dtype=float)
            X_test = X_test_df.to_numpy(dtype=float)

            # A rank-deficient design cannot estimate all coefficients.
            rank = np.linalg.matrix_rank(X_train)

            if rank < X_train.shape[1]:
                reason = (
                    "Rank-deficient training design matrix "
                    f"(rank={rank}, columns={X_train.shape[1]})"
                )

                print(f"  {model_name}: SKIPPED - {reason}")

                skipped_results.append({
                    "fold": fold_number,
                    "held_out_location": held_out_location,
                    "model": model_name,
                    "reason": reason,
                })
                continue

            y_train = train["disconnect_events"].to_numpy()
            y_test = test["disconnect_events"].to_numpy()

            beta, alpha, train_ll = fit_nb2(
                X_train, y_train
            )

            train_pred = predict_mean(X_train, beta)
            test_pred = predict_mean(X_test, beta)

            train_mae, train_rmse, train_log_score = (
                calculate_metrics(y_train, train_pred, alpha)
            )

            test_mae, test_rmse, test_log_score = (
                calculate_metrics(y_test, test_pred, alpha)
            )

            fold_results.append({
                "fold": fold_number,
                "held_out_location": held_out_location,
                "model": model_name,
                "n_train": len(train),
                "n_test": len(test),
                "n_coefficients": len(beta),
                "alpha": alpha,
                "train_log_likelihood": train_ll,
                "train_MAE": train_mae,
                "train_RMSE": train_rmse,
                "train_mean_log_score": train_log_score,
                "test_MAE": test_mae,
                "test_RMSE": test_rmse,
                "test_mean_log_score": test_log_score,
                "converged": True,
            })

            for i, (_, row) in enumerate(test.iterrows()):
                prediction_results.append({
                    "fold": fold_number,
                    "held_out_location": held_out_location,
                    "session_id": row["session_id"],
                    "model": model_name,
                    "actual_disconnect_events": int(y_test[i]),
                    "predicted_disconnect_events": float(test_pred[i]),
                    "absolute_error": float(
                        abs(y_test[i] - test_pred[i])
                    ),
                })

            print(
                f"  {model_name}: OK | "
                f"Test MAE={test_mae:.3f} | "
                f"Test RMSE={test_rmse:.3f} | "
                f"Test log score={test_log_score:.3f}"
            )

        except Exception as exc:
            reason = f"Model fitting/evaluation error: {exc}"

            print(f"  {model_name}: FAILED - {reason}")

            skipped_results.append({
                "fold": fold_number,
                "held_out_location": held_out_location,
                "model": model_name,
                "reason": reason,
            })


# ------------------------------------------------------------
# 7. SAVE FOLD RESULTS
# ------------------------------------------------------------

fold_df = pd.DataFrame(fold_results)
pred_df = pd.DataFrame(prediction_results)
skipped_df = pd.DataFrame(skipped_results)

fold_path = OUTPUT_DIR / "step16_cv_fold_results.csv"
pred_path = OUTPUT_DIR / "step16_cv_predictions.csv"
skipped_path = OUTPUT_DIR / "step16_cv_skipped_folds.csv"

fold_df.to_csv(fold_path, index=False)
pred_df.to_csv(pred_path, index=False)
skipped_df.to_csv(skipped_path, index=False)


# ------------------------------------------------------------
# 8. MODEL SUMMARY
# ------------------------------------------------------------

if fold_df.empty:
    raise RuntimeError(
        "No successful CV folds. Check the data and optimizer."
    )

summary = (
    fold_df.groupby("model")
    .agg(
        successful_folds=("fold", "nunique"),
        mean_train_MAE=("train_MAE", "mean"),
        mean_test_MAE=("test_MAE", "mean"),
        mean_train_RMSE=("train_RMSE", "mean"),
        mean_test_RMSE=("test_RMSE", "mean"),
        mean_test_log_score=("test_mean_log_score", "mean"),
        mean_alpha=("alpha", "mean"),
        min_alpha=("alpha", "min"),
        max_alpha=("alpha", "max"),
    )
    .reset_index()
)

summary["MAE_generalization_gap"] = (
    summary["mean_test_MAE"] - summary["mean_train_MAE"]
)

summary["RMSE_generalization_gap"] = (
    summary["mean_test_RMSE"] - summary["mean_train_RMSE"]
)

# Common folds: only folds successfully evaluated by every model.
fold_sets = {
    model: set(
        fold_df.loc[fold_df["model"] == model, "fold"]
    )
    for model in MODEL_SPECS
}

common_folds = set.intersection(*fold_sets.values())

summary["common_folds"] = len(common_folds)

summary_path = OUTPUT_DIR / "step16_cv_model_summary.csv"
summary.to_csv(summary_path, index=False)


# ------------------------------------------------------------
# 9. COMMON-FOLD COMPARISON
# ------------------------------------------------------------

common_df = fold_df[fold_df["fold"].isin(common_folds)].copy()

if not common_df.empty:
    common_summary = (
        common_df.groupby("model")
        .agg(
            common_folds=("fold", "nunique"),
            mean_train_MAE=("train_MAE", "mean"),
            mean_test_MAE=("test_MAE", "mean"),
            mean_train_RMSE=("train_RMSE", "mean"),
            mean_test_RMSE=("test_RMSE", "mean"),
            mean_test_log_score=("test_mean_log_score", "mean"),
        )
        .reset_index()
    )

    common_summary["RMSE_generalization_gap"] = (
        common_summary["mean_test_RMSE"]
        - common_summary["mean_train_RMSE"]
    )

    common_summary.to_csv(
        OUTPUT_DIR / "step16_cv_common_fold_comparison.csv",
        index=False,
    )


# ------------------------------------------------------------
# 10. PLOT
# ------------------------------------------------------------

model_order = list(MODEL_SPECS.keys())

plot_data = summary.set_index("model").reindex(model_order)

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

x = np.arange(len(model_order))
width = 0.35

axes[0].bar(
    x - width / 2,
    plot_data["mean_train_RMSE"],
    width,
    label="Train RMSE",
)

axes[0].bar(
    x + width / 2,
    plot_data["mean_test_RMSE"],
    width,
    label="Test RMSE",
)

axes[0].set_xticks(x)
axes[0].set_xticklabels(model_order, rotation=15, ha="right")
axes[0].set_ylabel("RMSE")
axes[0].set_title("Train vs Test RMSE")
axes[0].legend()

axes[1].bar(
    x,
    plot_data["mean_test_MAE"],
)

axes[1].set_xticks(x)
axes[1].set_xticklabels(model_order, rotation=15, ha="right")
axes[1].set_ylabel("MAE")
axes[1].set_title("LOLO-CV Test MAE")

plt.tight_layout()

plot_path = OUTPUT_DIR / "step16_cv_model_comparison.png"
plt.savefig(plot_path, dpi=300, bbox_inches="tight")
plt.close()


# ------------------------------------------------------------
# 11. FINAL REPORT
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("STEP 16 - CROSS-VALIDATION SUMMARY")
print("=" * 70)

print(f"Total locations: {len(locations)}")
print(f"Common successful folds: {len(common_folds)}")

print("\nMODEL SUMMARY:")
print(summary.round(5).to_string(index=False))

if not common_df.empty:
    print("\nCOMMON-FOLD COMPARISON:")
    print(common_summary.round(5).to_string(index=False))

print("\nSKIPPED / FAILED FOLDS:")
if skipped_df.empty:
    print("None")
else:
    print(skipped_df.to_string(index=False))

print("\nOUTPUT FILES:")
print(f"- {fold_path}")
print(f"- {pred_path}")
print(f"- {skipped_path}")
print(f"- {summary_path}")
print(f"- {plot_path}")

print("\nSTEP 16 COMPLETED")
