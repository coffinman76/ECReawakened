"""The Mobile Edition's engine hooks (see engine/edition.py): serving phones on this PC's network.

  - one CA for phones to install (mobile/certs.py) and the phone setup page at https://<this PC>/reawakened/
    (mobile/phonesetup.py), with this PC's public CA certificate and the FF7EC Reawakened app from mobile/phone/
  - DNS-over-HTTPS for iPhones and iPads (mobile/doh.py)
  - the official phone asset lists from mobile/optional/, installed where a phone platform has none (the repository's
    gameassets/fileindex/android and ios lists, copied there by the CI and the Mac builder)
  - files this PC lacks fetched by MD5 from a data server the player supplies: through the access key saved in
    data-access.json when there is one (engine/data_access.py and engine/remote_data.py, as the Pro launcher), otherwise
    from the address typed or loaded from cdn-key.txt (mobile/cdn.py); Reawakened names no data server
  - the phones' ad-paid gacha banners and "watch an ad for crystals" offer hidden, as there are no ads offline

None of this ships in ECReawakened.zip.
"""
import hashlib
import os
import threading
import time
import uuid
from pathlib import Path

from mobile import cdn, certs, doh

FOLDER = Path(__file__).resolve().parent
HOME = os.environ.get("EC_HOME") or os.getcwd()
# This PC's public CA certificate, served by LAN address to the FF7EC Reawakened phone app (never the key). The second
# path is what app 1.0 asks for (from when there were two CAs); it gets the same certificate.
PUBLIC_CERTS = {"/reawakened/certs/ca.cer": "ca.cer", "/reawakened/certs/sdk-ca.cer": "ca.cer"}
# Octo platform ids of the phone clients: Android, iOS, and the iOS staging id an older default used (catalogs.py).
MOBILE_IDS = ("223173179", "123173179", "123173170")
BUNDLED = {'android': 'android-index.pb', 'ios': 'ios-index.pb'}
ENDED = 620009999001          # condition set masterdata_patches adds: ended long ago
AD_PAYMENT = 6                # m_gacha_step col 4, the game's GachaConsumptionType_Advertisement


# --- certificates -------------------------------------------------------------------------------------------------

def certificates(folder, hosts, log, system_setup):
    ca, crt, key, replaced = certs.ensure(folder, hosts)
    if replaced:
        log.info('certificates: made one new certificate for this PC in place of %d older ones; phones set up before '
                 'need it installed again (phone setup page)', len(replaced))
    if system_setup:
        for thumbprint, ok in certs.untrust(replaced):
            if not ok: log.error('certificates: could not remove the replaced certificate %s', thumbprint)
    return (ca,), crt, key, folder


def certificate_files():
    return ['certs/ca.cer']


def ready(log, addresses):
    for address in addresses:
        log.info('phone setup: open https://%s/reawakened/ on the phone (accept the warning)', address)


# --- asset lists --------------------------------------------------------------------------------------------------

def use_bundled_where_missing(root):
    """Install the official phone asset list shipped in mobile/optional/ (file names and checksums only, no game files)
    for each phone platform that has no list yet, so phones can download their files without setup. A list the player
    imported themselves is never replaced. -> the platforms installed now."""
    from engine.catalogs import ingest
    root = Path(root)
    done = []
    for platform, name in BUNDLED.items():
        source = FOLDER / 'optional' / name
        if source.is_file() and not any((root / 'gameassets' / 'fileindex' / platform).glob('*/catalog.pb')):
            ingest(platform, source, root)
            done.append(platform)
    return done


def prepare(log):
    try:
        for platform in use_bundled_where_missing(HOME):
            log.info("phones: installed the bundled %s asset list", platform)
    except Exception as e: log.error("phones: bundled asset list not installed (%r)", e)
    access = _access()
    if access is not None:
        access.start()           # signed in before the first file is needed
        log.info("files: data server on (access key; address not logged)")
        return
    found = cdn.current(HOME)
    log.info("files: data server %s", f"on ({found['cdn_source']}; address not logged)" if found['cdn_host']
             else 'off (no data server address)')


# --- the access key -----------------------------------------------------------------------------------------------

