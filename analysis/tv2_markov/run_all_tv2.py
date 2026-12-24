"""Run all TV2 Markov analysis steps in the correct order."""
from __future__ import annotations
import argparse, subprocess, sys
import os
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--bootstrap",type=int,default=1999)
    args=ap.parse_args()
    root=Path(__file__).resolve().parents[2]
    base=root/"analysis"/"tv2_markov"
    venv_python = root / ".venv" / (
        "Scripts/python.exe" if os.name == "nt" else "bin/python"
    )
    python_executable = str(venv_python if venv_python.exists() else sys.executable)
    steps=[
        [python_executable,str(base/"markov_analysis.py")],
        [python_executable,str(base/"markov_validation.py")],
        [python_executable,str(base/"sensitivity_analysis.py")],
        [python_executable,str(base/"markov_order_test.py"),"--bootstrap",str(args.bootstrap),"--seed","20261216"],
        [python_executable,str(base/"plot_markov_results.py")],
    ]
    for cmd in steps:
        print("\n>>>"," ".join(cmd),flush=True)
        subprocess.run(cmd,cwd=root,check=True)
    print("\nTV2 PIPELINE COMPLETED")
    print("Outputs:",root/"results"/"tv2_kq")

if __name__=="__main__":
    main()
