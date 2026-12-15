"""Game data and asset files from a data server the player names (the Pro launcher, the Mobile Edition and the Android
app; never ECReawakened.zip, whose engine expects every file in place and downloads nothing).

The player supplies one base address, for example https://<host>/. Nothing in this file or its tests names a host.
The server is laid out like gameassets/:

    ecr-cdn.json                                      {"format": 1, "region": "global" or "jp",
                                                       "fileindex": {"android": n, "ios": n, "steam": n}}
    masterdata/catalog-path.txt, masterdata/stock/catalog.enc, masterdata/stock/tables/<table>.enc
    language/language-path.txt, language/stock/language_catalog.enc, language/stock/language/<name>.enc
    fileindex/<platform>/<n>/catalog.pb
    blobs/by-md5/<md5[:2]>/<md5>
    restored.json                                     {"format": 1, "files": [{"name", "md5", "size"}, …]}

restored.json (optional) lists files the publisher pulled that the data server has copies of (engine/restored.py):
each name as gameassets/restored/ holds it (a steam/, android/ or ios/ folder first for one platform's file), the
file itself under blobs/by-md5. Download restored files (`restored` below) puts the server's copy of each listed file
into gameassets/restored/ where it is missing or differs. It only ever adds or replaces listed files: nothing else in
the folder is touched, and nothing is ever deleted.

The region comes from the server: ecr-cdn.json names it, and the LocalizeText catalog's language (en for global, ja
for Japan) must agree. Every file is checked before it is kept: game data against its catalog (client_ingest's
checks, the same as the zip import), asset files against their MD5 and size. Game data is gathered in
gameassets/.data-download/ (kept, so a stopped download resumes) and swapped in only when complete. Stop the server
before downloading game data: it reads those files.

Run as a script (the Pro launcher's buttons through pro/data_server.py, the Windows troubleshooter through its own copy
of this file, which uses the engine of the server folder it sits in):

    python -m engine.remote_data [--address <base address> [--remember]] assets [steam|android|ios] [--game <folder>]
    python -m engine.remote_data [--address <base address> [--remember]] gamedata
    python -m engine.remote_data [--address <base address> [--remember]] index [steam|android|ios …]
    python -m engine.remote_data [--address <base address> [--remember]] restored [steam|android|ios …]
    python -m engine.remote_data --access assets|gamedata|index|restored …     (the saved access key only)

`index` installs the asset lists alone, without their files (the Mobile Edition's Download asset lists).

The address defaults to the one in data-server.txt in the server folder (written by --remember and the Pro window's
Save; never part of a release). Without --address, an access key saved in data-access.json (engine/data_access.py,
the Pro window's Access fields or `access` below) is used in its place: the data server's address then comes signed
from the access server, for the region of the installed game data (or the one saved with the key when there is none;
gamedata always uses the saved one, so downloading game data is how the edition changes). A launcher can give the
address in the EC_DATA_SERVER environment variable instead of --address, so it is never on a command line.

    python -m engine.remote_data access [--server <access server>] [--region gl|jp] [--forget]

saves the access server and asks for the key (typed, never on the command line).
"""
from __future__ import annotations

import argparse
import errno
import hashlib
import http.client
import json
import logging
import os
import re
import shutil
import socket
import ssl
import stat
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit

if __package__ in (None, ''):       # run as a file (the troubleshooter's copy): the server folder's engine
    sys.path.insert(0, os.environ.get('EC_HOME') or str(Path(__file__).resolve().parent.parent))
from engine import catalogs, client_ingest, files       # noqa: E402
_HERE = Path(__file__).resolve().parent
if __package__ in (None, '') and not (_HERE / '__init__.py').is_file() and (_HERE / 'data_access.py').is_file():
    # The troubleshooter's copy (not the engine package's own file run directly): windowshelper.zip carries the
    # matching data_access.py beside it. It wins over the server folder's engine, which can be an older Pro's (base
    # Reawakened's engine has no download code), and is loaded by its path: the bundled Python's ._pth file leaves
    # the script's folder off the import path.
    import importlib.util                               # noqa: E402
    _spec = importlib.util.spec_from_file_location('data_access', _HERE / 'data_access.py')
    data_access = importlib.util.module_from_spec(_spec)
    sys.modules['data_access'] = data_access
    _spec.loader.exec_module(data_access)
else:
    try:
        from engine import data_access                  # noqa: E402
    except ImportError:
        data_access = None
try:
    from engine import winroots                         # noqa: E402
except ImportError:     # the troubleshooter's copy beside an older server folder
    winroots = None
try:
    from engine.logtext import error_kind               # noqa: E402
except ImportError:     # the troubleshooter's copy beside an older server folder, whose engine lacks logtext.py
    def error_kind(error):
        return type(error).__name__                     # never the error's text: it can hold an address or a path

USER_AGENT = 'EC-Reawakened/1.0'
ADDRESS_FILE = 'data-server.txt'
MANIFEST = 'ecr-cdn.json'
FORMAT = 1
RESTORED_LIST = 'restored.json'
RESTORED_FORMAT = 1
RESTORED = ('gameassets', 'restored')                       # engine/restored.py FOLDER
RESTORED_LOCK = ('gameassets', 'restored-download.lock')   # one Download restored files at a time per install
STAGING = '.restored-download'      # inside gameassets/restored (its drive), skipped by engine/restored.py found()
MAX_RESTORED_LIST = 1024 * 1024
MAX_RESTORED_FILES = 20000
RESTORED_TRIES = 3          # tries per restored file when the connection fails
RESTORED_RETRY_WAIT = 2     # seconds before the second try (twice that before the third)
RESTORED_WORKERS = 2        # restored files stream to disk (never whole in memory): the movies are tens of MB
CHUNK = 1024 * 1024         # what a streamed download holds at a time
PLATFORMS = ('android', 'ios', 'steam')
REGIONS = {'global': 'gl', 'gl': 'gl', 'jp': 'jp', 'japan': 'jp'}    # ecr-cdn.json "region" -> gl or jp
LANGUAGES = {'gl': 'en', 'jp': 'ja'}                                    # LocalizeText language of each region
BY_MD5 = 'blobs/by-md5'
WORK = '.data-download'
MAX_SMALL = 64 * 1024
MAX_INDEX = 64 * 1024 * 1024
MAX_BLOB = 2 * 1024 * 1024 * 1024
GIVE_UP = 20          # failed connections in a row before an asset download stops
# Write errors that mean no file can be kept: the asset download stops at the first rather than fetch the rest for
# nothing (EDQUOT, a full user quota, has no number on Windows).
DISK_FULL = {errno.ENOSPC, *([errno.EDQUOT] if hasattr(errno, 'EDQUOT') else [])}
SPARE_BYTES = 1 << 30  # free space an asset download leaves on the drive, beyond the files themselves
HASH = r'[A-Z2-7]{52}'
# server.log on Android (and wherever a launcher sends its log). The address itself is never logged: log bundles get
# shared, and it is the player's own setting.
log = logging.getLogger('data')


class DataServerError(ValueError):
    """A problem told in this module's own words: safe to log and show once quiet() has replaced the address. Any
    other error's text (a file path, a network message) is not, so logs give only its kind (engine/logtext.py)."""


class DownloadError(DataServerError):
    """The data server could not be reached, lacks a file, or sent one that fails its check."""


class Stopped(DownloadError):
    """The caller asked the download to stop."""


class AccessFailed(DownloadError, *((data_access.AccessError,) if data_access is not None else ())):
    """Signing in failed, or the data server refused even a renewed token: not that it lacks a file. Stops a whole
    download (every other file would fail the same way) and is shown as an access problem, never as a missing file."""


class _Forbidden(Exception):
    """(access mode) The data server answered 403: the token is refused, not the file missing."""


