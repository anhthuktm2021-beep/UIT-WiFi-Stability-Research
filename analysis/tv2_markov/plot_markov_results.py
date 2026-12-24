"""Create the three timestamp-aware Markov figures for TV2."""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

STATES=["Good","Fair","Weak","Disconnected"]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--results-dir",default="results/tv2_kq")
    args=ap.parse_args()
    root=Path(__file__).resolve().parents[2]
    out=Path(args.results_dir); out=out if out.is_absolute() else root/out
    figdir=out/"figures"; figdir.mkdir(parents=True,exist_ok=True)
    prob=pd.read_csv(out/"markov_transition_probabilities.csv")
    summary=pd.read_csv(out/"markov_summary.csv")

    # 1) Overall transition heatmap
    overall=prob[(prob.group_type=="overall") & (prob.group_id=="ALL")].set_index("from_state").reindex(STATES)
    mat=overall[STATES].apply(pd.to_numeric,errors="coerce").to_numpy(float)
    cmap=plt.cm.YlGnBu.copy()
    cmap.set_bad("lightgray")
    masked=np.ma.masked_invalid(mat)
    fig,ax=plt.subplots(figsize=(8,6))
    im=ax.imshow(masked,cmap=cmap,vmin=0,vmax=1)
    ax.set_xticks(range(4),STATES)
    ax.set_yticks(range(4),STATES)
    ax.set_xlabel("Trạng thái kế tiếp")
    ax.set_ylabel("Trạng thái hiện tại")
    ax.set_title("Ma trận xác suất chuyển trạng thái Markov – Toàn bộ dữ liệu")
    for i in range(4):
        for j in range(4):
            label="N/A" if not np.isfinite(mat[i,j]) else f"{mat[i,j]:.3f}"
            ax.text(j,i,label,ha="center",va="center")
    fig.colorbar(im,ax=ax,label="Xác suất chuyển trạng thái")
    fig.tight_layout()
    fig.savefig(figdir/"markov_heatmap_overall.png",dpi=300,bbox_inches="tight")
    plt.close(fig)

    # 2) P(Good -> Good) by location
    loc=summary[summary.group_type=="location"].copy()
    loc["P_Good_to_Good"]=pd.to_numeric(loc["P_Good_to_Good"],errors="coerce")
    loc=loc.sort_values("group_id")
    fig,ax=plt.subplots(figsize=(11,5.8))
    vals=loc["P_Good_to_Good"].to_numpy(float)
    bars=ax.bar(loc["group_id"],np.nan_to_num(vals,nan=0.0))
    for bar,val in zip(bars,vals):
        if np.isfinite(val):
            ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+0.012,f"{val:.1%}",ha="center",va="bottom",fontsize=8)
        else:
            ax.text(bar.get_x()+bar.get_width()/2,0.015,"N/A",ha="center",va="bottom",fontsize=8)
    ax.set_ylim(0,1)
    ax.set_ylabel("P(Good → Good)")
    ax.set_xlabel("Địa điểm")
    ax.set_title("Xác suất duy trì trạng thái Good theo địa điểm")
    fig.tight_layout()
    fig.savefig(figdir/"markov_p_good_good_by_location.png",dpi=300,bbox_inches="tight")
    plt.close(fig)

    # 3) Stationary Good by location
    loc["stationary_P_Good"]=pd.to_numeric(loc["stationary_P_Good"],errors="coerce")
    vals=loc["stationary_P_Good"].to_numpy(float)
    fig,ax=plt.subplots(figsize=(11,5.8))
    bars=ax.bar(loc["group_id"],np.nan_to_num(vals,nan=0.0))
    for bar,val in zip(bars,vals):
        if np.isfinite(val):
            ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+0.012,f"{val:.1%}",ha="center",va="bottom",fontsize=8)
        else:
            ax.text(bar.get_x()+bar.get_width()/2,0.015,"N/A",ha="center",va="bottom",fontsize=8)
    ax.set_ylim(0,1)
    ax.set_ylabel("Xác suất Good trong phân phối dừng")
    ax.set_xlabel("Địa điểm")
    ax.set_title("Phân phối dừng của trạng thái Good theo địa điểm")
    fig.tight_layout()
    fig.savefig(figdir/"markov_stationary_good_by_location.png",dpi=300,bbox_inches="tight")
    plt.close(fig)

    print("Đã tạo 3 biểu đồ trong:",figdir)


if __name__=="__main__":
    main()
