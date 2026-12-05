"""Read Bambu printer telemetry and stream sanitized snapshots to Quickshell."""

import getpass
import json
import os
import re
import secrets
import select
import socket
import ssl
import stat
import sys
import tempfile
import threading
import time
from pathlib import Path

from ams import AmsStatus
from mqtt_wire import field, packet, send
from printer_models import MODELS, PREFIXES, model_code, printer_identity, reported_model


CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "omarchy-bambu-monitor" / "printers.json"
STATES = {
    "IDLE": "Idle", "RUNNING": "Printing", "PREPARE": "Preparing",
    "PAUSE": "Paused", "FINISH": "Finished", "FAILED": "Failed", "SLICING": "Slicing",
}


def config():
    with CONFIG.open() as stream:
        info = os.fstat(stream.fileno())
        if info.st_uid != os.getuid() or info.st_mode & 0o077 or not stat.S_ISREG(info.st_mode):
            raise ValueError("Printer settings must be owned by you and have mode 600.")
        printers = json.load(stream)
    if not isinstance(printers, list) or not 1 <= len(printers) <= 8:
        raise ValueError("Configure between one and eight printers.")
    if not all(
        isinstance(p, dict) and all(isinstance(p.get(key), str) for key in ("name", "host", "serial", "code"))
        and 1 <= len(p["name"]) <= 48 and re.fullmatch(r"[A-Za-z0-9.:-]{1,253}", p["host"])
        and re.fullmatch(r"[A-Z0-9]{10,32}", p["serial"]) and 1 <= len(p["code"]) <= 128
        for p in printers
    ) or len({p["serial"] for p in printers}) != len(printers):
        raise ValueError("Check printer settings or run setup again.")
    if any("model" in p and p["model"] not in ("", *MODELS) for p in printers):
        raise ValueError("Check the saved printer model.")
    return printers


def setup():
    os.close(os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY))
    if CONFIG.exists() and input("Replace saved printer settings? [y/N] ").strip().lower() != "y":
        return
    count = int(input("Number of printers [2]: ").strip() or "2")
    if not 1 <= count <= 8:
        raise ValueError("Enter a number from 1 to 8.")
    printers = []
    for index in range(1, count + 1):
        name = input(f"Printer {index} name [Printer {index}]: ").strip() or f"Printer {index}"
        host = input(f"Printer {index} IP address or hostname: ").strip()
        serial = getpass.getpass(f"Printer {index} serial (hidden): ").strip().upper()
        code = getpass.getpass(f"Printer {index} LAN access code (hidden): ").strip()
        if (not re.fullmatch(r"[A-Za-z0-9.:-]{1,253}", host)
                or not re.fullmatch(r"[A-Z0-9]{10,32}", serial)
                or not 1 <= len(code) <= 128 or len(name) > 48
                or any(p["serial"] == serial for p in printers)):
            raise ValueError("Check the address, serial, access code, and unique printer entries.")
        printers.append(dict(name=name, host=host, serial=serial, code=code))
    save_config(printers)
    print("Printer settings saved. The widget will connect automatically.")


def save_config(printers):
    CONFIG.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=CONFIG.parent, delete=False) as stream:
        try:
            json.dump(printers, stream, indent=2)
            stream.flush()
            os.replace(stream.name, CONFIG)
        finally:
            Path(stream.name).unlink(missing_ok=True)



def set_model(position, selection):
    printers = config()
    index = int(position) - 1
    if not 0 <= index < len(printers):
        raise ValueError("Choose a configured printer number.")
    override = model_code(selection)
    if selection.casefold() != "auto" and not override:
        raise ValueError("Unknown model. Run the models command to see the available options.")
    printers[index]["model"] = override
    save_config(printers)
    print(f"Printer {index + 1} model set to {MODELS.get(override, 'Auto')}.")


def report(body, topic, ams=None, detect_model=False):
    end = 2 + int.from_bytes(body[:2], "big")
    if body[2:end] != topic:
        return None
    try:
        message = json.loads(body[end:])
    except (UnicodeError, ValueError):
        return None
    if not isinstance(message, dict):
        return None
    if detect_model and (model := reported_model(message.get("info"))):
        return printer_identity(model)
    data = message.get("print")
    if not isinstance(data, dict) or data.get("command", "push_status") != "push_status":
        return None
    fields = {}
    if "gcode_state" in data and isinstance(data["gcode_state"], str):
        fields["state"] = STATES.get(data["gcode_state"], "Unknown")
    for key, alias, limit in (("mc_percent", "progress", 100), ("mc_remaining_time", "minutes", 100_000)):
        value = data.get(key)
        if type(value) in (int, float) and 0 <= value <= limit:
            fields[alias] = int(value)
    error = data.get("print_error")
    if type(error) is int and 0 <= error <= 0xffffffff:
        fields["error"] = f"{error:08X}" if error else ""
    if isinstance(data.get("hms"), list):
        fields["hms"] = sum(isinstance(entry, dict) and bool(entry) for entry in data["hms"])
    if ams is not None and isinstance(data.get("ams"), dict):
        fields["ams"] = ams.update(data["ams"])
    return fields or None


