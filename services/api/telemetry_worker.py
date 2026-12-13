"""Periodic telemetry outbox dispatcher; run as a separate service process."""

import argparse
import logging
import signal
import time

from services.api.routes.telemetry import _deliver_pending


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=float, default=5.0,
                        help="seconds between dispatch attempts (default: 5)")
    parser.add_argument("--once", action="store_true",
                        help="dispatch one due batch and exit")
    args = parser.parse_args()
    if args.interval <= 0:
        parser.error("--interval must be positive")

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    stopping = False

    def stop(_signum, _frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    while not stopping:
        try:
            delivered = _deliver_pending()
            logging.info(
                "Telemetry outbox dispatch completed; delivered=%d", delivered)
        except Exception:
            # Avoid payload contents in operational logs.
            logging.exception("Telemetry outbox dispatch failed")
        if args.once:
            break
        deadline = time.monotonic() + args.interval
        while not stopping and time.monotonic() < deadline:
            time.sleep(min(0.25, deadline - time.monotonic()))


if __name__ == "__main__":
    main()
