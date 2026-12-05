"""DNS-over-HTTPS for iPhones and iPads (RFC 8484), at https://doh.app.gl.ffviiec.com/dns-query on this server.

The iOS profile (mobile/phonesetup.py) sends only the game's names here: they are answered with the address the
device used to reach this PC, so the answer is right on whatever network it is. Any other name is forwarded to a
public resolver unchanged. AAAA and other types for the game's names get an empty answer, so devices use IPv4.
"""
import base64
import socket
import struct

DOH_HOST = "doh.app.gl.ffviiec.com"
DOH_PATH = "/dns-query"
LOCAL_NAMES = ("ffviiec.com", "i-sdk.mediation.unity3d.com")
UPSTREAM = (("1.1.1.1", 53), ("8.8.8.8", 53))


def _question(query):
    """(lowercase name, type, offset after the question) of the first question."""
    if len(query) < 17 or struct.unpack(">H", query[4:6])[0] < 1:
        raise ValueError("no DNS question")
    i, labels = 12, []
    while query[i]:
        if query[i] & 0xC0:
            raise ValueError("compressed name in question")
        labels.append(query[i + 1:i + 1 + query[i]].decode("ascii", "replace"))
        i += 1 + query[i]
    qtype = struct.unpack(">H", query[i + 1:i + 3])[0]
    return ".".join(labels).lower(), qtype, i + 5


def is_local(name):
    return any(name == n or name.endswith("." + n) for n in LOCAL_NAMES)


def local_reply(query, end, qtype, address):
    """An answer to the question with one A record for address (IPv4 text); an empty NOERROR for other types."""
    head = bytearray(query[:end])
    head[2] = 0x80 | (query[2] & 0x01)          # QR, keep RD
    head[3] = 0x80                              # RA, NOERROR
    head[4:12] = b"\x00\x01\x00\x00\x00\x00\x00\x00"
    if qtype != 1:
        return bytes(head)
    head[7] = 1
    return bytes(head) + b"\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04" + socket.inet_aton(address)


def forward(query):
    for server in UPSTREAM:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(3)
            try:
                s.sendto(query, server)
                return s.recv(4096)
            except OSError:
                continue
    return None


def query_from_request(method, path, body):
    """The DNS message of a DoH request: GET ?dns=<base64url> or POST application/dns-message."""
    if method == "POST":
        return body
    params = dict(p.split("=", 1) for p in path.partition("?")[2].split("&") if "=" in p)
    value = params.get("dns", "")
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def answer(query, address):
    """(reply bytes, name, local?) for one DNS message; address is this PC's address as the device reached it."""
    name, qtype, end = _question(query)
    if is_local(name):
        return local_reply(query, end, qtype, address), name, True
    return forward(query), name, False
