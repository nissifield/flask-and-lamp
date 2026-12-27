"""Private LAN or Tailscale fixture for the attended Pixel check. Run in its own process."""
from contextlib import contextmanager, redirect_stdout
import fcntl
from io import StringIO
from ipaddress import IPv4Address
from types import SimpleNamespace
import os
from pathlib import Path
import re
import sys
import tempfile
import threading

PARENT = Path(__file__).resolve().parents[1] / "parent"


def show_invite(phone, host, fingerprint):
    """Show the invitation only on the operator's desktop, never in test output."""
    import qrcode
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QImage, QPixmap
    from PySide6.QtWidgets import QApplication, QDialog, QLabel, QVBoxLayout

    with redirect_stdout(StringIO()) as output:
        phone.invite(host, fingerprint)
    code = qrcode.QRCode(border=4)
    code.add_data(output.getvalue().splitlines()[-1])
    matrix = code.get_matrix()
    size = len(matrix)
    image = QImage(size, size, QImage.Format.Format_RGB32)
    for y, row in enumerate(matrix):
        for x, dark in enumerate(row):
            image.setPixel(x, y, 0xff000000 if dark else 0xffffffff)
    app = QApplication.instance() or QApplication([])
    dialog = QDialog()
    dialog.setWindowTitle("Flask and Lamp • Test phone only")
    box = QVBoxLayout(dialog)
    box.addWidget(QLabel(f"Scan invitation on the test Pixel. Check {host} before pairing."))
    qr = QLabel()
    scale = min(9, max(2, (app.primaryScreen().availableGeometry().height()-180)//size))
    qr.setPixmap(QPixmap.fromImage(image.scaled(size*scale, size*scale)))
    box.addWidget(qr)
    box.addWidget(QLabel("Fictional devices only. Expires in five minutes. Close to cancel."))
    timer = QTimer(dialog)
    timer.timeout.connect(lambda: dialog.accept() if phone.PHONE.exists() else None)
    timer.start(300)
    QTimer.singleShot(300000, dialog.reject)
    dialog.exec()
    if not phone.PHONE.exists():
        raise RuntimeError("Test pairing was cancelled or expired.")


@contextmanager
def gateway(host, home, *, tailnet=False):
    # Set HOME before importing storage. The dashboard child inherits only the lab path.
    os.umask(0o077)
    home.mkdir(parents=True, exist_ok=True, mode=0o700)
    if home.is_symlink() or home.stat().st_mode & 0o077 or not home.is_dir():
        raise RuntimeError("Use a private test directory.")
    os.environ["HOME"] = str(home)
    sys.path.insert(0, str(PARENT))
    import phone
    if not phone.DATA.resolve().is_relative_to(home.resolve()):
        raise RuntimeError("Refusing to use the household planner directory.")
    if tailnet:
        host = phone.tailscale_ip()
    elif not any(IPv4Address(host) in network for network in phone.PRIVATE):
        raise RuntimeError("Use a local private IPv4 address for the lab.")

    class Lab(phone.Gateway):
        offline = False
        dropped = 0

        def verify_request(self, request, addr):
            if self.offline:
                self.dropped += 1
                return False
            return super().verify_request(request, addr)

    with (home / "lab.lock").open("a") as lock, tempfile.TemporaryDirectory() as tmp:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        directory = phone.TAIL_HOME if tailnet else phone.HOME
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        address = directory / "address.json"
        if not address.exists():
            phone.save(address, host)
        fingerprint = phone.certificate(host)
        # Exercise real session handling, persistence and refresh. No router access.
        phone.ROUTES = re.compile(r"/(open|refresh|logout)")
        phone.ROOT = Path(tmp)
        (phone.ROOT / "dashboard.py").write_text(f"""import sys
sys.path.insert(0, {str(PARENT)!r})
import dashboard
dashboard.fetch_leases = lambda _: dashboard.read_leases(
    ['0 02:00:00:00:00:42 192.168.4.42 Toy-tablet *'], [])
dashboard.main()
""")
        # Provide the shared session state expected by the remote gateway without a LAN listener.
        shared = None
        if tailnet:
            shared = SimpleNamespace(lan_host="127.0.0.1", planner=phone.Planner(),
                                     lock=threading.Lock(), slots=threading.BoundedSemaphore(12))
        with Lab(host, shared) as server:
            server.paired = phone.PHONE.exists
            server.invite = lambda: show_invite(phone, host, fingerprint)
            server.snapshot = phone.DATA / "leases.json"
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                yield server
            finally:
                server.shutdown()
                worker.join()
                with server.lock:
                    phone.INVITE.unlink(missing_ok=True)
                    server.planner.close()
