"""
First- vs second-order Markov test for UIT Wi-Fi Internet states.

Method:
- Uses only Internet observations.
- Sorts observations within session and splits at sequence gaps.
- Never joins separate sessions or crosses sequence gaps.
- Compares first- and second-order conditional likelihoods on the SAME
  triple-based observations.
- Fits a separate first-order null transition matrix for each session.
- Uses a parametric bootstrap under that session-specific first-order null
  to calibrate the likelihood-ratio statistic. Jeffreys smoothing (alpha=0.5)
  is used ONLY to simulate bootstrap sequences, not to alter observed MLEs.
"""

from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

STATES = ["Good", "Fair", "Weak", "Disconnected"]
STATE_TO_ID = {name: i for i, name in enumerate(STATES)}
N_STATES = len(STATES)


def load_sessions(input_path: Path):
    if not input_path.exists():
        raise FileNotFoundError(
            f"Khong tim thay file: {input_path}\n"
            "Can co data/processed/wifi_markov_internet.csv"
        )

    grouped = defaultdict(list)
    with input_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"session_id", "sequence", "status"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"File thieu cot bat buoc: {sorted(missing)}")

        has_target = "target" in (reader.fieldnames or [])
        for row in reader:
            if has_target and (row.get("target") or "").strip().lower() != "internet":
                continue

            session_id = (row.get("session_id") or "").strip()
            status = (row.get("status") or "").strip()
            if not session_id or status not in STATE_TO_ID:
                continue

            try:
                seq = int(float(row["sequence"]))
            except (TypeError, ValueError):
                continue

            grouped[session_id].append((seq, STATE_TO_ID[status]))

    sessions = {}
    total_observations = 0
    total_segments = 0
    duplicate_count = 0
    gap_count = 0

    for session_id, items in grouped.items():
        items.sort(key=lambda item: item[0])
        seqs = [item[0] for item in items]
        if len(seqs) != len(set(seqs)):
            duplicate_count += len(seqs) - len(set(seqs))
            raise ValueError(
                f"Session {session_id} co sequence bi trung. "
                "Hay xu ly trung lap truoc khi kiem dinh."
            )

        segments = []
        current = []
        previous_seq = None
        for seq, state_id in items:
            if previous_seq is not None and seq != previous_seq + 1:
                if current:
                    segments.append(np.asarray(current, dtype=np.int8))
                gap_count += 1
                current = []
            current.append(state_id)
            previous_seq = seq

        if current:
            segments.append(np.asarray(current, dtype=np.int8))

        sessions[session_id] = segments
        total_observations += len(items)
        total_segments += len(segments)

    if not sessions:
        raise ValueError("Khong co quan sat Internet hop le.")

    return sessions, {
        "n_sessions": len(sessions),
        "n_observations": total_observations,
        "n_segments": total_segments,
        "n_sequence_gaps": gap_count,
    }


def transition_counts_from_segments(segments):
    counts = np.zeros((N_STATES, N_STATES), dtype=np.int64)
    for seq in segments:
        if len(seq) >= 2:
            np.add.at(counts, (seq[:-1], seq[1:]), 1)
    return counts


def triple_counts_from_segments(segments):
    c1 = np.zeros((N_STATES, N_STATES), dtype=np.int64)
    c2 = np.zeros((N_STATES, N_STATES, N_STATES), dtype=np.int64)
    n_triples = 0

    for seq in segments:
        if len(seq) < 3:
            continue
        previous = seq[:-2]
        current = seq[1:-1]
        nxt = seq[2:]

        np.add.at(c1, (current, nxt), 1)
        np.add.at(c2, (previous, current, nxt), 1)
        n_triples += len(seq) - 2

    return c1, c2, n_triples


def log_likelihood_from_counts(counts):
    """Conditional multinomial log-likelihood at the MLE."""
    totals = counts.sum(axis=-1, keepdims=True)
    probs = np.divide(
        counts,
        totals,
        out=np.zeros(counts.shape, dtype=float),
        where=totals > 0,
    )
    mask = counts > 0
    safe_probs = np.where(mask, probs, 1.0)
    return float(np.sum(np.where(mask, counts * np.log(safe_probs), 0.0)))


