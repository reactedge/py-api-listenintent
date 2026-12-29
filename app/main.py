from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.traffic import TrafficLimits
from app.routes.evaluate import router

app = FastAPI(title="Listen Intent")
app.add_middleware(TrafficLimits)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins(),
    allow_methods=["GET", "HEAD", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)
app.include_router(router)


@app.exception_handler(HTTPException)
async def service_error(_request: Request, error: HTTPException) -> JSONResponse:
    return JSONResponse({"error": error.detail}, status_code=error.status_code)


@app.exception_handler(RequestValidationError)
async def invalid_exercise(
    _request: Request, _error: RequestValidationError
) -> JSONResponse:
    return JSONResponse({"error": "Exercice invalide."}, status_code=422)


@app.get("/listenintent/status")
def status() -> dict[str, str]:
    return {"status": "ok"}
