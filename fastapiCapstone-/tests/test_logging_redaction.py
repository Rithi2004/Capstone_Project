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

	logger.info(
		"redaction_test",
		Token="DEMO-DO-NOT-USE",
		device_id="RTRTEST",
		nested={"API_KEY": "DEMO-NESTED-KEY"},
		items=[{"password": "DEMO-PASSWORD"}],
	)

	event = json.loads(stream.getvalue().strip())
	assert event["Token"] == "***"
	assert event["device_id"] == "RTRTEST"
	assert event["nested"]["API_KEY"] == "***"
	assert event["items"][0]["password"] == "***"
	test_logger.handlers = []