_signed = {}                     # 'saved': data-access.json as read, 'access': its Access, for this server run
_signed_lock = threading.Lock()


def _access():
    """The sign-in (engine/data_access.py Access) for the access key saved in data-access.json, or None without one.
    Read once a server run (the launcher says to restart after a change); one sign-in, renewed in the background."""
    from engine import data_access
    with _signed_lock:
        if 'saved' not in _signed:
            _signed['saved'] = data_access.load(HOME)
            _signed['access'] = (data_access.Access(_signed['saved']['server'], _signed['saved']['key'])
                                 if _signed['saved'] else None)
        return _signed['access']


def _signed_blob(access, md5):
    """(bytes or None, problem or None): the file by MD5 from the access key's data server, for the installed game
    data's edition. The problem leaves out the key, the token and every address. A 403 is handled as in every
    launcher (data_access.Access.refused(): one renewal for the requests refused together, then a pause)."""
    from engine import data_access, remote_data
    region = data_access.installed_region(HOME) or _signed['saved'].get('region') or 'gl'
    try:
        return remote_data.DataServer(access=access, region=region).blob(md5), None
    except remote_data.DataServerError as error:
        return None, data_access.scrub(error)


def asset_list(handler, parts):
    """A phone that already holds an asset index, with none imported here for its platform: it is told its own
    revision is current (each install's revision differs), so it plays from what it has."""
    if parts[2] in MOBILE_IDS and parts[:2] == ['v1', 'list'] and len(parts) == 4 \
            and parts[3].isdecimal() and int(parts[3]) > 0:
        from engine.net import _varint
        handler._note('LIST', f'phone r{parts[3]}; no local index, up to date')
        handler._send(200, {"Content-Type": "application/x-protobuf"}, b'\x08' + _varint(int(parts[3])))
        return True
    return False


# --- requests -----------------------------------------------------------------------------------------------------

def route(handler, host, path, body):
    from engine.net import HOSTS
    if host == doh.DOH_HOST and path == doh.DOH_PATH:
        # DNS-over-HTTPS for iPhones/iPads using this PC's profile: the game's names -> this PC.
        query = doh.query_from_request(handler.command, handler.path, body)
        reply, name, local = doh.answer(query, handler.connection.getsockname()[0])
        handler._note("DNS", f"{name} -> {'this PC' if local else 'forwarded'}")
        if reply is None: handler._send(502, {}, b"")
        else: handler._send(200, {"Content-Type": "application/dns-message"}, reply)
        return True
    if host in HOSTS:
        return False
    if path in PUBLIC_CERTS:
        with open(os.path.join(HOME, "certs", PUBLIC_CERTS[path]), "rb") as f: cert = f.read()
        handler._note("CERT", PUBLIC_CERTS[path])
        handler._send(200, {"Content-Type": "application/x-x509-ca-cert"}, cert)
        return True
    if path == "/reawakened" or path.startswith("/reawakened/"):
        _phone_setup(handler, path)
        return True
    return False


def _phone_setup(handler, path):
    """The phone setup page (mobile/phonesetup.py) and what it offers: the iOS profile and the Android app."""
    from mobile import phonesetup
    address = phonesetup.address_for(handler.path, handler.connection.getsockname()[0])
    if path in ("/reawakened", "/reawakened/"):
        handler._note("SETUP", "page")
        return handler._send(200, {"Content-Type": "text/html; charset=utf-8"},
                             phonesetup.page(HOME, address, handler.data.registry))
    if path == "/reawakened/ios.mobileconfig":
        handler._note("SETUP", f"iOS profile for {address}")
        return handler._send(200, {"Content-Type": "application/x-apple-aspen-config",
                                   "Content-Disposition": 'attachment; filename="Reawakened.mobileconfig"'},
                             phonesetup.ios_profile(HOME, address))
    if path == "/reawakened/android.apk":
        apk = phonesetup.android_app(HOME)
        if apk:
            handler._note("SETUP", "Android app")
            with open(apk, "rb") as f: data = f.read()
            return handler._send(200, {"Content-Type": "application/vnd.android.package-archive",
                                       "Content-Disposition": 'attachment; filename="FF7EC-Reawakened.apk"'}, data)
    return handler._send(404, {}, b"")


