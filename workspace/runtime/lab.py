"""Isolated, disposable two-adult editing lab. No deployment, household data or app installation on the host."""
from base64 import b64decode, b64encode
from contextlib import ExitStack, contextmanager
from hashlib import sha256
from http.client import HTTPSConnection
from io import BytesIO
from ipaddress import ip_network
import json
from pathlib import Path
import secrets
import socket
import ssl
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import time
from urllib.parse import urlencode, quote

HERE = Path(__file__).resolve().parent
CACHE = Path.home() / ".cache/flask-RC5-operator"
NEXT = "docker.io/library/nextcloud@sha256:d8020596e790bf5f20579f33e488b886547ae19026eb9d67c105cb5a4149e029"
DOCS = "ghcr.io/nextcloud-releases/office-documentserver@sha256:e0439f2ff3be440e71f75a12738e8fb0b945ca3c9cc69cf61af9b104443bdec4"
PROXY = "docker.io/library/caddy@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0"
HOST = "127.0.0.54"
FILES = "files.test"
OFFICE = "office.test"
CONNECTOR = "eurooffice-v11.0.7.tar.gz"
EXPECTED = "309e8cd1f0b6040a87a7957ea972757cc67ba6d4f92f16e8f6d7919c56fb336d"


def command(*args, data=None, cwd=None, timeout=90):
    result = subprocess.run(args, input=data, cwd=cwd, timeout=timeout, capture_output=True)
    if result.returncode:
        step = args[2] if args[0] == "podman" else args[1]
        raise RuntimeError(f"{args[0]} {step} failed ({result.returncode}).")
    return result.stdout


def pod(*args, data=None):
    return command("podman", "--remote=false", *args, data=data)


def connector(folder):
    """Check the Nextcloud App Store certificate, CRL and package signature before extraction."""
    package = (CACHE / CONNECTOR).read_bytes()
    if sha256(package).hexdigest() != EXPECTED:
        raise ValueError("Unexpected Euro-Office connector")
    apps = json.loads((CACHE / "apps.json").read_bytes())
    app = next(a for a in apps if a["id"] == "eurooffice")
    release = next(v for v in app["releases"] if v["version"] == "11.0.7")
    (folder / "connector.pem").write_text(app["certificate"])
    (folder / "connector.sig").write_bytes(b64decode(release["signature"], validate=True))
    for ext in ("crt", "crl"):
        root = pod("run", "--rm", "--network=none", "--pull=never", "--read-only", "--image-volume=ignore",
                   "--entrypoint=cat", NEXT, "/usr/src/nextcloud/resources/codesigning/root." + ext)
        (folder / ("root." + ext)).write_bytes(root)
    command("openssl", "verify", "-CAfile", "root.crt", "-CRLfile", "root.crl", "-crl_check", "connector.pem", cwd=folder)
    key = command("openssl", "x509", "-in", "connector.pem", "-noout", "-pubkey", cwd=folder)
    subject = command("openssl", "x509", "-in", "connector.pem", "-noout", "-subject", "-nameopt", "RFC2253", cwd=folder)
    if subject.strip() != b"subject=CN=eurooffice":
        raise ValueError("Wrong connector certificate")
    (folder / "public.pem").write_bytes(key)
    command("openssl", "dgst", "-sha512", "-verify", "public.pem", "-signature", "connector.sig", cwd=folder, data=package)
    return package


def identity(folder):
    def openssl(*args):
        command("openssl", *args, cwd=folder)
    options = ("-newkey", "rsa:2048", "-sha256", "-nodes")
    openssl("req", "-x509", *options, "-days", "1", "-subj", "/CN=Disposable workspace",
            "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign",
            "-addext", "subjectKeyIdentifier=hash", "-keyout", "ca.key", "-out", "ca.pem")
    for host in (FILES, OFFICE):
        openssl("req", "-new", *options, "-subj", "/CN=" + host, "-keyout", host + ".key", "-out", "site.csr")
        (folder / "ext").write_text(f"subjectAltName=DNS:{host}\nextendedKeyUsage=serverAuth\n"
                                    "subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid:always\n"
                                    "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\n")
        openssl("x509", "-req", "-in", "site.csr", "-CA", "ca.pem", "-CAkey", "ca.key", "-days", "1",
                "-extfile", "ext", "-out", host + ".pem")
    (folder / "ca.key").unlink()


