"""Run all TV2 Markov analysis steps in the correct order."""
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--bootstrap",type=int,default=1999)
    args=ap.parse_args()
    root=Path(__file__).resolve().parents[2]
    base=root/"analysis"/"tv2_markov"
    steps=[
        [sys.executable,str(base/"markov_analysis.py")],
        [sys.executable,str(base/"markov_validation.py")],
        [sys.executable,str(base/"sensitivity_analysis.py")],
        [sys.executable,str(base/"markov_order_test.py"),"--bootstrap",str(args.bootstrap),"--seed","20261216"],
        [sys.executable,str(base/"plot_markov_results.py")],
    ]
    for cmd in steps:
        print("\\n>>>"," ".join(cmd),flush=True)
        subprocess.run(cmd,cwd=root,check=True)
    print("\\nTV2 PIPELINE COMPLETED")
    print("Outputs:",root/"results"/"tv2_kq")

if __name__=="__main__":
    main()
