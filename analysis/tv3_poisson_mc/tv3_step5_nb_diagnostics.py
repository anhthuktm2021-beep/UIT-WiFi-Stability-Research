
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.optimize import minimize
from scipy.stats import nbinom


# ==========================================
# 1. PATHS
# ==========================================
ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "data" / "processed" / "wifi_poisson_5min.csv"
OUTPUT_DIR = ROOT / "results" / "tv3"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. LOAD DATA
# ==========================================
df = pd.read_csv(DATA_FILE)

print("\n===== DATA COLUMNS =====")
print(df.columns.tolist())

TARGET = "disconnect_events"

if TARGET not in df.columns:
    raise ValueError(
        f"Cannot find column '{TARGET}'. "
        f"Available columns: {df.columns.tolist()}"
    )

y = pd.to_numeric(df[TARGET], errors="coerce").dropna()
y = y[y >= 0].astype(int).to_numpy()

if len(y) < 5:
    raise ValueError("Not enough valid observations.")

n_obs = len(y)

observed_mean = float(np.mean(y))
observed_variance = float(np.var(y, ddof=1))


# ==========================================
# 3. FIT NEGATIVE BINOMIAL NB2
# ==========================================
# NB2:
# Variance = mu + alpha * mu^2
#
# scipy parameterization:
# n = 1 / alpha
# p = n / (n + mu)

def negative_log_likelihood(params):
    log_mu, log_alpha = params

    mu = np.exp(log_mu)
    alpha = np.exp(log_alpha)

    r = 1.0 / alpha
    p = r / (r + mu)

    log_likelihood = nbinom.logpmf(y, r, p)

    if not np.all(np.isfinite(log_likelihood)):
        return 1e100

    return -np.sum(log_likelihood)


initial_mu = max(observed_mean, 1e-6)
initial_alpha = max(
    (observed_variance - observed_mean) / (observed_mean ** 2),
    0.01
)

initial_params = [
    np.log(initial_mu),
    np.log(initial_alpha)
]

fit = minimize(
    negative_log_likelihood,
    initial_params,
    method="L-BFGS-B",
    bounds=[
        (np.log(1e-6), np.log(1e6)),
        (np.log(1e-8), np.log(1e4))
    ]
)

if not fit.success:
    print("\nWARNING: Optimizer did not fully converge.")
    print(fit.message)

mu = float(np.exp(fit.x[0]))
alpha = float(np.exp(fit.x[1]))

predicted_variance = mu + alpha * mu**2


# ==========================================
# 4. MODEL SUMMARY
# ==========================================
print("\n===== STEP 5: NB MODEL DIAGNOSTICS =====")

print(f"Number of observations : {n_obs}")
print(f"Observed mean          : {observed_mean:.4f}")
print(f"Predicted mean         : {mu:.4f}")
print(f"Observed variance      : {observed_variance:.4f}")
print(f"Predicted variance     : {predicted_variance:.4f}")
print(f"Estimated alpha        : {alpha:.6f}")
print(f"Optimization success   : {fit.success}")

print("\n===== VARIANCE COMPARISON =====")

variance_ratio = observed_variance / predicted_variance

print(
    "Observed / Predicted variance ratio:",
    f"{variance_ratio:.4f}"
)


# ==========================================
# 5. PEARSON RESIDUALS
# ==========================================
predicted_counts = np.full(n_obs, mu)

predicted_var_each = mu + alpha * mu**2

pearson_residuals = (
    y - predicted_counts
) / np.sqrt(predicted_var_each)

diagnostics = pd.DataFrame({
    "session_index": np.arange(1, n_obs + 1),
    "observed_count": y,
    "predicted_count": predicted_counts,
    "pearson_residual": pearson_residuals
})

diagnostics.to_csv(
    OUTPUT_DIR / "nb_diagnostics_by_session.csv",
    index=False
)

print("\n===== RESIDUAL SUMMARY =====")
print(diagnostics["pearson_residual"].describe())

print(
    "\nMean Pearson residual:",
    f"{pearson_residuals.mean():.4f}"
)

print(
    "Std Pearson residual:",
    f"{pearson_residuals.std(ddof=1):.4f}"
)


# ==========================================
# 6. OBSERVED VS PREDICTED COUNTS
# ==========================================
comparison = pd.DataFrame({
    "Metric": ["Mean", "Variance"],
    "Observed": [observed_mean, observed_variance],
    "Predicted": [mu, predicted_variance]
})

comparison.to_csv(
    OUTPUT_DIR / "nb_observed_vs_predicted.csv",
    index=False
)

print("\n===== OBSERVED VS PREDICTED =====")
print(comparison.to_string(index=False))


# ==========================================
# 7. DIAGNOSTIC PLOTS
# ==========================================
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

# Observed vs predicted
axes[0].scatter(
    range(1, n_obs + 1),
    y,
    label="Observed"
)

axes[0].axhline(
    mu,
    linestyle="--",
    label="NB predicted mean"
)

axes[0].set_title("Observed Counts vs NB Predicted Mean")
axes[0].set_xlabel("Session")
axes[0].set_ylabel("Disconnection Events")
axes[0].legend()

# Pearson residuals
axes[1].scatter(
    range(1, n_obs + 1),
    pearson_residuals
)

axes[1].axhline(0, linestyle="--")
axes[1].axhline(2, linestyle=":")
axes[1].axhline(-2, linestyle=":")

axes[1].set_title("Pearson Residuals")
axes[1].set_xlabel("Session")
axes[1].set_ylabel("Pearson Residual")

plt.tight_layout()

plot_path = OUTPUT_DIR / "nb_diagnostic_plots.png"

plt.savefig(plot_path, dpi=300)
plt.close()


# ==========================================
# 8. SAVE FIT INFORMATION
# ==========================================
fit_summary = pd.DataFrame({
    "Metric": [
        "Number of observations",
        "Observed mean",
        "Predicted mean",
        "Observed variance",
        "Predicted variance",
        "Estimated alpha",
        "Variance ratio",
        "Optimization success"
    ],
    "Value": [
        n_obs,
        observed_mean,
        mu,
        observed_variance,
        predicted_variance,
        alpha,
        variance_ratio,
        fit.success
    ]
})

fit_summary.to_csv(
    OUTPUT_DIR / "nb_step5_fit_summary.csv",
    index=False
)


# ==========================================
# 9. OUTPUT
# ==========================================
print("\n===== OUTPUT FILES =====")

print(OUTPUT_DIR / "nb_diagnostics_by_session.csv")
print(OUTPUT_DIR / "nb_observed_vs_predicted.csv")
print(OUTPUT_DIR / "nb_step5_fit_summary.csv")
print(plot_path)

print("\nStep 5 diagnostics completed.")
