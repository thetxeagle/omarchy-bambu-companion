"""Decode one local Bambu chamber stream on demand."""

import base64
import socket
import sys
import time

from monitor import config, printer_tls


CAMERA_PORT = 322


def view(printer, frames):
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("GstRtsp", "1.0")
    from gi.repository import Gio, Gst, GstRtsp

    class CameraTlsDatabase(Gio.TlsDatabase):
        def do_verify_chain(self, chain, purpose, identity, interaction, flags, cancellable):
            try:
                if certificate and bytes(chain.get_property("certificate")) == certificate:
                    return Gio.TlsCertificateFlags(0)
            except (AttributeError, TypeError, ValueError):
                pass
            return Gio.TlsCertificateFlags.GENERIC_ERROR

    host = printer["host"]
    with socket.create_connection((host, CAMERA_PORT), timeout=5) as tcp:
        with printer_tls().wrap_socket(tcp, server_hostname=printer["serial"]) as conn:
            certificate = conn.getpeercert(binary_form=True)

    Gst.init(None)
    pipeline = Gst.parse_launch(
        "rtspsrc name=camera ! application/x-rtp,media=video ! decodebin3 ! "
        "videoconvert ! videoscale ! videorate drop-only=true ! "
        "video/x-raw,width=640,height=360,pixel-aspect-ratio=1/1,framerate=8/1 ! jpegenc quality=78 ! "
        "appsink name=frames sync=false max-buffers=1 drop=true"
    )
    camera = pipeline.get_by_name("camera")
    address = f"[{host}]" if ":" in host else host
    camera.set_property("location", f"rtsps://{address}:{CAMERA_PORT}/streaming/live/1")
    camera.set_property("protocols", GstRtsp.RTSPLowerTrans.TCP)
    camera.set_property("latency", 250)
    camera.set_property("tcp-timeout", 6_000_000)
    camera.set_property("user-id", "bblp")
    camera.set_property("user-pw", printer["code"])

    sink = pipeline.get_by_name("frames")
    bus = pipeline.get_bus()
    # GStreamer consults the default database first. Scope the pin to this
    # camera helper process so every stream handshake checks the verified leaf.
    backend = Gio.TlsBackend.get_default()
    previous_database = backend.get_default_database()
    backend.set_default_database(CameraTlsDatabase())
    try:
        pipeline.set_state(Gst.State.PLAYING)
        deadline = time.monotonic() + 15
        frame_count = 0
        while not frames or frame_count < frames:
            sample = sink.emit("try-pull-sample", Gst.SECOND)
            if sample:
                buffer = sample.get_buffer()
                image = buffer.extract_dup(0, buffer.get_size())
                print(base64.b64encode(image).decode("ascii"), flush=True)
                frame_count += 1
                deadline = time.monotonic() + 8
            elif bus.pop_filtered(Gst.MessageType.ERROR | Gst.MessageType.EOS) or time.monotonic() >= deadline:
                raise RuntimeError("Camera stream ended or produced no video.")
    finally:
        try:
            pipeline.set_state(Gst.State.NULL)
        finally:
            backend.set_default_database(previous_database)


if __name__ == "__main__":
    try:
        index = int(sys.argv[1])
        if index < 0:
            raise ValueError
        view(config()[index], 1 if sys.argv[2:] == ["--check"] else 0)
    except (ImportError, ValueError, IndexError, OSError, RuntimeError):
        raise SystemExit("Camera unavailable. Check Liveview, TCP 322, and GStreamer.") from None
