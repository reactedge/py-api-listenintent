from fastapi import APIRouter, HTTPException
from openai import OpenAIError
from pydantic import ValidationError

from app.clients.openai_client import call_model
from app.config import settings
from app.schemas import Evaluation, Exercise

router = APIRouter(prefix="/v1/listenintent")


@router.post("/evaluate")
def evaluate(exercise: Exercise) -> Evaluation:
    if not settings.openai_api_key.get_secret_value().strip():
        raise HTTPException(503, "Évaluation indisponible.")
    try:
        return Evaluation.model_validate_json(call_model(exercise))
    except (OpenAIError, ValidationError) as error:
        raise HTTPException(502, "Évaluation impossible. Réessayez.") from error
