import logging

import structlog


_CONFIGURED = False
_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}


def redact_sensitive_fields(logger, method_name, event_dict):
	for key, value in list(event_dict.items()):
		if key.lower() in _SENSITIVE_FIELDS:
			event_dict[key] = "***"
	return event_dict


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
