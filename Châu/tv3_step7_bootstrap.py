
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

N_BOOTSTRAP = 2000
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


# ==========================================
# 3. NEGATIVE BINOMIAL NB2 MLE
# ==========================================
# NB2:
# Variance = mu + alpha * mu^2
#
# scipy parameterization:
# r = 1 / alpha
# p = r / (r + mu)


def fit_nb2(data):
    data = np.asarray(data, dtype=int)

    data_mean = float(np.mean(data))
    data_variance = float(np.var(data, ddof=1))

    initial_mu = max(data_mean, 1e-6)

    initial_alpha = max(
        (data_variance - data_mean) / (data_mean ** 2),
        0.01
    )

    def negative_log_likelihood(params):
        log_mu, log_alpha = params

        mu = np.exp(log_mu)
        alpha = np.exp(log_alpha)

        r = 1.0 / alpha
        p = r / (r + mu)

        log_likelihood = nbinom.logpmf(data, r, p)

        if not np.all(np.isfinite(log_likelihood)):
            return 1e100

        return -np.sum(log_likelihood)

    result = minimize(
        negative_log_likelihood,
        [np.log(initial_mu), np.log(initial_alpha)],
        method="L-BFGS-B",
        bounds=[
            (np.log(1e-6), np.log(1e6)),
            (np.log(1e-8), np.log(1e4))
        ]
    )

    if not result.success:
        raise RuntimeError(str(result.message))

    mu = float(np.exp(result.x[0]))
    alpha = float(np.exp(result.x[1]))

    return mu, alpha


# Fit original dataset
original_mu, original_alpha = fit_nb2(y)


# ==========================================
# 4. BOOTSTRAP RESAMPLING
# ==========================================
rng = np.random.default_rng(RANDOM_SEED)

bootstrap_results = []

failed_fits = 0

for b in range(N_BOOTSTRAP):

    # Sample 30 observations with replacement
    sample = rng.choice(
        y,
        size=n_obs,
        replace=True
    )

    sample_mean = float(np.mean(sample))
    sample_variance = float(np.var(sample, ddof=1))

    try:
        bootstrap_mu, bootstrap_alpha = fit_nb2(sample)

        bootstrap_results.append({
            "bootstrap_id": b + 1,
            "sample_mean": sample_mean,
            "sample_variance": sample_variance,
            "estimated_mu": bootstrap_mu,
            "estimated_alpha": bootstrap_alpha
        })

    except Exception:
        failed_fits += 1


bootstrap_df = pd.DataFrame(bootstrap_results)

if len(bootstrap_df) < 0.9 * N_BOOTSTRAP:
    raise RuntimeError(
        "Too many failed bootstrap fits. "
        "Inspect the optimization and data."
    )


# ==========================================
# 5. BOOTSTRAP CONFIDENCE INTERVALS
# ==========================================
def percentile_ci(values):
    return np.percentile(values, [2.5, 97.5])


mean_ci = percentile_ci(
    bootstrap_df["sample_mean"]
)

variance_ci = percentile_ci(
    bootstrap_df["sample_variance"]
)

mu_ci = percentile_ci(
    bootstrap_df["estimated_mu"]
)

alpha_ci = percentile_ci(
    bootstrap_df["estimated_alpha"]
)


# ==========================================
# 6. PRINT RESULTS
# ==========================================
print("\n===== STEP 7: BOOTSTRAP ANALYSIS =====")

print(f"Original observations : {n_obs}")
print(f"Requested bootstrap   : {N_BOOTSTRAP}")
print(f"Successful bootstrap  : {len(bootstrap_df)}")
print(f"Failed fits           : {failed_fits}")

print("\n===== ORIGINAL DATA =====")
print(f"Observed mean         : {observed_mean:.4f}")
print(f"Observed variance     : {observed_variance:.4f}")
print(f"Original NB2 mu       : {original_mu:.4f}")
print(f"Original NB2 alpha    : {original_alpha:.6f}")

