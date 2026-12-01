import re
import time
import uuid

import structlog
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response


_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _get_request_id(request: Request) -> str:
	client_request_id = request.headers.get("X-Request-ID")
	if client_request_id and _REQUEST_ID_PATTERN.fullmatch(client_request_id):
		return client_request_id
	return uuid.uuid4().hex


class RequestIDMiddleware(BaseHTTPMiddleware):
	async def dispatch(
		self, request: Request, call_next: RequestResponseEndpoint
	) -> Response:
		structlog.contextvars.clear_contextvars()
		request_id = _get_request_id(request)
		structlog.contextvars.bind_contextvars(request_id=request_id)
		started_at = time.perf_counter()
		status_code = 500
		logger = structlog.get_logger("netpulse.request")
		try:
			response = await call_next(request)
			status_code = response.status_code
			response.headers["X-Request-ID"] = request_id
			return response
		except Exception as error:
			logger.exception(
				"unexpected_error",
				exception_type=type(error).__name__,
			)
			raise
		finally:
			route = request.scope.get("route")
			path_template = getattr(route, "path", None)
			path = path_template or request.url.path
			duration_ms = round((time.perf_counter() - started_at) * 1000, 3)
			logger.info(
				"request_completed",
				request_id=request_id,
				method=request.method,
				path=path,
				status_code=status_code,
				duration_ms=duration_ms,
			)
			structlog.contextvars.clear_contextvars()
