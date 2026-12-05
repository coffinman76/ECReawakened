"""Check, or download, the final MasterData tables and English LocalizeText for Reawakened Pro.

    python pro/masterdata_download.py [--check] [--out gameassets] [--game <Steam FF7EC folder>]

A copy of windowstroubleshooting/masterdata_download.py (the launcher's old "Download MasterData & LocalizeText", plus
--check, which checks the installed files against their own catalogs without going online), kept separate so the
troubleshooter add-on and this build never depend on each other. The server folder is EC_HOME when set (the Pro
launcher sets it), else this folder's parent. Writes, under --out (default: <server folder>/gameassets):

    masterdata/stock/catalog.enc, catalog.json, tables/<table>.enc     masterdata/catalog-path.txt
    language/stock/language_catalog.enc, .json, language/<name>.enc    language/language-path.txt

The catalogs are fetched by their known final addresses and checked against the sha256 in those addresses; every
file is checked against its catalog size and both checksums. Files already present with matching checksums are
reused. Everything is staged first and swapped in only when complete, with the previous files restored on failure.
--game optionally checks a Steam install's own MasterData index first, as the launcher did.

Needs pycryptodome and lz4 (both in requirements.txt).
"""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import http.client
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(os.environ.get('EC_HOME') or Path(__file__).resolve().parent.parent)
PUBLISHER = 'https://client-masterdata-c9ps53g2.app.gl.ffviiec.com/prd'
PUBLISHERS = {'gl': PUBLISHER, 'jp': 'https://client-masterdata-r7jquwfi.app.jp.ffviiec.com/prd'}
MASTER_CATALOG_PATH = '/catalogs/WYVIWSYV6YVV5WVV2S4CCQA4N76KR3LWUVHLEX7X4HLMY2R2H2AA.json'
LANGUAGE_CATALOG_PATH = '/language_catalogs/en/52W7VP37EXPOVAUDKDWZBHKX4XDDIGUHPBNJ2DCPFIZKL5DR32AA.json'
# The Japan edition's final catalogs (its MasterData and Japanese LocalizeText), as global's above.
CATALOG_PATHS = {'gl': (MASTER_CATALOG_PATH, LANGUAGE_CATALOG_PATH),
                 'jp': ('/catalogs/AQYYZ6Q7GNS6SQKASYJN74QV4NJM3HWGBI2AXPQPVFPHA3U3MRXA.json',
                        '/language_catalogs/ja/YIBJH2ZVXPN4OA72EGAS3Z2MQWG6LALBMYKO5RWMWCSDNQLDGG5Q.json')}
FILE_KEY = bytes([102, 213, 122, 113, 226, 89, 169, 26, 130, 132, 188, 167, 10, 45, 6, 6,
                  121, 122, 150, 83, 91, 70, 132, 153, 161, 61, 144, 105, 181, 62, 72, 144])
MAX_CATALOG_BYTES = 8 * 1024 * 1024
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
HASH = r'[A-Z2-7]{52}'
CATALOG_PATTERN = re.compile(rf'/(?:catalogs|language_catalogs/(?:en|ja))/{HASH}\.json')
RESERVED = frozenset(('con', 'prn', 'aux', 'nul', *(f'com{n}' for n in range(1, 10)), *(f'lpt{n}' for n in range(1, 10))))


# gameplay-settings.json "region": "gl" (global, the default) or "jp" (the Japan edition); any other value is global.
REGIONS = ('gl', 'jp')


def region():
    try:
        value = json.loads((ROOT / 'gameplay-settings.json').read_text(encoding='utf-8-sig')).get('region')
    except (OSError, ValueError, AttributeError):
        value = None
    value = str(value or '').strip().lower()
    return value if value in REGIONS else 'gl'


def _digest(data):
    return base64.b32encode(hashlib.sha256(data).digest()).decode('ascii').rstrip('=')


def _aes_decrypt(payload):
    try:
        from Crypto.Cipher import AES
        from Crypto.Util.Padding import unpad
    except ImportError:
        raise SystemExit('Needs pycryptodome: python -m pip install pycryptodome lz4')
    return unpad(AES.new(FILE_KEY, AES.MODE_CBC, payload[:16]).decrypt(payload[16:]), 16)


def _decrypt_file(payload):
    data = _aes_decrypt(payload)
    if data[:4] == b'\x04"M\x18':
        try:
            import lz4.frame
        except ImportError:
            raise SystemExit('Needs lz4: python -m pip install lz4')
        return lz4.frame.decompress(data)
    if data[:2] == b'\x1f\x8b':
        return gzip.decompress(data)
    return data