def check_name(name):
    if not name or "/" in name or name in (".", "..") or "\\" in name:
        raise ValueError("Choose one test file")


def prepared(files):
    payload = BytesIO()
    with tarfile.open(mode="w", fileobj=payload) as archive:
        for name, data in files.items():
            member = tarfile.TarInfo(name)
            member.mode = 0o600
            member.size = len(data)
            archive.addfile(member, BytesIO(data))
    return payload.getvalue()


class Loopback(HTTPSConnection):
    def connect(self):
        sock = socket.create_connection((HOST, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


class Session:
    files = "https://files.test:18443"
    office = "https://office.test:19443"

    def __init__(self, folder, name):
        self.ca = folder / "ca.pem"
        self.users = {name: secrets.token_urlsafe(26) for name in ("river", "garden", "guest")}
        self.tls = ssl.create_default_context(cafile=str(self.ca))
        self.name = name

    def request(self, verb, path, *, user=None, data=None, headers=None, editor=False):
        connection = (Loopback(OFFICE, 19443, context=self.tls, timeout=18) if editor else
                      Loopback(FILES, 18443, context=self.tls, timeout=18))
        fields = dict(headers or {})
        if user:
            if editor:
                raise ValueError("Files credentials stay on the Files origin")
            encoded = b64encode((user + ":" + self.users[user]).encode()).decode()
            fields["Authorization"] = "Basic " + encoded
        try:
            connection.request(verb, path, data, fields)
            reply = connection.getresponse()
            return reply.status, reply.read()
        finally:
            connection.close()

    def dav(self, method, name, user, data=None):
        check_name(name)
        path = "/remote.php/dav/files/" + user + "/" + quote(name)
        headers = {"If-None-Match": "*"} if method == "PUT" else None
        return self.request(method, path, user=user, data=data, headers=headers)

    def upload(self, name, data, user="river"):
        if self.dav("PUT", name, user, data)[0] != 201:
            raise RuntimeError("Could not create a new test file")

    def download(self, name, user="river"):
        status, body = self.dav("GET", name, user)
        if status != 200:
            raise RuntimeError(f"Download failed ({status})")
        return body

    def grant(self, method, user, suffix="", **form):
        path = "/ocs/v2.php/apps/files_sharing/api/v1/shares" + suffix + "?format=json"
        status, body = self.request(method, path, user=user, data=urlencode(form),
                                    headers={"Content-Type": "application/x-www-form-urlencoded", "OCS-APIRequest": "true"})
        if status != 200:
            raise RuntimeError(f"Permission change failed ({status})")
        return json.loads(body)["ocs"]["data"]

    def share(self, name, target="garden", user="river"):
        check_name(name)
        if target not in self.users or target == user:
            raise ValueError("Choose a second test account")
        grant = self.grant("POST", user, path="/" + name, shareType=0, shareWith=target, permissions=3)
        return int(grant["id"])

    def revoke(self, grant, user="river"):
        self.grant("DELETE", user, "/" + str(int(grant)))

    def inside(self, role, *args):
        return pod("exec", self.name + "-" + role, *args)

    def start(self, role, image, ip, front, files, entry, *options):
        name = self.name + "-" + role
        pod("run", "-d", "--name", name, "--network", self.name, "--ip", ip, "--pull=never",
            "--add-host", FILES + ":" + front, "--add-host", OFFICE + ":" + front,
            "--http-proxy=false", "--log-driver=none", "--image-volume=ignore", "--security-opt=no-new-privileges",
            "--entrypoint", "/bin/sh", *options, image, "-ec",
            "while ! test -e /tmp/go; do sleep .2; done; exec /bin/sh /tmp/lab/launch >/tmp/startup 2>&1")
        allowed = {f"{p}/tcp -> {HOST}:{p}" for p in (18443, 19443)} if role == "proxy" else set()
        if set(pod("port", name).decode().splitlines()) != allowed:
            raise RuntimeError("Unexpected port binding")
        pod("exec", "-i", name, "/bin/sh", "-ec", "umask 077; mkdir /tmp/lab; tar -xf - -C /tmp/lab; touch /tmp/go",
            data=prepared(dict(files, launch=entry)))
        if b"00000000" in [row.split()[1] for row in self.inside(role, "cat", "/proc/net/route").splitlines()[1:]]:
            raise RuntimeError("Unexpected default route")

    def wait(self, editor):
        until = time.monotonic() + 195
        while time.monotonic() < until:
            try:
                status, data = self.request("GET", "/healthcheck" if editor else "/status.php", editor=editor)
                if status == 200 and (data.strip() == b"true" if editor else json.loads(data)["installed"]):
                    return
            except (OSError, ValueError):
                pass
            time.sleep(1)
        raise RuntimeError("Office health check failed" if editor else "Files health check failed")


@contextmanager
def running():
    if pod("info", "--format", "{{.Host.Security.Rootless}} {{.Host.Arch}}").strip() != b"true amd64":
        raise RuntimeError("Use rootless Podman on Linux amd64 for this trial")
    for image in (NEXT, DOCS, PROXY):
        pod("image", "exists", image)
    name = "lamp-test-" + secrets.token_hex(6)
    with TemporaryDirectory(prefix=name + "-") as private:
        folder = Path(private)
        package = connector(folder)
        identity(folder)
        session = Session(folder, name)
        key = secrets.token_hex(32).encode()
        ca = session.ca.read_bytes()
        pod("network", "create", "--internal", "--disable-dns", session.name)
        with ExitStack() as cleanup:
            cleanup.callback(pod, "network", "rm", session.name)
            for role in ("files", "office", "proxy"):
                cleanup.callback(pod, "rm", "-f", "--ignore", "-t", "1", session.name + "-" + role)
            config = json.loads(pod("network", "inspect", session.name))[0]
            if not config["internal"] or config["dns_enabled"] or config.get("ipv6_enabled"):
                raise RuntimeError("Use an isolated network")
            network = ip_network(config["subnets"][0]["subnet"])
            front, nc, editor = [str(network[i]) for i in (10, 11, 12)]
            proxy = f"""{{
    admin off
    auto_https disable_redirects
}}
https://files.test:18443 {{
    tls /tmp/lab/files.test.pem /tmp/lab/files.test.key
    reverse_proxy {nc}:80
}}
https://office.test:19443 {{
    tls /tmp/lab/office.test.pem /tmp/lab/office.test.key
    reverse_proxy {editor}:80
}}
""".encode()
            keys = {host + ext: (folder / (host + ext)).read_bytes()
                    for host in (FILES, OFFICE) for ext in (".pem", ".key")}
            session.start("proxy", PROXY, front, front, dict(keys, Caddyfile=proxy),
                          b'exec caddy run --config /tmp/lab/Caddyfile --adapter caddyfile',
                          "-p", HOST + ":18443:18443", "-p", HOST + ":19443:19443")
            for filename in keys:
                (folder / filename).unlink()
            del keys
            session.start("office", DOCS, editor, front, {"ca.pem": ca, "key": key},
                          (HERE / "office.sh").read_bytes(), "--memory=2400m", "--cpus=2")
            session.start("files", NEXT, nc, front,
                          {"connector.tgz": package, "ca.pem": ca, "key": key, "users": json.dumps(session.users).encode(),
                           "files.config.php": (HERE / "files.config.php").read_bytes()},
                          (HERE / "files.sh").read_bytes(), "--memory=1200m", "--cpus=2")
            session.wait(False)
            session.wait(True)
            session.inside("office", "sh", "-ec", """jq -e '
                .externalRequest.directIfIn.allowList == ["https://files.test:18443/"]
                and .externalRequest.action.allow == false
                and (.services.CoAuthoring.token.enable |
                    .browser == true and .request.inbox == true and .request.outbox == true)
            ' "$EO_CONF/local.json" >/dev/null""")
            checked = pod("exec", "--workdir=/usr/src/nextcloud", "--user=33",
                          "--env", "NEXTCLOUD_CONFIG_DIR=/tmp/config", session.name + "-files",
                          "php", "occ", "eurooffice:documentserver", "--check")
            if b"is successfully connected" not in checked.lower():
                raise RuntimeError("Office did not verify file transfer")
            yield session
