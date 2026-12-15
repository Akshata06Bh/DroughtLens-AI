"""Consistent HTTP exception handlers for DroughtLens AI FastAPI backend."""

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


class ResourceUnavailableError(HTTPException):
    def __init__(self, detail: str):
        super().__init__(status_code=503, detail=detail)


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": "Internal server error while processing analytical request.",
            "detail": str(exc),
        },
    )
