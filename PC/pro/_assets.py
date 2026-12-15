"""Octo asset check and download for Reawakened Pro (assets.py). A copy of windowstroubleshooting/_assets.py, kept
separate so the troubleshooter add-on and this build never depend on each other.

The server folder is EC_HOME when set (the Pro launcher sets it), else this folder's parent.
Standard library only. Pass a decrypted catalog .pb: the encrypted octocacheevai needs internaltools/octo.

Blobs are stored the way the server reads them: gameassets/blobs/<platform>/<revision>/<lowercase md5>.
Every download is checked against the catalog's size and md5 before it replaces the final file, so a rerun resumes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(os.environ.get('EC_HOME') or Path(__file__).resolve().parent.parent)      # the server folder
MAX_CATALOG_SIZE = 64 * 1024 * 1024
USER_AGENT = 'EC-Local/1.0'
ASSET_HOSTS = {'gl': 'resources-data-w6d4k7cz.app.gl.ffviiec.com', 'jp': 'resources-data-u8hrp32d.app.jp.ffviiec.com'}

# gameplay-settings.json "region": "gl" (global, the default) or "jp" (the Japan edition); any other value is global.
REGIONS = ('gl', 'jp')


def region():
    try:
        value = json.loads((ROOT / 'gameplay-settings.json').read_text(encoding='utf-8-sig')).get('region')
    except (OSError, ValueError, AttributeError):
        value = None
    value = str(value or '').strip().lower()
    return value if value in REGIONS else 'gl'


# ---- Octo catalog (decrypted protobuf) --------------------------------------------------------------------------

def _varint(data, offset):
    value = 0
    for n in range(10):
        if offset >= len(data):
            raise ValueError('Truncated protobuf varint')
        byte = data[offset]
        offset += 1
        value |= (byte & 127) << (7 * n)
        if byte < 128:
            return value, offset
    raise ValueError('Oversized protobuf varint')


def _fields(raw):
    pos = 0
    while pos < len(raw):
        tag, pos = _varint(raw, pos)
        field, wire = tag >> 3, tag & 7
        if not field:
            raise ValueError('Invalid protobuf field zero')
        if wire == 0:
            value, pos = _varint(raw, pos)
        elif wire == 2:
            length, pos = _varint(raw, pos)
            if length > len(raw) - pos:
                raise ValueError('Truncated length-delimited field')
            value, pos = raw[pos:pos + length], pos + length
        elif wire in (1, 5):
            size = 8 if wire == 1 else 4
            if pos + size > len(raw):
                raise ValueError('Truncated fixed field')
            value, pos = raw[pos:pos + size], pos + size
        else:
            raise ValueError(f'Unsupported wire type {wire}')
        yield field, wire, value


class Catalog:
    """revision, url_format and [(object, md5, size)] of one Octo database."""

    def __init__(self, raw):
        self.revision = self.url_format = None
        found = {}
        for field, wire, value in _fields(raw):
            if field == 1 and wire == 0:
                self.revision = value
            elif field == 5 and wire == 2:
                self.url_format = value.decode('utf-8')
            elif field in (2, 4) and wire == 2:
                item = {k: v for k, _, v in _fields(value)}
                if item.get(9) == 4 or 10 not in item or 11 not in item:      # 9 == 4: deleted
                    continue
                obj, md5 = item[11].decode('ascii'), item[10].decode('ascii').lower()
                if not re.fullmatch(r'[A-Za-z0-9]{1,16}', obj) or not re.fullmatch(r'[0-9a-f]{32}', md5):
                    raise ValueError('Invalid Octo object name or md5')
                size = item.get(4, 0)
                if md5 in found and found[md5][2] != size:
                    raise ValueError('Conflicting sizes for the same md5')
                found[md5] = (obj, md5, size)
        if self.revision is None or not self.url_format or not found:
            raise ValueError('Not a complete Octo database')
        if self.url_format.count('{o}') != 1:
            raise ValueError('Catalog URL format must contain {o} once')
        self.entries = list(found.values())

    def url(self, obj):
        return self.url_format.replace('{o}', obj)

    def for_region(self, place):
        """Download from `place`'s asset host when the catalog names one of the game's asset hosts."""
        for host in ASSET_HOSTS.values():
            if self.url_format.startswith(f'https://{host}/'):
                self.url_format = self.url_format.replace(host, ASSET_HOSTS[place], 1)
        return self


def read_catalog(path):
    """A decrypted .pb, or the game's octocacheevai (encrypted or plain SecureFile)."""
    path = Path(path)
    if path.stat().st_size > MAX_CATALOG_SIZE:
        raise ValueError('Catalog exceeds 64 MiB')
    raw = path.read_bytes()
    if raw[:1] in (b'\x00', b'\x01'):
        sys.path.insert(0, str(Path(__file__).resolve().parent / 'octo'))
        from parse_ff7ec_octo import decrypt_securefile
        raw, _ = decrypt_securefile(path)
    return Catalog(raw)


