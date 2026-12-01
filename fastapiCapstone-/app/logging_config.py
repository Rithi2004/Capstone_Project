import logging


_CONFIGURED = False


def configure_logging() -> None:
	global _CONFIGURED
	if _CONFIGURED:
		return

	logging.getLogger().setLevel(logging.INFO)
	logging.getLogger("netpulse").setLevel(logging.INFO)
	logging.getLogger("netpulse.device_service").setLevel(logging.INFO)
	_CONFIGURED = True
