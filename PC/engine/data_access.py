"""Signing in to a data access server (the access server the player names, with the access key it gave them) to get
short-lived signed addresses of the data servers (engine/remote_data.py's layout): one for each region it serves.

    POST <access server>v1/session   {"key": "<access key>"}
    200 {"bases": {"gl": "https://<host>/bcdn_token=…/", "jp": …}, "expires": <unix time>}
    401 the key is unknown or revoked · 429 too many sign-ins today · 503 the access server is busy

A signed address ("base") carries its token in its path, so files are fetched by adding their path to it, exactly as
with a plain data server address. The token is a password for a while: it is never written to disk, never logged,
never shown, and every error text that could hold it goes through scrub(). The access key is kept in its own file
(data-access.json): on a PC in the server folder (never part of a release or a backup), on Android in the app's
private folder (never in the shared data folder, which backups copy).

Nothing in this file or its tests names a host. The player's access server is their own trust decision; the addresses
it hands back must still be https host names (no IP literal, user name, query or fragment), whose addresses are
public when connected to (checked by the code that connects), and redirects are never followed.

One Access per process: sign-in is single-flight (one request at a time; the others wait for its answer), the token
is renewed in the background once 75% of its life has passed, and a 403 from a data server renews it at most once
for the token that got it (refresh(seen)). Downloads that fetch file by file as a game asks (Android, Mobile) and
whole downloads (Pro, the troubleshooter) alike report a 403 to refused(): the requests refused together share one
renewal, and if the token that renewal signed in for is refused too, signed downloads pause for REFUSED_PAUSE
instead of signing in again for every file (the key holder's daily sign-ins are limited). A sign-in started before
forget() (a new key, say) can't put its answer back. Callers wait with their own stop event, so stopping the server doesn't cancel a download, and the reverse."""
from __future__ import annotations

import codecs
import ipaddress
import json
import os
import re
import ssl
import threading
import time
from array import array
from bisect import bisect_right
from http.client import HTTPSConnection
from pathlib import Path
from urllib.parse import unquote, urlsplit

try:
    from engine import winroots
except ImportError:      # a copy beside an older server folder (the troubleshooter's)
    winroots = None

FILE = 'data-access.json'
REGIONS = ('gl', 'jp')
SESSION = 'v1/session'
CALL_DEADLINE = 10          # seconds for one sign-in, in all (connect, TLS, request, answer)
MAX_REPLY = 16 * 1024
MAX_LIFE = 24 * 3600        # an expiry further away than this is refused
RENEW_AT = 0.75             # of a token's life
RETRY = 30                  # seconds after a failed sign-in before the next try
RETRY_REFUSED = 600         # ...after the key was refused
REFUSED_PAUSE = 600         # seconds without signed downloads once a data server refused a token signed in for after
CONFIRM_WITHIN = 120        # a refusal, this recently (refused())
USER_AGENT = 'EC-Reawakened/1.0'
SEGMENT = re.compile(r'bcdn_token(?:=|%3[dD])[^/\s"\'<>]*', re.IGNORECASE)
QUERY = re.compile(r'(?<=[?&])(?:token|expires|token_path|uid|bcdn_token)=[^&#\s"\'<>]*', re.IGNORECASE)
CONTROL = re.compile(r'([\x00-\x1f\x7f])')
DECODE_ROUNDS = 6
SPLIT_ROUNDS = 64           # decodings tried when looking for a secret cut by a line break
SPLIT_WORK = 2_000_000      # characters decoded in all, at most, for that (else every line is hidden)
SPLIT_INPUT = 500_000       # and the longest encoded text it is tried on at all (8 bytes of spans a character)
ESCAPES = re.compile(r'(?:%[0-9A-Fa-f]{2})+')
UTF8 = codecs.getincrementaldecoder('utf-8')
RETIRE_AFTER = 3 * CALL_DEADLINE   # seconds before a sign-in request that never ended stops holding up the next one
MAX_RETIRED = 2             # ...but no more than this many may be left running at once (threads are not unbounded)
BASE_PATH = re.compile(r'/bcdn_token=[A-Za-z0-9_\-=&%.~]{8,1024}/')


class AccessError(Exception):
    """A sign-in or access problem, in this module's own words (never a key, token or address)."""


class AccessRefused(AccessError):
    """The access server refused the key, or a data server refused a renewed token."""


