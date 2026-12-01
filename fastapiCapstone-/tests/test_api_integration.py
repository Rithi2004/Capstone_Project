import io
import json
import logging
import re

import structlog

from app.logging_config import configure_logging


def test_generated_request_id(test_client) -> None:
	response = test_client.get("/health")

	assert response.status_code == 200
	assert re.fullmatch(r"[0-9a-f]{32}", response.headers["X-Request-ID"])


def test_supplied_request_id(test_client) -> None:
	response = test_client.get("/health", headers={"X-Request-ID": "Lab_Request-123"})

	assert response.status_code == 200
	assert response.headers["X-Request-ID"] == "Lab_Request-123"


def test_invalid_request_id(test_client) -> None:
	response = test_client.get("/health", headers={"X-Request-ID": "bad request/value"})

	assert response.status_code == 200
	assert re.fullmatch(r"[0-9a-f]{32}", response.headers["X-Request-ID"])


def test_request_completed_json_log(test_client, caplog) -> None:
	configure_logging()
	response = test_client.get("/health", headers={"X-Request-ID": "log-request-1"})

	completed = []
	for message in caplog.messages:
		if message.startswith("{"):
			event = json.loads(message)
			if event.get("event") == "request_completed":
				completed.append(event)

	assert response.status_code == 200
	assert len(completed) == 1
	assert completed[0]["level"] == "info"
	assert "timestamp" in completed[0]
	assert completed[0]["request_id"] == "log-request-1"


def test_redaction_renders_masked_json() -> None:
	configure_logging()
	stream = io.StringIO()
	handler = logging.StreamHandler(stream)
	logger_name = "netpulse.integration_redaction_test"
	test_logger = logging.getLogger(logger_name)
	test_logger.handlers = [handler]
	test_logger.propagate = False
	test_logger.setLevel(logging.INFO)

	logger = structlog.get_logger(logger_name)
	logger.info("redaction_test", token="DEMO-DO-NOT-USE", device_id="RTRTEST")

	event = json.loads(stream.getvalue().strip())
	assert event["token"] == "***"
	assert event["device_id"] == "RTRTEST"
	test_logger.handlers = []


def test_register_update_and_alert_persist(test_client, sqlite_engine) -> None:
	created = test_client.post(
		"/devices",
		json={
			"device_id": "test-router-01",
			"name": "Test router",
			"device_type": "router",
			"ip_address": "192.168.50.10",
			"status": "online",
		},
	)
	assert created.status_code == 201

	updated = test_client.patch(
		"/devices/test-router-01/status",
		json={"status": "offline"},
	)
	assert updated.status_code == 200

	updated_again = test_client.patch(
		"/devices/test-router-01/status",
		json={"status": "offline"},
	)
	assert updated_again.status_code == 200

	alerts = test_client.get("/alerts")
	assert alerts.status_code == 200
	assert len(alerts.json()) == 1
	assert alerts.json()[0]["device_id"] == "test-router-01"


def test_duplicate_and_missing_responses(test_client) -> None:
	created = test_client.post(
		"/devices",
		json={
			"device_id": "duplicate-router",
			"name": "Duplicate router",
			"device_type": "router",
			"ip_address": "192.168.50.11",
			"status": "online",
		},
	)
	assert created.status_code == 201

	duplicate = test_client.post(
		"/devices",
		json={
			"device_id": "duplicate-router",
			"name": "Duplicate router",
			"device_type": "router",
			"ip_address": "192.168.50.12",
			"status": "online",
		},
	)
	assert duplicate.status_code == 409

	missing = test_client.get("/devices/missing-router")
	assert missing.status_code == 404
