
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.optimize import minimize
from scipy.special import gammaln
from scipy.stats import nbinom


# ============================================================
# STEP 15: PARAMETRIC BOOTSTRAP GOF FOR NB2 REGRESSION
# ============================================================

INPUT_FILE = Path("data/processed/wifi_poisson_5min.csv")
OUTPUT_DIR = Path("results/tv3_step15_nb_regression_gof")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

B = 2000
SEED = 42

TARGET = "disconnect_events"

PREDICTORS = [
    "time_slot",
    "crowd_level",
    "environment"
]

# Fixed support for the discrete CDF statistic.
MAX_K = 250


# ------------------------------------------------------------
# 1. LOAD DATA
# ------------------------------------------------------------

df = pd.read_csv(INPUT_FILE)

required = [TARGET] + PREDICTORS
missing = [c for c in required if c not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

df = df.dropna(subset=required).copy()

y = df[TARGET].to_numpy(dtype=int)
n = len(y)

if np.any(y < 0):
    raise ValueError("Counts must be non-negative.")

print("=" * 70)
print("STEP 15 - PARAMETRIC BOOTSTRAP GOF FOR NB2 REGRESSION")
print("=" * 70)

print("Number of sessions:", n)
print("Total disconnect events:", y.sum())
print("Observed mean:", round(y.mean(), 6))
print("Observed variance:", round(y.var(ddof=1), 6))
print("Bootstrap simulations:", B)
print("Random seed:", SEED)


# ------------------------------------------------------------
# 2. BUILD DESIGN MATRIX
# ------------------------------------------------------------

def make_design(data):

    parts = [
        pd.DataFrame(
            {"Intercept": np.ones(len(data))},
            index=data.index
        )
    ]

    for column in PREDICTORS:

        dummy = pd.get_dummies(
            data[column].astype(str),
            prefix=column,
            drop_first=True,
            dtype=float
        )

        parts.append(dummy)

    X = pd.concat(parts, axis=1)

    return X.astype(float)


X = make_design(df)
X_array = X.to_numpy(dtype=float)

if np.linalg.matrix_rank(X_array) < X_array.shape[1]:
    raise ValueError("Design matrix is rank deficient.")

print("\nDesign matrix columns:")
print(list(X.columns))

print("Number of regression coefficients:", X.shape[1])


# ------------------------------------------------------------
# 3. NB2 NEGATIVE LOG-LIKELIHOOD
# ------------------------------------------------------------

def negative_log_likelihood(params, X, y):

    beta = params[:-1]
    log_alpha = params[-1]

    alpha = np.exp(log_alpha)

    eta = X @ beta
    eta = np.clip(eta, -20, 20)

    mu = np.exp(eta)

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
# 4. FIT NB2 REGRESSION
# ------------------------------------------------------------

def fit_nb2(X, y, start_params=None):

    if start_params is None:

        initial_beta = np.zeros(X.shape[1])
        initial_beta[0] = np.log(max(np.mean(y), 0.1))

        start_params = np.append(
            initial_beta,
            np.log(0.2)
        )

    result = minimize(
        negative_log_likelihood,
        start_params,
        args=(X, y),
        method="L-BFGS-B",
        bounds=[
            (-20, 20)
        ] * X.shape[1] + [
            (-10, 5)
        ],
        options={
            "maxiter": 5000,
            "ftol": 1e-11,
            "gtol": 1e-7
        }
    )

    if not np.isfinite(result.fun):
        raise RuntimeError("Non-finite likelihood.")

    beta = result.x[:-1]
    alpha = np.exp(result.x[-1])

    mu = np.exp(
        np.clip(X @ beta, -20, 20)
    )

    return {
        "result": result,
        "params": result.x,
        "beta": beta,
        "alpha": alpha,
        "mu": mu,
        "log_likelihood": -result.fun,
        "converged": result.success
    }


# ------------------------------------------------------------
# 5. FIT OBSERVED MODEL
# ------------------------------------------------------------

observed_fit = fit_nb2(X_array, y)

if not observed_fit["converged"]:
    raise RuntimeError(
        "Observed NB2 regression did not converge: "
        + str(observed_fit["result"].message)
    )

mu_observed = observed_fit["mu"]
alpha_observed = observed_fit["alpha"]

print("\n" + "=" * 70)
print("OBSERVED MODEL FIT")
print("=" * 70)

print("Converged:", observed_fit["converged"])
print("Log-likelihood:", observed_fit["log_likelihood"])
print("Alpha:", alpha_observed)
print("Mean fitted count:", mu_observed.mean())
print("Minimum fitted count:", mu_observed.min())
print("Maximum fitted count:", mu_observed.max())


# ------------------------------------------------------------
# 6. DISCRETE CRAMER-VON MISES-TYPE STATISTIC
# ------------------------------------------------------------

K = np.arange(MAX_K + 1)


def nb2_cdf_and_pmf(mu, alpha, support):

    size = 1.0 / alpha

    # One NB2 distribution for each session.
    prob = size / (size + mu)

    cdf_matrix = nbinom.cdf(
        support[None, :],
        size,
        prob[:, None]
    )

    pmf_matrix = nbinom.pmf(
        support[None, :],
        size,
        prob[:, None]
    )

    return cdf_matrix, pmf_matrix


def gof_statistic(y, mu, alpha):

    cdf_matrix, pmf_matrix = nb2_cdf_and_pmf(
        mu,
        alpha,
        K
    )

    # Average fitted CDF and PMF across the fixed sessions.
    model_cdf = cdf_matrix.mean(axis=0)
    model_pmf = pmf_matrix.mean(axis=0)

    empirical_cdf = np.array([
        np.mean(y <= k) for k in K
    ])

    statistic = len(y) * np.sum(
        (empirical_cdf - model_cdf) ** 2
        * model_pmf
    )

    return float(statistic)


observed_statistic = gof_statistic(
    y,
    mu_observed,
    alpha_observed
)

print("\nObserved GOF statistic:", observed_statistic)


# ------------------------------------------------------------
# 7. PARAMETRIC BOOTSTRAP
# ------------------------------------------------------------

rng = np.random.default_rng(SEED)

bootstrap_statistics = []
failed = 0
nonconverged = 0

start_params = observed_fit["params"]

print("\n" + "=" * 70)
print("RUNNING PARAMETRIC BOOTSTRAP")
print("=" * 70)

for b in range(B):

    # Generate one count per original session,
    # retaining the original explanatory variables.
    size = 1.0 / alpha_observed
    prob = size / (size + mu_observed)

    y_sim = nbinom.rvs(
        size,
        prob,
        random_state=rng
    )

    try:

        simulated_fit = fit_nb2(
            X_array,
            y_sim,
            start_params=start_params
        )

        if not simulated_fit["converged"]:
            nonconverged += 1
            continue

        simulated_statistic = gof_statistic(
            y_sim,
            simulated_fit["mu"],
            simulated_fit["alpha"]
        )

        if not np.isfinite(simulated_statistic):
            failed += 1
            continue

        bootstrap_statistics.append(
            simulated_statistic
        )

    except Exception:
        failed += 1

    if (b + 1) % 100 == 0:
        print(
            f"Completed {b + 1}/{B} | "
            f"Successful: {len(bootstrap_statistics)} | "
            f"Failed: {failed} | "
            f"Non-converged: {nonconverged}"
        )


# ------------------------------------------------------------
# 8. BOOTSTRAP P-VALUE
# ------------------------------------------------------------

bootstrap_statistics = np.asarray(
    bootstrap_statistics,
    dtype=float
)

successful = len(bootstrap_statistics)

if successful == 0:
    raise RuntimeError("No successful bootstrap fits.")

exceedances = int(
    np.sum(
        bootstrap_statistics >= observed_statistic
    )
)

# Add-one correction.
p_value = (
    exceedances + 1
) / (
    successful + 1
)

q025, q50, q975 = np.quantile(
    bootstrap_statistics,
    [0.025, 0.50, 0.975]
)

print("\n" + "=" * 70)
print("PARAMETRIC BOOTSTRAP GOF RESULTS")
print("=" * 70)

print("Observed statistic:", observed_statistic)
print("Successful simulations:", successful)
print("Failed simulations:", failed)
print("Non-converged simulations:", nonconverged)
print("Exceedances:", exceedances)
print("Bootstrap p-value:", p_value)

print("Bootstrap statistic 2.5%:", q025)
print("Bootstrap statistic median:", q50)
print("Bootstrap statistic 97.5%:", q975)

if p_value <= 0.05:
    print("Conclusion: REJECT NB2 REGRESSION GOF at 5%.")
else:
    print("Conclusion: DO NOT REJECT NB2 REGRESSION GOF at 5%.")

if successful < 0.95 * B:
    print(
        "WARNING: Fewer than 95% of bootstrap fits converged. "
        "Interpret the p-value cautiously."
    )


# ------------------------------------------------------------
# 9. SAVE BOOTSTRAP STATISTICS
# ------------------------------------------------------------

bootstrap_df = pd.DataFrame({
    "replicate": np.arange(1, successful + 1),
    "gof_statistic": bootstrap_statistics
})

bootstrap_df.to_csv(
    OUTPUT_DIR / "nb_regression_bootstrap_statistics.csv",
    index=False
)


# ------------------------------------------------------------
# 10. SAVE SUMMARY
# ------------------------------------------------------------

summary = pd.DataFrame([{
    "n": n,
    "total_events": y.sum(),
    "observed_mean": y.mean(),
    "observed_variance": y.var(ddof=1),
    "alpha": alpha_observed,
    "observed_gof_statistic": observed_statistic,
    "requested_simulations": B,
    "successful_simulations": successful,
    "failed_simulations": failed,
    "nonconverged_simulations": nonconverged,
    "exceedances": exceedances,
    "bootstrap_p_value": p_value,
    "bootstrap_q025": q025,
    "bootstrap_median": q50,
    "bootstrap_q975": q975,
    "support_max_k": MAX_K
}])

summary.to_csv(
    OUTPUT_DIR / "nb_regression_gof_summary.csv",
    index=False
)


# ------------------------------------------------------------
# 11. PLOT BOOTSTRAP DISTRIBUTION
# ------------------------------------------------------------

fig, ax = plt.subplots(figsize=(10, 6))

ax.hist(
    bootstrap_statistics,
    bins=40,
    edgecolor="black",
    alpha=0.75
)

ax.axvline(
    observed_statistic,
    linestyle="--",
    linewidth=2,
    label="Observed statistic"
)

ax.set_title(
    "Parametric Bootstrap GOF - NB2 Regression"
)

ax.set_xlabel("GOF Statistic")
ax.set_ylabel("Frequency")
ax.legend()
ax.grid(axis="y", alpha=0.25)

fig.tight_layout()

fig.savefig(
    OUTPUT_DIR / "nb_regression_bootstrap_gof.png",
    dpi=300
)

plt.close(fig)


# ------------------------------------------------------------
# 12. FINISH
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("STEP 15 COMPLETED")
print("=" * 70)

print("Output folder:", OUTPUT_DIR.resolve())

for file in sorted(OUTPUT_DIR.iterdir()):
    print(" -", file.name)
