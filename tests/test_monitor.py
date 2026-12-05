import unittest

import monitor
from mqtt_wire import field


class Reports(unittest.TestCase):
    topic = "device/fixture/report"

    def parse(self, payload):
        return monitor.report(field(self.topic) + payload, self.topic.encode())

    def test_normalizes_live_report(self):
        self.assertEqual(self.parse(
            b'{"print":{"command":"push_status","gcode_state":"RUNNING","mc_percent":46,'
            b'"mc_remaining_time":37,"hms":[{"code":1}],"print_error":9}}'
        ), dict(state="Printing", progress=46, minutes=37, hms=1, error="00000009"))

    def test_delta_explicitly_clears_warnings(self):
        self.assertEqual(self.parse(b'{"print":{"hms":[],"print_error":0}}'), dict(hms=0, error=""))

    def test_ignores_invalid_or_unrelated_data(self):
        self.assertIsNone(self.parse(b'{"print":{"mc_percent":-10,"mc_remaining_time":true}}'))
        self.assertIsNone(self.parse(b'{"print":{"command":"pause","mc_percent":37}}'))
        self.assertIsNone(self.parse(b'invalid json'))
        self.assertIsNone(monitor.report(field("device/other/report") + b'{}', self.topic.encode()))


class PrinterIdentity(unittest.TestCase):
    def test_model_reply_requires_known_ota_product(self):
        topic = Reports.topic
        payload = b'{"info":{"command":"get_version","module":[{"name":"ota","product_name":"Bambu Lab H2S"}]}}'
        message = field(topic) + payload
        self.assertIsNone(monitor.report(message, topic.encode()))
        self.assertEqual(monitor.report(message, topic.encode(), detect_model=True),
                         dict(model="O1S", modelName="H2S", cameraAvailable=True))
        unknown = field(topic) + payload.replace(b"Bambu Lab H2S", b"New Printer")
        self.assertIsNone(monitor.report(unknown, topic.encode(), detect_model=True))
        self.assertNotIn("094", monitor.PREFIXES)
        self.assertNotIn("00M", monitor.PREFIXES)