def default_catalog(platform):
    """The list the server in ROOT uses (engine/catalogs.py active), or None when it has none."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from engine import catalogs
    chosen = catalogs.active(platform, ROOT)[0]
    return chosen.path if chosen else None


# ---- what is already here ----------------------------------------------------------------------------------------

def game_cache_md5s(game):
    """md5 names of every file a Steam install keeps under <game>/octo/v1/3001/<n>/<hex>/<md5>."""
    root = Path(game) / 'octo' / 'v1' / '3001'
    have = set()
    if root.is_dir():
        for n in root.iterdir():
            for d in (n.iterdir() if n.is_dir() else ()):
                for f in (d.iterdir() if d.is_dir() else ()):
                    if len(f.name) == 32 and f.is_file():
                        have.add(f.name.lower())
    return have


def _md5_file(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'md5').hexdigest()


def store_file(md5):
    """Where the shared store keeps a file: gameassets/blobs/by-md5/<first two>/<md5> (the data server download and
    restored files go there, and the server looks there first)."""
    return ROOT / 'gameassets' / 'blobs' / 'by-md5' / md5[:2] / md5


def missing(catalog, out, game=None, verify=False):
    """Entries found neither in the game's octo cache, nor in out, nor in the shared by-md5 store."""
    have = game_cache_md5s(game) if game else set()
    result = []
    for obj, md5, size in catalog.entries:
        if md5 in have:
            continue
        if any(file.is_file() and file.stat().st_size == size and (not verify or _md5_file(file) == md5)
               for file in (out / md5, store_file(md5))):
            continue
        result.append((obj, md5, size))
    return result


# ---- download ----------------------------------------------------------------------------------------------------

def _get(url, timeout):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': USER_AGENT}), timeout=timeout) as r:
            data = r.read()
            return data if r.status == 200 and data else None
    except (urllib.error.URLError, OSError, ValueError):
        return None


def points_here(url):
    """True when the host resolves to this PC (hosts file or LAN DNS still redirecting it to the server)."""
    import ipaddress, socket
    from urllib.parse import urlsplit
    try:
        addresses = {a[4][0] for a in socket.getaddrinfo(urlsplit(url).hostname, None)}
        local = {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None)}
        return any(ipaddress.ip_address(a).is_loopback or ipaddress.ip_address(a).is_unspecified or a in local
                   for a in addresses)
    except (OSError, ValueError):
        return False


