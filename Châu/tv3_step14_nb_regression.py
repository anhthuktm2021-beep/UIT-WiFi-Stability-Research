
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.optimize import minimize
from scipy.special import gammaln
from scipy.stats import chi2


# ============================================================
# STEP 14: NEGATIVE BINOMIAL REGRESSION (NB2)
# ============================================================

INPUT_FILE = Path("data/processed/wifi_poisson_5min.csv")
OUTPUT_DIR = Path("results/tv3_step14_nb_regression")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "disconnect_events"


# ------------------------------------------------------------
# 1. LOAD DATA
# ------------------------------------------------------------

df = pd.read_csv(INPUT_FILE)

required = [
    TARGET,
    "time_slot",
    "crowd_level",
    "environment"
]

missing = [c for c in required if c not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

df = df.dropna(subset=required).copy()
df[TARGET] = pd.to_numeric(df[TARGET], errors="raise")

y = df[TARGET].to_numpy(dtype=float)

if np.any(y < 0) or not np.all(y == np.floor(y)):
    raise ValueError("Target must contain non-negative integer counts.")

n = len(y)


# ------------------------------------------------------------
# 2. DESIGN MATRICES
# ------------------------------------------------------------

def make_design(data, columns):
    """Create intercept and reference-coded categorical variables."""

    parts = [
        pd.DataFrame(
            {"Intercept": np.ones(len(data))},
            index=data.index
        )
    ]

    for column in columns:
        dummy = pd.get_dummies(
            data[column].astype(str),
            prefix=column,
            drop_first=True,
            dtype=float
        )

        parts.append(dummy)

    X = pd.concat(parts, axis=1)

    # Remove constant or duplicated columns if any.
    X = X.loc[:, ~X.columns.duplicated()]

    return X.astype(float)


model_specs = {
    "NB2_Baseline": [],
    "NB2_Time_Crowd": ["time_slot", "crowd_level"],
    "NB2_Time_Crowd_Environment": [
        "time_slot",
        "crowd_level",
        "environment"
    ]
}


# ------------------------------------------------------------
# 3. NB2 LOG-LIKELIHOOD
# ------------------------------------------------------------

def negative_log_likelihood(params, X, y):

    beta = params[:-1]
    log_alpha = params[-1]

    alpha = np.exp(log_alpha)

    eta = X @ beta
    eta = np.clip(eta, -20, 20)

    mu = np.exp(eta)

    # NB2 parameterization:
    # Var(Y) = mu + alpha * mu^2

    size = 1.0 / alpha
    prob = size / (size + mu)

    log_likelihood = (
        gammaln(y + size)
        - gammaln(size)
        - gammaln(y + 1)
        + size * np.log(prob)
        + y * np.log1p(-prob)
    )

    return -np.sum(log_likelihood)


# ------------------------------------------------------------
# 4. FIT NB2 MODEL
# ------------------------------------------------------------

def fit_nb2(X, y):

    X_array = X.to_numpy(dtype=float)

    initial_beta = np.zeros(X_array.shape[1])
    initial_beta[0] = np.log(np.mean(y))

    initial_params = np.append(
        initial_beta,
        np.log(0.3)
    )

    result = minimize(
        negative_log_likelihood,
        initial_params,
        args=(X_array, y),
        method="L-BFGS-B",
        bounds=[
            (-20, 20)
        ] * X_array.shape[1] + [
            (-10, 5)
        ],
        options={
            "maxiter": 10000,
            "ftol": 1e-12,
            "gtol": 1e-8
        }
    )

    if not result.success:
        print("WARNING:", result.message)

    beta = result.x[:-1]
    alpha = np.exp(result.x[-1])

    mu = np.exp(
        np.clip(X_array @ beta, -20, 20)
    )

    log_likelihood = -result.fun

    k = len(result.x)

    aic = -2 * log_likelihood + 2 * k
    bic = -2 * log_likelihood + np.log(len(y)) * k

    return {
        "result": result,
        "beta": beta,
        "alpha": alpha,
        "mu": mu,
        "log_likelihood": log_likelihood,
        "aic": aic,
        "bic": bic,
        "k": k,
        "X": X
    }


# ------------------------------------------------------------
# 5. FIT ALL MODELS
# ------------------------------------------------------------

fitted_models = {}
comparison_rows = []
coefficient_rows = []
prediction_frames = []

for model_name, predictors in model_specs.items():

    print("\n" + "=" * 65)
    print("FITTING:", model_name)
    print("=" * 65)

    X = make_design(df, predictors)

    if np.linalg.matrix_rank(X.to_numpy()) < X.shape[1]:
        raise ValueError(
            f"Design matrix for {model_name} is rank deficient."
        )

    fitted = fit_nb2(X, y)

    fitted_models[model_name] = fitted

    print("Observations:", n)
    print("Parameters including alpha:", fitted["k"])
    print("Converged:", fitted["result"].success)
    print("Log-likelihood:", round(fitted["log_likelihood"], 6))
    print("Alpha:", round(fitted["alpha"], 6))
    print("AIC:", round(fitted["aic"], 6))
    print("BIC:", round(fitted["bic"], 6))

    comparison_rows.append({
        "model": model_name,
        "n": n,
        "number_of_parameters": fitted["k"],
        "log_likelihood": fitted["log_likelihood"],
        "alpha": fitted["alpha"],
        "AIC": fitted["aic"],
        "BIC": fitted["bic"],
        "converged": fitted["result"].success
    })

    for variable, coefficient in zip(
        fitted["X"].columns,
        fitted["beta"]
    ):
        coefficient_rows.append({
            "model": model_name,
            "variable": variable,
            "coefficient": coefficient,
            "incidence_rate_ratio": np.exp(coefficient)
        })

    prediction_frames.append(
        pd.DataFrame({
            "session_id": df["session_id"].values,
            "observed": y,
            "predicted": fitted["mu"],
            "model": model_name
        })
    )


# ------------------------------------------------------------
# 6. MODEL COMPARISON
# ------------------------------------------------------------

comparison = pd.DataFrame(comparison_rows)

comparison["delta_AIC"] = (
    comparison["AIC"] - comparison["AIC"].min()
)

comparison["delta_BIC"] = (
    comparison["BIC"] - comparison["BIC"].min()
)

comparison.to_csv(
    OUTPUT_DIR / "nb_regression_model_comparison.csv",
    index=False
)

print("\n" + "=" * 65)
print("MODEL COMPARISON")
print("=" * 65)
print(
    comparison.sort_values("AIC").to_string(index=False)
)


# ------------------------------------------------------------
# 7. NESTED LIKELIHOOD RATIO TESTS
# ------------------------------------------------------------

def lr_test(reduced, full, df_difference):

    statistic = max(
        0.0,
        2 * (
            full["log_likelihood"]
            - reduced["log_likelihood"]
        )
    )

    p_value = chi2.sf(
        statistic,
        df_difference
    )

    return statistic, df_difference, p_value


lr_rows = []

# Add time and crowd to intercept-only baseline.
m0 = fitted_models["NB2_Baseline"]
m1 = fitted_models["NB2_Time_Crowd"]

df1 = m1["k"] - m0["k"]

stat1, dof1, p1 = lr_test(m0, m1, df1)

lr_rows.append({
    "comparison": "Baseline vs Time + Crowd",
    "LR_statistic": stat1,
    "df": dof1,
    "p_value": p1
})

# Add environment to time + crowd.
m2 = fitted_models["NB2_Time_Crowd_Environment"]

df2 = m2["k"] - m1["k"]

stat2, dof2, p2 = lr_test(m1, m2, df2)

lr_rows.append({
    "comparison": "Time + Crowd vs Time + Crowd + Environment",
    "LR_statistic": stat2,
    "df": dof2,
    "p_value": p2
})

lr_df = pd.DataFrame(lr_rows)

lr_df.to_csv(
    OUTPUT_DIR / "nb_regression_likelihood_ratio_tests.csv",
    index=False
)

print("\n" + "=" * 65)
print("LIKELIHOOD RATIO TESTS")
print("=" * 65)
print(lr_df.to_string(index=False))


# ------------------------------------------------------------
# 8. COEFFICIENTS AND INCIDENCE RATE RATIOS
# ------------------------------------------------------------

coef_df = pd.DataFrame(coefficient_rows)

coef_df.to_csv(
    OUTPUT_DIR / "nb_regression_coefficients.csv",
    index=False
)

print("\n" + "=" * 65)
print("COEFFICIENTS AND IRR")
print("=" * 65)
print(coef_df.to_string(index=False))


# ------------------------------------------------------------
# 9. SAVE PREDICTIONS
# ------------------------------------------------------------

predictions = pd.concat(
    prediction_frames,
    ignore_index=True
)

predictions.to_csv(
    OUTPUT_DIR / "nb_regression_predictions.csv",
    index=False
)


# ------------------------------------------------------------
# 10. PLOT OBSERVED VS PREDICTED
# ------------------------------------------------------------

fig, axes = plt.subplots(
    1, 3,
    figsize=(16, 5)
)

for ax, model_name in zip(axes, model_specs.keys()):

    subset = predictions[
        predictions["model"] == model_name
    ]

    ax.scatter(
        subset["observed"],
        subset["predicted"],
        alpha=0.75
    )

    low = min(
        subset["observed"].min(),
        subset["predicted"].min()
    )

    high = max(
        subset["observed"].max(),
        subset["predicted"].max()
    )

    ax.plot(
        [low, high],
        [low, high],
        linestyle="--"
    )

    ax.set_title(model_name)
    ax.set_xlabel("Observed Disconnect Events")
    ax.set_ylabel("Predicted Disconnect Events")
    ax.grid(alpha=0.25)

fig.tight_layout()

fig.savefig(
    OUTPUT_DIR / "nb_regression_observed_vs_predicted.png",
    dpi=300
)

plt.close(fig)


# ------------------------------------------------------------
# 11. SAVE SUMMARY
# ------------------------------------------------------------

with open(
    OUTPUT_DIR / "step14_summary.txt",
    "w",
    encoding="utf-8"
) as file:

    file.write("STEP 14 - NEGATIVE BINOMIAL REGRESSION\n")
    file.write(f"Number of sessions: {n}\n")
    file.write(f"Total disconnect events: {y.sum():.0f}\n")
    file.write(f"Mean disconnect events: {y.mean():.6f}\n")
    file.write(f"Variance: {y.var(ddof=1):.6f}\n\n")

    file.write("MODEL COMPARISON\n")
    file.write(comparison.to_string(index=False))
    file.write("\n\nLIKELIHOOD RATIO TESTS\n")
    file.write(lr_df.to_string(index=False))


# ------------------------------------------------------------
# 12. FINISH
# ------------------------------------------------------------

print("\n" + "=" * 65)
print("STEP 14 COMPLETED")
print("=" * 65)

print("Output folder:", OUTPUT_DIR.resolve())

for file in sorted(OUTPUT_DIR.iterdir()):
    print(" -", file.name)