print("\n===== BOOTSTRAP RESULTS =====")

print("\nSample Mean:")
print(f"Bootstrap mean        : {bootstrap_df['sample_mean'].mean():.4f}")
print(
    f"95% CI                : "
    f"[{mean_ci[0]:.4f}, {mean_ci[1]:.4f}]"
)

print("\nSample Variance:")
print(
    f"Bootstrap mean        : "
    f"{bootstrap_df['sample_variance'].mean():.4f}"
)
print(
    f"95% CI                : "
    f"[{variance_ci[0]:.4f}, {variance_ci[1]:.4f}]"
)

print("\nNB2 Mean Parameter (mu):")
print(
    f"Bootstrap mean        : "
    f"{bootstrap_df['estimated_mu'].mean():.4f}"
)
print(
    f"95% CI                : "
    f"[{mu_ci[0]:.4f}, {mu_ci[1]:.4f}]"
)

print("\nNB2 Dispersion Parameter (alpha):")
print(
    f"Bootstrap mean        : "
    f"{bootstrap_df['estimated_alpha'].mean():.6f}"
)
print(
    f"95% CI                : "
    f"[{alpha_ci[0]:.6f}, {alpha_ci[1]:.6f}]"
)


# ==========================================
# 7. SAVE BOOTSTRAP RESULTS
# ==========================================
bootstrap_df.to_csv(
    OUTPUT_DIR / "nb_bootstrap_samples.csv",
    index=False
)

summary = pd.DataFrame({
    "Parameter": [
        "Sample mean",
        "Sample variance",
        "NB2 mu",
        "NB2 alpha"
    ],
    "Original estimate": [
        observed_mean,
        observed_variance,
        original_mu,
        original_alpha
    ],
    "Bootstrap mean": [
        bootstrap_df["sample_mean"].mean(),
        bootstrap_df["sample_variance"].mean(),
        bootstrap_df["estimated_mu"].mean(),
        bootstrap_df["estimated_alpha"].mean()
    ],
    "CI lower 2.5%": [
        mean_ci[0],
        variance_ci[0],
        mu_ci[0],
        alpha_ci[0]
    ],
    "CI upper 97.5%": [
        mean_ci[1],
        variance_ci[1],
        mu_ci[1],
        alpha_ci[1]
    ]
})

summary.to_csv(
    OUTPUT_DIR / "nb_bootstrap_summary.csv",
    index=False
)


# ==========================================
# 8. BOOTSTRAP DISTRIBUTION PLOTS
# ==========================================
fig, axes = plt.subplots(2, 2, figsize=(12, 9))

plot_items = [
    ("sample_mean", observed_mean, "Bootstrap Sample Mean"),
    ("sample_variance", observed_variance, "Bootstrap Sample Variance"),
    ("estimated_mu", original_mu, "Bootstrap NB2 Mean (mu)"),
    ("estimated_alpha", original_alpha, "Bootstrap NB2 Alpha")
]

for ax, (column, original_value, title) in zip(
    axes.flatten(),
    plot_items
):
    ax.hist(
        bootstrap_df[column],
        bins=35,
        edgecolor="black"
    )

    ax.axvline(
        original_value,
        linestyle="--",
        label="Original estimate"
    )

    ax.set_title(title)
    ax.set_xlabel("Estimated value")
    ax.set_ylabel("Frequency")
    ax.legend()

plt.tight_layout()

plot_path = OUTPUT_DIR / "nb_bootstrap_plots.png"

plt.savefig(plot_path, dpi=300)
plt.close()


# ==========================================
# 9. OUTPUT
# ==========================================
print("\n===== OUTPUT FILES =====")
print(OUTPUT_DIR / "nb_bootstrap_samples.csv")
print(OUTPUT_DIR / "nb_bootstrap_summary.csv")
print(plot_path)

print("\nStep 7 Bootstrap completed.")
