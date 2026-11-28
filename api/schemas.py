from typing import Literal, Optional

from pydantic import BaseModel, Field

Sex = Literal["Male", "Female"]
AgeGroup = Literal["15-24", "25-34", "35-44", "45-54", "55-64", "65+"]


class Metrics(BaseModel):
    MSE: float
    RMSE: float
    MAE: float
    R2: float


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    model_loaded: bool
    version: str
    detail: Optional[str] = None


class Meta(BaseModel):
    sexes: list[str]
    age_groups: list[str]
    first_date: str
    last_date: str
    model: str
    feature_set: str
    test_metrics: Metrics
    train_period: list[str]
    test_period: list[str]


class SurveyRound(BaseModel):
    round_id: int
    date: str
    year: int
    month: int
    in_training_data: bool


class Query(BaseModel):
    sex: Sex
    age_group: AgeGroup
    year: int
    month: int


class Band(BaseModel):
    low: float
    high: float
    basis: str


class Lookup(BaseModel):
    value: Optional[float]
    basis: str


class ModelInfo(BaseModel):
    name: str
    feature_set: str
    test_metrics: Metrics


class Prediction(BaseModel):
    input: Query
    features: dict
    prediction: float
    band: Band
    actual: Optional[float]
    lookup: Lookup
    in_training_data: bool
    model: ModelInfo


class EncodedValue(BaseModel):
    name: str
    value: float


class TreeVotes(BaseModel):
    count: int
    min: float
    median: float
    max: float
    std: float
    votes: list[float]


class Explanation(Prediction):
    encoding: list[EncodedValue]
    trees: Optional[TreeVotes]


class PatternCell(BaseModel):
    sex: Sex
    age_group: AgeGroup
    prediction: float
    actual: Optional[float]
    lookup: Optional[float]
    in_training_data: bool


class Pattern(BaseModel):
    year: int
    month: int
    era: str
    covid_phase: str
    band_half_width: float
    is_survey_round: bool
    cells: list[PatternCell] = Field(min_length=12, max_length=12)


class SeriesPoint(BaseModel):
    date: str
    actual: float
    predicted: float
    lookup: Optional[float]
    in_training_data: bool


class Series(BaseModel):
    sex: Sex
    age_group: AgeGroup
    points: list[SeriesPoint]


class Problem(BaseModel):
    error: str
    detail: str


class PatternCellFull(BaseModel):
    sex: Sex
    age_group: AgeGroup
    prediction: float
    actual: float
    lookup: Optional[float]
    in_training_data: bool


class PatternRound(BaseModel):
    round_id: int
    date: str
    year: int
    month: int
    era: str
    covid_phase: str
    in_training_data: bool
    cells: list[PatternCellFull]


class Patterns(BaseModel):
    band_half_width: float
    test_start: str
    rounds: list[PatternRound]
