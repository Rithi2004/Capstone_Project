from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow


def main() -> None:
	engine = create_engine("sqlite:///:memory:")
	Base.metadata.create_all(bind=engine)

	with Session(engine) as session:
		device = DeviceRow(
			device_id="demo-router",
			name="Demo router",
			device_type="router",
			ip_address="192.168.100.10",
			status="online",
		)
		session.add(device)
		session.commit()
		print("CREATE: inserted demo-router")

		device = session.scalar(
			select(DeviceRow).where(DeviceRow.device_id == "demo-router")
		)
		print(f"READ: found {device.device_id} with status {device.status}")

		device.status = "offline"
		session.commit()
		print("UPDATE: changed demo-router status to offline")

		session.delete(device)
		session.commit()
		print("DELETE: removed demo-router using session.delete()")

		remaining = session.scalar(select(DeviceRow))
		print(f"RESULT: remaining device is {remaining}")


if __name__ == "__main__":
	main()
