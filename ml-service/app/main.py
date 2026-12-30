"""AdmitAI model service. Only the Express server calls it, using a shared key."""

import hmac
import os
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, field_validator

from .exams import Cutoffs
from .predictor import Predictor
from .sop import analyse

KEY = os.environ.get("ML_API_KEY", "")
if not KEY:
    raise RuntimeError("Set ML_API_KEY. The Express server must use the same value.")

app = FastAPI(title="AdmitAI model service", version="1.0.0")
predictor = Predictor()
cutoffs = Cutoffs()


def check_key(x_api_key: str = Header(default="")):
    if not hmac.compare_digest(x_api_key.encode(), KEY.encode()):
        raise HTTPException(401, "Missing or wrong X-API-Key header.")


class Student(BaseModel):
    gre: int = Field(ge=260, le=340)
    toefl: int = Field(ge=0, le=120)
    university_rating: int = Field(ge=1, le=5)
    sop: float = Field(ge=1, le=5)
    lor: float = Field(ge=1, le=5)
    cgpa: float = Field(ge=0, le=10)
    research: Literal[0, 1]

    @field_validator("sop", "lor")
    @classmethod
    def half_steps(cls, value):
        if value * 2 != int(value * 2):
            raise ValueError("Ratings go in steps of 0.5.")
        return value


class Statement(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


class ExamQuery(BaseModel):
    exam: Literal["EAMCET", "NEET", "PGCET"]
    rank: int = Field(ge=1, le=3_000_000)
    category: str = Field(max_length=20)
    gender: str | None = Field(default=None, max_length=20)
    region: str | None = Field(default=None, max_length=60)
    course: str | None = Field(default=None, max_length=200)
    college: str | None = Field(default=None, max_length=100)
    show_beyond: bool = False
    page: int = Field(default=1, ge=1)


@app.get("/health")
def health():
    return {"status": "ok", "model": predictor.summary["selected"]["name"]}


@app.post("/predict", dependencies=[Depends(check_key)])
def predict(student: Student):
    return predictor.predict(student.model_dump())


@app.post("/sop", dependencies=[Depends(check_key)])
def sop(statement: Statement):
    try:
        return analyse(statement.text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/models", dependencies=[Depends(check_key)])
def models():
    return predictor.summary


@app.get("/exams", dependencies=[Depends(check_key)])
def exams():
    return cutoffs.options()


@app.post("/exams/check", dependencies=[Depends(check_key)])
def exams_check(query: ExamQuery):
    try:
        return cutoffs.check(**query.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
