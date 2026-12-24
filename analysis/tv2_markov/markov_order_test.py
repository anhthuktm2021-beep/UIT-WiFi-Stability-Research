"""
Timestamp-aware first- vs second-order Markov test for UIT Wi-Fi data.

Primary rule shared with markov_analysis.py:
- Split a session if sequence is not consecutive, timestamp is invalid/non-increasing,
  or elapsed time between consecutive sequence rows exceeds 1.5 seconds.
- Thus L08_PUB_MOR sequence 272->273 (44.627 s) is removed as a transition
  and splits the segment; it creates two excluded order-2 triples.
- Positive intervals below 0.75 s are retained but reported as cadence warnings.
"""
from __future__ import annotations
import argparse, csv, math
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

STATES = ["Good", "Fair", "Weak", "Disconnected"]
STATE_TO_ID = {s:i for i,s in enumerate(STATES)}
N_STATES = len(STATES)
MAX_GAP_SECONDS = 1.5
SHORT_INTERVAL_WARNING_SECONDS = 0.75


def parse_time(s):
    try:
        return datetime.fromisoformat(str(s))
    except Exception:
        return None


def load_sessions(input_path: Path):
    if not input_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {input_path}")
    grouped = defaultdict(list)
    with input_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"session_id","sequence","status","timestamp"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"File thiếu cột: {sorted(missing)}")
        has_target = "target" in (reader.fieldnames or [])
        for row in reader:
            if has_target and (row.get("target") or "").strip().lower() != "internet":
                continue
            sid = (row.get("session_id") or "").strip()
            status = (row.get("status") or "").strip()
            if not sid or status not in STATE_TO_ID:
                continue
            try:
                seq = int(float(row["sequence"]))
            except (TypeError, ValueError):
                continue
            ts = parse_time(row["timestamp"])
            grouped[sid].append((seq, STATE_TO_ID[status], ts, row["timestamp"]))

    sessions = {}
    total_obs = 0
    total_segments = 0
    seq_gaps = 0
    timestamp_breaks = 0
    short_warnings = 0
    subsecond_intervals = 0
    candidate_pairs = 0
    for sid, items in grouped.items():
        items.sort(key=lambda x:x[0])
        seqs=[x[0] for x in items]
        if len(seqs)!=len(set(seqs)):
            raise ValueError(f"Session {sid}: sequence trùng.")
        segments=[]
        current=[]
        prev=None
        for item in items:
            seq, state, ts, ts_text = item
            split_reason = None
            if prev is not None:
                pseq, pstate, pts, pts_text = prev
                candidate_pairs += 1
                if seq != pseq+1:
                    split_reason="SEQUENCE_GAP"
                    seq_gaps += 1
                elif ts is None or pts is None:
                    split_reason="INVALID_TIMESTAMP"
                    timestamp_breaks += 1
                else:
                    dt=(ts-pts).total_seconds()
                    if dt <= 0:
                        split_reason="NON_INCREASING_TIMESTAMP"
                        timestamp_breaks += 1
                    elif dt > MAX_GAP_SECONDS:
                        split_reason="TIMESTAMP_GAP_GT_1_5S"
                        timestamp_breaks += 1
                    else:
                        if dt < 1.0:
                            subsecond_intervals += 1
                        if dt < SHORT_INTERVAL_WARNING_SECONDS:
                            short_warnings += 1
            if split_reason:
                if current:
                    segments.append(np.asarray(current,dtype=np.int8))
                current=[]
            current.append(state)
            prev=item
        if current:
            segments.append(np.asarray(current,dtype=np.int8))
        sessions[sid]=segments
        total_obs += len(items)
        total_segments += len(segments)
    if not sessions:
        raise ValueError("Không có quan sát Internet hợp lệ.")
    return sessions, {
        "n_sessions":len(sessions),
        "n_observations":total_obs,
        "n_segments":total_segments,
        "n_sequence_gaps":seq_gaps,
        "n_timestamp_breaks":timestamp_breaks,
        "n_short_interval_warnings_retained":short_warnings,
        "n_subsecond_intervals_retained":subsecond_intervals,
        "n_candidate_adjacent_pairs":candidate_pairs,
        "n_valid_transitions":candidate_pairs-seq_gaps-timestamp_breaks,
    }


