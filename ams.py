"""Merge Bambu AMS telemetry deltas and expose display fields only."""

import re


def index(value, limit, base=10):
    if type(value) is int:
        number = value
    elif isinstance(value, str) and re.fullmatch(r"[0-9a-fA-F]{1,16}" if base == 16 else r"[0-9]{1,3}", value):
        number = int(value, base)
    else:
        return None
    return number if 0 <= number <= limit else None


def sensor(value, low, high):
    if isinstance(value, str) and re.fullmatch(r"-?\d{1,3}(\.\d{1,3})?", value):
        value = float(value)
    return round(value, 1) if type(value) in (float, int) and low <= value <= high else None


class AmsStatus:
    def __init__(self):
        self.units = {}
        self.active = None
        self.present = None

    def update(self, data):
        if "tray_now" in data:
            self.active = index(data["tray_now"], 255)
        mask = index(data.get("tray_exist_bits"), 2**64 - 1, base=16)
        if mask is not None:
            self.present = mask
        units = data.get("ams")
        if isinstance(units, list):
            if not units:
                self.units.clear()
            for unit in units:
                if not isinstance(unit, dict):
                    continue
                key = index(unit.get("id"), 255)
                if key is not None:
                    self.update_unit(self.units.setdefault(key, {"trays": {}}), unit)

        result = []
        for key, unit in sorted(self.units.items()):
            trays = []
            for slot, tray in sorted(unit["trays"].items()):
                address = key if key >= 128 else key * 4 + slot
                occupied = tray.get("occupied")
                if self.present is not None and address < 64:
                    occupied = bool(self.present & (1 << address))
                if occupied is False:
                    tray.update(occupied=False, material="", color="", remaining=None)
                trays.append({
                    "slot": slot + 1, "occupied": bool(occupied),
                    "active": bool(occupied) and self.active == address,
                    "material": tray.get("material", ""), "color": tray.get("color", ""),
                    "remaining": tray.get("remaining"),
                })
            result.append({
                "name": f"AMS {key + 1}" if key < 128 else f"AMS HT {key - 127}",
                "humidity": unit.get("humidity"), "temperature": unit.get("temperature"),
                "dryMinutes": unit.get("dryMinutes"), "trays": trays,
            })
        return result

    def update_unit(self, unit, data):
        for field, key, low, high in (("humidity_raw", "humidity", 0, 100),
                ("temp", "temperature", -20, 100), ("dry_time", "dryMinutes", 0, 100_000)):
            if field in data:
                unit[key] = sensor(data[field], low, high)
        trays = data.get("tray")
        if not isinstance(trays, list):
            return
        for entry in trays:
            if not isinstance(entry, dict):
                continue
            slot = index(entry.get("id"), 15)
            if slot is None:
                continue
            tray = unit["trays"].setdefault(slot, {})
            material = entry.get("tray_type")
            if isinstance(material, str):
                tray["material"] = material[:20].strip()
                tray["occupied"] = bool(tray["material"])
            state = index(entry.get("state"), 255)
            if state is not None:
                tray["occupied"] = bool(state & 1)
            color = entry.get("tray_color")
            if isinstance(color, str):
                tray["color"] = "#" + color[:6] if re.fullmatch(r"[\dA-Fa-f]{8}", color) else ""
            if "remain" in entry:
                tray["remaining"] = index(entry["remain"], 100)
