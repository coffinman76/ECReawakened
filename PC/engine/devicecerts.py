"""One CA per device, limited to the game's ffviiec.com hosts and the mobile SDK host, signing this server's two
certificates (server.crt for the game's hosts, sdk-server.crt for the SDK host, picked by SNI in
engine/offline_sdk.tls_context). Made on the device on first use, kept there and never shipped, so no two installs
share a key. Used by the Mobile Edition's PC (mobile/certs.py, whose phones install the CA) and by ECR Android (the
phone's own CA, built into the player's game by its patcher). A folder that holds Reawakened's two CAs (one per
domain) has them replaced by this one; the caller is told their thumbprints."""
import datetime, hashlib, os

from engine.certs import _current, _x509


def _thumbprint(cert):
    """SHA-1 thumbprint as Windows' certificate store names it."""
    _, _, _, serialization, _ = _x509()
    return hashlib.sha1(cert.public_bytes(serialization.Encoding.DER)).hexdigest().upper()


def _permitted(cert):
    x509 = _x509()[0]
    try:
        constraints = cert.extensions.get_extension_for_class(x509.NameConstraints).value
        return {n.value for n in constraints.permitted_subtrees or []}
    except x509.ExtensionNotFound:
        return set()


def _ca(folder, title, permitted):
    """ca.pem (CA certificate and key) and its public ca.cer, made once, limited to the `permitted` domains. A CA
    limited to other domains (an older build's) is replaced, and so is an older build's separate SDK CA.
    -> (ca certificate, ca.pem bytes, thumbprints of the CAs replaced)"""
    x509, NameOID, hashes, serialization, rsa = _x509()
    os.makedirs(folder, exist_ok=True)
    ca_pem, ca_cer = os.path.join(folder, "ca.pem"), os.path.join(folder, "ca.cer")
    now = datetime.datetime.now(datetime.timezone.utc)
    replaced = []
    if os.path.isfile(ca_pem):
        old = x509.load_pem_x509_certificate(open(ca_pem, "rb").read())
        if _permitted(old) != set(permitted):
            replaced.append(_thumbprint(old))
            os.remove(ca_pem)
    for name in ("sdk-ca.pem", "sdk-ca.cer"):   # an older build's separate SDK CA
        f = os.path.join(folder, name)
        if os.path.isfile(f):
            if name == "sdk-ca.pem":
                replaced.append(_thumbprint(x509.load_pem_x509_certificate(open(f, "rb").read())))
            os.remove(f)
    if not os.path.isfile(ca_pem):   # first start, a replaced CA, or certs/ still holds an older fixed certificate
        k = rsa.generate_private_key(65537, 2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, title)])
        c = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key())
             .serial_number(x509.random_serial_number())
             .not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + datetime.timedelta(days=36500))
             .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
             .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
             .add_extension(x509.NameConstraints(permitted_subtrees=[x509.DNSName(d) for d in permitted], excluded_subtrees=None), critical=False)
             .add_extension(x509.SubjectKeyIdentifier.from_public_key(k.public_key()), critical=False)
             .sign(k, hashes.SHA256()))
        pem = c.public_bytes(serialization.Encoding.PEM)
        with open(ca_pem, "wb") as file:
            file.write(pem + k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
                                             serialization.NoEncryption()))
        with open(ca_cer, "wb") as file: file.write(pem)
    raw = open(ca_pem, "rb").read()
    return x509.load_pem_x509_certificate(raw), raw, replaced


def _issue(folder, prefix, ca, ca_raw, hosts, ec=False):
    """A server certificate for `hosts` signed by the CA, made again when the CA is new, a host is missing or it
    ends within RENEW; an EC P-256 key with ec. -> (<prefix>server.crt, <prefix>server.key)"""
    x509, NameOID, hashes, serialization, rsa = _x509()
    crt, key = (os.path.join(folder, prefix + n) for n in ("server.crt", "server.key"))
    now = datetime.datetime.now(datetime.timezone.utc)
    if not (os.path.isfile(key) and _current(crt, ca, hosts, now)):
        ck = serialization.load_pem_private_key(ca_raw, password=None)
        if ec:
            from cryptography.hazmat.primitives.asymmetric import ec as curves
            k = curves.generate_private_key(curves.SECP256R1())
        else:
            k = rsa.generate_private_key(65537, 2048)
        c = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, hosts[0])]))
             .issuer_name(ca.subject).public_key(k.public_key()).serial_number(x509.random_serial_number())
             .not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + datetime.timedelta(days=800))
             .add_extension(x509.SubjectAlternativeName([x509.DNSName(h) for h in hosts]), critical=False)
             .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
             .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
             .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca.public_key()), critical=False)
             .sign(ck, hashes.SHA256()))
        with open(crt, "wb") as file:
            file.write(c.public_bytes(serialization.Encoding.PEM) + ca.public_bytes(serialization.Encoding.PEM))
        with open(key, "wb") as file:
            file.write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
                                       serialization.NoEncryption()))
    return crt, key


def permitted():
    """The names the CA may vouch for. Never change this in an update: _ca makes a new CA when the list differs, and
    every phone patched to trust the old one would have to be patched again (tests pin it)."""
    from engine.offline_sdk import SDK_HOST
    return ["ffviiec.com", SDK_HOST]


def ensure(folder, hosts, title="Ever Crisis Reawakened (this PC)"):
    """This device's CA (limited to ffviiec.com and the SDK host), a server certificate for `hosts` and one for the
    SDK host (sdk-server.crt/.key, picked by SNI in offline_sdk.tls_context).
    -> (ca.cer, server.crt, server.key, thumbprints of older CAs it replaced)"""
    from engine.offline_sdk import SDK_HOST
    ca, raw, replaced = _ca(folder, title, permitted())
    crt, key = _issue(folder, "", ca, raw, list(hosts) + ["*.app.gl.ffviiec.com"])
    _issue(folder, "sdk-", ca, raw, [SDK_HOST])
    return os.path.join(folder, "ca.cer"), crt, key, replaced


def ensure_ec(folder, hosts, title="Ever Crisis Reawakened (this PC)"):
    """For Detailed logging's EC start-up test (engine/net.py startup_test): ec-server.crt/.key, the same hosts as
    server.crt with an EC P-256 key, signed by the same CA, so a game patched for this CA needs nothing new."""
    ca, raw, _ = _ca(folder, title, permitted())
    return _issue(folder, "ec-", ca, raw, list(hosts) + ["*.app.gl.ffviiec.com"], ec=True)