def transition_counts_from_segments(segments):
    counts=np.zeros((N_STATES,N_STATES),dtype=np.int64)
    for seq in segments:
        if len(seq)>=2:
            np.add.at(counts,(seq[:-1],seq[1:]),1)
    return counts


def triple_counts_from_segments(segments):
    c1=np.zeros((N_STATES,N_STATES),dtype=np.int64)
    c2=np.zeros((N_STATES,N_STATES,N_STATES),dtype=np.int64)
    n=0
    for seq in segments:
        if len(seq)<3: continue
        prev,current,nxt=seq[:-2],seq[1:-1],seq[2:]
        np.add.at(c1,(current,nxt),1)
        np.add.at(c2,(prev,current,nxt),1)
        n += len(seq)-2
    return c1,c2,n


def loglik(counts):
    totals=counts.sum(axis=-1,keepdims=True)
    probs=np.divide(counts,totals,out=np.zeros(counts.shape,float),where=totals>0)
    mask=counts>0
    safe=np.where(mask,probs,1.0)
    return float(np.sum(np.where(mask,counts*np.log(safe),0.0)))


def param_counts(c1,c2):
    return 3*int(np.count_nonzero(c1.sum(axis=1)>0)), 3*int(np.count_nonzero(c2.sum(axis=2)>0))


def analyze_observed(sessions):
    ll1=ll2=0.0
    k1=k2=ntrip=0
    by_session=[]
    null={}
    for sid,segments in sorted(sessions.items()):
        c1,c2,n=triple_counts_from_segments(segments)
        l1,l2=loglik(c1),loglik(c2)
        p1,p2=param_counts(c1,c2)
        pair_counts=transition_counts_from_segments(segments).astype(float)
        alpha=.5
        pnull=(pair_counts+alpha)/(pair_counts.sum(axis=1,keepdims=True)+alpha*N_STATES)
        null[sid]=pnull
        by_session.append({
            "session_id":sid,
            "n_observations":int(sum(len(s) for s in segments)),
            "n_segments":len(segments),
            "n_valid_transitions":int(sum(max(0,len(s)-1) for s in segments)),
            "n_triples":n,
            "loglik_order1":l1,
            "loglik_order2":l2,
            "lr_statistic_descriptive":max(0.0,2*(l2-l1)),
            "parameters_order1":p1,
            "parameters_order2":p2,
        })
        ll1+=l1; ll2+=l2; k1+=p1; k2+=p2; ntrip+=n
    return {"ll1":ll1,"ll2":ll2,"lr":max(0.0,2*(ll2-ll1)),
            "k1":k1,"k2":k2,"n_triples":ntrip,
            "by_session":by_session,"null_transition":null}


def batch_loglik(counts):
    totals=counts.sum(axis=-1,keepdims=True)
    probs=np.divide(counts,totals,out=np.zeros(counts.shape,float),where=totals>0)
    mask=counts>0
    safe=np.where(mask,probs,1.0)
    axes=tuple(range(1,counts.ndim))
    return np.sum(np.where(mask,counts*np.log(safe),0.0),axis=axes)


