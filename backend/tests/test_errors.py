"""Every error uses the shared {"error": {...}} format."""

from fastapi import FastAPI

from app.core.errors import AppError
from tests.conftest import ClientFactory


def _add_test_routes(app: FastAPI) -> None:
	@app.get("/api/test/app-error")
	def raise_app_error() -> None:
		raise AppError(409, "conflict_example", "A readable message.", {"field": "value"})

	@app.get("/api/test/crash")
	def crash() -> None:
		raise RuntimeError("secret internal detail")

	@app.get("/api/test/needs-int")
	def needs_int(number: int) -> int:
		return number


def test_unknown_route_returns_not_found(make_client: ClientFactory) -> None:
	response = make_client().get("/api/does-not-exist")

	assert response.status_code == 404
	assert response.json() == {
		"error": {"code": "not_found", "message": "Not Found", "details": None}
	}


def test_wrong_method_returns_method_not_allowed(make_client: ClientFactory) -> None:
	response = make_client().post("/api/health")

	assert response.status_code == 405
	assert response.json()["error"]["code"] == "method_not_allowed"


def test_app_error_keeps_its_code_and_details(make_client: ClientFactory) -> None:
	response = make_client(app_hook=_add_test_routes).get("/api/test/app-error")

	assert response.status_code == 409
	assert response.json() == {
		"error": {
			"code": "conflict_example",
			"message": "A readable message.",
			"details": {"field": "value"},
		}
	}


def test_validation_error_lists_locations_without_echoing_input(
	make_client: ClientFactory,
) -> None:
	response = make_client(app_hook=_add_test_routes).get("/api/test/needs-int?number=abc")

	assert response.status_code == 422
	error = response.json()["error"]
	assert error["code"] == "validation_error"
	assert error["details"][0]["loc"] == ["query", "number"]
	assert "abc" not in response.text


def test_unexpected_error_hides_internal_details(make_client: ClientFactory) -> None:
	response = make_client(app_hook=_add_test_routes).get("/api/test/crash")

	assert response.status_code == 500
	assert response.json()["error"]["code"] == "internal_error"
	assert "secret internal detail" not in response.text