def base_address(text):
    """The base address of a data server ('' for none). Accepts 'host', 'https://host/' or 'https://host/folder/',
    and the by-md5 address testers used before (…/blobs/by-md5). -> 'https://host/' or 'https://host/folder/'."""
    value = (text or '').strip()
    if not value:
        return ''
    if '://' not in value:
        value = 'https://' + value
    try:
        parts = urlsplit(value)
        host, port = parts.hostname, parts.port
    except ValueError:
        raise DataServerError('That is not a web address.') from None
    if parts.scheme.lower() not in ('http', 'https') or not host:
        raise DataServerError('That is not a web address (http:// or https://).')
    if parts.username or parts.password or parts.query or parts.fragment:
        raise DataServerError('Enter the data server address alone, without a user name, ? or #.')
    path = parts.path.rstrip('/')
    if re.search(r'bcdn_token|(?:^|/)(?:token|expires|token_path)=', path, re.IGNORECASE):
        # A signed address from an access server: a password for a while, never kept or passed on.
        raise DataServerError('That address carries an access token. Save the access server and key instead.')
    if path.lower().endswith('/' + BY_MD5):
        path = path[:-len(BY_MD5) - 1]
    netloc = host.lower() + (f':{port}' if port else '')
    if ':' in host:
        netloc = f'[{host.lower()}]' + (f':{port}' if port else '')
    address = f'{parts.scheme.lower()}://{netloc}{path}/'
    if files.refused(address):
        raise DataServerError('Reawakened does not download from that address.')
    return address


def _signed(url, limit, into=None, stop=None):
    return _get(url, limit, signed=True, into=into, stop=stop)


_signed.streams = True


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None                 # a signed address is never followed elsewhere


class Streamed:
    """What a download streamed into a file (`into`) instead of returning: its size and MD5."""

    def __init__(self, size, md5):
        self.size, self.md5 = size, md5

    def __len__(self):
        return self.size


def _read(answer, limit, url, into=None, stop=None):
    """The body (at most limit + 1 bytes, so the caller can tell a larger one), or with `into` a Streamed after writing
    it there CHUNK by CHUNK: a big file is never held in memory. stop (an Event) is checked at each chunk."""
    if into is None:
        return answer.read(limit + 1)
    digest, got = hashlib.md5(), 0
    with open(into, 'wb') as out:
        while got <= limit:
            if stop is not None and stop.is_set():
                raise Stopped('Stopped.')
            chunk = answer.read(min(CHUNK, limit + 1 - got))
            if not chunk:
                break
            got += len(chunk)
            if got > limit:
                break
            digest.update(chunk)
            out.write(chunk)
    return Streamed(got, digest.hexdigest())


def _get(url, limit, timeout=60, signed=False, into=None, stop=None):
    """The body of a 200 answer of at most `limit` bytes; None when the server has no such file (403 or 404).
    Raises DownloadError when the server can't be reached or the answer is cut short or too large.
    signed (an address from the access server): a 403 raises _Forbidden, redirects are refused, and the host must be
    a public address. into (a file): the body is streamed there and a Streamed is returned (_read)."""
    if signed:
        if into is None:
            return _signed_get(url, limit, timeout)
        return _signed_get(url, limit, timeout, into=into, stop=stop)
    began = time.monotonic()
    try:
        return _plain_get(url, limit, timeout, into, stop)
    except _CertificateRefused as refused:
        # The host that refused: the address's own, or the one a redirect led to.
        if not _windows_root(refused.host, None, refused.port, began):
            raise DownloadError(str(refused)) from None
    try:                                    # Windows has fetched the root since: once more
        return _plain_get(url, limit, timeout, into, stop)
    except _CertificateRefused as refused:
        raise DownloadError(str(refused)) from None


class _CertificateRefused(Exception):
    """_plain_get: a server's certificate could not be verified. Its text is the DownloadError's; host and port are
    the server that refused."""

    def __init__(self, text, host, port):
        super().__init__(text)
        self.host, self.port = host, port


class _Followed(urllib.request.HTTPRedirectHandler):
    """Follows redirects as urllib does, noting where each leads: a certificate refused after one belongs to that
    server, not the address typed."""

    def __init__(self, seen):
        self._seen = seen

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self._seen.append(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(request, timeout, seen):
    return urllib.request.build_opener(_Followed(seen)).open(request, timeout=timeout)


def _plain_get(url, limit, timeout, into, stop):
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    seen = [url]
    try:
        with _open(request, timeout, seen) as answer:
            length = answer.headers.get('Content-Length')
            if length is not None and (not length.isdigit() or int(length) > limit):
                raise DownloadError(f'{url}: larger than expected.')
            if answer.status != 200:
                return None
            data = _read(answer, limit, url, into, stop)
    except DataServerError:
        raise                                                          # our own words (Stopped, too large)
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 404, 410):
            return None
        raise DownloadError(f'{url}: the server answered HTTP {exc.code}.') from None
    except (urllib.error.URLError, OSError, http.client.HTTPException, ValueError) as exc:
        if _certificate_refused(exc):
            last = urlsplit(seen[-1])
            raise _CertificateRefused(f'{url}: {error_kind(exc)}', last.hostname, last.port or 443) from None
        raise DownloadError(f'{url}: {error_kind(exc)}') from None     # never the error's own text (engine/logtext.py)
    if len(data) > limit:
        raise DownloadError(f'{url}: larger than expected.')
    if length is not None and len(data) != int(length):
        raise DownloadError(f'{url}: the download was cut short.')
    return data


_get.streams = True         # takes into= and stop= (DataServer.fetch); a get swapped in for tests may not


_PUBLIC = {}        # host -> (its checked addresses, until time.monotonic())
_VERIFIED = []      # the verified TLS context, made when first needed


def _verified():
    """The verified TLS context (certificate and host name checked), made when first needed and again after Windows
    has fetched a root (engine/winroots.py): a context only has the roots that were in the store when it was made."""
    made = winroots.generation() if winroots is not None else 0
    kept = _VERIFIED[0] if _VERIFIED else None
    if kept is None or kept[1] != made:
        kept = (ssl.create_default_context(), made)
        _VERIFIED[:] = [kept]
    return kept[0]


def _windows_root(host, address=None, port=443, since=None):
    """A certificate for host could not be verified on a connection begun at `since`: on Windows, have Windows fetch
    its root (engine/winroots.py: one repair per host, which every worker that failed meanwhile waits for).
    -> True when the caller should connect again."""
    return winroots is not None and winroots.repair(host, address, port, since)


def _certificate_refused(error):
    """Whether a download error is a certificate that could not be verified (also inside urllib's URLError)."""
    return isinstance(error, ssl.SSLCertVerificationError) \
        or isinstance(getattr(error, 'reason', None), ssl.SSLCertVerificationError)


def _public_addresses(host):
    """host's addresses, each checked to be public; AccessFailed unless all are (a signed address must never reach
    this PC or a LAN device, whatever the access server or a DNS change says). The connection is then made to one of
    these very addresses, so a name that answers differently a moment later can't slip past the check."""
    kept = _PUBLIC.get(host)
    if kept and kept[1] > time.monotonic():
        return kept[0]
    try:
        found = list(dict.fromkeys(info[4][0] for info in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)))
    except OSError:
        raise DownloadError('The data server\'s name could not be looked up.') from None
    if not found or not all(data_access.public(address) for address in found):
        raise AccessFailed('The data server\'s name leads to an address that is not on the internet: not used.')
    _PUBLIC[host] = (found, time.monotonic() + 60)
    return found


