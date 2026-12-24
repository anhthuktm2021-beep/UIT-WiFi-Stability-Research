"""
Timestamp-aware sensitivity analysis for TV2 Markov results.
Scenario A: all 30 sessions, excluding timestamp gaps > 1.5 seconds.
Scenario B: same timestamp rule, but additionally excluding the four audited
high-Internet-loss sessions. Scenario B is supplementary, not the primary result.
"""
from __future__ import annotations
import argparse, csv, math, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from markov_analysis import (
    STATES, read_input, build_transition_audit, group_definitions,
    analyze_group, fmt, write_csv
)

FLAGGED_SESSIONS = [
    "L10_PUB_AFT", "L13_PUB_AFT", "L13_PUB_MOR", "L14_PUB_AFT"
]


def summarize_scenario(df, audit, exclude_flagged):
    if exclude_flagged:
        used_ids=set(df["session_id"])-set(FLAGGED_SESSIONS)
    else:
        used_ids=set(df["session_id"])
    d=df[df["session_id"].isin(used_ids)].copy()
    e=audit[audit["session_id"].isin(used_ids)].copy()
    res=analyze_group(d,e)
    return d,e,res


def make_group_key_rows(df, audit, scenario):
    rows=[]
    for gt,gid,sessions in group_definitions(df):
        d=df[df.session_id.isin(sessions)]
        e=audit[audit.session_id.isin(sessions)]
        r=analyze_group(d,e)
        rows.append({
            "scenario":scenario,"group_type":gt,"group_id":gid,
            "n_observations":r["n_obs"],
            "n_valid_transitions":r["n_transitions"],
            "P_Good_to_Good":fmt(r["pgg"]),
            "P_Good_to_Disconnected":fmt(r["p_gd"]),
            "P_Disconnected_to_Good":fmt(r["p_dg"]),
            "P_Disconnected_to_Disconnected":fmt(r["p_dd"]),
            "stationary_P_Good":fmt(r["pi"][0] if r["pi"] is not None else math.nan),
            "stationary_status":r["pi_status"],
        })
    return rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",default="data/processed/wifi_markov_internet.csv")
    parser.add_argument("--output-dir",default="results/tv2_kq/sensitivity")
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    inp=Path(args.input); inp=inp if inp.is_absolute() else root/inp
    out=Path(args.output_dir); out=out if out.is_absolute() else root/out
    df=read_input(inp)
    audit=build_transition_audit(df)
    a_df,a_edges,a=summarize_scenario(df,audit,False)
    b_df,b_edges,b=summarize_scenario(df,audit,True)

    metric_keys=[
        ("P_Good_to_Good","pgg"),("P_Good_to_Disconnected","p_gd"),
        ("P_Disconnected_to_Good","p_dg"),("P_Disconnected_to_Disconnected","p_dd"),
        ("stationary_Good","pi_good"),("stationary_Fair","pi_fair"),
        ("stationary_Weak","pi_weak"),("stationary_Disconnected","pi_disconnected")
    ]
    def scenario_row(name,d,e,r):
        pi=r["pi"]
        vals={"P_Good_to_Good":r["pgg"],"P_Good_to_Disconnected":r["p_gd"],
              "P_Disconnected_to_Good":r["p_dg"],"P_Disconnected_to_Disconnected":r["p_dd"],
              "stationary_Good":pi[0] if pi is not None else math.nan,
              "stationary_Fair":pi[1] if pi is not None else math.nan,
              "stationary_Weak":pi[2] if pi is not None else math.nan,
              "stationary_Disconnected":pi[3] if pi is not None else math.nan}
        return {
            "scenario":name,"n_observations":len(d),"n_sessions":d.session_id.nunique(),
            "n_candidate_adjacent_pairs":len(e),
            "n_valid_transitions":r["n_transitions"],
            "n_timestamp_exclusions":int(
                e["decision"].str.startswith("EXCLUDED_TIMESTAMP").sum()
            ),
            "n_short_interval_warnings_retained":int(e.short_interval_warning_lt_0_75s.sum()),
            "n_subsecond_intervals_retained":int(e.subsecond_interval_lt_1s.sum()),
            "empirical_Good_share":fmt(r["empirical"][0]),
            "empirical_Fair_share":fmt(r["empirical"][1]),
            "empirical_Weak_share":fmt(r["empirical"][2]),
            "empirical_Disconnected_share":fmt(r["empirical"][3]),
            "stationary_status":r["pi_status"],
            **{k:fmt(v) for k,v in vals.items()}
        }
    rows=[
        scenario_row("A_ALL_30_SESSIONS_TIMESTAMP_CLEANED",a_df,a_edges,a),
        scenario_row("B_EXCLUDE_4_FLAGGED_SESSIONS_TIMESTAMP_CLEANED",b_df,b_edges,b)
    ]
    # Delta in numeric fields
    ra,rb=rows
    delta={"scenario":"DELTA_B_MINUS_A"}
    numeric=[k for k in ra if k not in ("scenario","stationary_status")]
    for k in numeric:
        try:
            va=float(ra[k]); vb=float(rb[k])
            delta[k]=fmt(vb-va)
        except Exception:
            delta[k]=""
    delta["stationary_status"]="comparison_only"
    rows.append(delta)

    # Overall matrices
    matrix_rows=[]
    for scenario, r in [("A_ALL_30_SESSIONS_TIMESTAMP_CLEANED",a),
                        ("B_EXCLUDE_4_FLAGGED_SESSIONS_TIMESTAMP_CLEANED",b)]:
        for i,s in enumerate(STATES):
            matrix_rows.append({
                "scenario":scenario,"from_state":s,
                **{STATES[j]:fmt(r["P"][i,j]) for j in range(4)},
                "n_from_state":int(r["outgoing"][i])
            })
    # Group-wise comparison A vs B
    group_rows=[]
    all_a=make_group_key_rows(df,audit,"A")
    # B group keys based on surviving data, but preserve keys from A
    b_keys=set(b_df.session_id)
    b_groups=make_group_key_rows(b_df,b_edges,"B")
    b_map={(x["group_type"],x["group_id"]):x for x in b_groups}
    for ar in all_a:
        key=(ar["group_type"],ar["group_id"])
        br=b_map.get(key)
        row={"group_type":key[0],"group_id":key[1]}
        for col in ["n_observations","n_valid_transitions"]:
            row[f"{col}_A"]=ar[col]
            row[f"{col}_B"]=br[col] if br else 0
        for col in ["P_Good_to_Good","P_Good_to_Disconnected",
                    "P_Disconnected_to_Good","P_Disconnected_to_Disconnected",
                    "stationary_P_Good"]:
            row[f"{col}_A"]=ar[col]
            row[f"{col}_B"]=br[col] if br else ""
            try:
                row[f"{col}_delta_B_minus_A"]=fmt(float(row[f"{col}_B"])-float(row[f"{col}_A"]))
            except Exception:
                row[f"{col}_delta_B_minus_A"]=""
        row["stationary_status_A"]=ar["stationary_status"]
        row["stationary_status_B"]=br["stationary_status"] if br else "NO_DATA_AFTER_EXCLUSION"
        group_rows.append(row)

    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/"sensitivity_overall_metrics.csv",rows)
    write_csv(out/"sensitivity_overall_transition_matrix.csv",matrix_rows)
    write_csv(out/"sensitivity_group_comparison.csv",group_rows)
    excluded_rows=[]
    for sid in FLAGGED_SESSIONS:
        s=df[df.session_id==sid]
        excluded_rows.append({
            "session_id":sid,"n_observations":len(s),
            "reason":"Flagged in prior Gateway-vs-Internet audit for very high Internet non-response; retained in primary analysis and excluded only in supplementary Scenario B."
        })
    write_csv(out/"sensitivity_excluded_sessions.csv",excluded_rows)
    (out/"README_sensitivity.txt").write_text(
        "Timestamp-aware sensitivity analysis. Scenario A is primary and retains all 30 sessions. "
        "Both scenarios remove transitions with timestamp gaps >1.5s, including L08_PUB_MOR 272->273. "
        "Scenario B additionally excludes four previously flagged sessions and is supplementary only. "
        "Short positive intervals <0.75s are flagged but retained. See markov_timestamp_transition_audit.csv.\n",
        encoding="utf-8"
    )
    print("SENSITIVITY ANALYSIS UPDATED")
    print(rows[0])
    print(rows[1])
    print("Output:",out)


if __name__=="__main__":
    main()