def fetch(catalog, todo, out, mirror=None, workers=8, publisher=True, log=print):
    """Download `todo` [(object, md5, size)] into `out`: the catalog's own URLs first, then <mirror>/o/<object>.
    Returns (ok, failed, bytes)."""
    out.mkdir(parents=True, exist_ok=True)
    stock = {'on': False, 'fails': 0}
    if todo and publisher and not points_here(catalog.url(todo[0][0])):
        obj, md5, _ = todo[0]
        data = _get(catalog.url(obj), 15)
        stock['on'] = data is not None and hashlib.md5(data).hexdigest() == md5
    if mirror and points_here(mirror):
        raise SystemExit('The mirror resolves to this PC. Stop the server and its DNS rewrites first.')
    if todo and not stock['on'] and not mirror:
        raise SystemExit("The catalog's download host does not answer (or points at this PC) and no --mirror was given.")
    log(f"Publisher host: {'answering' if stock['on'] else 'not used'}; mirror: {mirror or 'none'}")
    lock = threading.Lock()

    def one(entry):
        obj, md5, size = entry
        data = None
        if stock['on']:
            data = _get(catalog.url(obj), 30)
            if data is None or hashlib.md5(data).hexdigest() != md5:
                data = None
                with lock:
                    stock['fails'] += 1
                    if stock['fails'] >= 20:
                        stock['on'] = False         # the publisher's host is gone: stop asking it
        if data is None and mirror:
            data = _get(f'{mirror}/o/{obj}', 60)
            if data is not None and hashlib.md5(data).hexdigest() != md5:
                data = None
        if data is None or len(data) != size:
            return None
        part = out / f'{md5}.{os.getpid()}.part'
        part.write_bytes(data)
        os.replace(part, out / md5)
        return len(data)

    ok = failed = got = 0
    start = last = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, e) for e in {e[1]: e for e in todo}.values()]
        for future in as_completed(futures):
            try:
                size = future.result()
            except OSError:
                size = None
            if size is None:
                failed += 1
            else:
                ok, got = ok + 1, got + size
            if time.time() - last > 2 or ok + failed == len(futures):
                last = time.time()
                log(f'{ok + failed}/{len(futures)} files, {got / 1024**3:.2f} GB, {failed} failed, '
                    f'{round(time.time() - start)} s')
    return ok, failed, got


# ---- command line ------------------------------------------------------------------------------------------------

def main(platform, argv=None):
    parser = argparse.ArgumentParser(
        prog=f'{platform}_download.py',
        description=f'Download the {platform} Octo asset files a catalog lists (internal tool, never shipped).')
    parser.add_argument('--catalog', help='decrypted catalog .pb or the game\'s octocacheevai '
                        f'(default: newest gameassets/fileindex/{platform}/*/catalog.pb)')
    parser.add_argument('--out', help=f'blob folder (default: gameassets/blobs/{platform}/<revision>)')
    if platform == 'steam':
        parser.add_argument('--game', help='Steam FF7EC folder: files its octo cache already has are skipped')
    parser.add_argument('--mirror', help='fallback host serving <mirror>/o/<object>')
    parser.add_argument('--no-publisher', action='store_true', help="don't try the catalog's own download host")
    parser.add_argument('--workers', type=int, default=8)
    parser.add_argument('--check', action='store_true', help='only report what is missing')
    parser.add_argument('--verify', action='store_true', help='md5-check files already downloaded')
    args = parser.parse_args(argv)

    try:
        catalog_file = args.catalog or default_catalog(platform)
    except ValueError as error:           # it has some, and none can be read
        raise SystemExit(str(error))
    if not catalog_file:
        raise SystemExit(f'No catalog. Pass --catalog, or keep one at gameassets/fileindex/{platform}/<revision>/catalog.pb.')
    catalog = read_catalog(catalog_file)
    out = Path(args.out) if args.out else ROOT / 'gameassets' / 'blobs' / platform / str(catalog.revision)
    todo = missing(catalog, out, getattr(args, 'game', None), args.verify)
    print(f'{platform} r{catalog.revision}: {len(catalog.entries)} files, {len(todo)} missing '
          f'({sum(s for _, _, s in todo) / 1024**3:.2f} GB) -> {out}')
    if args.check or not todo:
        return 0
    place = region()
    catalog.for_region(place)
    print(f"Region: {'Japan' if place == 'jp' else 'global'}, downloading from {catalog.url_format.split('/')[2]}", flush=True)
    ok, failed, got = fetch(catalog, todo, out, args.mirror and args.mirror.rstrip('/'), args.workers,
                            not args.no_publisher)
    print(f'Done: {ok} downloaded ({got / 1024**3:.2f} GB), {failed} failed. Run again to retry the failures.')
    return 1 if failed else 0