def missing_file(handler, obj, md5, target):
    """Only with an access key or a data server address the player gave: fetch a file this PC lacks (by MD5; from an
    address, also by object name from an older CDN), check it against the list's MD5 and keep it in the by-MD5 store
    for next time. The access key wins over an address, as in the other launchers."""
    misses = type(handler)._miss
    access = _access()
    host = '' if access is not None else cdn.current(HOME)['cdn_host']
    if (access is None and not host) or time.time() - misses.get(obj, 0) <= 600:
        return False
    problem = None
    if access is not None:
        data, problem = _signed_blob(access, md5)
    else:
        data = cdn.fetch(obj, host, md5=md5)
    if data is not None and hashlib.md5(data).hexdigest() == md5:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        tmp = f"{target}.{uuid.uuid4().hex}.part"
        with open(tmp, "wb") as h: h.write(data)
        os.replace(tmp, target)
        handler._note("CDN", f"{len(data)}B from the data server{' (access key)' if access else ''}, kept by MD5")
        handler._send(200, {"Content-Type": "application/octet-stream"}, data)
        return True
    if handler.data.source:
        return False             # the core's LAN source gets a try next
    if problem is None:          # an access or connection problem is not remembered as a missing file: it may pass
        misses[obj] = time.time()
    handler._note("MISSING", f"{obj}: " + (problem or
                  f"the data server gave {'nothing' if data is None else 'a file with the wrong md5'}"))
    handler._send(404, {}, b"")
    return True


# --- MasterData ---------------------------------------------------------------------------------------------------

def patch_recipe(recipe):
    """m_advertisement is rebuilt too, so the crystal offer can be taken out of it."""
    recipe['tables'].setdefault('m_advertisement', {'key_columns': [0], 'cells': []})


def patch_tables(tables, source):
    """Phones offer a 10-draw for watching an ad (banners whose steps are paid by an ad) and crystals for watching
    one (m_advertisement). There are no ads to watch offline, so those banners end and the crystal offer goes."""
    groups = {row[0]: row[1] for row in source('m_gacha_step_group')}
    ads = {groups.get(step[3]) for step in source('m_gacha_step') if len(step) > 4 and step[4] == AD_PAYMENT}
    for row in tables.get('m_gacha', []):
        if row[0] in ads:
            row[3] = ENDED
    if 'm_advertisement' in tables:
        tables['m_advertisement'].clear()


# --- commands -----------------------------------------------------------------------------------------------------

USAGE = """
    python -m engine.cli phone-settings [--client-cache on|off] [--cdn-host <address>|""] [--cdn-key <file>]
                                          show or change where phones' files come from (restart after)
    python -m engine.cli use-bundled-index android|ios
                                          install a bundled phone asset list over an existing one (done automatically where none)
"""


def command(a, out):
    def option(name, default):
        return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default
    if a[0] == 'phone-settings':
        from engine.catalogs import save_settings, settings
        changes = {}
        if '--client-cache' in a: changes['steam_cache'] = {'on': True, 'off': False}.get(option('--client-cache', ''), '?')
        try:
            if '--cdn-key' in a:
                cdn.install_key(HOME, option('--cdn-key', ''))
            if '--cdn-host' in a:
                cdn.save(HOME, option('--cdn-host', ''))
            current = save_settings(HOME, **changes) if changes else settings(HOME)
        except (OSError, ValueError) as error:
            out(ok=False, error=str(error)); return True
        out(ok=True, restart_needed=bool(changes) or '--cdn-host' in a or '--cdn-key' in a, **current, **cdn.current(HOME))
        return True
    if a[0] == 'use-bundled-index' and len(a) == 2:
        # The official phone asset index shipped in mobile/optional/ (file names and checksums only, no game files).
        # The server installs it by itself where a platform has none; this installs it over a list imported before.
        from engine.catalogs import ingest
        if a[1] not in BUNDLED: raise ValueError('Bundled indexes: ' + ', '.join(BUNDLED))
        out(ok=True, **ingest(a[1], FOLDER / 'optional' / BUNDLED[a[1]], HOME))
        return True
    return False