def parameter_counts(c1, c2):
    # Each active multinomial context has 4 outcomes -> 3 free parameters.
    k1 = 3 * int(np.count_nonzero(c1.sum(axis=1) > 0))
    k2 = 3 * int(np.count_nonzero(c2.sum(axis=2) > 0))
    return k1, k2


def analyze_observed(sessions):
    ll1_total = 0.0
    ll2_total = 0.0
    k1_total = 0
    k2_total = 0
    n_triples_total = 0
    by_session = []
    null_transition = {}

    for session_id, segments in sorted(sessions.items()):
        c1, c2, n_triples = triple_counts_from_segments(segments)
        ll1 = log_likelihood_from_counts(c1)
        ll2 = log_likelihood_from_counts(c2)
        k1, k2 = parameter_counts(c1, c2)

        # First-order null transition matrix estimated from all adjacent
        # within-segment transitions in this session.
        full_pair_counts = transition_counts_from_segments(segments).astype(float)
        alpha = 0.5
        p_null = (full_pair_counts + alpha) / (
            full_pair_counts.sum(axis=1, keepdims=True) + alpha * N_STATES
        )
        null_transition[session_id] = p_null

        lr = max(0.0, 2.0 * (ll2 - ll1))
        by_session.append({
            "session_id": session_id,
            "n_observations": int(sum(len(s) for s in segments)),
            "n_segments": len(segments),
            "n_triples": n_triples,
            "loglik_order1": ll1,
            "loglik_order2": ll2,
            "lr_statistic_descriptive": lr,
            "parameters_order1": k1,
            "parameters_order2": k2,
        })

        ll1_total += ll1
        ll2_total += ll2
        k1_total += k1
        k2_total += k2
        n_triples_total += n_triples

    lr_total = max(0.0, 2.0 * (ll2_total - ll1_total))
    return {
        "ll1": ll1_total,
        "ll2": ll2_total,
        "lr": lr_total,
        "k1": k1_total,
        "k2": k2_total,
        "n_triples": n_triples_total,
        "by_session": by_session,
        "null_transition": null_transition,
    }


def batch_loglik(counts):
    """Vectorized conditional log likelihood for counts shaped (B, context, outcome)."""
    totals = counts.sum(axis=-1, keepdims=True)
    probs = np.divide(
        counts,
        totals,
        out=np.zeros(counts.shape, dtype=float),
        where=totals > 0,
    )
    mask = counts > 0
    safe_probs = np.where(mask, probs, 1.0)
    return np.sum(np.where(mask, counts * np.log(safe_probs), 0.0), axis=tuple(range(1, counts.ndim)))


def simulate_bootstrap_lr(sessions, null_transition, bootstrap_reps, seed):
    rng = np.random.default_rng(seed)
    lr_values = np.zeros(bootstrap_reps, dtype=float)

    for session_id, segments in sorted(sessions.items()):
        p = null_transition[session_id]
        cdf = np.cumsum(p, axis=1)
        ll1_b_session = np.zeros(bootstrap_reps, dtype=float)
        ll2_b_session = np.zeros(bootstrap_reps, dtype=float)

        for observed_segment in segments:
            n = len(observed_segment)
            if n < 3:
                continue

            # Condition on the first two observed states of each contiguous
            # segment. Simulate the remaining states under the fitted order-1 null.
            simulated = np.empty((bootstrap_reps, n), dtype=np.int8)
            simulated[:, 0] = observed_segment[0]
            simulated[:, 1] = observed_segment[1]

            for t in range(1, n - 1):
                current = simulated[:, t]
                uniforms = rng.random(bootstrap_reps)
                next_state = (uniforms[:, None] > cdf[current]).sum(axis=1)
                simulated[:, t + 1] = np.minimum(next_state, N_STATES - 1)

            previous = simulated[:, :-2]
            current = simulated[:, 1:-1]
            nxt = simulated[:, 2:]

            encoded1 = current * N_STATES + nxt
            encoded2 = (
                previous * (N_STATES ** 2)
                + current * N_STATES
                + nxt
            )

            c1_batch = np.apply_along_axis(
                lambda x: np.bincount(x, minlength=N_STATES ** 2),
                1,
                encoded1,
            ).reshape(bootstrap_reps, N_STATES, N_STATES)

            c2_batch = np.apply_along_axis(
                lambda x: np.bincount(x, minlength=N_STATES ** 3),
                1,
                encoded2,
            ).reshape(
                bootstrap_reps,
                N_STATES,
                N_STATES,
                N_STATES,
            )

            ll1_b_session += batch_loglik(c1_batch)
            ll2_b_session += batch_loglik(c2_batch)

        lr_values += 2.0 * (ll2_b_session - ll1_b_session)

    return np.maximum(lr_values, 0.0)


