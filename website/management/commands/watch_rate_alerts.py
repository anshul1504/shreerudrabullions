import logging
import time
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from website.rate_alerts import poll_rate_alerts, deliver_pending_alerts

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Watch the main Gold/Silver sell rates and dispatch threshold push alerts."

    def add_arguments(self, parser):
        parser.add_argument("--interval", type=int, default=15)
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        if options["interval"] < 5:
            raise CommandError("Use an interval of at least 5 seconds.")
        while True:
            close_old_connections()
            try:
                created = poll_rate_alerts()
                sent = deliver_pending_alerts()
                if created or sent or options["once"]:
                    self.stdout.write(f"Queued {created}; sent {sent} rate alerts.")
            except KeyboardInterrupt:
                return
            except Exception:
                logger.exception("Rate alert poll failed; continuing next interval.")
                if options["once"]:
                    raise CommandError("Rate alert check failed; see server logs.")
            if options["once"]:
                return
            try:
                time.sleep(options["interval"])
            except KeyboardInterrupt:
                return
