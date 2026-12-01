"""Run every example and report pass/fail.  Usage: python run_all.py"""
import pathlib
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parent.parent
failed = []
for f in sorted([*root.glob("exercises/*.py"), *root.glob("[0-9][0-9]_*/*.py"), *root.glob("[0-9][0-9]_*/deep_dives/*.py")]):
    r = subprocess.run([sys.executable, str(f)], capture_output=True, text=True, timeout=120)
    status = "ok  " if r.returncode == 0 else "FAIL"
    print(f"{status} {f.relative_to(root)}")
    if r.returncode:
        failed.append(f)
        print(r.stderr[-800:])
print(f"\n{len(failed)} failed")
sys.exit(1 if failed else 0)
