"""Fetch single files this PC lacks from the data server the player supplies ("cdn_host" in
gameassets/fileindex/platforms.json, typed in the window's Data server box, or the first line of cdn-key.txt next to
launcher.py, which an older window's "Load key…" put there and which saving the box retires; the typed address wins).
Reawakened itself names no server, and this file never ships in ECReawakened.zip.

The address is a base address, the same one the other launchers take (engine/remote_data.base_address): a bare host,
https://host/ or https://host/folder/, over https or http; the by-md5 address testers used (.../blobs/by-md5) works
too. A file is asked for by its MD5 first, at <address>blobs/by-md5/<first two>/<md5>, the layout of a Reawakened data
server; an older CDN that serves files by object name (<address><object>) still works, as the next try. Once one way
has worked for an address, only that way is used. The caller checks each file against the asset list's MD5.

While this server runs, the hosts file points the game's own names at this PC, so those are looked up through public
DNS and the connection goes to the real address; any other name (a CDN, or a NAS on the player's network) goes
through the system's DNS, with public DNS as the fallback. TLS is checked as usual, against the real name. The
address is never written to the log.
"""
import http.client
import json
import logging
import os
import random
import re
import socket
import ssl
import struct
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

RESOLVERS = ("1.1.1.1", "8.8.8.8", "9.9.9.9")
log = logging.getLogger("svc")
_lock = threading.Lock()
_addresses = {}                  # host -> {"ips": [...], "until": time}


def _lookup(name, resolver):
    """IPv4 addresses for name from one DNS server (plain UDP)."""
    query = struct.pack(">HHHHHH", random.randrange(65536), 0x0100, 1, 0, 0, 0)
    query += b"".join(bytes([len(p)]) + p.encode("ascii") for p in name.split(".")) + b"\0" + struct.pack(">HH", 1, 1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(4)
        s.sendto(query, (resolver, 53))
        reply = s.recv(4096)
    if reply[:2] != query[:2] or reply[3] & 0x0F:
        return []
    count, pos, ips = struct.unpack(">H", reply[6:8])[0], len(query), []
    for _ in range(count):
        pos += 2 if reply[pos] & 0xC0 == 0xC0 else reply.index(b"\0", pos) - pos + 1
        rtype, _, _, length = struct.unpack(">HHIH", reply[pos:pos + 10])
        pos += 10
        if rtype == 1 and length == 4:
            ips.append(socket.inet_ntoa(reply[pos:pos + 4]))
        pos += length
    return ips


GAME_DOMAIN = 'ffviiec.com'      # names the hosts file may point at this PC while the server runs
BY_MD5 = 'blobs/by-md5'
_ways = {}                       # address -> 'md5' or 'object': the way that last worked there


def _public(host):
    for resolver in RESOLVERS:
        try:
            ips = _lookup(host, resolver)
        except OSError:
            continue
        if ips:
            return ips
    return []


def _system(host, port):
    try:
        found = [a[4][0] for a in socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)]
    except OSError:
        return []
    return [ip for ip in dict.fromkeys(found) if not ip.startswith('127.')]


def _cdn_addresses(host, port=443):
    """IPv4 addresses to dial for host (an IP address is itself)."""
    if re.fullmatch(r'\d{1,3}(\.\d{1,3}){3}', host):
        return [host]
    with _lock:
        known = _addresses.get(host)
        if known and time.time() < known["until"]:
            return list(known["ips"])
        game = host == GAME_DOMAIN or host.endswith('.' + GAME_DOMAIN)
        ips = _public(host) if game else (_system(host, port) or _public(host))
        if ips:
            _addresses[host] = {"ips": ips, "until": time.time() + 600}
        return list(ips)