def _catalog(raw, path, kind, locale='en'):
    if not CATALOG_PATTERN.fullmatch(path):
        raise ValueError('Invalid catalog reference.')
    if _digest(raw) != path.rsplit('/', 1)[1].removesuffix('.json'):
        raise ValueError('Catalog checksum does not match its address.')
    if kind != 'master' and not path.startswith(f'/language_catalogs/{locale}/'):
        raise ValueError('Catalog has an unexpected locale.')
    try:
        parsed = json.loads(_decrypt_file(raw))
    except (ValueError, UnicodeError) as exc:
        raise ValueError('Catalog could not be decoded.') from exc
    entries = parsed.get('tables' if kind == 'master' else 'files') if isinstance(parsed, dict) else None
    if not isinstance(entries, list) or not 1 <= len(entries) <= 4096:
        raise ValueError('Catalog has an invalid file list.')
    key = 'table' if kind == 'master' else 'name'
    prefix, extension = ('/assets', 'dat') if kind == 'master' else (f'/language_assets/{locale}', 'json')
    names, total = set(), 0
    for entry in entries:
        name = entry.get(key) if isinstance(entry, dict) else None
        if (not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_]{1,128}', name)
                or name.casefold() in names or name.casefold() in RESERVED):
            raise ValueError('Catalog has an unsafe or duplicate file name.')
        names.add(name.casefold())
        if not isinstance(entry.get('path'), str) or not re.fullmatch(rf'{prefix}/{HASH}/{HASH}\.{extension}', entry['path']):
            raise ValueError('Catalog has an unsafe download reference.')
        if not isinstance(entry.get('hash'), str) or not re.fullmatch(HASH, entry['hash']):
            raise ValueError('Catalog has an invalid file checksum.')
        if type(entry.get('size')) is not int or not 32 <= entry['size'] <= MAX_FILE_BYTES:
            raise ValueError('Catalog has an invalid file size.')
        total += entry['size']
    if total > MAX_TOTAL_BYTES:
        raise ValueError('Catalog exceeds the download size limit.')
    return parsed


def check_game(game):
    """The Steam install's own MasterData index must reference valid catalogs (proves a real install was supplied)."""
    folder = Path(game) / 'FF7EC_Data' / 'StreamingAssets' / 'MasterData'
    try:
        index = json.loads((folder / 'index.json').read_bytes()[:64 * 1024])
        for key, kind in (('master_data_catalog', 'master'), ('language_catalog_en', 'language')):
            reference = index.get(key) if isinstance(index, dict) else None
            if not isinstance(reference, str) or not CATALOG_PATTERN.fullmatch(reference):
                raise ValueError('The Steam install has an invalid MasterData index.')
            _catalog(folder.joinpath(*reference.lstrip('/').split('/')).read_bytes(), reference, kind)
    except FileNotFoundError as exc:
        raise ValueError('Select the Steam FF7EC folder that contains FF7EC_Data/StreamingAssets/MasterData.') from exc


def _fetch(url, limit):
    opener = urllib.request.build_opener(type('NoRedirect', (urllib.request.HTTPRedirectHandler,),
                                              {'redirect_request': lambda *a: None}))
    try:
        with opener.open(urllib.request.Request(url, headers={'User-Agent': 'ECLocal-client-data/1'}), timeout=20) as r:
            length = r.headers.get('Content-Length')
            if length is not None and (not length.isdigit() or int(length) > limit):
                raise ValueError('Download exceeds its size limit.')
            data = r.read(limit + 1)
            if len(data) > limit or (length is not None and len(data) != int(length)):
                raise ValueError(f'Incomplete or oversized download: {url}')
            return data
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, http.client.HTTPException) as exc:
        raise SystemExit(f'Download failed ({exc}); nothing was replaced: {url}')


def _verify(raw, entry):
    if len(raw) != entry['size']:
        raise ValueError('File has the wrong size.')
    if _digest(raw) != entry['path'].rsplit('/', 1)[1].split('.', 1)[0]:
        raise ValueError('File checksum does not match its address.')
    if _digest(_aes_decrypt(raw)) != entry['hash']:
        raise ValueError('File content checksum does not match its catalog.')


TARGETS = ['masterdata/stock', 'language/stock/language', 'language/stock/language_catalog.enc',
           'language/stock/language_catalog.json', 'masterdata/catalog-path.txt', 'language/language-path.txt']


def _install(assets, stage):
    """Swap the staged files in; on any failure put the previous ones back. Other locales and live data are kept."""
    backup = stage / '.previous'
    backup.mkdir()
    done = []
    try:
        for n, name in enumerate(TARGETS):
            target, source = assets / name, stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            existed = target.exists()
            if existed:
                target.rename(backup / str(n))
            done.append((target, backup / str(n), existed))
            source.rename(target)
    except BaseException:
        for target, previous, existed in reversed(done):
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
            if existed:
                previous.rename(target)
        raise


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


CHECKS = (('MasterData', 'masterdata/stock', 'catalog', 'masterdata/catalog-path.txt', 'master', 'tables', 'table'),
          ('LocalizeText', 'language/stock', 'language_catalog', 'language/language-path.txt', 'language', 'language',
           'name'))


