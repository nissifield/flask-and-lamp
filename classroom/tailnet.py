"""Prepare a pair of user socket units for a verified, existing Tailscale classroom."""
import argparse
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
import socket
import subprocess

TAILNET = IPv4Network("100.64.0.0/10")
PROXY = Path("/usr/lib/systemd/systemd-socket-proxyd")
NAME = "flask-and-lamp-classroom@"
WATCH = "flask-and-lamp-classroom-watch"


def verify(host, ca):
    if host not in TAILNET:
        raise ValueError("Use this server's Tailscale IPv4 address.")
    current = subprocess.check_output(["tailscale", "ip", "-4"], text=True, timeout=5).strip()
    if str(host) != current:
        raise ValueError("The classroom address differs from tailscale ip -4.")
    socket.if_nametoindex("tailscale0")
    if not PROXY.is_file():
        raise ValueError(f"Missing {PROXY}.")
    # Verify the numeric certificate without SNI, using the existing LAN trust anchor.
    for port, path, expected in ((8080, "/status/", "200"), (8081, "/", "404")):
        code = subprocess.check_output([
            "curl", "-q", "--noproxy", "*", "--cacert", ca, "--silent", "--show-error",
            "--connect-to", f"{host}:{port}:127.0.0.1:1{port}", "-o", "/dev/null",
            "-w", "%{http_code}", f"https://{host}:{port}{path}"], text=True, timeout=10)
        if code != expected:
            raise ValueError(f"Unexpected classroom response on {port}.")


def units(host):
    if host not in TAILNET:
        raise ValueError("Expected a Tailscale IPv4 address.")
    # A user manager may start before tailscaled or keep a dead interface
    # index after it restarts. Never interrupt an already bound listener.
    checks = "\n".join(
        f"""ExecStart=/bin/sh -ec 'ss -Hln4t | grep -Fq " {host}%%tailscale0:{port} " || systemctl --user --no-block restart {NAME}{port}.socket'"""
        for port in (8080, 8081))
    return {WATCH + ".service": f"""[Unit]
Description=Recover private classroom sockets when Tailscale returns

[Service]
Type=oneshot
Environment=PATH=/usr/bin:/bin:/usr/sbin:/sbin
ExecCondition=/bin/sh -c 'ip -o -4 addr show dev tailscale0 | grep -Fq " inet {host}/"'
{checks}
""", WATCH + ".timer": """[Unit]
Description=Check the private classroom listeners each minute

[Timer]
OnCalendar=minutely
AccuracySec=5s

[Install]
WantedBy=timers.target
""", NAME + ".socket": f"""[Unit]
Description=Private classroom on the tailnet, port %i

[Socket]
BindToDevice=tailscale0
ListenStream={host}:%i

[Install]
WantedBy=sockets.target
""", NAME + ".service": f"""[Unit]
Description=Forward encrypted classroom traffic on port %i
Requires={NAME}%i.socket
After={NAME}%i.socket
PartOf={NAME}%i.socket

[Service]
ExecStart={PROXY} 127.0.0.1:1%i
NoNewPrivileges=yes
"""}


def install(host, ca):
    verify(host, ca)
    folder = Path.home() / ".config/systemd/user"
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in units(host).items():
        path = folder / name
        if path.exists():
            if path.read_text() != text:
                raise ValueError(f"Check the existing unit before replacing it: {path}")
        else:
            with path.open("x") as out:
                out.write(text)
    print("Verified both classroom certificates. User units are ready to enable.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", type=IPv4Address)
    parser.add_argument("--ca", type=Path, required=True, help="Previously verified LAN classroom CA")
    args = parser.parse_args()
    try:
        install(args.host, args.ca)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
