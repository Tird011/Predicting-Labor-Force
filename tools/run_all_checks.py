import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = HERE.parent / "models" / "lfpr_model.joblib"

jobs = [
    ("check_clean.py", ["check_clean.py"] + sys.argv[1:]),
    ("check_training_ready.py", ["check_training_ready.py"] + sys.argv[1:]),
]
if MODEL.exists():
    jobs.append(("predict_cli.py --selftest", ["predict_cli.py", "--selftest"]))
    jobs.append(("check_api.py", ["check_api.py"]))

codes = [subprocess.call([sys.executable, str(HERE / args[0])] + args[1:]) for _, args in jobs]

print()
print("=" * 40)
for (name, _), code in zip(jobs, codes):
    print(f"{name:28s} {'OK' if code == 0 else 'FAILED'}")
if not MODEL.exists():
    print("predict_cli.py --selftest    skipped (run the notebook to create models/lfpr_model.joblib)")
    print("check_api.py                 skipped (same reason)")
print("OVERALL: " + ("ALL CHECKS PASSED - ready for training" if not any(codes) else "FIX THE FAILED CHECKS FIRST"))
sys.exit(1 if any(codes) else 0)
