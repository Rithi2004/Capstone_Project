import logging

import structlog


_CONFIGURED = False
_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}


def _redact_sensitive_value(value):
	if isinstance(value, dict):
		return {
			key: ("***" if isinstance(key, str) and key.lower() in _SENSITIVE_FIELDS else _redact_sensitive_value(nested_value))
			for key, nested_value in value.items()
		}
	if isinstance(value, list):
		return [_redact_sensitive_value(item) for item in value]
	if isinstance(value, tuple):
		return tuple(_redact_sensitive_value(item) for item in value)
	return value


def redact_sensitive_fields(logger, method_name, event_dict):
	return _redact_sensitive_value(event_dict)


def configure_logging() -> None:
	global _CONFIGURED
	if _CONFIGURED:
		return

	logging.getLogger().setLevel(logging.INFO)
	logging.getLogger("netpulse").setLevel(logging.INFO)
	logging.getLogger("netpulse.device_service").setLevel(logging.INFO)

	structlog.configure(
		processors=[
			structlog.contextvars.merge_contextvars,
			structlog.processors.add_log_level,
			structlog.processors.TimeStamper(fmt="iso", utc=True),
			redact_sensitive_fields,
			structlog.processors.JSONRenderer(),
		],
		wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
		logger_factory=structlog.stdlib.LoggerFactory(),
		cache_logger_on_first_use=True,
	)
	_CONFIGURED = True