def write_csv(path: Path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(
        description="Kiem dinh Markov bac mot so voi bac hai cho du lieu Wi-Fi"
    )
    parser.add_argument(
        "--input",
        default="data/processed/wifi_markov_internet.csv",
        help="CSV dau vao",
    )
    parser.add_argument(
        "--output-dir",
        default="results/markov_order_test",
        help="Thu muc luu ket qua",
    )
    parser.add_argument(
        "--bootstrap",
        type=int,
        default=1999,
        help="So lan bootstrap (mac dinh 1999)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=20261216,
        help="Random seed de tai lap ket qua",
    )
    parser.add_argument(
        "--alpha",
        type=float,
        default=0.05,
        help="Muc y nghia thong ke",
    )
    args = parser.parse_args()

    if args.bootstrap < 99:
        raise ValueError("Nen dung it nhat 99 bootstrap; khuyen nghi 999 hoac 1999.")

    script_path = Path(__file__).resolve()
    project_root = script_path.parent.parent if script_path.parent.name == "analysis" else Path.cwd()

    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = project_root / input_path

    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = project_root / output_dir

    sessions, data_info = load_sessions(input_path)
    observed = analyze_observed(sessions)

    bootstrap_lr = simulate_bootstrap_lr(
        sessions,
        observed["null_transition"],
        args.bootstrap,
        args.seed,
    )

    observed_lr = observed["lr"]
    exceedances = int(np.sum(bootstrap_lr >= observed_lr))
    p_boot = (exceedances + 1) / (args.bootstrap + 1)

    n = observed["n_triples"]
    k1 = observed["k1"]
    k2 = observed["k2"]
    aic1 = 2 * k1 - 2 * observed["ll1"]
    aic2 = 2 * k2 - 2 * observed["ll2"]
    bic1 = math.log(n) * k1 - 2 * observed["ll1"]
    bic2 = math.log(n) * k2 - 2 * observed["ll2"]

    if p_boot < args.alpha:
        conclusion = (
            "Bac bo H0 bac mot o muc y nghia da chon: co bang chung "
            "rang thong tin X_(t-1) giup mo ta X_(t+1) sau khi biet X_t."
        )
    else:
        conclusion = (
            "Chua co du bang chung de bac bo H0 bac mot. "
            "Khong ket luan rang Markov bac mot chac chan dung; "
            "chi noi du lieu chua cho thay cai thien bac hai co y nghia."
        )

    preferred_bic = "ORDER_1" if bic1 < bic2 else "ORDER_2"

    summary = [{
        **data_info,
        "n_triples_used": n,
        "loglik_order1": f"{observed['ll1']:.8f}",
        "loglik_order2": f"{observed['ll2']:.8f}",
        "lr_statistic": f"{observed_lr:.8f}",
        "bootstrap_replicates": args.bootstrap,
        "bootstrap_exceedances": exceedances,
        "bootstrap_p_value": f"{p_boot:.6f}",
        "bootstrap_lr_mean": f"{np.mean(bootstrap_lr):.8f}",
        "bootstrap_lr_q95": f"{np.quantile(bootstrap_lr, 0.95):.8f}",
        "parameters_order1": k1,
        "parameters_order2": k2,
        "AIC_order1": f"{aic1:.6f}",
        "AIC_order2": f"{aic2:.6f}",
        "BIC_order1": f"{bic1:.6f}",
        "BIC_order2": f"{bic2:.6f}",
        "preferred_model_by_BIC": preferred_bic,
        "significance_level": args.alpha,
        "conclusion": conclusion,
        "bootstrap_alpha_for_null_simulation": 0.5,
    }]

    output_dir.mkdir(parents=True, exist_ok=True)

    write_csv(
        output_dir / "markov_order_test_summary.csv",
        list(summary[0].keys()),
        summary,
    )

    write_csv(
        output_dir / "markov_order_test_by_session.csv",
        list(observed["by_session"][0].keys()),
        observed["by_session"],
    )

    write_csv(
        output_dir / "markov_order_test_bootstrap_lr.csv",
        ["replicate", "lr_statistic_under_order1_null"],
        [
            {
                "replicate": i + 1,
                "lr_statistic_under_order1_null": f"{value:.8f}",
            }
            for i, value in enumerate(bootstrap_lr)
        ],
    )

    note = f"""KIEM DINH MARKOV BAC MOT SO VOI BAC HAI

Du lieu: {input_path}
So session: {data_info['n_sessions']}
So quan sat hop le: {data_info['n_observations']}
So doan lien tuc: {data_info['n_segments']}
So khoang gap sequence: {data_info['n_sequence_gaps']}
So bo ba (X[t-1], X[t], X[t+1]) duoc dung: {n}

H0: P(X[t+1] | X[t], X[t-1]) = P(X[t+1] | X[t])
H1: Thong tin X[t-1] cung giup du doan X[t+1].

Phuong phap:
- So sanh conditional log-likelihood bac 1 va bac 2 tren CUNG bo ba quan sat.
- Uoc luong ma tran Markov bac 1 rieng cho tung session de giam anh huong
  khac biet giua dia diem/buoi.
- Parametric bootstrap duoi H0 voi {args.bootstrap} lan lap.
- Jeffreys smoothing alpha=0.5 chi dung de mo phong duoi H0;
  log-likelihood quan sat duoc tinh bang MLE khong lam tron.
- Khong noi session va khong noi qua khoang sequence bi khuyet.

Ket qua:
LR = {observed_lr:.8f}
Bootstrap p-value = {p_boot:.6f}
AIC bac 1 = {aic1:.6f}; AIC bac 2 = {aic2:.6f}
BIC bac 1 = {bic1:.6f}; BIC bac 2 = {bic2:.6f}
Mo hinh duoc BIC uu tien: {preferred_bic}

Ket luan:
{conclusion}

LUU Y:
- Bootstrap p-value la kiem dinh plug-in theo mo hinh bac 1 rieng moi session.
- Khong bac bo H0 khong co nghia chung minh H0 dung tuyet doi.
- Ket qua nay danh gia phu thuoc bac 2; chua tu dong kiem tra cac gia dinh khac
  nhu dong nhat theo thoi gian, tinh dung yen, hay anh huong cua bien ngoai.
"""
    (output_dir / "README_markov_order_test.txt").write_text(note, encoding="utf-8")

    # Optional histogram, if matplotlib is already installed.
    try:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.hist(bootstrap_lr, bins=35, edgecolor="black", alpha=0.75)
        ax.axvline(
            observed_lr,
            color="red",
            linestyle="--",
            linewidth=2,
            label=f"Observed LR = {observed_lr:.2f}",
        )
        ax.set_title("Parametric Bootstrap: First-order Markov Null")
        ax.set_xlabel("Likelihood-ratio statistic")
        ax.set_ylabel("Frequency")
        ax.legend()
        fig.tight_layout()
        fig.savefig(
            output_dir / "markov_order_test_bootstrap.png",
            dpi=300,
            bbox_inches="tight",
        )
        plt.close(fig)
        plot_note = "Da tao markov_order_test_bootstrap.png"
    except ImportError:
        plot_note = "Bo qua bieu do bootstrap (chua cai matplotlib)."

    print("\nKIEM DINH MARKOV BAC MOT SO VOI BAC HAI - HOAN TAT")
    print(f"So session: {data_info['n_sessions']}")
    print(f"So quan sat: {data_info['n_observations']}")
    print(f"So bo ba dung kiem dinh: {n}")
    print(f"LR statistic: {observed_lr:.4f}")
    print(f"Bootstrap p-value: {p_boot:.4f}")
    print(f"AIC bac 1 / bac 2: {aic1:.2f} / {aic2:.2f}")
    print(f"BIC bac 1 / bac 2: {bic1:.2f} / {bic2:.2f}")
    print(f"BIC uu tien: {preferred_bic}")
    print("Ket luan:", conclusion)
    print("Ket qua luu tai:", output_dir)
    print(plot_note)


if __name__ == "__main__":
    main()
