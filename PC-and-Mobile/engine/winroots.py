"""Windows fetches a trusted root certificate into its store only when Windows itself is asked to check a certificate
that needs it, and Python only reads the store. A PC that has never met a server's root therefore refuses it with
CERTIFICATE_VERIFY_FAILED, though every browser on it would connect. repair() has Windows check the server's
certificate, which makes it fetch the root; a TLS context made afterwards has it.

Nothing is trusted here. The one unverified connection only reads the server's certificate to hand to Windows: no
request, key or token is ever sent on it, and the caller connects again with full verification.

Many downloads fail together on such a PC (eight at once), so a host has one repair at a time: the first caller
starts it, the others wait for its outcome, and all of them then try again. A repair that fails (the network
dropped, Windows could not build a trusted chain) does not use the host up: it is tried again, RETRY_AFTER seconds
later at the soonest and MAX_FAILURES times at most. A repair that worked is not repeated: a certificate still
refused after it is a real refusal.

Windows only; elsewhere repair() answers False without connecting."""
import logging
import os
import socket
import ssl
import threading
import time

log = logging.getLogger('roots')
MAX_FAILURES = 3          # failed repairs of one host before it is left alone (per process)
RETRY_AFTER = 30          # seconds after a failed repair before the next
CONNECT_TIMEOUT = 15      # seconds to read the server's certificate
WAIT = 45                 # seconds a caller waits for a repair by default (Windows may go to Windows Update)
UNTRUSTED = 0x20 | 0x10000      # CERT_TRUST_IS_UNTRUSTED_ROOT | CERT_TRUST_IS_PARTIAL_CHAIN


class _Host:
    def __init__(self):
        self.flight = None            # an Event while a repair runs
        self.repaired_at = None       # time.monotonic() of the repair that worked
        self.failures = 0
        self.failed_at = None


_lock = threading.Lock()
_hosts = {}
_generation = 0


def generation():
    """Goes up with each repair that worked: a cached TLS context older than this lacks the new root."""
    return _generation


def repair(host, address=None, port=443, since=None, wait=WAIT):
    """A certificate for `host` could not be verified on a connection begun at `since` (time.monotonic(); now when
    not given). -> True when Windows has fetched its root since then, so the caller should connect again with a new
    context; False when there is nothing to try (not Windows, the repair failed, or it had already been done before
    that connection, so the refusal stands). Waits up to `wait` seconds for a repair in progress; the repair itself
    goes on in its own thread, so a later attempt still gains from one that outlasts the wait.
    address: where to read the certificate (an address already checked by the caller), else the host's own."""
    if os.name != 'nt' or not host:
        return False
    since = time.monotonic() if since is None else since
    with _lock:
        state = _hosts.setdefault(host, _Host())
        if state.repaired_at is not None:
            return state.repaired_at > since      # strictly: a connection begun as it ended already had the root
        flight = state.flight
        if flight is None:
            now = time.monotonic()
            if state.failures >= MAX_FAILURES or (state.failed_at is not None and now - state.failed_at < RETRY_AFTER):
                return False
            flight = state.flight = threading.Event()
            flight.worked = False
            try:
                threading.Thread(target=_run, args=(host, address, port, state, flight), name='windows-root',
                                 daemon=True).start()
            except RuntimeError:
                state.flight = None
                return False
    # The outcome of the very repair this caller started or joined (its connection began before it ended).
    return flight.wait(max(0.0, wait)) and flight.worked


def _run(host, address, port, state, flight):
    global _generation
    try:
        worked = _ask_windows(host, address, port)
    except Exception as error:                       # noqa: BLE001  told by kind only: its text can hold an address
        worked = False
        log.info('could not ask Windows for the server\'s root certificate (%s)', type(error).__name__)
    with _lock:
        if worked:
            state.repaired_at = time.monotonic()
            _generation += 1
        else:
            state.failures += 1
            state.failed_at = time.monotonic()
        state.flight = None
    flight.worked = worked
    if worked:
        log.info('asked Windows for the server\'s root certificate; trying again')
    flight.set()


def _ask_windows(host, address, port):
    """Read the server's certificate and have Windows build its chain, which fetches a missing root from Windows
    Update. -> whether Windows now trusts the chain's root."""
    import ctypes
    from ctypes import wintypes
    reader = ssl.create_default_context()
    reader.check_hostname, reader.verify_mode = False, ssl.CERT_NONE       # only to read the certificate
    with socket.create_connection((address or host, port), timeout=CONNECT_TIMEOUT) as raw, \
            reader.wrap_socket(raw, server_hostname=host) as tls:
        der = tls.getpeercert(True)
    if not der:
        return False

    class ChainPara(ctypes.Structure):       # CERT_CHAIN_PARA with an empty RequestedUsage
        _fields_ = [('cbSize', wintypes.DWORD), ('dwType', wintypes.DWORD), ('cUsageIdentifier', wintypes.DWORD),
                    ('rgpszUsageIdentifier', ctypes.c_void_p)]
    crypt32 = ctypes.WinDLL('crypt32')
    crypt32.CertCreateCertificateContext.restype = ctypes.c_void_p
    crypt32.CertCreateCertificateContext.argtypes = [wintypes.DWORD, ctypes.c_char_p, wintypes.DWORD]
    crypt32.CertGetCertificateChain.restype = wintypes.BOOL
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
        if not crypt32.CertGetCertificateChain(None, cert, None, None, ctypes.byref(para), 0, None,
                                               ctypes.byref(chain)) or not chain.value:
            return False
        try:
            # CERT_CHAIN_CONTEXT: cbSize, then TrustStatus.dwErrorStatus.
            status = ctypes.cast(chain, ctypes.POINTER(wintypes.DWORD * 2)).contents[1]
            return not status & UNTRUSTED
        finally:
            crypt32.CertFreeCertificateChain(chain)
    finally:
        crypt32.CertFreeCertificateContext(cert)
