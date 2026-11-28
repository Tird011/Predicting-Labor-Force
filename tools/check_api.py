import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checker import Checker

c = Checker("API self-test")

c.section("1. Server starts")
try:
    from fastapi.testclient import TestClient
    from api.main import app
    from api.engine import engine
except ImportError as error:
    c.check("fastapi, uvicorn and httpx are installed", False, f"{error}; run pip install -r requirements.txt")
    sys.exit(c.finish())
c.check("fastapi, uvicorn and httpx are installed", True)

with TestClient(app) as client:
    health = client.get("/api/v1/health").json()
    if not c.check("health reports the model is loaded", health.get("model_loaded"), health.get("detail", "")):
        sys.exit(c.finish())
    c.check("API docs page is served", client.get("/docs").status_code == 200)
    paths = set(client.get("/api/v1/openapi.json").json()["paths"])
    expected = {f"/api/v1/{p}" for p in ["health", "meta", "rounds", "predict", "explain", "pattern", "patterns", "series"]}
    c.check("all 8 endpoints are published", expected <= paths, f"{len(paths)} paths")

    c.section("2. Metadata")
    meta = client.get("/api/v1/meta").json()
    c.check("meta lists 2 sexes and 6 age groups", len(meta["sexes"]) == 2 and len(meta["age_groups"]) == 6)
    c.check("meta date range is April 2005 to September 2026",
            (meta["first_date"], meta["last_date"]) == ("2005-04", "2026-09"))
    rounds = client.get("/api/v1/rounds").json()
    c.check("rounds lists 132 survey rounds in order", len(rounds) == 132
            and [r["round_id"] for r in rounds] == sorted(r["round_id"] for r in rounds))

    c.section("3. Predictions match the engine")
    query = {"sex": "Female", "age_group": "35-44", "year": 2025, "month": 7}
    response = client.get("/api/v1/predict", params=query)
    body = response.json()
    c.check("predict returns 200", response.status_code == 200)
    direct = engine.predict(**query)
    c.check("API prediction equals the engine prediction", body["prediction"] == direct["prediction"],
            f"{body['prediction']} vs {direct['prediction']}")
    c.check("band surrounds the prediction", body["band"]["low"] < body["prediction"] < body["band"]["high"])
    c.check("a survey month returns the PSA value and the 3-round lookup",
            body["actual"] is not None and body["lookup"]["value"] is not None)
    gap = client.get("/api/v1/predict", params={**query, "year": 2010, "month": 2}).json()
    c.check("a month without a survey round still predicts", gap["actual"] is None and gap["prediction"] > 0)

    explain = client.get("/api/v1/explain", params=query).json()
    votes = explain["trees"]["votes"]
    c.check("explain returns 300 tree votes", len(votes) == 300)
    c.check("mean of the tree votes equals the prediction", abs(sum(votes) / len(votes) - explain["prediction"]) < 0.01)
    c.check("explain returns the 19 encoded inputs", len(explain["encoding"]) == 19)

    pattern = client.get("/api/v1/pattern", params={"year": 2025, "month": 7}).json()
    c.check("pattern returns all 12 groups", len(pattern["cells"]) == 12)
    cell = next(x for x in pattern["cells"] if x["sex"] == "Female" and x["age_group"] == "35-44")
    c.check("pattern cell equals the single prediction", cell["prediction"] == body["prediction"])

    everything = client.get("/api/v1/patterns").json()
    c.check("patterns returns 132 rounds of 12 groups", len(everything["rounds"]) == 132
            and all(len(r["cells"]) == 12 for r in everything["rounds"]))
    last = everything["rounds"][-1]
    same = client.get("/api/v1/pattern", params={"year": last["year"], "month": last["month"]}).json()
    c.check("patterns agrees with pattern for the last round",
            all(abs(a["prediction"] - b["prediction"]) < 1e-9
                for a, b in zip(sorted(last["cells"], key=lambda x: (x["sex"], x["age_group"])),
                                sorted(same["cells"], key=lambda x: (x["sex"], x["age_group"])))))

    series = client.get("/api/v1/series", params={"sex": "Male", "age_group": "25-34"}).json()
    c.check("series has one point per survey round", len(series["points"]) == 132)

    c.section("4. Bad input is refused clearly")
    cases = {
        "unknown sex": {**query, "sex": "Other"},
        "unknown age group": {**query, "age_group": "10-14"},
        "month 13": {**query, "month": 13},
        "date before April 2005": {**query, "year": 2005, "month": 1},
        "date after September 2026": {**query, "year": 2026, "month": 12},
        "year as text": {**query, "year": "soon"},
    }
    for name, params in cases.items():
        status = client.get("/api/v1/predict", params=params).status_code
        c.check(f"{name} returns 422", status == 422, f"got {status}")
    c.check("browser from the Vite dev server is allowed (CORS)",
            client.get("/api/v1/health", headers={"Origin": "http://localhost:5173"})
            .headers.get("access-control-allow-origin") == "http://localhost:5173")

    c.section("5. Speed")
    start = time.perf_counter()
    for _ in range(50):
        client.get("/api/v1/predict", params=query)
    per_call = (time.perf_counter() - start) / 50 * 1000
    c.warn("one prediction takes under 100 ms", per_call < 100, f"{per_call:.1f} ms per call")
    start = time.perf_counter()
    for _ in range(10):
        client.get("/api/v1/explain", params=query)
    c.note(f"explain with 300 tree votes: {(time.perf_counter() - start) / 10 * 1000:.1f} ms per call")

sys.exit(c.finish())