class NotReady(AccessError):
    """Not signed in yet, and the caller would not wait."""


class Stopped(AccessError):
    """The caller's stop event was set while it waited."""


class Paused(AccessError):
    """Signed downloads are paused: a data server refused a token signed in for after a refusal (refused())."""


PAUSED = 'Downloads from the data server are paused for a while: it refused a fresh access token.'


# ---- secrets kept out of every text --------------------------------------------------------------------------------

_SECRETS = {}               # the key, every signed base and its host, while this process runs -> what replaces it
_SECRETS_LOCK = threading.Lock()


def _remember(*values, label='<hidden>'):
    with _SECRETS_LOCK:
        for value in values:
            if isinstance(value, str) and len(value) >= 4:
                _SECRETS.setdefault(value, label)


def plain(base):
    """A signed base without its token: 'https://<host>/'. Safe to keep (resume records) but still not logged."""
    parts = urlsplit(base)
    path = BASE_PATH.sub('/', parts.path) if parts.path else '/'
    return f'{parts.scheme}://{parts.netloc}{path}'


def scrub(text):
    """text without any key, token or data server host this process knows, nor anything shaped like a token.

    Each line (control characters split the text and stay as they are) is checked as written and fully decoded, so
    percent-encoding can't hide a secret. A line where nothing is hidden is returned exactly as written; one where
    something is hidden is shown decoded, with any control character the decoding made shown as \\xNN, so an encoded
    line break can't start a log line of its own. A secret cut
    across line breaks hides each line it touches."""
    with _SECRETS_LOCK:
        secrets = sorted(_SECRETS.items(), key=lambda item: len(item[0]), reverse=True)
    parts = CONTROL.split(str(text))         # [line, control, line, …]: the controls are the text's own
    split = _split_secrets(parts[0::2], secrets)
    for index in range(0, len(parts), 2):
        parts[index] = '<hidden>' if index // 2 in split else _scrub_line(parts[index], secrets)
    return ''.join(parts)


def _split_secrets(lines, secrets):
    """Which of the lines hold part of a secret that only shows once the lines are joined (a key wrapped or cut by a
    line break, as written or percent-encoded across the break): those lines are hidden whole. Text with no secret
    across a break is untouched. Text still encoded after SPLIT_ROUNDS decodings, or too long to decode that often
    (SPLIT_WORK), can't be checked: every line of it is hidden."""
    if len(lines) < 2 or not secrets:
        return set()
    joined, starts, at = ''.join(lines), [], 0
    for line in lines:
        starts.append(at)
        at += len(line)
    spans = _decoded_spans(joined)
    if spans is None:
        return set(range(len(lines)))
    decoded, first_of, end_of = spans
    marked = set()
    for secret, _ in secrets:
        found = decoded.find(secret)
        while found >= 0:
            first = bisect_right(starts, first_of[found]) - 1
            last = bisect_right(starts, end_of[found + len(secret) - 1] - 1) - 1
            if first != last:
                marked.update(range(first, last + 1))
            found = decoded.find(secret, found + 1)
    return marked


def _decoded_spans(text):
    """text percent-decoded as unquote() does it (UTF-8, a bad sequence as U+FFFD), again and again until nothing is
    left to decode, and for each decoded character where in text it begins and ends: (decoded, begins, ends).
    None when it is still encoded after SPLIT_ROUNDS, would take decoding more than SPLIT_WORK characters, or is
    longer than SPLIT_INPUT."""
    if '%' not in text:
        return text, range(len(text)), range(1, len(text) + 1)
    if len(text) > SPLIT_INPUT:
        return None                      # before any per-character span is made: the cap is on memory too
    begins, ends, work = array('I', range(len(text))), array('I', range(1, len(text) + 1)), 0
    for _ in range(SPLIT_ROUNDS):
        work += len(text)
        if work > SPLIT_WORK:
            return None
        pieces, new_begins, new_ends, at = [], array('I'), array('I'), 0
        for match in ESCAPES.finditer(text):
            pieces.append(text[at:match.start()])
            new_begins.extend(begins[at:match.start()])
            new_ends.extend(ends[at:match.start()])
            decoder, first = UTF8('replace'), match.start()
            for index in range(match.start(), match.end(), 3):      # byte by byte, so each character has its span
                chars = decoder.decode(bytes([int(text[index + 1:index + 3], 16)]))
                if chars:
                    pieces.append(chars)
                    new_begins.extend(array('I', [begins[first]]) * len(chars))
                    new_ends.extend(array('I', [ends[index + 2]]) * len(chars))
                    first = index + 3 - 3 * len(decoder.getstate()[0])
            chars = decoder.decode(b'', True)
            if chars:                                                # a sequence cut short at the end of the run
                pieces.append(chars)
                new_begins.extend(array('I', [begins[min(first, match.end() - 3)]]) * len(chars))
                new_ends.extend(array('I', [ends[match.end() - 1]]) * len(chars))
            at = match.end()
        if not at:
            return text, begins, ends
        pieces.append(text[at:])
        new_begins.extend(begins[at:])
        new_ends.extend(ends[at:])
        text, begins, ends = ''.join(pieces), new_begins, new_ends
    return None if ESCAPES.search(text) else (text, begins, ends)


