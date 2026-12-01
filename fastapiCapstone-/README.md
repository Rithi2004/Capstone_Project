# Device API

A small modular FastAPI service for registering and managing network devices. Routes handle HTTP requests, the service layer applies device rules, the SQLAlchemy repository persists data in SQLite, and the events module creates alerts when a device goes offline.

Device and alert data is stored in `netpulse.db`. Restarting the server does not delete existing devices or alerts.

## Setup

From the project root, create and activate a virtual environment, then install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

Start the development server from the project root:

```bash
python -m uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for the interactive Swagger UI. The generated OpenAPI document is at [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json).

Uvicorn is the ASGI server, while `app.main:app` is the FastAPI ASGI application. ASGI supports async endpoints, such as the simulated `/devices/{device_id}/probe` route. Synchronous SQLAlchemy lookups are small-lab SQLite operations and should use `def` routes so FastAPI runs them in a worker thread rather than blocking the async event loop. This differs from the older synchronous WSGI interface, where one request/call is handled through a synchronous application callable and HTTP server adapter.

Logging redaction is a last-resort safety net for exact sensitive field names. Developers must still avoid logging whole request bodies, personal data, credentials, and nested sensitive structures; redaction does not make unsafe payload logging acceptable.

Run the standalone asynchronous probe timing demo from the project root (no database or API server required):

```bash
python -m examples.async_probe_demo
```

## Endpoints

- `POST /devices` registers a device and returns `201`.
- `GET /devices` lists registered devices.
- `GET /devices/summary` returns device totals, status counts, and sorted unique device types.
- `GET /devices/{device_id}` retrieves a device.
- `PATCH /devices/{device_id}/status` updates a device to `online` or `offline`.
- `GET /alerts` lists offline alerts. An alert is created when an existing device changes from `online` to `offline`.
- `GET /health` returns `{"status":"ok"}`.

Device types are `router`, `switch`, or `server`; IP addresses must be IPv4. Status defaults to `online` when omitted during registration.

## Logging and request tracing

NetPulse emits one JSON object per application event. The middleware reads a valid `X-Request-ID`, or generates a 32-character UUID hex value, and returns the same value in the `X-Request-ID` response header.

- `request_id` identifies one HTTP request and is added automatically by the middleware; it does not identify a device.
- `device_id` identifies the registered device and appears only in safe device workflow events.
- `timestamp` is ISO-8601 UTC, `level` identifies severity, and `duration_ms` measures request elapsed time.
- `INFO` records successful workflow events such as `device_registered`, `device_status_changed`, and `request_completed`.
- `WARNING` records expected 404/409 domain errors and `offline_alert_created` events.
- `ERROR` records unexpected failures with the exception type and stack trace, but never raw exception strings or payload fields that may contain secrets.

Do not log request bodies, passwords, tokens, authorization headers, personal data, or nested sensitive structures. Exact sensitive field names are also redacted before JSON rendering as a last-resort safety net.

A useful trace for Swagger or curl can correlate events with:

```text
request_id=lab-trace-401
X-Request-ID: lab-trace-401
```

For that request ID, `device_status_changed`, `offline_alert_created`, and `request_completed` can be correlated to the same request. Repeating an offline status update does not create another alert.

## Tests

Run the service tests from the project root:

```bash
python -m pytest -q
```
