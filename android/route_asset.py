"""Create an optional private build asset from two public gateway certificates."""
import hashlib
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
import ssl
import subprocess
import sys


def endpoint(host, path, networks):
    address = IPv4Address(host)
    if str(address) != host or not any(address in IPv4Network(net) for net in networks):
        raise ValueError("Unexpected gateway address range")
    pem = Path(path).read_bytes().strip()
    if (not pem.startswith(b"-----BEGIN CERTIFICATE-----") or
            not pem.endswith(b"-----END CERTIFICATE-----") or pem.count(b"-----BEGIN ") != 1):
        raise ValueError("Expected one public PEM certificate")
    der = ssl.PEM_cert_to_DER_cert(pem.decode("ascii"))
    result = subprocess.run(["openssl", "x509", "-inform", "DER", "-noout", "-checkend", "60",
                             "-ext", "subjectAltName"], input=der, check=True, capture_output=True)
    names = {name.strip() for line in result.stdout.decode().splitlines() for name in line.split(",")}
    if f"IP Address:{host}" not in names:
        raise ValueError("Certificate does not cover this address")
    return host + ":" + hashlib.sha256(der).hexdigest()


if __name__ == "__main__":
    try:
        lan = endpoint(sys.argv[1], sys.argv[2], ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"])
        tail = endpoint(sys.argv[3], sys.argv[4], ["100.64.0.0/10"])
    except (ValueError, OSError, subprocess.CalledProcessError, IndexError):
        sys.exit("Check private LAN and Tailscale addresses and their public gateway certificates.")
    print(lan + ":" + tail)