def _get(base, path, why=None):
    """(HTTP status or None, bytes) for base + path. Logs and reasons leave the address out."""
    parts = urlsplit(base)
    host, scheme = parts.hostname, parts.scheme
    port = parts.port or (443 if scheme == 'https' else 80)
    target = parts.path.rstrip('/') + '/' + path
    netloc = host + (f':{parts.port}' if parts.port else '')

    def note(text):
        text = str(text).replace(netloc, '<data server>').replace(host, '<data server>')
        log.info("CDN %s: %s", path.rsplit('/', 1)[-1], text)
        if why is not None:
            why.append(text)
    addresses = _cdn_addresses(host, port)[:2]
    if not addresses:
        note('no address found for the data server\'s name (system DNS, then 1.1.1.1, 8.8.8.8, 9.9.9.9)')
    status = None
    for ip in addresses:
        for attempt in (1, 2):
            try:
                if scheme == 'https':
                    context = ssl.create_default_context()      # made each time: it reads the system's roots when made
                    conn = http.client.HTTPSConnection(host, port=port, timeout=60, context=context)
                    conn.sock = context.wrap_socket(socket.create_connection((ip, port), timeout=20),
                                                    server_hostname=host)
                else:
                    conn = http.client.HTTPConnection(ip, port=port, timeout=60)
                conn.request("GET", target, headers={"Host": netloc, "User-Agent": "EC-Local/1.0"})
                response = conn.getresponse()
                data = response.read()
                conn.close()
                if response.status == 200 and data:
                    return 200, data
                status = response.status
                if response.status in (403, 404, 410):
                    return status, None
                note(f'the data server answered HTTP {response.status}')
            except ssl.SSLCertVerificationError as e:
                if attempt == 1 and _windows_root(host, ip, port):
                    continue
                note(repr(e))
            except (OSError, http.client.HTTPException, ssl.SSLError) as e:
                note(repr(e))
            break
    return status, None


def fetch(obj, address, why=None, md5=None):
    """The file's bytes from the data server at address, or None (not there, unreachable, or gone): by MD5 when md5
    is given, else (or when that finds nothing on a server not known to keep files by MD5) by object name. ``why``:
    a list that gets the reasons for a None, without the address."""
    address = address if '://' in address else f'https://{address}/'
    md5 = (md5 or '').lower()
    ways = []
    if re.fullmatch(r'[0-9a-f]{32}', md5) and _ways.get(address) != 'object':
        ways.append(('md5', f'{BY_MD5}/{md5[:2]}/{md5}'))
    if _ways.get(address) != 'md5' or not ways:
        ways.append(('object', obj))
    for way, path in ways:
        status, data = _get(address, path, why)
        if data is not None:
            _ways[address] = way
            return data
        if status is None:
            break                # unreachable: the other way would be too
    if why is not None and not why:
        why.append('the data server does not have it')
    return None


_root_asked = set()


def _windows_root(host, ip, port=443):
    """Windows adds a trusted root to its store only when a program asks Windows itself to check a certificate, so a
    PC that has never visited a site using that root lacks it, and Python (which only reads the store) rejects the
    CDN. Having Windows check the CDN's certificate once makes it fetch the root from Windows Update. Once per host;
    -> True when Windows was asked (so the caller tries again)."""
    if os.name != 'nt' or host in _root_asked:
        return False
    _root_asked.add(host)
    try:
        import ctypes
        from ctypes import wintypes
        insecure = ssl.create_default_context()
        insecure.check_hostname, insecure.verify_mode = False, ssl.CERT_NONE   # only to read the certificate
        with socket.create_connection((ip, port), timeout=20) as raw, \
                insecure.wrap_socket(raw, server_hostname=host) as tls:
            der = tls.getpeercert(True)

        class ChainPara(ctypes.Structure):       # CERT_CHAIN_PARA with an empty RequestedUsage
            _fields_ = [('cbSize', wintypes.DWORD), ('dwType', wintypes.DWORD), ('cUsageIdentifier', wintypes.DWORD),
                        ('rgpszUsageIdentifier', ctypes.c_void_p)]
        crypt32 = ctypes.WinDLL('crypt32')
        crypt32.CertCreateCertificateContext.restype = ctypes.c_void_p
        crypt32.CertCreateCertificateContext.argtypes = [wintypes.DWORD, ctypes.c_char_p, wintypes.DWORD]
        crypt32.CertGetCertificateChain.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                                    ctypes.POINTER(ChainPara), wintypes.DWORD, ctypes.c_void_p,
                                                    ctypes.POINTER(ctypes.c_void_p)]
        crypt32.CertFreeCertificateChain.argtypes = [ctypes.c_void_p]
        crypt32.CertFreeCertificateContext.argtypes = [ctypes.c_void_p]
        cert = crypt32.CertCreateCertificateContext(0x10001, der, len(der))   # X509_ASN | PKCS_7_ASN encoding
        if not cert:
            return False
        try:
            para, chain = ChainPara(ctypes.sizeof(ChainPara), 0, 0, None), ctypes.c_void_p()
            if crypt32.CertGetCertificateChain(None, cert, None, None, ctypes.byref(para), 0, None, ctypes.byref(chain)):
                crypt32.CertFreeCertificateChain(chain)
        finally:
            crypt32.CertFreeCertificateContext(cert)
        log.info("CDN: asked Windows for the data server's root certificate")
        return True
    except Exception as e:
        log.info("CDN: could not ask Windows for the root certificate (%r)", e)
        return False


