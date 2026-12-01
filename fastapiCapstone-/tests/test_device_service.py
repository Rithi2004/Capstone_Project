import json

import pytest

from app.db.database import get_session
from app.logging_config import configure_logging
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def service_and_repository(sql_session_factory):
    configure_logging()
    session_generator = get_session()
    session = next(session_generator)
    repository = SQLAlchemyDeviceRepository(session)
    yield DeviceService(repository), repository
    try:
        next(session_generator)
    except StopIteration:
        pass


def make_device(device_id: str = "router-01", status: str = "online") -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Main router",
        device_type="router",
        ip_address="192.168.1.10",
        status=status,
    )


def test_registration(service_and_repository, caplog) -> None:
    service, _ = service_and_repository

    device = service.register(make_device())

    assert device.device_id == "router-01"
    assert device.status == "online"
    assert service.get("router-01") == device
    assert service.list() == [device]
    event = json.loads(caplog.messages[-1])
    assert event["event"] == "device_registered"
    assert event["level"] == "info"
    assert event["device_id"] == "router-01"
    assert "timestamp" in event


def test_empty_device_summary(service_and_repository) -> None:
    service, _ = service_and_repository

    summary = service.get_device_summary()

    assert summary.total_devices == 0
    assert summary.online_count == 0
    assert summary.offline_count == 0
    assert summary.device_types == []


def test_device_summary_counts_statuses_and_sorts_unique_device_types(service_and_repository) -> None:
    service, _ = service_and_repository
    service.register(make_device("router-01", "online"))
    service.register(
        DeviceCreate(
            device_id="switch-01",
            name="Core switch",
            device_type="switch",
            ip_address="192.168.1.11",
            status="offline",
        )
    )
    service.register(
        DeviceCreate(
            device_id="router-02",
            name="Backup router",
            device_type="router",
            ip_address="192.168.1.12",
            status="offline",
        )
    )

    summary = service.get_device_summary()

    assert summary.total_devices == 3
    assert summary.online_count == 1
    assert summary.offline_count == 2
    assert summary.device_types == ["router", "switch"]


def test_duplicate_registration_raises_device_already_exists(service_and_repository) -> None:
    service, _ = service_and_repository
    service.register(make_device())

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())


def test_get_missing_device_raises_device_not_found(service_and_repository, caplog) -> None:
    service, _ = service_and_repository

    with pytest.raises(DeviceNotFoundError) as error:
        service.get("missing-device")
    assert error.value.device_id == "missing-device"
    assert caplog.messages == []


def test_updating_missing_device_raises_device_not_found(service_and_repository) -> None:
    service, _ = service_and_repository

    with pytest.raises(DeviceNotFoundError):
        service.update_status("missing-device", "offline")


def test_initial_offline_registration_does_not_create_alert(service_and_repository) -> None:
    service, repository = service_and_repository

    service.register(make_device(status="offline"))

    assert repository.list_alerts() == []


def test_online_to_offline_creates_one_alert(service_and_repository) -> None:
    service, repository = service_and_repository
    service.register(make_device())

    updated_device = service.update_status("router-01", "offline")

    alerts = repository.list_alerts()
    assert updated_device.status == "offline"
    assert len(alerts) == 1
    assert alerts[0].device_id == "router-01"
    assert "went offline" in alerts[0].message
    assert alerts[0].timestamp.utcoffset().total_seconds() == 0


def test_repeated_offline_update_does_not_create_another_alert(service_and_repository) -> None:
    service, repository = service_and_repository
    service.register(make_device())
    service.update_status("router-01", "offline")

    service.update_status("router-01", "offline")

    assert len(repository.list_alerts()) == 1
