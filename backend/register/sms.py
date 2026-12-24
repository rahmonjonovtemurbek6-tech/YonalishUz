import logging

logger = logging.getLogger(__name__)


def send_sms(phone, message):
    # SMS provider integration is intentionally isolated here.
    # Configure Eskiz credentials before enabling provider delivery.
    logger.warning('SMS yuborish provideri sozlanmagan: phone=%s', phone)
    return False