KEY_FILE = 'cdn-key.txt'


def address(text):
    """The data server's base address ('' for none), as the other launchers read it (engine/remote_data.py): 'host',
    'https://host/', 'http://192.168.1.50:8080/' or 'https://host/folder/', and the old .../blobs/by-md5 address."""
    from engine.remote_data import base_address      # not at import: engine.files reads EC_HOME once
    return base_address(text)


def _config_path(root):
    return Path(root) / 'gameassets' / 'fileindex' / 'platforms.json'


def _config(root):
    try:
        config = json.loads(_config_path(root).read_text(encoding='utf-8-sig'))
        return config if isinstance(config, dict) else {}
    except (OSError, ValueError):
        return {}


def current(root):
    """{'cdn_host': the address in use or '', 'cdn_source': 'setting', 'key file' or ''}. Invalid values count as none."""
    candidates = [(_config(root).get('cdn_host'), 'setting')]
    try:
        lines = (Path(root) / KEY_FILE).read_text(encoding='utf-8-sig').strip().splitlines()
        candidates.append((lines[0] if lines else '', 'key file'))
    except OSError:
        pass
    for value, source in candidates:
        try:
            host = address(value) if isinstance(value, str) else ''
        except ValueError:
            host = ''
        if host:
            return {'cdn_host': host, 'cdn_source': source}
    return {'cdn_host': '', 'cdn_source': ''}


def save(root, value):
    """Set the typed CDN address ('' for none) in platforms.json, keeping everything else in the file. The window's
    box is the only way to set it now (no Load key… button), so saving also retires an old cdn-key.txt: what was
    typed, even nothing, is what is used. Until then a key file loaded before still counts (current)."""
    _typed(root, address(value if isinstance(value, str) else ''))
    (Path(root) / KEY_FILE).unlink(missing_ok=True)
    return current(root)


def _typed(root, host):
    config = _config(root)
    config['cdn_host'] = host
    config.pop('cdn_fallback', None)          # an older name for this setting
    path = _config_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')


def install_key(root, source):
    """Copy a CDN key file (its first line is the address) to cdn-key.txt and clear a typed address, so the key is
    the one used. -> the address. Raises ValueError for a file that holds no address."""
    source = Path(source)
    if source.stat().st_size > 4096:
        raise ValueError('That file is too large to be a CDN key (a key file holds one address).')
    lines = source.read_text(encoding='utf-8-sig', errors='replace').strip().splitlines()
    host = address(lines[0] if lines else '')
    if not host:
        raise ValueError('That file is empty: a CDN key file holds the address on its first line.')
    target = Path(root) / KEY_FILE
    temp = target.with_suffix('.part')
    temp.write_text(host + '\n', encoding='utf-8')
    os.replace(temp, target)
    _typed(root, '')
    return host
