"""Timestamp-aware numerical validation for TV2 Markov outputs."""
from __future__ import annotations
import argparse, csv, math
from pathlib import Path
import numpy as np
import pandas as pd

STATES=["Good","Fair","Weak","Disconnected"]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--results-dir",default="results/tv2_kq")
    ap.add_argument("--tolerance",type=float,default=1e-7)
    args=ap.parse_args()
    root=Path(__file__).resolve().parents[2]
    out=Path(args.results_dir); out=out if out.is_absolute() else root/out
    pfile=out/"markov_transition_probabilities.csv"
    sfile=out/"markov_stationary_distribution.csv"
    if not pfile.exists() or not sfile.exists():
        raise FileNotFoundError("Chạy markov_analysis.py trước.")
    pdf=pd.read_csv(pfile)
    sdf=pd.read_csv(sfile)
    rows=[]
    for (gt,gid),g in pdf.groupby(["group_type","group_id"],sort=False):
        g=g.set_index("from_state").reindex(STATES)
        mat=g[STATES].apply(pd.to_numeric,errors="coerce").to_numpy(float)
        complete=np.isfinite(mat).all()
        valid_rows=np.isfinite(mat).any(axis=1)
        row_sums=np.nansum(mat,axis=1)
        max_row_error=float(np.max(np.abs(row_sums[valid_rows]-1))) if valid_rows.any() else math.nan
        if complete and max_row_error <= args.tolerance:
            matrix_status="PASS"
        elif not complete:
            matrix_status="INCOMPLETE"
        else:
            matrix_status="FAIL"
        sg=sdf[(sdf.group_type==gt)&(sdf.group_id==gid)].set_index("state").reindex(STATES)
        pi=pd.to_numeric(sg["stationary_probability"],errors="coerce").to_numpy(float)
        if np.isfinite(mat).all() and np.isfinite(pi).all():
            residual=float(np.max(np.abs(pi@mat-pi)))
            sum_error=float(abs(pi.sum()-1))
            stationary_status="PASS" if residual<=args.tolerance and sum_error<=args.tolerance else "FAIL"
        else:
            residual=math.nan; sum_error=math.nan; stationary_status="NOT_AVAILABLE"
        missing=";".join(g.index[~valid_rows].tolist())
        rows.append({
            "group_type":gt,"group_id":gid,
            "transition_matrix_check":matrix_status,
            "max_row_sum_error":max_row_error,
            "missing_or_empty_from_states":missing,
            "stationary_check":stationary_status,
            "stationary_error":residual,
            "stationary_sum_error":sum_error,
            "tolerance":args.tolerance,
        })
    path=out/"markov_validation_report.csv"
    pd.DataFrame(rows).to_csv(path,index=False,encoding="utf-8-sig")
    print("MARKOV VALIDATION COMPLETED")
    print(pd.DataFrame(rows).transition_matrix_check.value_counts().to_string())
    print("\nStationary:")
    print(pd.DataFrame(rows).stationary_check.value_counts().to_string())
    print("Saved:",path)


if __name__=="__main__":
    main()
