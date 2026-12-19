
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.optimize import minimize
from scipy.stats import nbinom


# ==========================================
# 1. PATHS AND SETTINGS
# ==========================================
ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "data" / "processed" / "wifi_poisson_5min.csv"
OUTPUT_DIR = ROOT / "results" / "tv3"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

N_SIMULATIONS = 10000
RANDOM_SEED = 42


# ==========================================
# 2. LOAD DATA
# ==========================================
df = pd.read_csv(DATA_FILE)

TARGET = "disconnect_events"

if TARGET not in df.columns:
    raise ValueError(f"Missing column: {TARGET}")

y = pd.to_numeric(df[TARGET], errors="coerce").dropna()
y = y[y >= 0].astype(int).to_numpy()

n_obs = len(y)

if n_obs < 5:
    raise ValueError("Not enough valid observations.")

observed_mean = float(np.mean(y))
observed_variance = float(np.var(y, ddof=1))
observed_min = int(np.min(y))
observed_max = int(np.max(y))


# ==========================================
# 3. FIT NEGATIVE BINOMIAL NB2
# ==========================================
# NB2 variance = mu + alpha * mu^2
#
# scipy parameterization:
# r = 1 / alpha
# p = r / (r + mu)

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
    (observed_variance - observed_mean) / observed_mean**2,
    0.01
)

fit = minimize(
    negative_log_likelihood,
    [np.log(initial_mu), np.log(initial_alpha)],
    method="L-BFGS-B",
    bounds=[
        (np.log(1e-6), np.log(1e6)),
        (np.log(1e-8), np.log(1e4))
    ]
)

if not fit.success:
    raise RuntimeError(f"NB2 fitting failed: {fit.message}")

mu = float(np.exp(fit.x[0]))
alpha = float(np.exp(fit.x[1]))

r = 1.0 / alpha
p = r / (r + mu)

predicted_variance = mu + alpha * mu**2


# ==========================================
# 4. MONTE CARLO SIMULATION
# ==========================================
rng = np.random.default_rng(RANDOM_SEED)

simulated_data = nbinom.rvs(
    r,
    p,
    size=(N_SIMULATIONS, n_obs),
    random_state=rng
)

simulated_means = simulated_data.mean(axis=1)

simulated_variances = simulated_data.var(
    axis=1,
    ddof=1
)

# Distribution of a single 5-minute observation
simulated_counts = simulated_data.flatten()


# ==========================================
# 5. MONTE CARLO SUMMARY
# ==========================================
mean_ci = np.percentile(
    simulated_means,
    [2.5, 97.5]
)

variance_ci = np.percentile(
    simulated_variances,
    [2.5, 97.5]
)

count_prediction_interval = np.percentile(
    simulated_counts,
    [2.5, 97.5]
)

# Lower-tail probability:
# How often does the simulated sample variance
# become as low as or lower than observed variance?
variance_lower_tail_probability = np.mean(
    simulated_variances <= observed_variance
)

# Upper-tail probability for sample mean
mean_upper_tail_probability = np.mean(
    simulated_means >= observed_mean
)

print("\n===== STEP 6: MONTE CARLO SIMULATION =====")

print(f"Number of observations : {n_obs}")
print(f"Number of simulations  : {N_SIMULATIONS}")
print(f"Random seed            : {RANDOM_SEED}")

print("\n===== NB2 PARAMETERS =====")
print(f"Estimated mean (mu)    : {mu:.4f}")
print(f"Estimated alpha        : {alpha:.6f}")
print(f"NB2 predicted variance : {predicted_variance:.4f}")

print("\n===== OBSERVED DATA =====")
print(f"Observed mean          : {observed_mean:.4f}")
print(f"Observed variance      : {observed_variance:.4f}")
print(f"Observed minimum       : {observed_min}")
print(f"Observed maximum       : {observed_max}")

print("\n===== SIMULATED SAMPLE MEAN =====")
print(f"Simulation mean        : {simulated_means.mean():.4f}")
print(
    "95% simulation interval:",
    f"[{mean_ci[0]:.4f}, {mean_ci[1]:.4f}]"
)

