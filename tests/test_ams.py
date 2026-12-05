import unittest

from ams import AmsStatus


class AmsReports(unittest.TestCase):
    def test_h2s_units_and_deltas(self):
        ams = AmsStatus()
        status = ams.update({
            "tray_now": "128", "tray_exist_bits": "2",
            "ams": [
                {"id": "0", "humidity_raw": "24", "temp": "27.0", "tray": [
                    {"id": "0", "state": 10},
                    {"id": "1", "state": 11, "tray_type": "PLA", "tray_color": "161616FF", "remain": -1},
                ]},
                {"id": "128", "dry_time": 35, "tray": [{"id": "0", "state": 1, "tray_type": "PETG"}]},
            ],
        })
        first, ht = status
        self.assertEqual((first["humidity"], first["temperature"]), (24, 27))
        self.assertFalse(first["trays"][0]["occupied"])
        self.assertEqual(first["trays"][1]["color"], "#161616")
        self.assertIsNone(first["trays"][1]["remaining"])
        self.assertTrue(ht["trays"][0]["active"])
        self.assertEqual(ht["dryMinutes"], 35)

        first, ht = ams.update({"tray_now": "1", "ams": [{"id": "0", "tray": [{"id": "1", "remain": 56}]}]})
        self.assertEqual(first["trays"][1]["material"], "PLA")
        self.assertEqual(first["trays"][1]["remaining"], 56)
        self.assertTrue(first["trays"][1]["active"])
        self.assertFalse(ht["trays"][0]["active"])

        removed = ams.update({"tray_exist_bits": "0"})[0]["trays"][1]
        self.assertFalse(removed["occupied"])
        self.assertFalse(removed["active"])
        self.assertEqual(removed["material"], "")
        self.assertEqual(ams.update({"ams": []}), [])
