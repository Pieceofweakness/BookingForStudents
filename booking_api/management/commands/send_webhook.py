import json
import urllib.request
from datetime import datetime, timezone

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Отправить webhook о смене статуса"

    def add_arguments(self, parser):
        parser.add_argument("--url", required=True)
        parser.add_argument("--event", required=True)
        parser.add_argument("--entity_id", type=int, required=True)
        parser.add_argument("--new_status", required=True)

    def handle(self, *args, **options):
        payload = {
            "event": options["event"],
            "entity_id": options["entity_id"],
            "new_status": options["new_status"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        req = urllib.request.Request(
            options["url"],
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.stdout.write(f"Webhook sent: {resp.status}")