print("\n===== SIMULATED SAMPLE VARIANCE =====")
print(f"Simulation mean        : {simulated_variances.mean():.4f}")
print(
    "95% simulation interval:",
    f"[{variance_ci[0]:.4f}, {variance_ci[1]:.4f}]"
)

print("\n===== PREDICTIVE INTERVAL =====")
print(
    "95% interval for one 5-minute count:",
    f"[{count_prediction_interval[0]:.0f}, "
    f"{count_prediction_interval[1]:.0f}]"
)

print("\n===== MONTE CARLO PROBABILITIES =====")
print(
    "P(simulated sample variance <= observed):",
    f"{variance_lower_tail_probability:.4f}"
)

print(
    "P(simulated sample mean >= observed):",
    f"{mean_upper_tail_probability:.4f}"
)


# ==========================================
# 6. SAVE SIMULATION SUMMARY
# ==========================================
summary = pd.DataFrame({
    "Metric": [
        "Number of observations",
        "Number of simulations",
        "NB2 mean",
        "NB2 alpha",
        "NB2 predicted variance",
        "Observed mean",
        "Observed variance",
        "Simulated mean of sample means",
        "Sample mean 2.5 percentile",
        "Sample mean 97.5 percentile",
        "Simulated mean of sample variances",
        "Sample variance 2.5 percentile",
        "Sample variance 97.5 percentile",
        "Single count 2.5 percentile",
        "Single count 97.5 percentile",
        "Variance lower-tail probability",
        "Mean upper-tail probability"
    ],
    "Value": [
        n_obs,
        N_SIMULATIONS,
        mu,
        alpha,
        predicted_variance,
        observed_mean,
        observed_variance,
        simulated_means.mean(),
        mean_ci[0],
        mean_ci[1],
        simulated_variances.mean(),
        variance_ci[0],
        variance_ci[1],
        count_prediction_interval[0],
        count_prediction_interval[1],
        variance_lower_tail_probability,
        mean_upper_tail_probability
    ]
})

summary.to_csv(
    OUTPUT_DIR / "nb_monte_carlo_summary.csv",
    index=False
)


# ==========================================
# 7. SAVE SIMULATED DISTRIBUTIONS
# ==========================================
simulation_results = pd.DataFrame({
    "simulation_id": np.arange(1, N_SIMULATIONS + 1),
    "sample_mean": simulated_means,
    "sample_variance": simulated_variances
})

simulation_results.to_csv(
    OUTPUT_DIR / "nb_monte_carlo_simulations.csv",
    index=False
)


# ==========================================
# 8. VISUALIZATION
# ==========================================
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

# Sample means
axes[0].hist(
    simulated_means,
    bins=40,
    edgecolor="black"
)

axes[0].axvline(
    observed_mean,
    linestyle="--",
    label="Observed mean"
)

axes[0].set_title("Monte Carlo Distribution of Sample Means")
axes[0].set_xlabel("Sample Mean")
axes[0].set_ylabel("Frequency")
axes[0].legend()

# Sample variances
axes[1].hist(
    simulated_variances,
    bins=40,
    edgecolor="black"
)

axes[1].axvline(
    observed_variance,
    linestyle="--",
    label="Observed variance"
)

axes[1].set_title("Monte Carlo Distribution of Sample Variances")
axes[1].set_xlabel("Sample Variance")
axes[1].set_ylabel("Frequency")
axes[1].legend()

plt.tight_layout()

plot_path = OUTPUT_DIR / "nb_monte_carlo_plots.png"

plt.savefig(plot_path, dpi=300)
plt.close()


# ==========================================
# 9. OUTPUT
# ==========================================
print("\n===== OUTPUT FILES =====")
print(OUTPUT_DIR / "nb_monte_carlo_summary.csv")
print(OUTPUT_DIR / "nb_monte_carlo_simulations.csv")
print(plot_path)

print("\nStep 6 Monte Carlo simulation completed.")
