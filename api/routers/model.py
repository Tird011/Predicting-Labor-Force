from fastapi import APIRouter, Query

from ..engine import engine
from ..schemas import AgeGroup, Explanation, Pattern, Patterns, Prediction, Series, Sex

router = APIRouter(tags=["model"])

YEAR = Query(ge=2005, le=2026, examples=[2025])
MONTH = Query(ge=1, le=12, examples=[7])


@router.get("/predict", response_model=Prediction)
def predict(sex: Sex, age_group: AgeGroup, year: int = YEAR, month: int = MONTH):
    return engine.predict(sex, age_group, year, month)


@router.get("/explain", response_model=Explanation)
def explain(sex: Sex, age_group: AgeGroup, year: int = YEAR, month: int = MONTH):
    return engine.explain(sex, age_group, year, month)


@router.get("/pattern", response_model=Pattern)
def pattern(year: int = YEAR, month: int = MONTH):
    return engine.pattern(year, month)


@router.get("/series", response_model=Series)
def series(sex: Sex, age_group: AgeGroup):
    return {"sex": sex, "age_group": age_group, "points": engine.series(sex, age_group)}


@router.get("/patterns", response_model=Patterns)
def patterns():
    return engine.patterns()
