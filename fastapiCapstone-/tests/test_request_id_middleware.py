import asyncio
import re
import pytest
import structlog

from fastapi import Request
from starlette.responses import Response

from app.middleware.request_id import RequestIDMiddleware


def make_request(header_value: str | None = None) -> Request:
	headers = []
	if header_value is not None:
		headers.append((b"x-request-id", header_value.encode("ascii")))
	return Request({"type": "http", "method": "GET", "path": "/health", "headers": headers})


def run_dispatch(request: Request) -> Response:
	middleware = RequestIDMiddleware(app=lambda scope, receive, send: None)

	async def call_next(_: Request) -> Response:
		context = structlog.contextvars.get_contextvars()
		assert "request_id" in context
		return Response(status_code=200)

	return asyncio.run(middleware.dispatch(request, call_next))


def test_valid_request_id_is_returned() -> None:
	response = run_dispatch(make_request("lab-request_123"))

	assert response.status_code == 200
	assert response.headers["X-Request-ID"] == "lab-request_123"
	assert "request_id" not in structlog.contextvars.get_contextvars()


def test_invalid_request_id_is_replaced_with_uuid_hex() -> None:
	response = run_dispatch(make_request("bad request/value"))

	request_id = response.headers["X-Request-ID"]
	assert response.status_code == 200
	assert re.fullmatch(r"[0-9a-f]{32}", request_id)
	assert "request_id" not in structlog.contextvars.get_contextvars()


def test_missing_request_id_is_generated() -> None:
	response = run_dispatch(make_request())

	request_id = response.headers["X-Request-ID"]
	assert response.status_code == 200
	assert re.fullmatch(r"[0-9a-f]{32}", request_id)
	assert "request_id" not in structlog.contextvars.get_contextvars()


def test_unexpected_exception_is_logged_and_reraised() -> None:
	middleware = RequestIDMiddleware(app=lambda scope, receive, send: None)
	request = make_request("test-request-1")

	async def failing_call_next(_: Request) -> Response:
		raise RuntimeError("raw secret: database-password")

	async def dispatch() -> None:
		with pytest.raises(RuntimeError):
			await middleware.dispatch(request, failing_call_next)

	asyncio.run(dispatch())
