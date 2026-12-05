"""Error text that is safe in a log players send around: the kind of error and its number, never its message. A
message from the network or TLS stack can hold a host name or address in any form (a reason phrase, a certificate
mismatch, a resolver error), so redacting known addresses is not enough. Used by the Android asset fetches, the
PC asset mirror and the data server download. Ships in ECReawakened.zip, whose CI check refuses any file that names
the download modules, so this file never names them."""
import os
import socket
import ssl

# OpenSSL reason codes worth keeping. Listed, not matched by pattern, so no other text can pass as one.
SSL_REASONS = frozenset((
    'CERTIFICATE_VERIFY_FAILED', 'WRONG_VERSION_NUMBER', 'UNEXPECTED_EOF_WHILE_READING', 'HTTP_REQUEST',
    'UNSUPPORTED_PROTOCOL', 'NO_PROTOCOLS_AVAILABLE', 'NO_SHARED_CIPHER', 'SSLV3_ALERT_HANDSHAKE_FAILURE',
    'SSLV3_ALERT_BAD_CERTIFICATE', 'SSLV3_ALERT_CERTIFICATE_UNKNOWN', 'TLSV1_ALERT_UNKNOWN_CA',
    'TLSV1_ALERT_PROTOCOL_VERSION', 'TLSV1_ALERT_INTERNAL_ERROR', 'TLSV1_UNRECOGNIZED_NAME',
    'RECORD_LAYER_FAILURE', 'BAD_RECORD_MAC', 'DH_KEY_TOO_SMALL', 'EE_KEY_TOO_SMALL', 'CA_MD_TOO_WEAK',
    'APPLICATION_DATA_AFTER_CLOSE_NOTIFY', 'DECRYPTION_FAILED_OR_BAD_RECORD_MAC', 'PACKET_LENGTH_TOO_LONG',
))


def error_kind(error):
    """'ConnectionRefusedError 111 (Connection refused)', 'URLError/gaierror -2', 'SSLCertVerificationError 1
    CERTIFICATE_VERIFY_FAILED (verify code 62)', 'RemoteDisconnected', ..."""
    name = type(error).__name__
    reason = getattr(error, 'reason', None)        # urllib wraps the real error
    if isinstance(reason, BaseException):
        error, name = reason, f'{name}/{type(reason).__name__}'
    number = getattr(error, 'errno', None)
    if isinstance(error, ssl.SSLError):            # OpenSSL's numbers and codes, not the system's
        code = getattr(error, 'reason', None)
        verify = getattr(error, 'verify_code', None)       # X509_V_ERR_*: why a certificate was refused
        return ''.join((name, f' {number}' if isinstance(number, int) else '',
                        f' {code}' if isinstance(code, str) and code in SSL_REASONS else '',
                        f' (verify code {verify})' if isinstance(verify, int) else ''))
    if isinstance(number, int) and number > 0 and not isinstance(error, socket.gaierror):
        return f'{name} {number} ({os.strerror(number)})'
    if isinstance(number, int):
        return f'{name} {number}'
    code = getattr(error, 'code', None)            # HTTPError: its status
    return f'{name} {code}' if isinstance(code, int) else name
