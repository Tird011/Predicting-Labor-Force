from fastapi import APIRouter

from ..config import settings
from ..engine import engine
from ..schemas import Health, Meta, SurveyRound

router = APIRouter(tags=["system"])


@router.get("/health", response_model=Health)
def health():
    try:
        engine.load_model()
        return Health(status="ok", model_loaded=True, version=settings.version)
    except FileNotFoundError as error:
        return Health(status="degraded", model_loaded=False, version=settings.version, detail=str(error))


@router.get("/meta", response_model=Meta)
def meta():
    return engine.meta()


@router.get("/rounds", response_model=list[SurveyRound])
def rounds():
    return engine.rounds()