def _hide(text, secrets):
    for secret, label in secrets:
        text = text.replace(secret, label)
    return QUERY.sub('<hidden>', SEGMENT.sub('bcdn_token=<hidden>', text))


def _scrub_line(line, secrets):
    plain = _hide(line, secrets)
    decoded, cut = line, False
    for _ in range(DECODE_ROUNDS):
        step = unquote(decoded)
        if step == decoded:
            break
        decoded = step
    else:
        if unquote(decoded) != decoded:      # still encoded after DECODE_ROUNDS: hide what is left of it
            decoded, cut = re.sub(r'%[0-9A-Fa-f]{2}[^/\s"\'<>]*', '%<hidden>', decoded), True
    if decoded == line:
        return plain
    hidden = _hide(decoded, secrets)
    if hidden == decoded and plain == line and not cut:
        return line                          # nothing to hide either way: as written
    return CONTROL.sub(lambda m: f'\\x{ord(m.group()):02x}', hidden)


# ---- the saved access server and key ------------------------------------------------------------------------------

def check_server(text):
    """The access server's address as 'https://host/' or 'https://host/folder/' ('' for none). https only: the key is
    sent to it."""
    value = (text or '').strip()
    if not value:
        return ''
    if '://' not in value:
        value = 'https://' + value
    try:
        parts = urlsplit(value)
        host, port = parts.hostname, parts.port
    except ValueError:
        raise AccessError('That is not a web address.') from None
    if parts.scheme.lower() != 'https' or not host:
        raise AccessError('The access server must be an https:// address.')
    if parts.username or parts.password or parts.query or parts.fragment:
        raise AccessError('Enter the access server address alone, without a user name, ? or #.')
    if SEGMENT.search(unquote(parts.path)):
        # A signed data server address (it carries a token): never kept, and never shown back as the access server.
        raise AccessError('That is a data server address, not an access server: enter the access server address '
                          'from your approval email.')
    netloc = (f'[{host.lower()}]' if ':' in host else host.lower()) + (f':{port}' if port else '')
    return f'https://{netloc}{parts.path.rstrip("/")}/'


def installed_region(root):
    """'jp' or 'gl' for the installed game data's edition; None when none is installed (then the saved choice)."""
    try:
        reference = (Path(root) / 'gameassets' / 'language' / 'language-path.txt').read_text(encoding='utf-8').strip()
    except (OSError, UnicodeError):
        return None
    if reference.startswith('/language_catalogs/ja/'):
        return 'jp'
    return 'gl' if reference.startswith('/language_catalogs/') else None


def check_key(text):
    key = (text or '').strip()
    if not re.fullmatch(r'[A-Za-z0-9_\-.~+/=]{16,256}', key):
        raise AccessError('That is not an access key: paste the whole key you were given.')
    return key


def load(folder):
    """{'server', 'key', 'region'} from folder/data-access.json; {} when there is none or it is unusable."""
    try:
        value = json.loads((Path(folder) / FILE).read_text(encoding='utf-8-sig'))
        server, key = check_server(value.get('server')), check_key(value.get('key'))
    except (OSError, ValueError, AttributeError, AccessError):
        return {}
    region = value.get('region') if value.get('region') in REGIONS else 'gl'
    _remember(key)
    return {'server': server, 'key': key, 'region': region} if server else {}