class _PinnedHTTPS(http.client.HTTPSConnection):
    """HTTPS to one checked address; the certificate and SNI are still the host name's."""

    def __init__(self, host, address, port, timeout):
        super().__init__(host, port, timeout=timeout, context=_verified())
        self._address = address

    def connect(self):
        raw = socket.create_connection((self._address, self.port), self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise


def _signed_get(url, limit, timeout=60, into=None, stop=None):
    """_get for a signed address: verified TLS to a checked public address, no redirect followed, and a 403 raises
    _Forbidden (the token was refused) instead of meaning "no such file"."""
    parts = urlsplit(url)
    host, port = parts.hostname, parts.port or 443
    path = (parts.path or '/') + (f'?{parts.query}' if parts.query else '')
    problem = None
    addresses = list(_public_addresses(host)[:2])
    while addresses:
        address = addresses.pop(0)
        began = time.monotonic()
        connection = _PinnedHTTPS(host, address, port, timeout)
        answered = False
        try:
            connection.request('GET', path, headers={'User-Agent': USER_AGENT, 'Host': parts.netloc})
            response = connection.getresponse()
            answered = True
            status, length = response.status, response.getheader('Content-Length')
            data = b''
            if status == 200 and not (length is not None and (not length.isdigit() or int(length) > limit)):
                data = _read(response, limit, url, into, stop)
        except DataServerError:
            raise                                                      # Stopped
        except (OSError, http.client.HTTPException, ValueError) as exc:
            problem = exc
            if not answered:
                if _certificate_refused(exc) and _windows_root(host, address, port, began):
                    addresses.insert(0, address)    # Windows has fetched the root since: this address once more
                                                    # (began later next time, so a second refusal stands)
                continue                    # not reached: the next address
            raise DownloadError(f'{url}: {error_kind(exc)}') from None
        finally:
            connection.close()
        if status == 403:
            raise _Forbidden()
        if 300 <= status < 400:
            raise DownloadError(f'{url}: the data server sent a redirect, which is not followed.')
        if status in (404, 410):
            return None
        if status != 200:
            raise DownloadError(f'{url}: the server answered HTTP {status}.')
        if (length is not None and (not length.isdigit() or int(length) > limit)) or len(data) > limit:
            raise DownloadError(f'{url}: larger than expected.')
        if length is not None and len(data) != int(length):
            raise DownloadError(f'{url}: the download was cut short.')
        return data
    raise DownloadError(f'{url}: {error_kind(problem)}' if problem else f'{url}: no address to connect to.')


def _write(target, data):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(f'{target.name}.{os.getpid()}.{threading.get_ident()}.part')
    part.write_bytes(data)
    os.replace(part, target)


class WriteGate:
    """Files a download's workers keep, only while the download is still running: close() (when it returns, even
    early after an access failure, without waiting for requests still on the network) waits for the writes already
    under way, which are local and short, and refuses any later one, so no old worker writes after it has returned."""

    def __init__(self):
        self._idle = threading.Condition(threading.Lock())
        self._open, self._writing = True, 0

    def begin(self):
        """-> True if a write may start (end() it after); False once closed."""
        with self._idle:
            if not self._open:
                return False
            self._writing += 1
            return True

    def end(self):
        with self._idle:
            self._writing -= 1
            self._idle.notify_all()

    def close(self):
        with self._idle:
            self._open = False
            while self._writing:
                self._idle.wait()


def keep_in_store(root=None):
    """A `keep` for fetch_blobs: files land in the shared store, gameassets/blobs/by-md5/<md5[:2]>/<md5>."""
    def keep(md5, data):
        _write(files.store_path(md5, root=str(root) if root is not None else None), data)
    return keep


class DataServer:
    """One data server. `get(url, limit)` can be swapped (the Android app reaches hosts its own way).

    With access (engine/data_access.py Access) instead of an address: the address is the region's signed base, asked
    of access for each file (it is renewed in the background); self.address is that base without its token, for
    resume records only. A 403 renews the token (data_access.Access.refused(): once for all the requests refused
    together) and asks again; a 403 for the renewed token too pauses signed downloads and raises AccessFailed. stop (an
    Event) ends a wait for sign-in."""

    def __init__(self, address=None, get=None, access=None, region='gl', stop=None):
        self._access, self._region, self._stop = access, region, stop
        if access is not None:
            self.address = data_access.plain(self._signed()[0])
            self._get = get or _signed
        else:
            self.address = base_address(address)
            if not self.address:
                raise DataServerError('Enter the data server address first.')
            self._get = get or _get
        self._manifest = None

    def _signed(self, wait=60.0):
        try:
            return self._access.ticket(self._region, wait, self._stop)
        except data_access.Stopped:
            raise Stopped('Stopped.') from None
        except data_access.AccessError as error:
            raise AccessFailed(str(error)) from None

    def quiet(self, text):
        """text with this server's address (and any key, token or signed address) replaced, for the log."""
        text = str(text).replace(self.address, '<data server>/')
        return data_access.scrub(text) if data_access is not None else text

    def said(self, error):
        """What the log may say about an error: our own words (DataServerError, address replaced), otherwise only the
        error's kind and number. A local file error's text holds a path, which can hold the player's user name."""
        return self.quiet(error) if isinstance(error, DataServerError) else error_kind(error)

    def url(self, path):
        return self.address + path

    def fetch(self, path, limit, into=None, stop=None):
        """The file at `path` under the base address, or None when the server lacks it. With `into` (a file) it is
        streamed there instead and a Streamed (size, MD5) is returned; stop (an Event) ends that early."""
        if self._access is None:
            return self._call(self.url(path), limit, into, stop)
        base, serial = self._signed()
        for attempt in (1, 2, 3):
            try:
                return self._call(base + path, limit, into, stop)
            except _Forbidden:
                if attempt == 3:                      # no try left to use another renewal
                    raise AccessFailed('The data server kept refusing the access token (download access '
                                       'refused).') from None
                try:                                  # one renewal shared with requests refused meanwhile, or a pause
                    base, serial = self._access.refused(self._region, base, serial, 60.0, self._stop)
                except data_access.Stopped:
                    raise Stopped('Stopped.') from None
                except (data_access.AccessError, KeyError) as error:
                    raise AccessFailed(str(error) if isinstance(error, data_access.AccessError)
                                       else 'The access server no longer serves this edition.') from None
            except DownloadError as error:
                if isinstance(error, (AccessFailed, Stopped)):
                    raise
                raise DownloadError(self.quiet(error).replace(base, '<data server>/')) from None

    def _call(self, url, limit, into, stop):
        if into is None:
            return self._get(url, limit)
        if getattr(self._get, 'streams', False):
            return self._get(url, limit, into=into, stop=stop)
        data = self._get(url, limit)            # a get without streaming (tests): written out the same way
        if data is None:
            return None
        Path(into).write_bytes(data)
        return Streamed(len(data), hashlib.md5(data).hexdigest())

    def need(self, path, limit):
        data = self.fetch(path, limit)
        if data is None:
            raise DownloadError(f'The data server has no {path}.')
        return data

    # ---- ecr-cdn.json and the region ------------------------------------------------------------------------------

    def manifest(self):
        """{'format', 'region': 'gl' or 'jp', 'fileindex': {platform: n}} from the server's ecr-cdn.json."""
        if self._manifest is None:
            raw = self.fetch(MANIFEST, MAX_SMALL)
            if raw is None:
                raise DownloadError(f'No {MANIFEST} at {self.address}: is this a Reawakened data server?')
            try:
                parsed = json.loads(raw.decode('utf-8-sig'))
            except (UnicodeError, ValueError):
                raise DownloadError(f'{MANIFEST} on the data server is not valid JSON.') from None
            if not isinstance(parsed, dict):
                raise DownloadError(f'{MANIFEST} on the data server is not a JSON object.')
            version = parsed.get('format', FORMAT)
            if type(version) is not int or version < 1:
                raise DownloadError(f'{MANIFEST} has an invalid "format".')
            if version > FORMAT:
                raise DownloadError('This data server needs a newer Reawakened.')
            region = REGIONS.get(str(parsed.get('region', '')).strip().lower())
            if region is None:
                raise DownloadError(f'{MANIFEST} must name its "region": "global" or "jp".')
            index = parsed.get('fileindex', {})
            if not isinstance(index, dict):
                raise DownloadError(f'{MANIFEST} has an invalid "fileindex".')
            numbers = {}
            for platform, number in index.items():
                if platform in PLATFORMS:
                    if isinstance(number, str) and number.isdecimal():
                        number = int(number)
                    if type(number) is not int or number < 1:
                        raise DownloadError(f'{MANIFEST} has an invalid fileindex number for {platform}.')
                    numbers[platform] = number
            self._manifest = {'format': version, 'region': region, 'fileindex': numbers}
            log.info('DATA     %s: format %d, region %s, asset lists %s', MANIFEST, version, region,
                     ', '.join(f'{p} {n}' for p, n in sorted(numbers.items())) or 'none')
        return self._manifest

    def _reference(self, path, pattern):
        raw = self.need(path, 1024)
        try:
            reference = raw.decode('utf-8-sig').strip()
        except UnicodeError:
            reference = ''
        if not re.fullmatch(pattern, reference):
            raise DownloadError(f'{path} on the data server is not a catalog reference.')
        return reference

    def region(self):
        """'gl' or 'jp': ecr-cdn.json's region, checked against the language of the server's LocalizeText."""
        region = self.manifest()['region']
        reference = self._reference('language/language-path.txt', rf'/language_catalogs/(en|ja)/{HASH}\.json')
        if reference.split('/')[2] != LANGUAGES[region]:
            log.info('DATA     region mismatch: %s names %s, LocalizeText is %s', MANIFEST, region, reference)
            raise DownloadError(f'{MANIFEST} says {"Japan" if region == "jp" else "global"}, but the data server '
                                'holds the other region\'s LocalizeText.')
        return region

    # ---- MasterData and LocalizeText ------------------------------------------------------------------------------

    def client_data(self, root, progress=None, stop=None, workers=8):
        """Download the server's MasterData and LocalizeText into root/gameassets, the way the zip import installs
        them. Files already installed or already downloaded that pass their check are reused. Raises DownloadError
        (nothing installed; what was fetched is kept for the next try). -> client_ingest's result plus 'region',
        'downloaded' and 'reused'."""
        report = progress or (lambda _: None)
        root = Path(root).absolute()
        started = time.time()
        region = self.region()
        language = LANGUAGES[region]
        master_ref = self._reference('masterdata/catalog-path.txt', rf'/catalogs/{HASH}\.json')
        language_ref = self._reference('language/language-path.txt', rf'/language_catalogs/{language}/{HASH}\.json')
        parts = []
        for kind, folder, name, reference in (('master', 'masterdata/stock', 'catalog', master_ref),
                                              ('language', 'language/stock', 'language_catalog', language_ref)):
            raw = self.need(f'{folder}/{name}.enc', client_ingest.MAX_CATALOG_BYTES)
            try:
                parsed, _ = client_ingest._catalog(raw, kind, reference, language)
            except client_ingest._ERRORS as exc:
                raise DownloadError(f'The data server\'s {folder}/{name}.enc fails its check: {exc}') from None
            parts.append((kind, folder, name, reference, raw, parsed))

        log.info('DATA     game data: MasterData %s, LocalizeText %s', master_ref, language_ref)
        assets = root / 'gameassets'
        work = assets / WORK
        source = json.dumps({'address': self.address, 'master': master_ref, 'language': language_ref})
        if (work / 'source.json').is_file() and (work / 'source.json').read_text(encoding='utf-8') != source:
            log.info('DATA     earlier partial download was for other catalogs: starting again')
            shutil.rmtree(work)                               # gathered for other catalogs: start again
        work.mkdir(parents=True, exist_ok=True)
        (work / 'source.json').write_text(source, encoding='utf-8')
        jobs = []
        for kind, folder, name, reference, raw, parsed in parts:
            _write(work / folder / f'{name}.enc', raw)
            (work / folder / f'{name}.json').write_text(json.dumps(parsed, indent=2) + '\n', encoding='utf-8')
            pointer = 'masterdata/catalog-path.txt' if kind == 'master' else 'language/language-path.txt'
            (work / pointer).write_text(reference + '\n', encoding='utf-8')
            files_folder = 'masterdata/stock/tables' if kind == 'master' else 'language/stock/language'
            for entry in parsed['tables' if kind == 'master' else 'files']:
                jobs.append((kind, f'{files_folder}/{entry["table" if kind == "master" else "name"]}.enc', entry))

        def good(path, entry, kind):
            try:
                if path.is_file() and path.stat().st_size == entry['size']:
                    client_ingest._verify(path.read_bytes(), entry, kind)
                    return True
            except client_ingest._ERRORS:
                pass
            return False

        halt = stop or threading.Event()
        writes = WriteGate()           # into the work folder only while this call runs (a next one reuses it)

        def keep(target, data):
            if halt.is_set() or not writes.begin():
                raise Stopped('Stopped.')
            try:
                _write(target, data)
            finally:
                writes.end()

        def one(job):
            kind, relative, entry = job
            if halt.is_set():
                raise Stopped('Stopped.')
            target = work / relative
            if good(target, entry, kind):
                return 'reused'
            installed = assets / relative
            if good(installed, entry, kind):
                keep(target, installed.read_bytes())
                return 'reused'
            data = self.need(relative, entry['size'])
            try:
                client_ingest._verify(data, entry, kind)
            except client_ingest._ERRORS as exc:
                raise DownloadError(f'{relative} from the data server fails its check: {exc}') from None
            keep(target, data)
            return 'downloaded'

        counts = {'reused': 0, 'downloaded': 0}
        errors = []
        access_error = None
        total_bytes = sum(entry['size'] for _, _, entry in jobs)
        log.info('DATA     %d files, %.1f MB to check or fetch', len(jobs), total_bytes / 1024 ** 2)
        size = 0
        pool = ThreadPoolExecutor(max_workers=workers)
        try:
            futures = {pool.submit(one, job): job for job in jobs}
            for done, future in enumerate(as_completed(futures), 1):
                try:
                    counts[future.result()] += 1
                    size += futures[future][2]['size']
                except Stopped:
                    pass
                except AccessFailed as exc:
                    if access_error is None:
                        access_error = exc
                        log.info('DATA     access problem: %s', self.said(exc))
                    halt.set()                        # every other file would fail the same way
                    break                             # ...so don't wait for the ones still running
                except (DownloadError, OSError) as exc:
                    errors.append(exc)
                    if len(errors) <= 5:
                        log.info('DATA     failed: %s', self.said(exc))
                    if len(errors) >= GIVE_UP and not halt.is_set():
                        log.info('DATA     %d failures: giving up on the rest', len(errors))
                        halt.set()                    # the server is gone or broken: don't ask for the rest
                report({'phase': 'downloading', 'label': 'Game data from the data server', 'done': done,
                        'total': len(jobs), 'bytes': size, 'total_bytes': total_bytes, 'failed': len(errors)})
        finally:
            # After an access failure the requests still running are left to end on their own (their files land in
            # the work folder, kept for the next try); otherwise every file is waited for as before.
            pool.shutdown(wait=access_error is None, cancel_futures=access_error is not None)
            writes.close()
        if access_error is not None:
            raise AccessFailed(self.quiet(access_error))
        gathered = counts['downloaded'] + counts['reused']
        log.info('DATA     %d downloaded, %d reused, %d failed, %d not reached, %d s', counts['downloaded'],
                 counts['reused'], len(errors), len(jobs) - gathered - len(errors), round(time.time() - started))
        if not errors and gathered < len(jobs):
            raise Stopped(f'Stopped: {gathered} of {len(jobs)} files gathered. Download again to continue.')
        if errors:
            raise DownloadError(f'{len(errors)} game data file(s) could not be downloaded; nothing was replaced. '
                                f'Download again to retry them. First problem: {self.said(errors[0])}')

        def go_on():
            if halt.is_set():
                raise Stopped('Stopped: the files are here, and not installed. Download again to install them.')

        def installing(update):
            if update.get('phase') == 'waiting':
                go_on()
            report(update)
        try:
            result = client_ingest.install_folder(root, work, language, installing, 'Data server', go_on)
        except Exception as exc:
            log.info('DATA     install failed, previous game data kept: %s', self.said(exc))
            raise
        shutil.rmtree(work, ignore_errors=True)
        log.info('DATA     installed %d tables and %d %s text files', result['tables'], result['language_files'],
                 language)
        return {**result, 'region': region, **counts}

    # ---- asset lists (fileindex) ----------------------------------------------------------------------------------

    def fileindex(self, root, platform):
        """Download the server's asset list for `platform` (android, ios or steam) into
        root/gameassets/fileindex/<platform>/<n>/catalog.pb. -> catalogs.ingest's result."""
        if platform not in PLATFORMS:
            raise DataServerError('Select android, ios or steam.')
        number = self.manifest()['fileindex'].get(platform)
        if number is None:
            raise DownloadError(f'The data server has no {platform} asset list ({MANIFEST} names none).')
        raw = self.need(f'fileindex/{platform}/{number}/catalog.pb', MAX_INDEX)
        try:
            revision = catalogs.inspect_catalog(raw)[0]
        except catalogs.UNREADABLE:
            raise DownloadError(f'The data server\'s {platform} asset list is not a complete asset list.') from None
        if revision != number:
            raise DownloadError(f'The data server\'s {platform} asset list is revision {revision}, '
                                f'but {MANIFEST} says {number}.')
        folder = Path(root) / 'gameassets' / 'fileindex'
        folder.mkdir(parents=True, exist_ok=True)
        part = folder / f'.{platform}-{number}.{os.getpid()}.download'
        try:
            part.write_bytes(raw)
            try:
                result = catalogs.ingest(platform, part, root=Path(root), skip_unchanged=True, trusted=True)
            except catalogs.ListRefused as error:
                raise DownloadError(f"The data server's asset list was not installed: {error}.") from error
            log.info('DATA     %s asset list %s: %s', platform, number,
                     'already installed' if result.get('unchanged') else f"installed, {result.get('objects')} files")
            return result
        finally:
            part.unlink(missing_ok=True)

    # ---- asset files by MD5 ---------------------------------------------------------------------------------------

    def blob(self, md5, size=None):
        """An asset file's bytes by its MD5, checked; None when the server lacks it or sends another file."""
        md5 = str(md5).lower()
        if not re.fullmatch(r'[0-9a-f]{32}', md5):
            raise DataServerError('Invalid MD5.')
        data = self.fetch(f'{BY_MD5}/{md5[:2]}/{md5}', size if size is not None else MAX_BLOB)
        if data is None or (size is not None and len(data) != size) or hashlib.md5(data).hexdigest() != md5:
            return None
        return data

    def fetch_blobs(self, entries, keep, workers=8, progress=None, stop=None):
        """Download `entries` [(object, md5, size)] by MD5 and hand each checked file to keep(md5, data).
        -> (done, failed, bytes). Stops early after GIVE_UP connection failures in a row (the server is gone).
        Calls progress({'done', 'failed', 'total', 'bytes', 'secs'}) as files land."""
        todo = list({entry[1].lower(): entry for entry in entries}.values())
        state = {'fails': 0}
        lock = threading.Lock()
        halt = stop or threading.Event()
        writes = WriteGate()

        def one(entry):
            _, md5, size = entry
            if halt.is_set():
                return None
            try:
                data = self.blob(md5, size)
            except AccessFailed as error:
                with lock:
                    if 'access' not in state:
                        state['access'] = error
                        log.info('DATA     access problem: %s', self.said(error))
                halt.set()                            # every other file would fail the same way
                return None
            except Stopped:
                return None
            except DownloadError:
                with lock:
                    state['fails'] += 1
                    if state['fails'] >= GIVE_UP and not halt.is_set():
                        log.info('DATA     %d connection failures in a row: stopping the asset download', GIVE_UP)
                        halt.set()
                return None
            with lock:
                state['fails'] = 0
                if data is None:
                    state['missing'] = state.get('missing', 0) + 1
                    if state['missing'] <= 5:
                        log.info('DATA     asset %s (%s) is not on the server or fails its MD5 check',
                                 self.quiet(entry[0]), md5)
            if data is None:
                return None
            if halt.is_set() or not writes.begin():
                return None                           # stopped or ended meanwhile: never kept after it returns
            try:
                keep(md5.lower(), data)
            except OSError as error:
                if error.errno in DISK_FULL:          # every other file would fail the same way: stop asking
                    with lock:
                        state.setdefault('full', error)
                    halt.set()
                raise
            finally:
                writes.end()
            return size

        done = failed = got = 0
        start = time.time()
        pool = ThreadPoolExecutor(max_workers=workers)
        try:
            for future in as_completed([pool.submit(one, entry) for entry in todo]):
                try:
                    size = future.result()
                except OSError:
                    size = None
                if size is None:
                    failed += 1
                else:
                    done, got = done + 1, got + size
                if progress:
                    progress({'done': done, 'failed': failed, 'total': len(todo), 'bytes': got,
                              'secs': round(time.time() - start)})
                if 'access' in state or 'full' in state:
                    break                     # the requests still running are not waited for
        finally:
            ended = 'access' in state or 'full' in state
            pool.shutdown(wait=not ended, cancel_futures=ended)
            writes.close()
        log.info('DATA     asset files: %d downloaded (%.1f MB), %d failed or not on the server, %d s', done,
                 got / 1024 ** 2, failed, round(time.time() - start))
        if 'access' in state:
            raise AccessFailed(f"{self.quiet(state['access'])} {done} files were downloaded before it; download again "
                               'to continue.')
        if 'full' in state:
            raise DownloadError(f'The disk is full: stopped after {done} files ({got / 1024 ** 3:.2f} GB), which are '
                                'kept. Free some space, then download again to continue.')
        return done, failed, got


    # ---- restored files (engine/restored.py) ----------------------------------------------------------------------

    def restored_list(self):
        """[{'name', 'md5', 'size'}] from the server's restored.json. DownloadError when it has none or it is invalid."""
        raw = self.fetch(RESTORED_LIST, MAX_RESTORED_LIST)
        if raw is None:
            raise DownloadError(f'The data server has no restored files ({RESTORED_LIST}).')
        try:
            parsed = json.loads(raw.decode('utf-8-sig'))
        except (UnicodeError, ValueError):
            raise DownloadError(f'{RESTORED_LIST} on the data server is not valid JSON.') from None
        if not isinstance(parsed, dict) or not isinstance(parsed.get('files'), list):
            raise DownloadError(f'{RESTORED_LIST} on the data server has no "files" list.')
        version = parsed.get('format', RESTORED_FORMAT)
        if type(version) is not int or version < 1:
            raise DownloadError(f'{RESTORED_LIST} has an invalid "format".')
        if version > RESTORED_FORMAT:
            raise DownloadError('This data server\'s restored files need a newer Reawakened.')
        if len(parsed['files']) > MAX_RESTORED_FILES:
            raise DownloadError(f'{RESTORED_LIST} lists too many files.')
        out, seen, sizes = [], set(), {}
        for item in parsed['files']:
            name = item.get('name') if isinstance(item, dict) else None
            md5 = str(item.get('md5', '')).lower() if isinstance(item, dict) else ''
            size = item.get('size') if isinstance(item, dict) else None
            if not restored_name(name) or not re.fullmatch(r'[0-9a-f]{32}', md5) or type(size) is not int \
                    or not 0 < size <= MAX_BLOB:
                raise DownloadError(f'{RESTORED_LIST} has an invalid entry: {str(name)[:120]!r}.')
            if name.lower() in seen:
                raise DownloadError(f'{RESTORED_LIST} lists {name!r} twice.')
            if sizes.setdefault(md5, size) != size:
                raise DownloadError(f'{RESTORED_LIST} gives one file ({md5}) two sizes.')
            seen.add(name.lower())
            out.append({'name': name, 'md5': md5, 'size': size})
        return out

    def restored(self, root, platforms, progress=None, stop=None, workers=RESTORED_WORKERS):
        """Download the restored files the data server lists into root/gameassets/restored: the shared ones and those
        in the folders of `platforms` (steam, android, ios). The server picks them up at its next start.

        One way, and the server's copy wins: a listed file that is missing, or whose MD5 differs, is downloaded and put
        in place of what is there. Nothing else in the folder is touched, and nothing is ever deleted. Files stream
        into a staging folder inside gameassets/restored (the same drive, even when the folder was moved elsewhere),
        are checked by MD5 and size, and go in with one rename, so a crash or a Stop leaves the old file or the new,
        never half of one. A link or junction on the way to a file is never followed. One run at a time per install
        (_RunLock).
        -> {'listed', 'present', 'downloaded', 'replaced', 'failed', 'bytes'}. Raises AccessFailed, or Stopped after
        what finished is kept."""
        report = progress or (lambda _: None)
        root = Path(root).absolute()
        wanted = set(platforms)
        _check_stop(stop)
        listed = [item for item in self.restored_list() if restored_platform(item['name']) in (None, *wanted)]
        with _RunLock(root.joinpath(*RESTORED_LOCK)):
            return self._restored(root, listed, wanted, report, stop, workers)

    def _restored(self, root, listed, wanted, report, stop, workers):
        base = root.joinpath(*RESTORED)
        staging = base / STAGING
        if _linked(staging):
            raise DownloadError(f'{STAGING} in the restored files folder is a link; nothing was changed. Delete it '
                                'and download again.')
        staging.mkdir(parents=True, exist_ok=True)
        if _linked(staging):                                           # made one meanwhile
            raise DownloadError(f'{STAGING} in the restored files folder is a link; nothing was changed.')
        for part in staging.glob('part-*'):
            part.unlink(missing_ok=True)                               # a cut-off download's
        counts = dict.fromkeys(('present', 'downloaded', 'replaced', 'failed', 'bytes'), 0)
        todo = []
        for item in listed:
            target = _target(base, item['name'])
            if target is None:
                counts['failed'] += 1
                log.info('DATA     restored file %s: a folder on its way is a link; not touched', item['md5'])
            elif _md5_of(target) == item['md5']:
                counts['present'] += 1
            else:
                todo.append(item)
        log.info('DATA     restored files: %d listed for %s, %d already here, %d to download', len(listed),
                 ', '.join(sorted(wanted)) or 'no platform', counts['present'], len(todo))
        if todo:
            self._restored_fetch(base, todo, counts, report, stop, workers)
        try:
            staging.rmdir()                                            # only when empty
        except OSError:
            pass
        _check_stop(stop, f"Stopped: {counts['downloaded'] + counts['replaced']} of {len(todo)} restored files "
                          'downloaded. Download them again to continue.')
        log.info('DATA     restored files: %d downloaded, %d replaced other copies, %d failed or not on the server',
                 counts['downloaded'], counts['replaced'], counts['failed'])
        return {'listed': len(listed), **counts}

    def _restored_fetch(self, base, todo, counts, report, stop, workers):
        """Stream each file of `todo` into the staging folder, check it, and swap it in (install below)."""
        groups = {}
        for item in todo:
            groups.setdefault(item['md5'], []).append(item)            # one download for names sharing a file
        total_bytes = sum(item['size'] for item in todo)
        work = base / STAGING
        lock = threading.Lock()
        halt = _Halt(stop)              # also set here after GIVE_UP failures: that is not the player's Stop
        state = {'fails': 0, 'done': 0, 'bytes': 0, 'missing': 0, 'ok': 0}

        def install(item, part):
            """Put part in place of item's file with one rename. -> 'downloaded', 'replaced' or 'failed'."""
            target = _target(base, item['name'])
            if target is None:
                return 'failed'
            target.parent.mkdir(parents=True, exist_ok=True)
            if _target(base, item['name']) is None:                    # made a link meanwhile
                return 'failed'
            there = os.path.lexists(target)
            try:
                os.replace(part, target)
            except OSError as error:                                   # open elsewhere, or a folder of that name
                log.info('DATA     restored file %s could not go in (%s)%s', item['md5'], type(error).__name__,
                         ': another program may have it open; close it and download again'
                         if isinstance(error, PermissionError) else '')
                return 'failed'
            return 'replaced' if there else 'downloaded'

        def one(md5, items):
            size = items[0]['size']
            if halt.is_set():
                return
            part = work / f'part-{md5}-{os.getpid()}-{threading.get_ident()}'
            try:
                for attempt in range(1, RESTORED_TRIES + 1):           # a big movie can drop mid-transfer
                    try:
                        got = self.fetch(f'{BY_MD5}/{md5[:2]}/{md5}', size, into=part, stop=halt)
                        break
                    except AccessFailed as error:
                        with lock:
                            state.setdefault('access', error)
                        halt.set()                                     # every other file would fail the same way
                        return
                    except Stopped:
                        return
                    except DownloadError as error:
                        if attempt < RESTORED_TRIES and not halt.is_set():
                            log.info('DATA     restored file %s: %s; trying again', md5, self.quiet(error).rstrip('.'))
                            if (stop if stop is not None else threading.Event()).wait(RESTORED_RETRY_WAIT * attempt):
                                return                                 # the player's Stop
                            continue
                        with lock:
                            state['fails'] += 1
                            log.info('DATA     restored file %s could not be downloaded: %s', md5,
                                     self.quiet(error).rstrip('.'))
                            if state['fails'] >= GIVE_UP and not halt.is_set():
                                log.info('DATA     %d connection failures in a row: stopping the download', GIVE_UP)
                                halt.set()
                        return
                with lock:
                    state['fails'] = 0
                if got is None or got.size != size or got.md5 != md5:
                    with lock:
                        state['missing'] += 1
                        if state['missing'] <= 5:                      # by MD5 only: a listed name is the server's text
                            log.info('DATA     restored file %s is not on the server or fails its MD5 check', md5)
                    return
                for number, item in enumerate(items):
                    if halt.is_set():
                        return
                    source = part
                    if number < len(items) - 1:                        # another name for the same file: a copy
                        source = part.with_name(part.name + f'.{number}')
                        shutil.copyfile(part, source)
                    outcome = install(item, source)
                    with lock:
                        if outcome != 'failed':
                            counts[outcome] += 1
                            counts['bytes'] += size
                            state['ok'] += 1
                    if source != part:
                        source.unlink(missing_ok=True)
            finally:
                part.unlink(missing_ok=True)
                with lock:
                    state['done'] += len(items)
                    state['bytes'] += size * len(items)
                    report({'phase': 'downloading', 'label': 'Restored files from the data server',
                            'done': state['done'], 'total': len(todo), 'bytes': state['bytes'],
                            'total_bytes': total_bytes, 'failed': state['done'] - state['ok']})

        pool = ThreadPoolExecutor(max_workers=max(1, workers))
        try:
            for future in as_completed([pool.submit(one, md5, items) for md5, items in groups.items()]):
                future.result()
                if 'access' in state:
                    break
        finally:
            halt_now = 'access' in state
            pool.shutdown(wait=True, cancel_futures=halt_now or halt.is_set())
            for part in work.glob('part-*'):
                part.unlink(missing_ok=True)
        counts['failed'] += len(todo) - state['ok']
        if 'access' in state:
            raise AccessFailed(f"{self.quiet(state['access'])} {counts['downloaded'] + counts['replaced']} restored "
                               'files were downloaded before it; download again to continue.')


class _Halt:
    """The stop fetch_blobs is given: set by the player's stop Event, or by fetch_blobs itself when it gives up."""

    def __init__(self, stop):
        self._stop, self._own = stop, threading.Event()

    def is_set(self):
        return self._own.is_set() or (self._stop is not None and self._stop.is_set())

    def set(self):
        self._own.set()


_RESERVED = {'CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$', 'CLOCK$',
             *(f'{device}{n}' for device in ('COM', 'LPT') for n in (*'0123456789', '\u00b9', '\u00b2', '\u00b3'))}


def restored_name(name):
    """Whether `name` may be a file in gameassets/restored: a relative path with / between its parts and nothing
    that could leave the folder or mean something else on Windows (reserved device names such as CON or AUX.txt,
    characters Windows refuses, a trailing dot or space it drops, a platform folder in other letter case, and a
    part with ~ and a digit, the shape of a Windows short name such as BATTLE~1.USM, which can be another spelling of
    any file or folder there, the staging folder too)."""
    if not isinstance(name, str) or not 0 < len(name) <= 300 or name != name.strip():
        return False
    if name.startswith('/') or any(c in '\\:*?"<>|' or ord(c) < 32 or ord(c) == 127 for c in name):
        return False
    parts = name.split('/')
    if len(parts) > 1 and parts[0].lower() in PLATFORMS and parts[0] not in PLATFORMS:
        return False
    if parts[0].lower() == STAGING:
        return False                                            # the download's own staging folder
    return all(part not in ('', '.', '..') and not part.endswith(('.', ' ')) and not re.search(r'~[0-9]', part)
               and part.split('.')[0].rstrip(' ').upper() not in _RESERVED for part in parts)


def restored_platform(name):
    """The platform a restored file is for (its first folder: steam, android or ios), or None for every platform."""
    first, slash, _ = name.partition('/')
    return first if slash and first in PLATFORMS else None


def restored_platforms(root):
    """The platforms whose asset lists this install has (the server puts restored files on each of those lists)."""
    folder = Path(root) / 'gameassets' / 'fileindex'
    return [platform for platform in PLATFORMS if any((folder / platform).glob('*/catalog.pb'))]


def _linked(path):
    """Whether path is a symbolic link or a Windows junction (or can't be checked); False when it doesn't exist."""
    try:
        status = os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return stat.S_ISLNK(status.st_mode) or bool(getattr(status, 'st_file_attributes', 0)
                                                & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _target(base, name):
    """base/name, or None when that file or a folder between base and it is a link or junction (it could lead out
    of the folder). base itself may be one: a player can move the whole folder elsewhere."""
    path = Path(base)
    for part in name.split('/'):
        path = path / part
        if _linked(path):
            return None
    return path


_RUNNING = set()                # lock files this process holds (_RunLock)
_RUNNING_LOCK = threading.Lock()
_BUSY = ({errno.EACCES, getattr(errno, 'EDEADLOCK', errno.EDEADLK), errno.EDEADLK} if os.name == 'nt'
         else {errno.EAGAIN, errno.EWOULDBLOCK})     # what a lock held elsewhere gives (flock never says EACCES)


class _RunLock:
    """One Download restored files at a time per install (a launcher's job and the command line alike): an OS lock
    on a file, released when the process ends however it ends, and a lock within this process. Where the drive
    has no file locks (some phone storage), only the lock within this process holds (the Android app runs one)."""

    def __init__(self, path):
        self.path, self.stream, self.locked = Path(path), None, False

    def __enter__(self):
        busy = DownloadError('Another restored files download is running for this install. Wait for it to finish.')
        key = os.path.normcase(str(self.path.absolute()))
        with _RUNNING_LOCK:
            if key in _RUNNING:
                raise busy
            _RUNNING.add(key)
        self.key = key
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.stream = open(self.path, 'a+b')
            try:
                if os.name == 'nt':
                    import msvcrt
                    self.stream.seek(0)
                    msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.locked = True
            except OSError as error:
                if error.errno in _BUSY:
                    raise busy from None
                log.info('DATA     restored files: no file lock on this drive (%s); one download at a time in this '
                         'app only', errno.errorcode.get(error.errno, error.errno))
        except BaseException:
            self._release()
            raise
        return self

    def __exit__(self, *exc):
        self._release()

    def _release(self):
        try:
            if self.locked and os.name == 'nt':
                import msvcrt
                self.stream.seek(0)
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        finally:
            if self.stream is not None:
                self.stream.close()                             # closing releases flock too
            self.stream, self.locked = None, False
            with _RUNNING_LOCK:
                _RUNNING.discard(self.key)


def _check_stop(stop, text='Stopped.'):
    if stop is not None and stop.is_set():
        raise Stopped(text)


def _md5_of(path):
    try:
        digest = hashlib.md5()
        with open(path, 'rb') as stream:
            while chunk := stream.read(1 << 20):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


# ---- the address a PC keeps, and the command line ----------------------------------------------------------------

def saved_address(root):
    """The data server address kept in root/data-server.txt, or ''."""
    try:
        lines = (Path(root) / ADDRESS_FILE).read_text(encoding='utf-8-sig').strip().splitlines()
        return base_address(lines[0]) if lines else ''
    except (OSError, UnicodeError, ValueError):
        return ''


def save_address(root, text):
    """Keep `text` (checked with base_address) in root/data-server.txt; '' removes it. -> the address kept."""
    address = base_address(text)
    target = Path(root) / ADDRESS_FILE
    if address:
        _write(target, (address + '\n').encode('utf-8'))
    else:
        target.unlink(missing_ok=True)
    return address


def _game_cache(game):
    """MD5 names of the files a Steam install keeps under <game>/octo/v1/3001/<n>/<hex>/<md5>."""
    have = set()
    base = Path(game) / 'octo' / 'v1' / '3001'
    for folder in (base.glob('*/*') if base.is_dir() else ()):
        for file in (folder.iterdir() if folder.is_dir() else ()):
            if len(file.name) == 32:
                have.add(file.name.lower())
    return have


def _present(root, catalog, md5, size):
    """In the shared store, or where files were kept before it (blobs/<platform>/<revision>/), with the right size."""
    for path in (Path(files.store_path(md5, root=str(root))),
                 Path(root) / 'gameassets' / 'blobs' / catalog.platform / str(catalog.revision) / md5):
        try:
            if path.stat().st_size == size:
                return True
        except OSError:
            pass
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(prog='remote_data', description='Download asset files or game data (MasterData '
                                     'and LocalizeText) from a Reawakened data server. Stop the server first.')
    parser.add_argument('--address', help=f'the data server\'s base address (default: the one in {ADDRESS_FILE})')
    parser.add_argument('--remember', action='store_true', help=f'keep --address in {ADDRESS_FILE}')
    parser.add_argument('--access', action='store_true', help='use the saved access server and key only (never the '
                        f'address in {ADDRESS_FILE})')
    commands = parser.add_subparsers(dest='command', required=True)
    assets = commands.add_parser('assets', help='the asset list and every asset file this PC lacks')
    assets.add_argument('platform', nargs='?', default='steam', choices=PLATFORMS)
    assets.add_argument('--game', help='Steam FF7EC folder: files its own octo cache has are skipped')
    assets.add_argument('--workers', type=int, default=8)
    commands.add_parser('gamedata', help='MasterData and LocalizeText, in the server\'s region')
    index = commands.add_parser('index', help='the asset lists only (no asset files), into gameassets/fileindex')
    index.add_argument('platforms', nargs='*', metavar='platform',
                       help='steam, android or ios (default: every one the data server has)')
    restored = commands.add_parser('restored', help='the restored files (files the publisher pulled) this install '
                                   'lacks, into gameassets/restored')
    # No choices=: older Pythons refuse an empty list with them. Checked after parsing instead.
    restored.add_argument('platforms', nargs='*', metavar='platform',
                          help='steam, android or ios (default: those whose asset lists are installed)')
    keys = commands.add_parser('access', help=f'save an access server and key (asked for, never an argument) in '
                               f'{data_access.FILE if data_access else "data-access.json"}')
    keys.add_argument('--server', help='the access server\'s address (default: the one saved)')
    keys.add_argument('--region', choices=('gl', 'jp'), help='the edition to download when no game data is installed')
    keys.add_argument('--forget', action='store_true', help='remove the saved access server and key')
    args = parser.parse_args(argv)
    if args.command in ('restored', 'index') and not set(args.platforms) <= set(PLATFORMS):
        parser.error(f'{args.command}: choose from ' + ', '.join(PLATFORMS))
    root = Path(os.environ.get('EC_HOME') or Path(__file__).resolve().parent.parent)
    logging.basicConfig(level=logging.INFO, format='%(message)s', stream=sys.stdout)
    if args.command == 'access':
        return _access_command(root, args)
    server = None
    try:
        if args.address is None and os.environ.get('EC_DATA_SERVER'):
            args.address = os.environ['EC_DATA_SERVER']                # as --address, off the command line
        address = saved_address(root) if args.address is None else args.address
        if args.remember and args.address is not None:
            save_address(root, args.address)
        if args.access and args.address is not None:
            print('Give --address or --access, not both.')
            return 2
        access = _saved_access(root, args.command) if args.address is None else None
        if access is not None:
            server = DataServer(access=access[0], region=access[1])
        elif args.access:
            print('No access key saved yet: save the access server and key first.')
            return 2
        elif not (address or '').strip():
            print(f'No data server address yet: enter it first (it is kept in {ADDRESS_FILE} in the server folder), '
                  'or save an access key.')
            return 2
        else:
            server = DataServer(address)
        region = server.region()
        print(f"Data server: {'Japan' if region == 'jp' else 'Global'} edition", flush=True)
        if args.command == 'gamedata':
            last = [0.0]

            def progress(update):
                if update.get('phase') == 'downloading' and (time.time() - last[0] > 2 or update['done'] == update['total']):
                    last[0] = time.time()
                    print(f"{update['done']}/{update['total']} files, {update['bytes'] / 1024 ** 2:.1f} / "
                          f"{update['total_bytes'] / 1024 ** 2:.1f} MB, {update['failed']} failed", flush=True)
            result = server.client_data(root, progress)
            print(f"Installed {result['tables']} MasterData tables and {result['language_files']} LocalizeText files "
                  f"({result['downloaded']} downloaded, {result['reused']} already here). Restart the server to use them.")
            return 0
        if args.command == 'restored':
            return _restored_command(server, root, args.platforms)
        if args.command == 'index':
            return _index_command(server, root, args.platforms)
        result = server.fileindex(root, args.platform)
        chosen, passed, failed = catalogs.active(args.platform, root)
        catalog = chosen.catalog
        for path, error in failed:
            print(f'{path} could not be read and is not used ({type(error).__name__}).', flush=True)
        for other, why in passed:
            print(f'{args.platform} r{other.revision} is not used: {why}.', flush=True)
        if not result.get('used'):
            print(f"The data server's list is r{result['revision']}. A newer one is installed here, and the files are the ones "
                  'it names.', flush=True)
        skip = _game_cache(args.game) if args.game and args.platform == 'steam' else set()
        entries = catalog.entries()
        todo = [entry for entry in entries if entry[1] not in skip and not _present(root, catalog, entry[1], entry[2])]
        needed = sum(size for _, _, size in todo)
        print(f'{args.platform} r{catalog.revision}: {len(entries)} files, {len(todo)} missing '
              f'({needed / 1024 ** 3:.2f} GB)', flush=True)
        if not todo:
            return 0
        free = _free_space(root)
        if free is not None:
            print(f'{free / 1024 ** 3:.2f} GB free on the drive they go to.', flush=True)
            if needed + SPARE_BYTES > free:
                print(f'Not enough space: the missing files need {needed / 1024 ** 3:.2f} GB, and '
                      f'{SPARE_BYTES / 1024 ** 3:.0f} GB is left free besides. Free some space and download again; '
                      'nothing was downloaded.')
                return 1
        last = [0.0]

        def report(update):
            if time.time() - last[0] > 2 or update['done'] + update['failed'] == update['total']:
                last[0] = time.time()
                print(f"{update['done'] + update['failed']}/{update['total']} files, {update['bytes'] / 1024 ** 3:.2f} GB, "
                      f"{update['failed']} failed, {update['secs']} s", flush=True)
        done, failed, got = server.fetch_blobs(todo, keep_in_store(root), max(1, args.workers), report)
        print(f'Done: {done} downloaded ({got / 1024 ** 3:.2f} GB), {failed} failed.'
              + (' Run it again to retry the failures.' if failed else ''))
        return 1 if failed else 0
    except AccessFailed as error:
        print(f'Download access refused: {_said(server, error)}')
        return 3
    except DownloadError as error:
        print(f'Download failed: {_said(server, error)}')
        return 1
    except ValueError as error:
        print(_said(server, error))
        return 2


def _free_space(root):
    """Free bytes on the drive of the asset store (gameassets/blobs/by-md5, or the nearest folder of it that exists),
    or None when that can't be read."""
    folder = Path(files.store_path('0' * 32, root=str(root))).parent
    while not folder.exists() and folder.parent != folder:
        folder = folder.parent
    try:
        return shutil.disk_usage(folder).free
    except OSError:
        return None


def _index_command(server, root, platforms):
    """The asset lists of `platforms` (default: every one the server's manifest names), each on its own: one the
    server lacks or that fails doesn't stop the others. An access refusal still ends the run (main's AccessFailed)."""
    platforms = list(dict.fromkeys(platforms)) or [p for p in PLATFORMS if p in server.manifest()['fileindex']]
    if not platforms:
        print('The data server has no asset lists.')
        return 1
    failed = 0
    for platform in platforms:
        try:
            result = server.fileindex(root, platform)
        except AccessFailed:
            raise
        except (ValueError, OSError) as error:     # a bad list or a failed install (catalogs.ingest): this one only
            failed += 1
            # Our own words, or only the error's kind: a catalogs.ingest ValueError or a file error can name a local
            # path, which can hold the player's user name (server.said).
            said = (server.said(error) if isinstance(error, DataServerError)
                    else f'could not be installed ({server.said(error)})')
            print(f'{platform} asset list: {said}', flush=True)
            continue
        state = 'already installed' if result.get('unchanged') else f"installed, {result.get('objects')} files"
        print(f"{platform} asset list r{result.get('revision', '?')}: {state}", flush=True)
    print('Restart the server to use them.' if not failed else 'Run it again to retry the failures.')
    return 1 if failed else 0


def _restored_command(server, root, platforms):
    platforms = list(dict.fromkeys(platforms)) or restored_platforms(root) or ['steam']
    last = [0.0]

    def report(update):
        if time.time() - last[0] > 2 or update['done'] + update['failed'] == update['total']:
            last[0] = time.time()
            print(f"{update['done'] + update['failed']}/{update['total']} files, {update['bytes'] / 1024 ** 2:.1f} / "
                  f"{update['total_bytes'] / 1024 ** 2:.1f} MB, {update['failed']} failed", flush=True)
    print(f"Restored files for {', '.join(platforms)}", flush=True)
    result = server.restored(root, platforms, report)
    print(restored_summary(result) + (' Run it again to retry the failures.' if result['failed'] else ''))
    return 1 if result['failed'] else 0


def restored_summary(result):
    """One line on what Download restored files did, for every launcher's log."""
    got = result['downloaded'] + result['replaced']
    parts = [f"{result['listed']} restored files on the data server: {got} downloaded"
             + (f" ({result['bytes'] / 1024 ** 2:.1f} MB)" if got else '') + f", {result['present']} already here"]
    if result['replaced']:
        parts.append(f"{result['replaced']} of them in place of a different copy")
    if result['failed']:
        parts.append(f"{result['failed']} failed")
    return ', '.join(parts) + '.' + (' Start the server again to use them.' if got else '')


def _said(server, error):
    if server is not None:
        return server.quiet(error)
    return data_access.scrub(error) if data_access is not None else str(error)


def _saved_access(root, command=None):
    """(Access, region) from root/data-access.json, or None. The region: for gamedata the one saved with the key (the
    player's choice: downloading game data is how the edition changes); otherwise the installed game data's, else the
    saved one."""
    if data_access is None:
        return None
    saved = data_access.load(root)
    if not saved:
        return None
    installed = data_access.installed_region(root)
    region = saved['region'] if command == 'gamedata' or not installed else installed
    return data_access.Access(saved['server'], saved['key']), region


def _access_command(root, args):
    if data_access is None:
        print('This server folder\'s engine is too old for access keys: update Reawakened first.')
        return 2
    try:
        if args.forget:
            data_access.save(root, '')
            print('Access server and key removed.')
            return 0
        saved = data_access.load(root)
        server = data_access.check_server(args.server) if args.server else saved.get('server', '')
        if not server:
            print('Give the access server with --server the first time.')
            return 2
        import getpass
        key = getpass.getpass('Access key (Enter keeps the saved one): ').strip()
        kept = data_access.save(root, server, key or None, args.region)
        print(f"Saved. Downloads sign in to the access server; edition when no game data is installed: "
              f"{'Japan' if kept['region'] == 'jp' else 'Global'}.")
        return 0
    except data_access.AccessError as error:
        print(error)
        return 2


if __name__ == '__main__':
    sys.exit(main())
