import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = ["check_clean.py", "check_training_ready.py"]

codes = [subprocess.call([sys.executable, str(HERE / name)] + sys.argv[1:]) for name in SCRIPTS]

print()
print("=" * 40)
for name, code in zip(SCRIPTS, codes):
    print(f"{name:28s} {'OK' if code == 0 else 'FAILED'}")
print("OVERALL: " + ("ALL CHECKS PASSED - ready for training" if not any(codes) else "FIX THE FAILED CHECKS FIRST"))
sys.exit(1 if any(codes) else 0)
