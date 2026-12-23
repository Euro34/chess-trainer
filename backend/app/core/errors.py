"""One error format for every API response: {"error": {"code", "message", "details"}}."""

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class ErrorBody(BaseModel):
	"""The content of an error response."""

	code: str
	message: str
	details: Any | None = None


class ErrorResponse(BaseModel):
	"""The envelope every failed request returns."""

	error: ErrorBody


class AppError(Exception):
	"""An expected failure that should reach the client with a stable code."""

	def __init__(
		self, status_code: int, code: str, message: str, details: Any | None = None
	) -> None:
		super().__init__(message)
		self.status_code = status_code
		self.code = code
		self.message = message
		self.details = details


def _error_response(
	status_code: int, code: str, message: str, details: Any | None = None
) -> JSONResponse:
	body = ErrorResponse(error=ErrorBody(code=code, message=message, details=details))
	return JSONResponse(status_code=status_code, content=body.model_dump())


def _code_for_status(status_code: int) -> str:
	"""Turn an HTTP status into a code such as 'not_found'."""
	try:
		return HTTPStatus(status_code).phrase.lower().replace(" ", "_").replace("-", "_")
	except ValueError:
		return "http_error"


async def _handle_app_error(_: Request, exc: Exception) -> JSONResponse:
	assert isinstance(exc, AppError)
	return _error_response(exc.status_code, exc.code, exc.message, exc.details)


async def _handle_http_error(_: Request, exc: Exception) -> JSONResponse:
	assert isinstance(exc, StarletteHTTPException)
	return _error_response(exc.status_code, _code_for_status(exc.status_code), str(exc.detail))


async def _handle_validation_error(_: Request, exc: Exception) -> JSONResponse:
	assert isinstance(exc, RequestValidationError)
	# Drop the raw input and context: they can echo request data back and are rarely useful.
	details = [{"loc": error["loc"], "msg": error["msg"]} for error in exc.errors()]
	return _error_response(422, "validation_error", "The request is not valid.", details)


async def _handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
	logger.exception("Unhandled error", exc_info=exc)
	return _error_response(500, "internal_error", "Something went wrong on the server.")


def register_error_handlers(app: FastAPI) -> None:
	"""Make every error, expected or not, use the shared error format."""
	app.add_exception_handler(AppError, _handle_app_error)
	app.add_exception_handler(StarletteHTTPException, _handle_http_error)
	app.add_exception_handler(RequestValidationError, _handle_validation_error)
	app.add_exception_handler(Exception, _handle_unexpected_error)
