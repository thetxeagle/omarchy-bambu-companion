import shutil
import socket
import ssl
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import camera


class CameraTlsTests(unittest.TestCase):
    def test_stream_rejects_a_different_trusted_certificate(self):
        try:
            import gi
            gi.require_version("Gst", "1.0")
            gi.require_version("GstRtsp", "1.0")
            from gi.repository import Gio, Gst
        except (ImportError, ValueError) as error:
            self.skipTest(str(error))

        Gst.init(None)
        if not Gst.ElementFactory.find("rtspsrc") or not shutil.which("openssl"):
            self.skipTest("Requires GStreamer camera support and OpenSSL")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = self.make_certificate(root, "preflight")
            second = self.make_certificate(root, "stream")
            anchors = root / "anchors.pem"
            anchors.write_bytes(first.read_bytes() + second.read_bytes())
            preflight = ssl.create_default_context(cafile=str(anchors))
            backend = Gio.TlsBackend.get_default()
            original_database = backend.get_default_database()
            trusted = Gio.TlsFileDatabase.new(str(anchors))
            peer = Gio.TlsCertificate.new_from_file(str(second))
            identity = Gio.NetworkAddress.new("127.0.0.1", 0)
            self.assertEqual(trusted.verify_chain(
                peer, Gio.TLS_DATABASE_PURPOSE_AUTHENTICATE_SERVER, identity,
                None, Gio.TlsDatabaseVerifyFlags.NONE, None), 0)
            backend.set_default_database(trusted)
            self.addCleanup(backend.set_default_database, original_database)

            with socket.create_server(("127.0.0.1", 0)) as listener, ThreadPoolExecutor(1) as executor:
                listener.settimeout(5)
                port = listener.getsockname()[1]
                stream_result = executor.submit(self.serve, listener, first, second)
                with patch.object(camera, "CAMERA_PORT", port), patch.object(camera, "printer_tls", return_value=preflight):
                    with self.assertRaisesRegex(RuntimeError, "Camera stream ended"):
                        camera.view({"host": "127.0.0.1", "serial": "127.0.0.1", "code": "test"}, 1)
                self.assertEqual(stream_result.result(), b"", "An unpinned peer must receive no RTSP data")

    @staticmethod
    def make_certificate(directory, name):
        certificate = directory / f"{name}.pem"
        subprocess.run([
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-noenc", "-days", "1",
            "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1",
            "-keyout", str(certificate.with_suffix(".key")), "-out", str(certificate),
        ], check=True, capture_output=True)
        return certificate

    @staticmethod
    def serve(listener, first, second):
        for certificate in (first, second):
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(certificate, certificate.with_suffix(".key"))
            connection, _ = listener.accept()
            with connection:
                connection.settimeout(5)
                try:
                    with context.wrap_socket(connection, server_side=True) as tls:
                        if certificate == second:
                            return tls.recv(4096)
                except (ssl.SSLError, ConnectionResetError):
                    if certificate == first:
                        raise
                    return b""
        raise AssertionError("Expected a stream connection")
