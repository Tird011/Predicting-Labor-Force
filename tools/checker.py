class Checker:
    def __init__(self, title):
        self.title = title
        self.passed = 0
        self.failed = 0
        self.warned = 0
        print()
        print(title)
        print("=" * len(title))

    def section(self, name):
        print()
        print(name)

    def check(self, name, ok, detail=""):
        ok = bool(ok)
        if ok:
            self.passed += 1
        else:
            self.failed += 1
        self._print("PASS" if ok else "FAIL", name, detail)
        return ok

    def warn(self, name, ok, detail=""):
        ok = bool(ok)
        if ok:
            self.passed += 1
        else:
            self.warned += 1
        self._print("PASS" if ok else "WARN", name, detail)
        return ok

    def note(self, text):
        print(f"  [INFO] {text}")

    def _print(self, status, name, detail):
        suffix = f"  ({detail})" if detail else ""
        print(f"  [{status}] {name}{suffix}")

    def finish(self):
        print()
        print(f"Result: {self.passed} passed, {self.warned} warnings, {self.failed} failed")
        print("STATUS: " + ("READY" if self.failed == 0 else "NOT READY - fix the FAIL lines above"))
        return 0 if self.failed == 0 else 1
