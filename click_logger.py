#!/usr/bin/env python3
"""
Minimal Geiger Counter Click Logger.

Each pulse from the Geiger Counter board is detected by an interrupt (edge callback)
and written as one timestamped line to a log file.
Runs in the foreground.

Exit codes: 0 = stopped normally, 1 = could not open or write the log file
(non-zero so that systemd's Restart=on-failure notices and retries).
"""

import signal
import sys
import threading
from datetime import datetime
from pathlib import Path

from gpiozero import DigitalInputDevice

# --- Settings ---------------------------------------------------------------
PULSE_BCM_PIN = 23   # BCM (GPIO) 23 = physical pin 16 on the header
LOG_PATH = Path.home() / "geiger" / "clicks.log"
# -----------------------------------------------------------------------------

stop = threading.Event()   # set when we should shut down
write_failed = threading.Event()  # set if the log file stops working
log_file = None


def open_log():
    """Open the log for appending; exit with a clear message if we can't."""
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        # "a" = append, so restarts never erase old data.
        # buffering=1 = line-buffered: each click is handed to the OS at once.
        return open(LOG_PATH, "a", buffering=1)
    except OSError as err:   # permission denied, bad path, read-only disk, ...
        print(f"Cannot open log file {LOG_PATH}: {err}", file=sys.stderr, flush=True)
        sys.exit(1)


def report_write_failure(err):
    """Print the first write problem only, so a full disk can't flood the journal."""
    if not write_failed.is_set():
        write_failed.set()
        print(f"Log write failed: {err}", file=sys.stderr, flush=True)


def on_click(channel):
    """Called by gpiozero (in its own thread) on every rising edge."""
    try:
        log_file.write(datetime.now().isoformat(timespec="milliseconds") + "\n")
    except OSError as err:   # disk full, I/O error, ...
        report_write_failure(err)
        stop.set()           # ask main() to shut down cleanly


def request_stop(signum, frame):
    stop.set()


def main():
    global log_file

    # Ctrl+C (SIGINT) and `systemctl stop` (SIGTERM) both end the program cleanly
    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)

    # Open the log BEFORE touching GPIO, so a failure leaves no pin configured.
    log_file = open_log()

    sensor = None
    try:
        # pull_up=False -> internal pull-down: the input idles low, matching a
        # board whose output idles low and pulses high.
        # bounce_time=None -> no software debouncing, so no real pulse is dropped.
        sensor = DigitalInputDevice(PULSE_BCM_PIN, pull_up=False, bounce_time=None)
        sensor.when_activated = on_click   # fires on the rising edge

        print(f"Logging clicks on GPIO {PULSE_BCM_PIN} to {LOG_PATH}", flush=True)
        stop.wait()   # sleep until a stop signal arrives; no busy loop
    finally:
        # Runs even if the GPIO setup above raised, so nothing is left claimed.
        if sensor is not None:
            sensor.close()   # releases the pin
        try:
            log_file.close()   # close() flushes, so it can fail too
        except OSError as err:
            report_write_failure(err)
        print("Stopped.", flush=True)


    sys.exit(1 if write_failed.is_set() else 0)


if __name__ == "__main__":
    main()