def save(folder, server, key=None, region=None):
    """Keep the access server and key in folder/data-access.json (readable by this user only). key None or '' keeps the
    key already saved for the same server; server '' removes the file. -> what load() now gives."""
    target = Path(folder) / FILE
    server = check_server(server)
    if not server:
        target.unlink(missing_ok=True)
        return {}
    old = load(folder)
    if key:
        key = check_key(key)
    elif old and old['server'] == server:
        key = old['key']
    else:
        raise AccessError('Enter the access key too.')
    region = region if region in REGIONS else (old.get('region') or 'gl')
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(f'.{FILE}.{os.getpid()}.part')
    descriptor = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as out:
        json.dump({'server': server, 'key': key, 'region': region}, out)
    os.replace(part, target)
    _remember(key)
    return load(folder)


def public(address):
    """True for an address on the internet (not this device, a LAN, a VPN or a reserved range)."""
    try:
        address = ipaddress.ip_address(address)
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return address.is_global and not address.is_multicast


def check_base(base):
    """A signed base the access server handed back, or AccessError: https, a host name, its token in the path."""
    if not isinstance(base, str) or len(base) > 2048:
        raise AccessError('The access server sent an address Reawakened can\'t use.')
    try:
        parts = urlsplit(base)
        port = parts.port
    except ValueError:
        raise AccessError('The access server sent an address Reawakened can\'t use.') from None
    host = parts.hostname or ''
    try:
        ipaddress.ip_address(host)
        literal = True
    except ValueError:
        literal = False
    if (parts.scheme != 'https' or not host or literal or parts.username or parts.password or parts.query
            or parts.fragment or not BASE_PATH.fullmatch(parts.path) or (port is not None and port != 443)
            or '.' not in host):
        raise AccessError('The access server sent an address Reawakened can\'t use.')
    return base


# ---- signing in ---------------------------------------------------------------------------------------------------

def _context():
    return ssl.create_default_context()      # certificate and host name checked (the key and tokens are passwords)


def _post(url, body, deadline):
    """POST body as JSON to url, verified TLS, no redirect followed, within deadline (time.monotonic()).
    -> (status, bytes of at most MAX_REPLY + 1)."""
    parts = urlsplit(url)
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError
    began = time.monotonic()
    connection = HTTPSConnection(parts.hostname, parts.port or 443, timeout=left, context=_context())
    try:
        try:
            connection.connect()
        except ssl.SSLCertVerificationError:
            # A Windows PC that has not fetched the access server's root yet (engine/winroots.py). Nothing has been
            # sent: the key only ever goes out on a verified connection. Within this sign-in's deadline; a repair
            # that takes longer still serves the next sign-in.
            connection.close()
            left = deadline - time.monotonic()
            if winroots is None or left <= 0.5 or not winroots.repair(parts.hostname, None, parts.port or 443,
                                                                      began, wait=left - 0.5):
                raise
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError from None
            connection = HTTPSConnection(parts.hostname, parts.port or 443, timeout=left, context=_context())
            connection.connect()
        sock = connection.sock     # kept: an answer that closes the connection takes it from connection.sock
        sock.settimeout(max(0.1, deadline - time.monotonic()))
        path = parts.path + (f'?{parts.query}' if parts.query else '')
        connection.request('POST', path, body=body, headers={'Content-Type': 'application/json',
                                                            'User-Agent': USER_AGENT, 'Host': parts.netloc})
        response = connection.getresponse()
        data = bytearray()
        while len(data) <= MAX_REPLY:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError
            try:
                sock.settimeout(left)
            except OSError:
                pass
            chunk = response.read1(4096)
            if not chunk:
                break
            data += chunk
        return response.status, bytes(data)
    finally:
        connection.close()


