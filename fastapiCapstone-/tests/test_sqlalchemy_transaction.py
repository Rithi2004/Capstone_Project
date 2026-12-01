import pytest

from app.db.database import get_session
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def test_online_to_offline_rollback_reverts_status_and_alert(sql_session_factory) -> None:
	create_generator = get_session()
	create_session = next(create_generator)
	create_repository = SQLAlchemyDeviceRepository(create_session)
	create_service = DeviceService(create_repository)
	create_service.register(
		DeviceCreate(
			device_id="router-rollback",
			name="Rollback router",
			device_type="router",
			ip_address="192.168.1.200",
			status="online",
		)
	)
	try:
		next(create_generator)
	except StopIteration:
		pass

	failed_generator = get_session()
	failed_session = next(failed_generator)
	failed_repository = SQLAlchemyDeviceRepository(failed_session)
	failed_service = DeviceService(failed_repository)
	failed_service.update_status("router-rollback", "offline")

	with pytest.raises(RuntimeError, match="simulated failure"):
		failed_generator.throw(RuntimeError("simulated failure"))

	verification_generator = get_session()
	verification_session = next(verification_generator)
	verification_repository = SQLAlchemyDeviceRepository(verification_session)

	device = verification_repository.get_device("router-rollback")
	assert device is not None
	assert device.status == "online"
	assert verification_repository.list_alerts() == []

	try:
		next(verification_generator)
	except StopIteration:
		pass


def test_persistence_across_separate_sessions(sql_session_factory) -> None:
	create_generator = get_session()
	create_session = next(create_generator)
	create_repository = SQLAlchemyDeviceRepository(create_session)
	create_service = DeviceService(create_repository)
	create_service.register(
		DeviceCreate(
			device_id="persistent-router",
			name="Persistent router",
			device_type="router",
			ip_address="192.168.1.201",
			status="online",
		)
	)
	try:
		next(create_generator)
	except StopIteration:
		pass

	read_generator = get_session()
	read_session = next(read_generator)
	read_repository = SQLAlchemyDeviceRepository(read_session)

	device = read_repository.get_device("persistent-router")
	assert device is not None
	assert device.status == "online"

	try:
		next(read_generator)
	except StopIteration:
		pass