def check(assets, log=print):
    """Offline check of the installed MasterData and LocalizeText against their own catalogs -> problems found."""
    problems = 0
    for label, folder, name, reference_file, kind, files, key in CHECKS:
        catalog_file = assets / folder / f'{name}.enc'
        reference = (assets / reference_file).read_text(encoding='utf-8-sig').strip() if (assets / reference_file).is_file() else ''
        if not catalog_file.is_file() or not reference:
            log(f'{label}: not installed ({folder}/{name}.enc or {reference_file} is missing)')
            problems += 1
            continue
        try:
            locale = reference.split('/')[2] if kind == 'language' else 'en'
            entries = _catalog(catalog_file.read_bytes(), reference, kind, locale)['tables' if kind == 'master' else 'files']
        except ValueError as exc:
            log(f'{label}: the catalog is damaged ({exc})')
            problems += 1
            continue
        missing = damaged = 0
        for entry in entries:
            file = assets / folder / files / f'{entry[key]}.enc'
            if not file.is_file():
                missing += 1
                continue
            try:
                _verify(file.read_bytes(), entry)
            except ValueError:
                damaged += 1
        log(f'{label}: {len(entries)} files, {missing} missing, {damaged} damaged')
        problems += missing + damaged
    return problems


def download(assets, base=PUBLISHER, workers=8, log=print, paths=(MASTER_CATALOG_PATH, LANGUAGE_CATALOG_PATH)):
    if points_here(base):
        raise SystemExit('The MasterData host points at this PC. Close Ever Crisis: Reawakened (its server) first.')
    assets.mkdir(parents=True, exist_ok=True)
    master_path, language_path = paths
    master_raw = _fetch(base + master_path, MAX_CATALOG_BYTES)
    master = _catalog(master_raw, master_path, 'master')
    language_raw = _fetch(base + language_path, MAX_CATALOG_BYTES)
    language = _catalog(language_raw, language_path, 'language', language_path.split('/')[2])
    jobs = [(e, 'masterdata/stock/tables', e['table']) for e in master['tables']]
    jobs += [(e, 'language/stock/language', e['name']) for e in language['files']]
    total = sum(e['size'] for e, _, _ in jobs)
    log(f"{len(master['tables'])} tables and {len(language['files'])} text files, {total / 1024**2:.1f} MB")
    with tempfile.TemporaryDirectory(prefix='.client-data-', dir=assets) as temporary:
        stage = Path(temporary)
        for directory in ('masterdata/stock/tables', 'language/stock/language'):
            (stage / directory).mkdir(parents=True)
        for folder, name, raw, decoded in (('masterdata/stock', 'catalog', master_raw, master),
                                           ('language/stock', 'language_catalog', language_raw, language)):
            (stage / folder / f'{name}.enc').write_bytes(raw)
            (stage / folder / f'{name}.json').write_text(json.dumps(decoded, indent=2) + '\n', encoding='utf-8')
        (stage / 'masterdata/catalog-path.txt').write_text(master_path + '\n', encoding='utf-8')
        (stage / 'language/language-path.txt').write_text(language_path + '\n', encoding='utf-8')

        def one(job):
            entry, directory, name = job
            existing = assets / directory / f'{name}.enc'
            raw = None
            if existing.is_file() and existing.stat().st_size == entry['size']:
                raw = existing.read_bytes()
                try:
                    _verify(raw, entry)
                except ValueError:
                    raw = None
            reused = raw is not None
            if raw is None:
                raw = _fetch(base + entry['path'], entry['size'])
                _verify(raw, entry)
            (stage / directory / f'{name}.enc').write_bytes(raw)
            return reused

        reused = done = 0
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for future in as_completed([pool.submit(one, job) for job in jobs]):
                reused += future.result()
                done += 1
                if done % 100 == 0 or done == len(jobs):
                    log(f'{done}/{len(jobs)} files ({reused} reused)')
        _install(assets, stage)
    return len(master['tables']), len(language['files']), reused


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--out', help='gameassets folder to fill (default: gameassets beside engine/)')
    parser.add_argument('--game', help='optional Steam FF7EC folder whose MasterData index is checked first')
    parser.add_argument('--base-url', help='masterdata host (default: the gameplay-settings.json region\'s, '
                        f'{PUBLISHER} for global)')
    parser.add_argument('--workers', type=int, default=8)
    parser.add_argument('--check', action='store_true', help='only check the installed files (no download)')
    args = parser.parse_args(argv)
    assets = Path(args.out) if args.out else ROOT / 'gameassets'
    if args.check:
        problems = check(assets)
        print('MasterData and LocalizeText are complete.' if not problems else
              f'{problems} problem(s) found. Download MasterData & LocalizeText to fix them.')
        return 1 if problems else 0
    place = region()
    paths = CATALOG_PATHS[place]
    if args.game and place == 'gl':
        check_game(args.game)
    print(f"Region: {'Japan' if place == 'jp' else 'global'}", flush=True)
    tables, texts, reused = download(assets, (args.base_url or PUBLISHERS[place]).rstrip('/'), args.workers, paths=paths)
    print(f'Installed {tables} MasterData tables and {texts} LocalizeText files into {assets} ({reused} reused). '
          'Restart the server to serve them.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