def listen(printer, context, update):
    ams = AmsStatus()
    serial = printer["serial"]
    topic = f"device/{serial}/report"
    with socket.create_connection((printer["host"], 8883), timeout=6) as tcp:
        with context.wrap_socket(tcp, server_hostname=serial) as conn:
            client = "omarchy-" + secrets.token_hex(6)
            send(conn, 0x10, field("MQTT") + b"\x04\xc2\x00\x3c"
                 + field(client) + field("bblp") + field(printer["code"]))
            if packet(conn, time.monotonic() + 6) != (0x20, b"\x00\x00"):
                raise ValueError("MQTT login rejected. Check the access code.")
            send(conn, 0x82, b"\x00\x01" + field(topic) + b"\x00")
            if packet(conn, time.monotonic() + 6) != (0x90, b"\x00\x01\x00"):
                raise ValueError("MQTT report subscription rejected.")
            send(conn, 0x30, field(f"device/{serial}/request")
                 + b'{"pushing":{"sequence_id":"0","command":"pushall"}}')
            if not printer.get("model"):
                send(conn, 0x30, field(f"device/{serial}/request")
                     + b'{"info":{"sequence_id":"1","command":"get_version"}}')
            update(connection="waiting", issue="", ams=[])
            last_ping = last_packet = time.monotonic()
            while True:
                now = time.monotonic()
                if now - last_packet > 55:
                    raise TimeoutError
                if now - last_ping >= 20:
                    conn.settimeout(6)
                    send(conn, 0xc0, b"")
                    last_ping = now
                if not conn.pending() and not select.select([conn], [], [], 2)[0]:
                    continue
                header, body = packet(conn, time.monotonic() + 6)
                last_packet = time.monotonic()
                if header >> 4 == 3 and not header & 1:
                    values = report(body, topic.encode(), ams, detect_model=not printer.get("model"))
                    if values and "model" in values:
                        update(**values)
                    elif values:
                        update(connection="online", issue="", seen=time.monotonic(), **values)


def worker(printer, context, row, lock):
    def update(**fields):
        with lock:
            row.update(fields)

    delay = 3
    while True:
        began = time.monotonic()
        try:
            listen(printer, context, update)
        except ssl.SSLCertVerificationError:
            update(connection="offline", issue="Certificate check failed. Verify the serial.")
        except ValueError as exc:
            update(connection="offline", issue=str(exc))
        except (OSError, TimeoutError):
            update(connection="offline", issue="Printer connection lost. Retrying.")
        if time.monotonic() - began > 60:
            delay = 3
        time.sleep(delay)
        delay = min(delay * 2, 60)


def emit(printers=None, issue=""):
    print(json.dumps({"printers": printers or [], "issue": issue}), flush=True)


def printer_tls():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=Path(__file__).with_name("bambu.cert"))
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return context


def run():
    try:
        config_stat = CONFIG.stat()
        printers = config()
    except FileNotFoundError:
        emit(issue="Add your printers using terminal setup.")
        return
    except (ValueError, OSError):
        emit(issue="Printer settings could not be read. Run terminal setup again.")
        return
    context = printer_tls()
    lock = threading.Lock()
    rows = [
        dict(name=p["name"], connection="connecting", issue="",
             **printer_identity(p.get("model") or PREFIXES.get(p["serial"][:3], "")))
        for p in printers
    ]
    for printer, row in zip(printers, rows):
        threading.Thread(target=worker, args=(printer, context, row, lock), daemon=True).start()
    previous = None
    while True:
        try:
            current = CONFIG.stat()
            if (current.st_ino, current.st_mtime_ns) != (config_stat.st_ino, config_stat.st_mtime_ns):
                return
        except FileNotFoundError:
            return
        with lock:
            snapshot = [row.copy() for row in rows]
        for row in snapshot:
            seen = row.pop("seen", None)
            row["stale"] = seen is not None and (row["connection"] != "online" or time.monotonic() - seen > 90)
        if snapshot != previous:
            emit(snapshot)
            previous = snapshot
        time.sleep(1)


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["setup"]:
            setup()
        elif sys.argv[1:] == ["models"]:
            print(", ".join(sorted(set(MODELS.values()))))
        elif len(sys.argv) == 4 and sys.argv[1] == "model":
            set_model(sys.argv[2], sys.argv[3])
        elif len(sys.argv) == 1:
            run()
        else:
            raise ValueError("Use setup, models, or model <printer number> <name or auto>.")
    except (EOFError, KeyboardInterrupt):
        raise SystemExit("Cancelled.") from None
    except BrokenPipeError:
        os._exit(0)
    except ValueError as error:
        message = str(error) if len(sys.argv) > 1 and sys.argv[1] == "model" else "Check the setup inputs."
        raise SystemExit(message) from None
    except OSError:
        raise SystemExit("Bambu Companion could not finish. Check the setup inputs and terminal.") from None