def batched_counts(encoded, n_context, n_outcomes, reps):
    # encoded shape: (reps, number of time positions)
    offsets=(np.arange(reps,dtype=np.int64)[:,None]*n_context)
    flat=(encoded+offsets).ravel()
    c=np.bincount(flat,minlength=reps*n_context)
    return c.reshape((reps,n_context//n_outcomes,n_outcomes))


def simulate_bootstrap_lr(sessions,null_transition,reps,seed):
    rng=np.random.default_rng(seed)
    lr_values=np.zeros(reps,float)
    for sid,segments in sorted(sessions.items()):
        p=null_transition[sid]
        cdf=np.cumsum(p,axis=1)
        ll1_b=np.zeros(reps,float)
        ll2_b=np.zeros(reps,float)
        for observed in segments:
            n=len(observed)
            if n<3: continue
            sim=np.empty((reps,n),dtype=np.int8)
            sim[:,0]=observed[0]; sim[:,1]=observed[1]
            for t in range(1,n-1):
                u=rng.random(reps)
                cur=sim[:,t]
                nxt=(u[:,None]>cdf[cur]).sum(axis=1)
                sim[:,t+1]=np.minimum(nxt,N_STATES-1)
            prev,cur,nxt=sim[:,:-2],sim[:,1:-1],sim[:,2:]
            enc1=(cur*N_STATES+nxt).astype(np.int64)
            enc2=(prev*N_STATES*N_STATES+cur*N_STATES+nxt).astype(np.int64)
            c1=batched_counts(enc1,N_STATES*N_STATES,N_STATES,reps)
            # 64 pair contexts x 4 outcomes
            c2=batched_counts(enc2,N_STATES**3,N_STATES,reps).reshape(reps,N_STATES,N_STATES,N_STATES)
            ll1_b += batch_loglik(c1)
            ll2_b += batch_loglik(c2)
        lr_values += 2.0*(ll2_b-ll1_b)
    return np.maximum(lr_values,0.0)


def write_csv(path, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys()),lineterminator="\n")
        w.writeheader(); w.writerows(rows)


def main():
    parser=argparse.ArgumentParser(description="Timestamp-aware Markov order 1 vs order 2 test.")
    parser.add_argument("--input",default="data/processed/wifi_markov_internet.csv")
    parser.add_argument("--output-dir",default="results/tv2_kq/markov_order_test")
    parser.add_argument("--bootstrap",type=int,default=1999)
    parser.add_argument("--seed",type=int,default=20261216)
    parser.add_argument("--alpha",type=float,default=0.05)
    args=parser.parse_args()
    if args.bootstrap<99: raise ValueError("Dùng ít nhất 99 bootstrap; báo cáo nên dùng 1999.")
    root=Path(__file__).resolve().parents[2]
    inp=Path(args.input); inp=inp if inp.is_absolute() else root/inp
    out=Path(args.output_dir); out=out if out.is_absolute() else root/out
    sessions,info=load_sessions(inp)
    obs=analyze_observed(sessions)
    boots=simulate_bootstrap_lr(sessions,obs["null_transition"],args.bootstrap,args.seed)
    exceed=int(np.sum(boots>=obs["lr"]))
    p=(exceed+1)/(args.bootstrap+1)
    n=obs["n_triples"]; k1=obs["k1"]; k2=obs["k2"]
    aic1=2*k1-2*obs["ll1"]; aic2=2*k2-2*obs["ll2"]
    bic1=math.log(n)*k1-2*obs["ll1"]; bic2=math.log(n)*k2-2*obs["ll2"]
    conclusion=("Bác bỏ H0 ở mức ý nghĩa đã chọn." if p<args.alpha else
        "Chưa đủ bằng chứng bác bỏ H0; dữ liệu chưa cho thấy cải thiện bậc hai có ý nghĩa.")
    summary=[{
        **info,"timestamp_gap_threshold_seconds":MAX_GAP_SECONDS,
        "short_interval_warning_threshold_seconds":SHORT_INTERVAL_WARNING_SECONDS,
        "n_triples_used":n,
        "loglik_order1":obs["ll1"],"loglik_order2":obs["ll2"],
        "lr_statistic":obs["lr"],"bootstrap_replicates":args.bootstrap,
        "bootstrap_exceedances":exceed,"bootstrap_p_value":p,
        "bootstrap_lr_mean":float(np.mean(boots)),"bootstrap_lr_q95":float(np.quantile(boots,.95)),
        "parameters_order1":k1,"parameters_order2":k2,
        "AIC_order1":aic1,"AIC_order2":aic2,
        "BIC_order1":bic1,"BIC_order2":bic2,
        "preferred_model_by_BIC":"ORDER_1" if bic1<bic2 else "ORDER_2",
        "significance_level":args.alpha,"conclusion":conclusion,
        "bootstrap_alpha_for_null_simulation":0.5,
        "bootstrap_seed":args.seed,
    }]
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/"markov_order_test_summary.csv",summary)
    write_csv(out/"markov_order_test_by_session.csv",obs["by_session"])
    write_csv(out/"markov_order_test_bootstrap_lr.csv",[
        {"replicate":i+1,"lr_statistic_under_order1_null":float(v)}
        for i,v in enumerate(boots)])
    readme=f"""KIEM DINH MARKOV BAC MOT VA BAC HAI - CO XET TIMESTAMP

Input: {inp}
Timestamp break rule: split if elapsed time > {MAX_GAP_SECONDS:.1f}s.
Sub-second intervals retained: {info["n_subsecond_intervals_retained"]}; intervals < {SHORT_INTERVAL_WARNING_SECONDS:.2f}s flagged but retained.
Excluded timestamp break(s): {info['n_timestamp_breaks']}
Sequence gaps: {info['n_sequence_gaps']}
Valid transitions: {info['n_valid_transitions']}
Triple windows used: {n}

H0: P(X[t+1] | X[t], X[t-1]) = P(X[t+1] | X[t]).
H1: the previous state adds predictive information.

LR = {obs['lr']:.8f}
Bootstrap reps = {args.bootstrap}; exceedances = {exceed}; p = {p:.6f}
AIC order 1 = {aic1:.4f}; order 2 = {aic2:.4f}
BIC order 1 = {bic1:.4f}; order 2 = {bic2:.4f}
Conclusion: {conclusion}

Important: the 44.627-second interval L08_PUB_MOR sequence 272->273 splits the
segment. Both order-2 triple windows that cross this break are excluded:
(271,272,273) and (272,273,274). Therefore 8,940 old triples become 8,938.
The 27 positive sub-0.75-second intervals in the same session are retained
under the agreed >1.5s gap exclusion rule but reported as cadence warnings.
The test is a plug-in parametric bootstrap under a session-specific order-1 null;
non-rejection does not prove the first-order assumption is exactly true.
"""
    (out/"README_markov_order_test.txt").write_text(readme,encoding="utf-8")
    try:
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots(figsize=(8,5))
        ax.hist(boots,bins=35,edgecolor="black",alpha=.75)
        ax.axvline(obs["lr"],color="red",linestyle="--",linewidth=2,label=f"Observed LR={obs['lr']:.2f}")
        ax.set_title("Timestamp-aware parametric bootstrap under Markov order-1 null")
        ax.set_xlabel("Likelihood-ratio statistic"); ax.set_ylabel("Frequency")
        ax.legend(); fig.tight_layout()
        fig.savefig(out/"markov_order_test_bootstrap.png",dpi=300,bbox_inches="tight")
        plt.close(fig)
    except ImportError:
        pass
    print("MARKOV ORDER TEST TIMESTAMP-AWARE COMPLETED")
    print("Sessions:",info["n_sessions"],"Observations:",info["n_observations"])
    print("Valid transitions:",info["n_valid_transitions"])
    print("Timestamp breaks:",info["n_timestamp_breaks"],"Sub-second intervals retained:",info["n_subsecond_intervals_retained"],"Very short warnings:",info["n_short_interval_warnings_retained"])
    print("Triples:",n,"LR:",round(obs["lr"],6),"Bootstrap p:",round(p,6))
    print("AIC:",round(aic1,2),round(aic2,2),"BIC:",round(bic1,2),round(bic2,2))
    print("Output:",out)


if __name__=="__main__":
    main()
