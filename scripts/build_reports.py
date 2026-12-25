#!/usr/bin/env python3
"""Build the three deliverables into <run_dir>/draft from dataset.json.
  build_reports.py <run_dir> [--only xlsx,docx,pdf]
Runs the dataset checks first. Final files come only from: workspace.py release <run_dir>"""
import argparse, subprocess, sys
from pathlib import Path
from silib import *

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("run"); ap.add_argument("--only", default="xlsx,docx,pdf")
a = ap.parse_args()
run = Path(a.run).resolve()
if subprocess.run([sys.executable, str(Path(__file__).with_name("qc.py")), "dataset", str(run)]).returncode:
    die("the dataset has failures. Fix them before building.", 1)
ds = Dataset(run / "dataset.json")
profile, _ = load_profile(run.parent.parent / "profile.yaml")
(run / "draft").mkdir(exist_ok=True)
import importlib
for ext, name in (("xlsx", "Research_and_Tracking"), ("docx", "Content_and_Implementation"), ("pdf", "Manager_Recommendations")):
    if ext in a.only.split(","):
        out = run / "draft" / f"{slugify(ds.meta['client'])}_{name}.{ext}"
        try:
            importlib.import_module("build_" + ext).build(ds, profile, out)
        except ModuleNotFoundError as e:
            die(f"missing library '{e.name}'. Install with: pip install -r {Path(__file__).with_name('requirements.txt')}")
        except (DataError, KeyError) as e:
            die(f"{ext}: {e}", 1)
        print("Built", out)
