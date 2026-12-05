"""Bounded Android optional fetches, with Stop checked between short socket reads.

A custom buffered reader retries socket timeouts internally. HTTP's line/body
parser never sees a timeout that would poison its makefile buffer. No watchdog
thread, duplicate socket, cross-thread close or connection reuse is involved.
"""
import http.client
import io
import socket
import ssl
import time
from urllib.parse import urlsplit, urljoin

from engine import android_assets, data_access, remote_data

# DNS/connect/TLS/headers have an overall bound. Bodies may be slow, but must
# keep making progress; Stop is checked during every short socket poll.
REQUEST_BUDGET = 120.0
STALL_WAIT = 60.0
POLL = .2


class _ReadBudget:
    def __init__(self, owner, ends):
        self.owner, self.ends, self.body = owner, ends, False

    def check(self):
        self.owner._check(self.ends)

    def begin_body(self):
        self.body = True
        self.ends = time.monotonic() + self.owner.stall

    def progress(self, count):
        if self.body and count:
            self.ends = time.monotonic() + self.owner.stall


class _Reader(io.RawIOBase):
    def __init__(self, sock, budget):
        super().__init__()
        self.sock, self.budget = sock, budget

    def readable(self):
        return True

    def readinto(self, buffer):
        while True:
            self.budget.check()
            try:
                count = self.sock.recv_into(buffer)
                self.budget.progress(count)
                return count
            except (TimeoutError, ssl.SSLWantReadError, ssl.SSLWantWriteError):
                pass


class _Socket:
    """HTTP may close its view; only the fetch owner closes the actual socket."""
    def __init__(self, sock, owner, ends):
        self.sock, self.budget = sock, _ReadBudget(owner, ends)

    def makefile(self, *args, **kwargs):
        return io.BufferedReader(_Reader(self.sock, self.budget))

    def close(self):
        pass

    def __getattr__(self, name):
        return getattr(self.sock, name)


class AndroidTransport:
    def __init__(self, stop, signed=False, budget=REQUEST_BUDGET, stall=None):
        self.stop, self.signed, self.budget = stop, signed, budget
        self.stall = STALL_WAIT if stall is None else stall
        self.sockets = set()
        self.closed = False

    def _check(self, ends):
        if self.stop.is_set():
            raise remote_data.Stopped('Stopped.')
        if self.closed or time.monotonic() >= ends:
            raise TimeoutError('Optional-content request deadline.')

    def close(self):
        self.closed = True

    def fetch(self, url, limit, into=None, stop=None):
        return self._fetch(url, limit, into, time.monotonic() + self.budget, 5)

    fetch.streams = True

    def _fetch(self, url, limit, into, ends, redirects):
        self._check(ends)
        parsed = urlsplit(url)
        if (parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password
                or self.signed and (parsed.scheme != 'https' or parsed.port not in (None, 443))):
            raise remote_data.DownloadError('Invalid optional-content source.')
        address = android_assets.server_address(parsed.scheme+'://'+parsed.netloc+'/', ends=ends, stop=self.stop)
        self._check(ends)
        if address is None:
            raise remote_data.DownloadError('The optional-content source could not be looked up.')
        if self.signed and not data_access.public(address):
            raise remote_data.AccessFailed('The signed source does not lead to a public address.')
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)
        sock = response = connection = None
        redirect = None
        body_budget = None
        try:
            sock = socket.socket(socket.AF_INET6 if ':' in str(address) else socket.AF_INET, socket.SOCK_STREAM)
            self.sockets.add(sock)
            from engine.asset_download import _connect
            _connect(sock, (str(address), port), self.stop, ends)
            self._check(ends)
            sock.settimeout(POLL)
            if parsed.scheme == 'https':
                raw = sock
                sock = ssl.create_default_context().wrap_socket(raw, server_hostname=parsed.hostname,
                                                                do_handshake_on_connect=False)
                self.sockets.discard(raw); self.sockets.add(sock)
                while True:
                    self._check(ends)
                    try:
                        sock.do_handshake(); break
                    except (TimeoutError, ssl.SSLWantReadError, ssl.SSLWantWriteError):
                        pass
            self._check(ends)
            connection = http.client.HTTPConnection(parsed.hostname, port)
            view = _Socket(sock, self, ends)
            connection.sock = view
            path = (parsed.path or '/') + ('?' + parsed.query if parsed.query else '')
            connection.request('GET', path, headers={'Host': parsed.netloc, 'Connection': 'close',
                                                    'User-Agent': 'EC-Reawakened/optional-content'})
            response = connection.getresponse()
            self._check(ends)
            if response.status == 403 and self.signed:
                raise remote_data._Forbidden()
            if response.status in (404, 410):
                return None
            if response.status in (301, 302, 303, 307, 308) and not self.signed and redirects:
                redirect = urljoin(url, response.getheader('Location') or '')
                if urlsplit(redirect).scheme not in ('http', 'https'):
                    raise remote_data.DownloadError('Invalid optional-content redirect.')
            elif response.status != 200:
                raise remote_data.DownloadError('The optional-content source refused the request.')
            else:
                body_budget = view.budget
                body_budget.begin_body()
                data = remote_data._read(response, limit, url, into=into, stop=self.stop)
                body_budget.check()
                if len(data) > limit or getattr(response, 'length', None) not in (None, 0):
                    raise remote_data.DownloadError('The optional-content answer was cut short or too large.')
                return data
        except (OSError, http.client.HTTPException):
            if body_budget is not None:
                body_budget.check()
            else:
                self._check(ends)
            raise
        finally:
            if response is not None:response.close()
            if connection is not None:connection.close()
            if sock is not None:
                self.sockets.discard(sock);sock.close()
        if redirect is not None:
            return self._fetch(redirect, limit, into, ends, redirects - 1)