class Access:
    """One player's sign-in with one access server and key. See the module's notes."""

    def __init__(self, server, key, post=None, wall=time.time, clock=time.monotonic):
        self.server, self._key = check_server(server), check_key(key)
        if not self.server:
            raise AccessError('Enter the access server address first.')
        _remember(self._key)
        self._post, self._wall, self._clock = post or _post, wall, clock
        self._cond = threading.Condition()
        self._bases = None            # region -> signed base, while valid
        self._ends = 0.0              # clock() when the token expires
        self._renew = 0.0             # clock() when it is renewed
        self._busy = False            # a sign-in is running
        self._generation = 0          # forget() starts a new one: an older sign-in's answer is thrown away
        self._error = None            # the last sign-in's problem (AccessError), until one succeeds
        self._next_try = 0.0          # clock() before which no new sign-in starts after a failure
        self._timer = None
        self._flight = None           # the generation of the sign-in running now (one at a time, across forget())
        self._again = False           # a sign-in was asked for while an older generation's was still running
        self._serial = 0              # successful sign-ins so far
        self._calls = {}              # sign-in request still running (even one given up on) -> when it began
        self._retired = set()         # ...of them, ones no longer waited for (forget(), or older than RETIRE_AFTER)
        self._waker = None            # a timer that tries again when a stuck request is retired
        self._why = None              # refused(): the generation whose next sign-in is a refusal's renewal
        self._renewed = None          # (generation, serial) of the last sign-in a refusal started...
        self._renewed_at = 0.0        # ...and clock() when it was published
        self._paused = 0.0            # clock() before which signed downloads are paused

    # -- what the page shows --

    def state(self):
        """{'state': 'signed_in' | 'signing_in' | 'refused' | 'busy' | 'unreachable' | 'idle', 'message': …}."""
        with self._cond:
            if self._valid():
                return {'state': 'signed_in', 'message': 'Signed in.', 'regions': sorted(self._bases)}
            if self._busy:
                return {'state': 'signing_in', 'message': 'Signing in…'}
            if isinstance(self._error, AccessRefused):
                return {'state': 'refused', 'message': str(self._error)}
            if self._error is not None:
                kind = 'busy' if 'busy' in str(self._error) or 'Too many' in str(self._error) else 'unreachable'
                return {'state': kind, 'message': str(self._error)}
            return {'state': 'idle', 'message': ''}

    # -- getting a base --

    def start(self):
        """Begin signing in, in the background, unless a valid token is here or a sign-in is running."""
        with self._cond:
            self._kick()

    def bases(self, wait=60.0, stop=None):
        """{region: signed base} of a valid token, signing in first if needed. Waits up to `wait` seconds (0: never,
        NotReady at once); `stop` (a threading.Event) ends the wait with Stopped."""
        ends = self._clock() + max(0.0, wait)
        with self._cond:
            while True:
                if self._valid():
                    if self._clock() >= self._renew:
                        self._kick()              # due for renewal: renewed meanwhile, this token still works
                    return dict(self._bases)
                if stop is not None and stop.is_set():
                    raise Stopped('Stopped.')
                started = self._kick()
                if not self._busy and not started and self._error is not None:
                    raise self._error           # failed lately, and not tried again yet
                left = ends - self._clock()
                if left <= 0:
                    raise NotReady('Not signed in to the access server yet.')
                self._cond.wait(min(left, 0.2) if stop is not None else min(left, 1.0))

    def base(self, region, wait=60.0, stop=None):
        bases = self.bases(wait, stop)
        if region not in bases:
            raise AccessError(f"The access server has no {'Japan' if region == 'jp' else 'Global'} edition data "
                              'server for this key.')
        return bases[region]

    def ticket(self, region, wait=60.0, stop=None):
        """(base, serial): base() plus which sign-in gave it, for refused() (or refresh()) after a 403. Raises Paused
        while signed downloads are paused."""
        ends = self._clock() + wait                  # one budget for all the tries, not one each
        with self._cond:
            if self._clock() < self._paused:
                raise Paused(PAUSED)
        for _ in range(3):
            self.base(region, max(0.0, ends - self._clock()), stop)    # signs in if need be; raises as base() does
            with self._cond:                         # the base and its sign-in's number from one moment
                if self._valid() and region in self._bases:
                    return self._bases[region], self._serial
        raise NotReady('Not signed in to the access server yet.')

    def refresh(self, seen, wait=60.0, stop=None, serial=None):
        """A data server refused the token in `seen` (a base, from the sign-in numbered `serial` when given, see
        ticket()): sign in again, once for that token (callers that saw the same token share the one sign-in; a
        refusal of a base from before the latest sign-in renews nothing, even when that sign-in handed back the very
        same base). -> bases() afterwards."""
        with self._cond:
            if (self._bases is not None and seen in self._bases.values()
                    and (serial is None or serial >= self._serial)):
                self._bases = None
                self._next_try = 0.0
                self._error = None
        return self.bases(wait, stop)

    def refused(self, region, seen, serial, wait=60.0, stop=None):
        """A data server answered 403 for the ticket (`seen`, `serial`) from ticket(). -> the ticket to try next.

        A 403 for the current token starts a sign-in marked as this refusal's; the requests refused together wait
        for that one sign-in (each within its own `wait` and `stop`) and get its token. If the token such a sign-in
        published is refused too, within CONFIRM_WITHIN and while it is still the current, unexpired token, the
        fault is the data server's or the signing's: signing in again for every file would only use up the key
        holder's daily sign-ins, so this raises Paused and ticket() refuses for REFUSED_PAUSE. The sign-in number
        tells a late 403 for an older token apart (two sign-ins can hand back the very same address): it renews
        nothing and never pauses. A token from the background renewal (or a sign-in that was already running) is
        renewed when refused, like any other, but its refusal never confirms a fault. A failed sign-in raises its
        AccessError and never pauses (sign-ins back off on their own); a request already stopped changes nothing."""
        with self._cond:
            if stop is not None and stop.is_set():
                raise Stopped('Stopped.')
            now = self._clock()
            if now < self._paused:
                raise Paused(PAUSED)
            if self._valid() and self._serial == serial and self._bases.get(region) == seen:
                if self._renewed == (self._generation, serial) and now - self._renewed_at < CONFIRM_WITHIN:
                    self._paused = now + REFUSED_PAUSE
                    raise Paused('The data server refused the access token even after signing in again (download '
                                 f'access refused): downloads from it pause for {REFUSED_PAUSE // 60} minutes.')
                self._bases, self._next_try, self._error = None, 0.0, None
                self._why = self._generation          # the next sign-in of this generation is this refusal's
                self._kick()
        return self.ticket(region, wait, stop)

    def forget(self):
        """Drop the token and any sign-in in progress (the key or server changed, or the app is closing)."""
        with self._cond:
            self._generation += 1      # a sign-in still running keeps _busy until it ends; its answer is dropped
            self._bases, self._error, self._next_try = None, None, 0.0
            self._why, self._renewed, self._paused = None, None, 0.0
            self._retired.update(self._calls)   # a request still running isn't waited for (within MAX_RETIRED)
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            self._cond.notify_all()

    # -- inside --

    def _valid(self):
        return self._bases is not None and self._clock() < self._ends

    def _kick(self):
        """(under the lock) Start a sign-in if none is running and one may start now. -> True if started."""
        if self._busy or self._holding():
            if not self._busy or self._flight != self._generation:
                self._again = True        # started when the older request ends or is retired
            return False
        if self._clock() < self._next_try:
            return False
        self._busy = True
        self._flight = generation = self._generation
        why = self._why == generation     # started for a refusal (refused()), not the background renewal
        if why:
            self._why = None
        try:
            threading.Thread(target=self._sign_in, args=(generation, why), name='data-access', daemon=True).start()
        except RuntimeError:              # no thread to be had: not signing in after all
            self._busy, self._flight = False, None
            if why:
                self._why = generation
            self._error = AccessError('Could not start signing in to the access server.')
            self._next_try = self._clock() + RETRY
            self._cond.notify_all()
            return False
        return True

    def _holding(self):
        """(under the lock) True while a sign-in request must end first: one still waited for, or MAX_RETIRED left
        running. A request older than RETIRE_AFTER is retired (a stuck name lookup can't block signing in forever)."""
        now = time.monotonic()
        for token, began in self._calls.items():
            if token not in self._retired and now - began > RETIRE_AFTER:
                self._retired.add(token)
        live = [began for token, began in self._calls.items() if token not in self._retired]
        if live:
            self._wake_at(min(live) + RETIRE_AFTER)
            return True
        return len(self._retired) >= MAX_RETIRED

    def _wake_at(self, when):
        if self._waker is not None:
            return

        def wake():
            with self._cond:
                self._waker = None
                if self._again and not self._busy:
                    self._again = False
                    self._kick()
                self._cond.notify_all()
        try:
            self._waker = threading.Timer(max(0.05, when - time.monotonic()), wake)
            self._waker.daemon = True
            self._waker.start()
        except RuntimeError:
            self._waker = None

    def _call_ended(self, token):
        with self._cond:
            self._calls.pop(token, None)
            self._retired.discard(token)
            if self._again and not self._busy and not self._holding():
                self._again = False
                self._kick()
            self._cond.notify_all()

    def _call(self, generation):
        """The sign-in request, in a thread of its own so its whole time, the name lookup included, ends within
        CALL_DEADLINE. -> (status, body); raises AccessError."""
        box, done = {}, threading.Event()
        deadline = time.monotonic() + CALL_DEADLINE

        def call():
            try:
                box['answer'] = self._post(self.server + SESSION, json.dumps({'key': self._key}).encode('utf-8'),
                                           deadline)
            except BaseException as problem:         # noqa: BLE001  told below, in our own words
                box['error'] = problem
            finally:
                self._call_ended(token)     # a request given up on still counts until it ends or is retired
                done.set()
        token = object()
        with self._cond:
            if generation != self._generation:      # forget() came before the request began: none is made
                raise AccessError('Signing in was given up on.')
            self._calls[token] = time.monotonic()   # from here on forget() sees it, and retires it
        try:
            threading.Thread(target=call, name='data-access-call', daemon=True).start()
        except RuntimeError:
            self._call_ended(token)
            raise AccessError('Could not start signing in to the access server.') from None
        if not done.wait(CALL_DEADLINE + 0.5):
            raise AccessError('The access server did not answer in time.')
        if isinstance(box.get('error'), AccessError):
            raise box['error']
        if 'error' in box:
            raise AccessError('The access server could not be reached.')
        return box['answer']

    def _sign_in(self, generation, why=False):
        bases, error, life = None, None, 0.0
        try:
            bases, life = self._answer(*self._call(generation))
        except AccessError as problem:
            error = problem
        except Exception:                                 # noqa: BLE001  a sign-in must always end
            error = AccessError('The access server sent a reply Reawakened can\'t use.')
        with self._cond:
            self._busy, self._flight = False, None
            if generation != self._generation:            # forget() came meanwhile: not this answer
                if self._again:
                    self._again = False
                    self._kick()
                self._cond.notify_all()
                return
            if bases is not None:
                now = self._clock()
                self._bases, self._ends, self._renew, self._error = bases, now + life, now + life * RENEW_AT, None
                self._serial += 1
                if why:                                   # a refusal's renewal: its token's 403 can confirm a fault
                    self._renewed, self._renewed_at = (generation, self._serial), now
                self._why = None                          # a token is here: no refusal is waiting for a sign-in now
                _remember(*bases.values(), label='<data server>/')
                _remember(*(urlsplit(b).hostname for b in bases.values()), label='<data server>')
                self._schedule(life * RENEW_AT, generation)
            else:
                self._error = error
                self._next_try = self._clock() + (RETRY_REFUSED if isinstance(error, AccessRefused) else RETRY)
                if why:
                    self._why = generation                # the next try is still the refusal's renewal
                if self._valid():
                    self._error = None                    # renewal failed: the token still works for now
                    self._schedule(RETRY, generation)
            self._cond.notify_all()

    def _schedule(self, seconds, generation):
        if self._timer is not None:
            self._timer.cancel()

        def renew():
            with self._cond:
                if generation == self._generation and self._timer is timer:    # not one replaced while it waited
                    self._kick()
        timer = self._timer = threading.Timer(max(1.0, seconds), renew)
        timer.daemon = True
        timer.start()

    def _answer(self, status, body):
        if status in (401, 403):
            raise AccessRefused('Access key refused (revoked or mistyped).')
        if status == 429:
            raise AccessError('Too many sign-ins today; try again later.')
        if status == 503:
            raise AccessError('The access server is busy; try again later.')
        if status != 200 or len(body) > MAX_REPLY:
            raise AccessError(f'The access server answered HTTP {status}.' if status != 200
                              else 'The access server sent a reply Reawakened can\'t use.')
        try:
            reply = json.loads(body.decode('utf-8'))
        except (UnicodeError, ValueError):
            raise AccessError('The access server sent a reply Reawakened can\'t use.') from None
        bases = reply.get('bases') if isinstance(reply, dict) else None
        expires = reply.get('expires') if isinstance(reply, dict) else None
        if not isinstance(bases, dict) or not bases or not set(bases) <= set(REGIONS):
            raise AccessError('The access server sent a reply Reawakened can\'t use.')
        if type(expires) is not int:
            raise AccessError('The access server sent a reply Reawakened can\'t use.')
        life = expires - self._wall()
        if life <= 0 or life > MAX_LIFE:
            raise AccessError('The access server sent a token that has already ended or lasts too long '
                              '(check this device\'s clock).')
        return {region: check_base(base) for region, base in bases.items()}, float(life)
