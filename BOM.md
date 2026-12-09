BILL OF MATERIALS
=================

Parts and software used in the Geiger click logger, why each was chosen,
and what could be used instead.


HARDWARE
--------

Raspberry Pi Model B Rev 2 (original Pi 1)
  Why:          It's what was on hand. Counting pulses and appending to a
                file needs almost no CPU.
  Alternatives: Pi Zero 2 W or Pi 3/4 (faster, 40-pin header; the Zero 2 W
                adds Wi-Fi). A microcontroller (Pico, ESP32): cheaper and
                lower power, but no Linux or dashboard.

Geiger counter kit with J305 Geiger-Muller tube
  NOTES:        Tube conversion factor: if the tube is ever changed, re-verify the
                CPM-to-uSv/h number rather than reusing the old one.

Level shifter
  Why:          The Pi's GPIO accepts only 3.3 V, and many boards output
                5 V pulses, so the shifter protects the pin.
  Alternatives: A two-resistor voltage divider is enough for a single slow
                signal. An optocoupler adds electrical isolation. No
                shifter is fine only if the board is confirmed to output
                3.3 V.


SOFTWARE
--------

Raspberry Pi OS Lite (Bookworm)
  Why:          The standard, well-supported OS, with no desktop overhead.
  Alternatives: DietPi is leaner. Other Debian-based ARMv6 images are
                possible but less convenient.

Python 3
  Why:          Readable, already installed, and a good language for
                learning.
  Alternatives: C or C++ with libgpiod, or Rust/Go, for tighter timing at
                high count rates.

gpiozero + lgpio
  Why:          RPi.GPIO's edge detection stopped working on newer
                kernels, and the rpi-lgpio shim rejects this board's
                old-style revision code. This pair uses the current kernel
                interface and comes prebuilt from apt.
  Alternatives: pigpio (needs a background daemon, works on Pi 1 to 4).
                libgpiod Python bindings (lower level). RPi.GPIO only on
                older kernels.

venv with --system-site-packages
  Why:          Isolates the project while reusing apt's prebuilt
                packages, so nothing has to compile on a slow CPU.
  Alternatives: A fully isolated venv with pinned pip packages. Docker
                isn't practical on ARMv6.

systemd service
  Why:          Starts at boot, restarts on failure, and handles clean
                shutdown and logging.
  Alternatives: cron @reboot is simpler but has no supervision.
                supervisor or tmux/screen are less robust.

Plain-text click log
  Why:          One timestamp per click is the simplest thing that works
                and is easy to inspect and process later.
  Alternatives: CSV with counts per interval, SQLite, or a time-series
                stack such as InfluxDB or Prometheus with Grafana
                (probably too heavy for a Pi 1).

setup.sh
  Why:          Makes the build repeatable from the repo with one command.
  Alternatives: Ansible for several machines, or a prebuilt SD card image.


PLANNED, NOT BUILT YET
----------------------

Real-time clock module (optional, e.g. DS3231)
  Why:          The Pi 1 has no battery-backed clock, so after a reboot
                with no network (for example, with a VPN kill switch
                blocking NTP) timestamps could be wrong.
  Alternatives: Relying on NTP, if that gap is acceptable.

Better logging, and visualisation

randum number generator
