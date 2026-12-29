import json
import logging
import urllib.request
from datetime import datetime, timezone

from django.conf import settings

logger = logging.getLogger(__name__)


def send_webhook(event: str, entity_id: int, new_status: str) -> None:
    """Отправляет webhook после коммита. Ошибки не ломают основной запрос."""
    url = getattr(settings, "WEBHOOK_URL", "")
    if not url:
        return
    payload = {
        "event": event,
        "entity_id": entity_id,
        "new_status": new_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            logger.info("Webhook %s -> %s (%s)", event, url, resp.status)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Webhook failed: %s", exc)
