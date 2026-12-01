import io
import json
import logging

import structlog

from app.logging_config import configure_logging


def test_sensitive_field_is_redacted_and_safe_field_is_preserved() -> None:
	configure_logging()
	stream = io.StringIO()
	handler = logging.StreamHandler(stream)
	logger = structlog.get_logger("netpulse.redaction_test")
	test_logger = logging.getLogger("netpulse.redaction_test")
	test_logger.handlers = [handler]
	test_logger.propagate = False
	test_logger.setLevel(logging.INFO)

	logger.info("redaction_test", token="DEMO-DO-NOT-USE", device_id="RTRTEST")

	event = json.loads(stream.getvalue().strip())
	assert event["token"] == "***"
	assert event["device_id"] == "RTRTEST"
	test_logger.handlers = []
