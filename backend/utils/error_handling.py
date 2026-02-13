from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"message": "Internal Server Error", "detail": str(exc)},
    )
