"""HTTPS service for the game's hostnames, available to this PC and its LAN."""
import base64, hashlib, json, logging, os, random, re, socket, ssl, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from engine import edition, storage
from engine import responses
from engine.offline_sdk import SDK_HOST, initialization_response, tls_context

HOME = os.environ.get("EC_HOME") or os.getcwd()
log = logging.getLogger("svc")

HOSTS = ["game-q74z3cyn.app.gl.ffviiec.com", "resources-api-c9ps53g2.app.gl.ffviiec.com",
         "resources-data-w6d4k7cz.app.gl.ffviiec.com", "client-masterdata-c9ps53g2.app.gl.ffviiec.com",
         "chat-pd381ne.app.gl.ffviiec.com", "webview-w62j4u3y.app.gl.ffviiec.com",
         # the Japan edition's servers, and the region pings both editions measure before connecting
         "game-d92afpwh.app.jp.ffviiec.com", "resources-api-y8i69z4b.app.jp.ffviiec.com",
         "client-masterdata-r7jquwfi.app.jp.ffviiec.com", "resources-data-u8hrp32d.app.jp.ffviiec.com",
         "us-ping-q8fbjkd2.app.gl.ffviiec.com", "ap-ping-y8tnhkau.app.gl.ffviiec.com", "eu-ping-d73ema8f.app.gl.ffviiec.com"]
# Names the game calls that are not its servers: its built-in crash reporter (Bugsnag, on the publisher's account)
# asks for these on every launch. While the service runs they get a hosts line to 0.0.0.0, so the game cannot reach them.
BLOCKED = ["sessions.bugsnag.com", "notify.bugsnag.com"]
MAX_BODY = 8 << 20
NOT_HERE = "Co-op isn't available when playing locally."

# The game stops at "End of Service Notice" instead of logging in once its clock reaches a time fixed in its own code
# (1791352799000 = 2026-10-07 05:59:59 UTC). Its clock is the X-Server-Time of the last API reply plus the time
# since, and the reply it holds when it looks is the one to /api/check. That reply is given a time one day earlier;
# all the others get the real time.
GAME_STOPS_AT = 1791352799000
CHECK_CLOCK = GAME_STOPS_AT - 24 * 3600 * 1000

def reply_clock(path):
    real = int(time.time() * 1000)
    return min(real, CHECK_CLOCK) if path == "/api/check" else real


def p(*parts): return storage.path(*parts, root=HOME)


class Data:
    """Everything read from disk once at start."""
    def __init__(self):
        from engine import optional_costumes, masterdata_patches, restored, startup_timing
        from engine.catalogs import remember_served
        before = optional_costumes.fallback_version(HOME)
        native, restored_ids = self._load()
        if optional_costumes.fallback_version(HOME) != before:
            # An overlay or a last-moment list change was detected while catalogs
            # were built. Rebuild both sides before any server can answer a call.
            with startup_timing.stage('live_data_again') as stage:      # an outfit fell back while the lists were made
                stage.outcome('rebuilt' if masterdata_patches.ensure_live_data(HOME) else 'kept')
            from engine import rules
            rules.MD.clear()
            rules._MDX.clear()
            native, restored_ids = self._load()
        with startup_timing.stage('catalog_revisions'):
            try:
                self.registry = restored.track_revisions(self.registry, HOME, native, restored_ids)
            except OSError as error:
                path = error.filename or p('gameassets', 'optional-content.lock')
                raise restored.RevisionError(f'Could not access "{path}" while refreshing the asset catalog. '
                                             'Close any app using it or wait for syncing, then start ECR again.') from error
            except ValueError as error:
                raise restored.RevisionError(f'Could not refresh the asset catalog. {error}') from error
            try:    # so a copy the game saves of one of these is not taken for a new list
                remember_served(HOME, self.registry, native)
            except (OSError, storage.LockBusy) as e: log.warning('asset index: served lists not noted (%r)', e)
        steam = next((c for c in self.registry.catalogs.values() if c.platform == 'steam'), None)
        self.assets = steam.data if steam else b''
        self.md5 = self.registry.objects
        self.rev, self.asset_url = (steam.revision, steam.url_format.encode()) if steam else (0, b'')

    def _load(self):
        from engine import restored, startup_timing
        timed = startup_timing.stage
        from engine import wire as P
        self.P = P
        live = p("gamedata", "live")
        from engine import masterdata_patches
        with timed('table_paths') as stage:
            with masterdata_patches.live_lock(HOME):      # the three files of one live folder, not of two
                masterdata_patches.patiently_read(lambda: self._read_live(live))
            stage.note(paths=len(self.paths or ()))
        with timed('seasons'): self._load_seasons()
        with timed('store_migration'): self._migrate_store()
        with timed('edition_prepare'): edition.call('prepare', log)
        from engine.catalogs import load, settings, _read_catalog
        with timed('native_lists') as stage:
            before = _read_catalog.cache_info()
            self.registry = load(HOME)
            after = _read_catalog.cache_info()
            stage.note(lists=len(self.registry.catalogs), bytes=sum(len(c.data) for c in self.registry.catalogs.values()),
                       read=after.misses - before.misses, kept=after.hits - before.hits)
        for other, why in self.registry.ignored:
            log.warning('asset index: %s r%s not used: %s (%s)', other.catalog.platform, other.revision, why, other.path)
        for path, error in self.registry.failed:
            log.error('asset index: %s could not be read and is not used (%r)', path, error)
        for platform, error in self.registry.unusable.items():
            log.error('asset index: no list for %s games. %s', platform, error)
        native = {ident: catalog.revision for ident, catalog in self.registry.catalogs.items()}
        with timed('story_titles'):
            try:    # Story titles and Daily Shop art, built from the native UI bundles
                from engine import masterdata_patches, storyart
                recipe, copies = masterdata_patches.story_titles(HOME, after_live_data=True)
                self.registry = storyart.extend(self.registry, HOME, recipe, copies, log)
            except Exception as e: log.error("story/shop artwork: asset lists left as they were (%r)", e)
        before_restoring = self.registry.catalogs
        with timed('restored_files'):
            try:    # files the publisher pulled, from saved copies in gameassets/restored
                self.registry = restored.extend(self.registry, HOME, log)
            except Exception as e: log.error("restored files: asset lists left as they were (%r)", e)
        restored_ids = {ident for ident, catalog in self.registry.catalogs.items()
                        if catalog is not before_restoring[ident]}
        del before_restoring
        from engine import optional_costumes
        with timed('outfit_lists'):
            self.registry = optional_costumes.extend(self.registry, HOME, log)
        from engine import kh_buster_sword
        with timed('weapon_lists'):          # every weapon in one pass over each list
            self.registry = kh_buster_sword.extend_all(self.registry, HOME, log)
        self.settings = settings(HOME)
        log.info("files: client cache %s", 'on' if self.settings['steam_cache'] else 'off')
        if not self.registry.catalogs:
            log.info('No asset index imported; running without local Octo asset serving.')
        try:
            with open(p("gamedata", "source.txt"), encoding="utf-8") as source:
                self.source = source.read().strip().rstrip("/") or None
        except OSError: self.source = None
        with timed('responses'):
            self.responses = responses.ServiceResponses(HOME, self.paths[self.catalog])
        log.info("data: generated API responses, %d table paths, catalog %s", len(self.paths), self.catalog)
        return native, restored_ids

    def _read_live(self, live):
        with open(os.path.join(live, "x-master-path.txt"), encoding="utf-8") as source:
            self.catalog = source.read().strip()
        lp = os.path.join(live, "x-master-language-path.txt")
        with open(lp if os.path.isfile(lp) else p("gamedata", "language-path.txt"), encoding="utf-8") as source:
            self.language = source.read().strip()
        self.languages = {'en': self.language}
        self.paths = self._paths(live)

    def _load_seasons(self):
        try:    # an old season pass, guild battle or farm visitor picked in the window: their tables and a catalog naming them (engine\seasons.py)
            from engine import seasons
            sid, gid, vid = seasons.chosen(HOME), seasons.chosen_guild_battle(HOME), seasons.chosen_farm_visitor(HOME)
            if vid:
                try: seasons._farm_cells(HOME, vid)
                except Exception as e: log.error("chocobo farm visitor %d: not shown (%r); the farm keeps its own", vid, e); vid = 0
            if sid or gid or vid:
                self.catalog, extra = seasons.build(HOME, sid, gid, vid); self.paths.update(extra)
                if sid: log.info("season pass %d: open", sid)
                if gid: log.info("guild battle %d: open for mock battles", gid)
                if vid: log.info("chocobo farm visitor %d: shown", vid)
        except Exception as e: log.error("season pass / guild battle / farm visitor: not opened (%r); the game shows none", e)

    def _migrate_store(self):
        from engine.files import migrate_store
        try:
            moved = migrate_store(HOME)
            if moved: log.info("files: moved %d saved files into the shared store (gameassets/blobs/by-md5)", moved)
        except Exception as e: log.error("files: saved files not moved (%r)", e)

    def _paths(self, live):
        stock = p("gamedata", "stock"); m = {}
        with open(p("gamedata", "catalog-path.txt"), encoding="utf-8") as source:
            m[source.read().strip()] = os.path.join(stock, "catalog.enc")
        with open(os.path.join(stock, "catalog.json"), encoding="utf-8") as source:
            tables = json.load(source)["tables"]
        for t in tables:
            m[t["path"]] = os.path.join(stock, "tables", t["table"] + ".enc")
        lc = p('gamedata', 'stock', 'language_catalog.json')
        if os.path.isfile(lc):
            with open(p("gamedata", "language-path.txt"), encoding="utf-8") as source:
                m[source.read().strip()] = p('gamedata', 'stock', 'language_catalog.enc')
            with open(lc, encoding="utf-8") as source:
                files = json.load(source)["files"]
            for t in files:
                m[t["path"]] = p('gamedata', 'stock', 'language', t["name"] + '.enc')
        japanese = p('gameassets', 'language', 'stock', 'ja')
        japanese_path = p('gameassets', 'language', 'language-path-ja.txt')
        if os.path.isfile(japanese_path) and os.path.isfile(os.path.join(japanese, 'language_catalog.json')):
            with open(japanese_path, encoding='utf-8') as source:
                reference = source.read().strip()
            self.languages['ja'] = reference
            m[reference] = os.path.join(japanese, 'language_catalog.enc')
            with open(os.path.join(japanese, 'language_catalog.json'), encoding='utf-8') as source:
                for entry in json.load(source)['files']:
                    m[entry['path']] = os.path.join(japanese, 'language', entry['name'] + '.enc')
        with open(os.path.join(live, "served_paths.json"), encoding="utf-8") as source:
            served_paths = json.load(source)
        for k, v in served_paths.items():
            m[k] = p('gamedata', 'live', *v.replace('\\', '/').split('/'))
        return m


def _pb_fields(b):
    """(field, value) pairs of one protobuf message: varints as int, length-delimited as bytes, fixed as bytes."""
    i, out = 0, []
    while i < len(b):
        k, i = _varint_at(b, i); f, w = k >> 3, k & 7
        if w == 0: v, i = _varint_at(b, i); out.append((f, v))
        elif w == 2: n, i = _varint_at(b, i); out.append((f, b[i:i + n])); i += n
        elif w == 1: out.append((f, b[i:i + 8])); i += 8
        elif w == 5: out.append((f, b[i:i + 4])); i += 4
        else: raise ValueError(f"wire type {w}")
    return out


def _varint_at(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 0x7F) << s; s += 7
        if not c & 0x80: return r, i


def asset_md5s(raw):
    """object name -> md5 for every entry of the asset list (fields 2 and 4 hold entries; 10 md5, 11 object)."""
    out = {}
    for f, v in _pb_fields(raw):
        if f in (2, 4):
            d = dict(_pb_fields(v))
            if 10 in d and 11 in d: out[d[11].decode()] = d[10].decode()
    return out


def asset_head(raw):
    """(revision, download address pattern) of the asset list: its fields 1 and 5."""
    rev, url = 0, b""
    for f, v in _pb_fields(raw):
        if f == 1 and isinstance(v, int): rev = v
        elif f == 5 and isinstance(v, bytes): url = v
    return rev, url


def _varint(n):
    out = b""
    while True:
        b = n & 0x7F; n >>= 7
        if n: out += bytes([b | 0x80])
        else: return out + bytes([b])


class Saves:
    """Accounts in saves/<player id>/. One is 'active': the game plays that one, whatever id it holds."""
    def __init__(self, data):
        from engine import vault
        self.vault = vault; self.data = data
        self.root = p("saves"); os.makedirs(self.root, exist_ok=True)
        self.open = {}; self.lock = threading.RLock(); self.names = {}

    def active(self):
        try: return open(os.path.join(self.root, "active.txt")).read().strip() or None
        except FileNotFoundError: return None

    def set_active(self, uid):
        open(os.path.join(self.root, "active.txt"), "w").write(str(uid))

    def exists(self, uid): return os.path.isfile(os.path.join(self.root, str(uid), "info.json"))

    # The account each game id last had its title screen from (served.json). The game keeps its own copy of where it
    # was (Story, unfinished battles, features opened) and signs in with the id it remembers, while ECR swaps in the
    # account picked here. After a switch, a new account or a removal, that copy belongs to another account: a new
    # account after one that had played Chapter 1 showed a Story screen with nothing to tap (Android, 2026-12-22).
    # So the next sign-in says is_device_change, and the game's title screen rebuilds its copy from this account
    # (TitleSceneBehaviour SetLocalSaveParameterAsync), as when an account moves to another phone.
    def _served_file(self): return os.path.join(self.root, "served.json")

    def _served(self):
        try:
            with open(self._served_file(), encoding="utf-8") as f: served = json.loads(f.read())
            return served if isinstance(served, dict) else {}
        except (OSError, ValueError): return {}

    def changed_since_title(self, game_uid, uid):
        """True unless this game id last had its title screen from this account (also when nothing is noted yet)."""
        return self._served().get(str(game_uid)) != str(uid)

    def note_title(self, game_uid, uid):
        with self.lock:
            served = self._served()
            if served.get(str(game_uid)) == str(uid): return
            served[str(game_uid)] = str(uid)
            tmp = self._served_file() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f: f.write(json.dumps(served))
            os.replace(tmp, self._served_file())

    def listing(self):
        out = []
        for d in sorted(os.listdir(self.root)):
            f = os.path.join(self.root, d, "info.json")
            if os.path.isfile(f):
                i = json.load(open(f)); out.append((d, i.get("name") or "", i.get("origin") or ""))
        return out

    def get(self, uid):
        with self.lock:
            st = self.open.get(uid)
            if st is None:
                folder = os.path.join(self.root, uid)
                if not self.exists(uid):
                    self.vault.create_account(folder, uid, "new")
                    log.info("new account %s", uid)
                st = self.vault.State.load(folder); self.open[uid] = st
            return st

    def note_name(self, uid, st):
        """Keep info.json's name (the launcher's account list) in step with the name set in game."""
        rows = list(st.tables.get("user_profile_list", {}).values())
        name = rows[0].name if rows else ""
        if not name or self.names.get(uid) == name: return
        f = os.path.join(self.root, str(uid), "info.json")
        try:
            i = json.load(open(f))
            if i.get("name") != name:
                i["name"] = name; json.dump(i, open(f + ".tmp", "w"), indent=1); os.replace(f + ".tmp", f)
            self.names[uid] = name
        except Exception as e: log.warning("name for %s not saved: %r", uid, e)

    def forget(self, uid):
        with self.lock:
            st = self.open.pop(uid, None)
            if st is not None and getattr(st, "_conn", None) is not None:
                try: st._conn.close()
                except Exception: pass


# The game hung up before the answer went out (it left the screen, or stopped waiting on a call that holds, like the
# guild chat check). Nothing went wrong on this side, so it is noted and not treated as an error.
GONE = (ssl.SSLEOFError, ssl.SSLZeroReturnError, BrokenPipeError, ConnectionResetError, ConnectionAbortedError)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 300
    # On a phone, how long a connection that has just served a MasterData table may then sit idle. The game opens a
    # connection for each table at start-up (about 530 at once) and mostly never uses it again, and each one kept
    # open holds a thread: at 300 s a slow phone carried 500 to 600 parked threads through its hardest minutes. The
    # game opens a new connection if it does come back later, as for any server that closes idle ones.
    # It is the wait for the next request's first byte only (_await_request): once a request has begun, its header
    # and body reads and its answer's writes run under the normal `timeout` again.
    TABLE_IDLE = 30
    data: Data = None; saves: Saves = None; rules = None; codec = None; tokens = {}
    integrate_steam = True

    def log_message(self, *a): pass

    def _send(self, status, headers, body):
        began = time.monotonic()
        if getattr(self, "_sending", None) is None: self._sending, self._cpu_sending = began, time.thread_time()   # TIMING
        self.send_response(status)
        for k, v in headers.items(): self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
        self._written = getattr(self, "_written", 0) + len(body); self._write_s = getattr(self, "_write_s", 0.0) + time.monotonic() - began
        self._sent, self._cpu_sent = time.monotonic(), time.thread_time()       # TIMING: the answer's last write

    def _note(self, what, extra=""):
        log.info("%-8s %-20s %s %s [%.0f ms]", what, self.headers.get("Host", "?").split(".")[0],
                 self.path.split("?")[0], extra, (time.perf_counter() - self._t0) * 1000)

    # Calls this service could not really answer (refused co-op, no handler, a handler that failed, an
    # unknown host) are kept in logs/gaps, one file per call: how often, when, and the last few requests decoded, so
    # Save logs carries them and what the game asked for can be looked into later.
    GAP_SAMPLES = 5
    _gap_lock = threading.Lock()

    def _gap(self, kind, body=b"", detail=""):
        try:
            host = self.headers.get("Host", "?").split(".")[0]; path = self.path.split("?")[0]
            reqd = self._named(self._plain) if self._plain else None
            now = time.strftime("%Y-%m-%d %H:%M:%S")
            s = {"time": now, "kind": kind}
            if self.path.partition("?")[2]: s["query"] = self.path.partition("?")[2]
            if detail: s["detail"] = detail
            if reqd: s["request"] = reqd
            elif body: s["body_hex"] = body[:4096].hex()
            d = p("logs", "gaps"); os.makedirs(d, exist_ok=True)
            f = os.path.join(d, re.sub(r"[^A-Za-z0-9]+", "_", f"{host}{path}").strip("_")[:120] + ".json")
            with self._gap_lock:
                try:
                    with open(f, encoding="utf-8") as fh: g = json.load(fh)
                except Exception: g = {"host": host, "method": self.command, "path": path, "count": 0, "first_seen": now, "samples": []}
                g["count"] += 1; g["last_seen"] = now; g["last_kind"] = kind
                g["samples"] = (g["samples"] + [s])[-self.GAP_SAMPLES:]
                with open(f + ".tmp", "w", encoding="utf-8") as fh: json.dump(g, fh, indent=1, default=str)
                os.replace(f + ".tmp", f)
        except Exception as e: log.warning("gap for %s not saved: %r", self.path.split("?")[0], e)

    # With Detailed logging on (detailed_logging below), every game call is also kept in logs/calls, one file per
    # call: the request and the reply decoded, with their field names, plus the raw request and the game's version
    # headers. Only the newest CALLS_KEPT stay, and Save logs carries them. It is off unless asked for: the replies
    # hold the account's own data, and some are large. The file is written after the reply has gone out, so the game
    # never waits on it.
    CALLS_KEPT = 50
    detailed = False           # set by start()
    _call_lock = threading.Lock()
    _call_seq = 0

    def _record(self, path, plain, status):
        if not self.detailed: return
        try:
            from google.protobuf.json_format import MessageToDict
            host = self.headers.get("Host", "?").split(".")[0]
            s = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "host": host, "path": path, "status": status}
            if getattr(self, "_t0", None) is not None: s["ms"] = round((time.perf_counter() - self._t0) * 1000)
            s["headers"] = {k: v for k, v in self.headers.items() if k.lower() in ("x-app-version", "x-master-path", "x-language")}
            if getattr(self, "_plain", b""):     # decoded to read; raw (decrypted, base64) for what decoding drops
                s["request"] = self._named(self._plain); s["request_raw"] = base64.b64encode(self._plain).decode()
            if plain:
                try:
                    m = self.data.P.Command_ApiNetwork_Api_ApiResponse(); m.ParseFromString(plain)
                    s["reply"] = MessageToDict(m, preserving_proto_field_name=True)
                except Exception: s["reply_hex"] = plain[:4096].hex()
                s["reply_bytes"] = len(plain)
            d = p("logs", "calls"); os.makedirs(d, exist_ok=True)
            with Handler._call_lock:
                Handler._call_seq += 1
                name = "%s-%05d-%s.json" % (time.strftime("%Y%m%d-%H%M%S"), Handler._call_seq,
                                            re.sub(r"[^A-Za-z0-9]+", "_", path).strip("_")[:80])
                f = os.path.join(d, name)
                with open(f + ".tmp", "w", encoding="utf-8") as fh: json.dump(s, fh, indent=1, default=str)
                os.replace(f + ".tmp", f)
                for old in sorted(n for n in os.listdir(d) if n.endswith(".json"))[:-self.CALLS_KEPT]:
                    try: os.remove(os.path.join(d, old))
                    except OSError: pass
        except Exception as e: log.warning("call record for %s not saved: %r", path, e)

    def _named(self, plain):
        """A decrypted game request with its field names, without the common header; field numbers where the names fail."""
        try:
            from google.protobuf.json_format import MessageToDict
            m = self.data.P.Command_ApiNetwork_Api_ApiRequest(); m.ParseFromString(plain); m.ClearField("common")
            return MessageToDict(m, preserving_proto_field_name=True) or self._reqdict(plain)
        except Exception: return self._reqdict(plain)

    def do_GET(self): self._route()
    def do_POST(self): self._route()

    # A request counts as in progress from its headers to its answer (TLSServer.drain waits for those). Once the
    # server is closing, a new request on a kept-open connection is refused, so no save can start after Stop.
    def parse_request(self):
        if not super().parse_request(): return False
        self._asked = time.monotonic()
        cls = type(self)        # this session's lists and miss record, so a call still working after a restart
        self.data, self._misses = cls.data, cls._miss     # never mixes the old session's with the new one's
        enter = getattr(self.server, "enter", None)      # TLSServer; other servers have no Stop to wait for
        if enter is None: return True
        host = (getattr(self, "headers", None) or {}).get("Host", "").lower()
        pool_for = getattr(self.server, "pool_for", None)
        self._pool = pool_for(host) if pool_for else True
        self._writes = not host.startswith(("client-masterdata", "resources-data"))     # only game calls write saves
        self._table = host.startswith("client-masterdata")
        if not enter(self._pool, self._writes): self.close_connection = True; return False
        self._entered = True; self._turn = time.monotonic(); self._cpu = time.thread_time(); return True


    def _await_request(self):
        """After a table answer on a phone (handle_one_request set _idle_wait): wait at most TABLE_IDLE for the next
        request's first byte, then put the normal timeout back before any of it is read. -> False when none came
        (or the game closed the connection): the connection ends quietly, as an idle one does after `timeout`."""
        if not getattr(self, "_idle_wait", False): return True
        self._idle_wait = False
        try:
            self.connection.settimeout(self.TABLE_IDLE)
            try: began = bool(self.rfile.peek(1))      # blocks for the first byte; reads nothing away
            finally: self.connection.settimeout(self.timeout)
        except OSError:                                # timed out idle, or the connection is gone
            began = False
        if not began: self.close_connection = True
        return began

    def handle_one_request(self):
        self._entered = False
        self._free, self._asked, self._turn, self._sending, self._written, self._write_s = time.monotonic(), None, None, None, 0, 0.0
        self._sent = self._cpu_sent = None
        if not self._await_request(): return
        try: super().handle_one_request()
        except OSError:
            if not getattr(self.server, "_closed", False): raise
            self.close_connection = True       # Stop ended this kept-open connection (TLSServer.server_close)
        finally:
            if self._entered:
                self.server.leave(self._pool, self._writes)
                if self.detailed: self._timing_line()
                # The next wait on this connection is the short one; the socket's own timeout is not touched here,
                # so nothing still being written or read is cut short.
                self._idle_wait = (getattr(self, "_table", False) and not self.close_connection
                                   and edition.name() == "android")

    def _timing_line(self):
        """Detailed logging: where one call's time went. 'read' is from this connection being free (after its
        handshake or its last answer) to its request line and headers being read: mostly the game's own wait, plus
        receiving them. 'for a turn' is the start-up test's limit. Handling runs from the turn to the answer's first
        write and writing from there to the end, each with this thread's CPU time over the same span: a time far above
        its cpu was spent waiting (for Python's turn, the disk or the network), not working."""
        try:
            failed = self._sending is not None and self._sent is None     # the write raised (the game hung up)
            end, cpu_end = ((self._sent, self._cpu_sent) if self._sent is not None
                            else (time.monotonic(), time.thread_time()))
            answer, cpu_answer = (self._sending, self._cpu_sending) if self._sending is not None else (end, cpu_end)
            ms = lambda s: round(s * 1000)
            turn = (f", {ms(self._turn - self._asked)} ms for a turn"
                    if self._pool is not None else "")
            written = (f"the answer's write failed after {ms(end - answer)} ms" if failed else
                       f"{self._written} bytes written in {ms(end - answer)} ms (cpu {ms(cpu_end - cpu_answer)} ms)")
            log.info("TIMING   %-20s %s: read %d ms after the connection was free%s, handled in %d ms (cpu %d ms), %s",
                     self.headers.get("Host", "?").split(".")[0], self.path.split("?")[0], ms(self._asked - self._free),
                     turn, ms(answer - self._turn), ms(cpu_answer - self._cpu), written)
        except Exception: pass

    def _route(self):
        self._t0 = time.perf_counter(); self._plain = b""
        host = self.headers.get("Host", "").split(':', 1)[0].lower(); path = self.path.split("?")[0]
        n = int(self.headers.get("Content-Length") or 0)
        log.info("<-       %-20s %s %s %dB %s", host.split(".")[0], self.command, path, n,
                 " ".join(f"{k}={v}" for k, v in self.headers.items() if k.lower() in ("transfer-encoding", "expect", "connection")))
        if n < 0 or n > MAX_BODY: self.close_connection = True; return self._send(413, {}, b"")
        body = self.rfile.read(n) if n else b""
        try:
            if host == SDK_HOST:
                status, headers, response = initialization_response(self.command, self.path)
                self._note('SDK', str(status)); return self._send(status, headers, response)
            if edition.call('route', self, host, path, body, default=False): return
            if host not in HOSTS: return self._send(404, {}, b'')
            if host.startswith(("game-", "chat-")): return self._api(path, body)
            if host.startswith("resources-api"): return self._resources(path)
            if host.startswith("resources-data"): return self._object(path)
            if host.startswith("client-masterdata"): return self._tables(path)
            if host.startswith("webview-"): return self._web(path)
            if "-ping-" in host: self._note("PING"); self._gap("PING", body); return self._send(200, {}, b"")
        except GONE:
            self._note("GONE", "the game closed this call before the answer went out"); self.close_connection = True; return
        except Exception as e:
            log.exception("error on %s", path); self._note("ERROR", repr(e)); self._gap("ERROR", body, repr(e))
            try:    # a game call gets an error the game handles (back to its home screen), anything else an empty 500
                if host.startswith(("game-", "chat-")):
                    try: return self._reply(path, responses.error("The local server could not process this request.").SerializeToString(), None, status=500)
                    except GONE: raise
                    except Exception: pass
                return self._send(500, {}, b"")
            except GONE: self.close_connection = True; return
        self._note("UNKNOWN"); self._gap("UNKNOWN", body); self._send(404, {}, b"")

    # ---- game calls ---------------------------------------------------------------------------------------------
    def _game_uid(self):
        m = re.search(r"user_id=(\d+)", self.path)
        return m.group(1) if m and m.group(1) != "0" else None

    def _api(self, path, body):
        C, P, R = self.codec, self.data.P, self.rules
        plain = self._plain = C.decrypt_api(body, False) if body else b""
        game_uid = self._game_uid(); uid = game_uid; swap = None
        if game_uid:    # the account picked in the window plays, whatever id the game remembers from an earlier run
            act = self.saves.active()
            if act and act != game_uid: uid = act; swap = (game_uid, act)
            elif not act: self.saves.set_active(game_uid)    # first start with no account here: this one is marked >
        if swap and plain: plain = self._swap(plain, *swap, request=True)
        if path == "/api/auth/game/register": return self._register(plain)
        if path in R.COOP_REFUSED: self._gap("NOT HERE"); return self._refuse(path)
        if path in responses.TRANSFER_PATHS:
            return self._reply(path, responses.error(
                "Square Enix account transfer is unavailable offline. Import an account export through EC Reawakened."
            ).SerializeToString(), uid, status=400)
        public = self.data.responses.public(path)
        if public is not None and path == "/api/auth/session" and game_uid and uid:
            try:
                if self.saves.changed_since_title(game_uid, uid):
                    public.post_auth_session.is_device_change = True
                    log.info("sign-in: the game last had another account's title screen; it rebuilds its own copy")
            except Exception as e: log.error("sign-in: account change not checked (%r)", e)
        if public is not None:
            self._note("GENERATED")
            return self._reply(path, public.SerializeToString(), uid)
        req = P.Command_ApiNetwork_Api_ApiRequest(); req.ParseFromString(plain)
        st = self.saves.get(uid) if uid else None
        fn = R.HANDLERS.get(path)
        out = None
        if st is not None and fn is not None:
            ctx = {"client_master": self.headers.get("x-master-path", ""), "server_master": self.data.catalog,
                   "app_version": self.headers.get("x-app-version", ""),
                   "master_version": self.data.responses.master_version}
            try:
                if getattr(fn, "unlocked", False): out = fn(st, req, dict(ctx, unlocked=True)).SerializeToString()
                else:
                    with st.lock:
                        out = fn(st, req, ctx).SerializeToString(); st.save()
                    self.saves.note_name(uid, st)
                self._note("OK", f"{len(out)}B")
            except Exception as e:
                log.exception("handler %s", path); self._note("FAILED", repr(e)); self._gap("FAILED", detail=repr(e))
                return self._reply(path, responses.error("The local server could not process this request.").SerializeToString(), uid, status=500)
        if out is None:
            self._note("UNSUPPORTED"); self._gap("UNSUPPORTED")
            return self._reply(path, responses.error("This request is not implemented by the local server.").SerializeToString(), uid, status=400)
        if path == "/api/pvt/user/title" and out is not None and game_uid:
            try: self.saves.note_title(game_uid, uid)
            except Exception as e: log.error("sign-in: title account not noted (%r)", e)
        if swap and out: out = self._swap(out, swap[1], swap[0])
        return self._reply(path, out, uid)

    def _reqdict(self, plain):
        if not plain: return {}
        try:
            d = self.codec.pb_to_json(self.codec.pb_decode(plain)); d.pop("101", None); return d
        except Exception: return {}

    def _swap(self, plain, old, new, request=False):
        cls = (self.data.P.Command_ApiNetwork_Api_ApiRequest if request else
               self.data.P.Command_ApiNetwork_Api_ApiResponse)
        m = cls(); m.ParseFromString(plain)
        self.saves.vault.rewrite_ids(m, int(old), int(new)); return m.SerializeToString()

    def _register(self, plain):
        P = self.data.P
        uid = self.saves.active()
        if not uid:
            uid = str(random.randint(10**17, 9 * 10**17))
            while self.saves.exists(uid): uid = str(random.randint(10**17, 9 * 10**17))
            self.saves.get(uid); self.saves.set_active(uid)
            try:    # the first account here: the game's GameSave becomes its own, not what was last played under this Steam id
                from engine import localsave
                if self.integrate_steam: log.info(localsave.attach(HOME, self.saves.root, uid))
            except Exception as e: log.error("local save: not set up for %s (%r); the game's own GameSave is used as it is", uid, e)
        r = responses.register(uid, self.rules.display_id_for(uid))
        self._note("REGISTER", uid)
        return self._reply("/api/auth/game/register", r.SerializeToString(), uid)

    def _refuse(self, path):
        self._note("NOT HERE")
        return self._reply(path, responses.error(NOT_HERE).SerializeToString(), None,
                           status=int(os.environ.get("EC_REFUSE_STATUS", "400")))

    def _reply(self, path, plain, uid, status=200):
        enc, h = self.codec.encrypt_api(plain) if plain else (b"", "")
        locale = self.headers.get('x-language', 'en').strip().lower().replace('_', '-').split('-')[0]
        language = getattr(self.data, 'languages', {}).get(locale, self.data.language)
        out = {"Content-Type": "application/protobuf", "X-Content-Encoding-Secure": "1", "X-Content-Hash": h,
               "X-Server-Time": str(reply_clock(path)), "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
               "X-Master-Base-Url": self.data.responses.master_base_url, "X-Master-Path": self.data.catalog,
               "X-Master-Language-Path": language, "X-Server-Master-Version": self.data.responses.master_version,
               "X-Announcement-Update-Datetime": "0"}
        if path.endswith("/auth/session"):
            Handler.tokens[uid] = out["X-Token"] = str(uuid.uuid4()) + uuid.uuid4().hex[:8]
        self._send(status, out, enc)
        self._record(path, plain, status)

    # ---- files ----------------------------------------------------------------------------------------------------
    def _resources(self, path):
        # The game asks which revision of the asset list is current, then for the list as of the revision it holds.
        # Both answers come from the list this service has: the revision is the list's own, a game holding that
        # revision is told it is up to date, and a game holding any other gets the whole list. (Recorded answers
        # name the revision of the day they were recorded, which a newer list no longer matches.)
        parts = path.strip("/").split("/"); pb = {"Content-Type": "application/x-protobuf"}
        if parts[:2] not in (['v1', 'revision'], ['v1', 'list']) or len(parts) < 3:
            return self._send(404, {}, b'')
        d = self.data.registry.get(parts[2])
        if d is None and edition.call('asset_list', self, parts, default=False): return
        if d is None:
            # Completed installs still check Octo even when no local index is supplied.
            # Only acknowledge the known final revision; never invent a full index.
            final_revision = {'323173179': 368, '223173179': 493, '123173179': 492,
                              '123173170': 492}.get(parts[2])
            if final_revision is not None:
                revision_check = parts[:2] == ['v1', 'revision'] and len(parts) == 3
                current_list = parts[:2] == ['v1', 'list'] and len(parts) == 4 and parts[3] == str(final_revision)
                if revision_check or current_list:
                    self._note('REVISION' if revision_check else 'LIST', f'installed client r{final_revision}; no local index')
                    return self._send(200, pb, b'\x08' + _varint(final_revision))
                self._note('MISSING', 'client needs an asset index; none supplied')
                return self._send(404, {}, b'')
            self._note('UNKNOWN', 'platform ' + parts[2]); return self._send(404, {}, b'')
        if parts[:2] == ["v1", "revision"] and len(parts) == 3:
            self._note("REVISION", f'{d.platform} r{d.revision}'); return self._send(200, pb, b"\x08" + _varint(d.revision))
        if parts[:2] == ["v1", "list"] and len(parts) == 4 and parts[3] == str(d.revision):
            self._note("LIST", "up to date")
            url = d.url_format.encode()
            return self._send(200, pb, b"\x08" + _varint(d.revision) + b"\x2a" + _varint(len(url)) + url)
        if parts[:2] == ["v1", "list"] and len(parts) == 4 and parts[3].isdecimal():
            self._note("LIST", f'{d.platform} full r{d.revision}'); return self._send(200, pb, d.data)
        self._note("MISSING"); self._send(404, {}, b"")

    _miss = {}      # object -> time the source last had nothing: quiet 404s for 10 min instead of a retry storm
    _verified = {}

    def _object(self, path):
        obj = path.strip("/")
        if obj.startswith('o/'): obj = obj[2:]
        if not re.fullmatch(r"[A-Za-z0-9]{1,16}", obj): return self._send(404, {}, b"")
        want = self.data.md5.get(obj)
        from engine.files import find_blob, store_path
        catalogs = self.data.registry.locations.get(obj, [])
        if not want: return self._send(404, {}, b'')
        f = store_path(want)
        steam = [c for c in self.data.registry.catalogs.values() if c.platform == 'steam']
        for catalog in catalogs:
            g = find_blob(catalog, obj, want, others=steam)
            if not g: continue
            with open(g, 'rb') as file:
                stat = os.fstat(file.fileno()); signature = (stat.st_mtime_ns, stat.st_size)
                if Handler._verified.get((g, want)) != signature:
                    if hashlib.file_digest(file, 'md5').hexdigest() != want: continue
                    Handler._verified[g, want] = signature
                file.seek(0)
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Length', str(stat.st_size)); self.end_headers()
                import shutil
                shutil.copyfileobj(file, self.wfile, 256 * 1024)
                self._note('FILE', f'{stat.st_size}B'); return
        if edition.call('missing_file', self, obj, want, f, default=False): return
        src = self.data.source
        misses = getattr(self, "_misses", Handler._miss)      # this call's session's (parse_request)
        if src and want and time.time() - misses.get(obj, 0) > 600:
            data = self._fetch(f"{src}/o/{obj}")
            if data is not None and hashlib.md5(data).hexdigest() == want:
                os.makedirs(os.path.dirname(f), exist_ok=True)
                tmp = f"{f}.{uuid.uuid4().hex}.part"
                with open(tmp, "wb") as h: h.write(data)
                os.replace(tmp, f)
                self._note("FETCHED", f"{len(data)}B, kept by MD5")
                return self._send(200, {"Content-Type": "application/octet-stream"}, data)
            misses[obj] = time.time()
            self._note("MISSING", f"{obj}: source gave {'nothing' if data is None else 'a file with the wrong md5'}")
            return self._send(404, {}, b"")
        self._note("MISSING", obj if want else f"{obj} (not in the asset list)"); self._send(404, {}, b"")

    @staticmethod
    def _fetch(url):
        """One file from the asset source, or None. Only another ECR on this network (a private IPv4 address, as the
        Android app's PC mirror sets): nothing is ever downloaded from the internet. Plain https with the system's
        roots (not our CA)."""
        import ipaddress, urllib.parse, urllib.request, urllib.error
        try: address = ipaddress.ip_address(urllib.parse.urlsplit(url).hostname or "")
        except ValueError: return None
        if not isinstance(address, ipaddress.IPv4Address) or not address.is_private or address.is_loopback: return None
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "EC-Local/1.0"}), timeout=60) as r:
                d = r.read()
                return d if r.status == 200 and d else None
        except (urllib.error.URLError, OSError, ValueError) as e:
            log.info("fetch %s: %r", url, e); return None

    def _tables(self, path):
        key = path.split("/prd", 1)[-1] if "/prd" in path else path
        f = self.data.paths.get(key)
        if f and os.path.isfile(f):
            with open(f, "rb") as source: data = source.read()
            self._note("TABLE", os.path.basename(f))
            return self._send(200, {"Content-Type": "application/octet-stream"}, data)
        self._note("MISSING"); self._send(404, {}, b"")

    _TYPES = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif", "webp": "image/webp",
              "json": "application/json", "html": "text/html", "css": "text/css", "js": "application/javascript"}

    def _web(self, path):
        rel = path.lstrip("/")
        if re.fullmatch(r"[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*\.[A-Za-z0-9]{1,5}", rel):
            f = p("gamedata", "web", rel)
            if os.path.isfile(f):
                with open(f, "rb") as source: data = source.read()
                return self._send(200, {"Content-Type": self._TYPES.get(rel.rsplit(".", 1)[-1].lower(), "application/octet-stream")},
                                  data)
        self._note("MISSING"); self._send(404, {}, b"")


def port_taken(port=443, wait=1.0):
    """True when something on this PC already answers on 127.0.0.1:port (another copy of this program, or any other
    local server)."""
    try:
        socket.create_connection(("127.0.0.1", port), timeout=wait).close(); return True
    except OSError:
        return False


def _process_use():
    """This process's memory now and at its peak, and its thread count (Linux and Android), for the LOAD line."""
    try:
        with open("/proc/self/status", encoding="ascii", errors="replace") as f:
            fields = dict(line.split(":", 1) for line in f if ":" in line)
        mb = lambda name: round(int(fields[name].split()[0]) / 1024)
        return f", memory {mb('VmRSS')} MB (peak {mb('VmHWM')} MB), {int(fields['Threads'])} threads{_device_memory()}"
    except (OSError, KeyError, ValueError, IndexError): return ""


def _device_memory():
    """The whole device's available memory and swap (engine/diagnostics.py system_memory), for the LOAD line: this
    app's own use says little about a phone that is short because of the game beside it."""
    try:
        from engine import diagnostics
        memory = diagnostics.system_memory()
        return f"; {memory}" if memory else ""
    except Exception: return ""


STARTUP_TESTS = {"": "normal start", "none": "no limit", "ec": "an EC server key in place of RSA",
                 "limit": "at most 8 connections worked on at once",
                 "tables": "at most 8 handshakes and MasterData table calls at once, and 8 asset calls (game calls never wait)",
                 # "tables" with the EC key: a slow phone spends most of the start-up burst's processor time on its
                 # ~530 RSA handshakes, and an EC handshake costs a fraction of one.
                 "ec_tables": "an EC server key in place of RSA, with at most 8 handshakes and MasterData table calls "
                              "at once, and 8 asset calls (game calls never wait)"}
EC_TESTS = ("ec", "ec_tables")            # served with ec-server.crt/.key
TABLE_TURNS = ("tables", "ec_tables")     # turns for handshakes and table calls only
TURNS = 8      # the "limit" and "tables" start-ups
ANDROID_START = "tables"   # a phone's normal start: the game's start-up burst (a connection per MasterData table)
                           # took about 9 s a table call unlimited, and never reached the game on slower phones


def startup_test():
    """Detailed logging's start-up test (game.json "startup_test", engine/gameplay_options.py): "", "none", "ec",
    "limit", "tables" or "ec_tables".
    For measuring the game's start-up burst on a slow phone; read when the server starts."""
    try:
        with open(os.path.join(HOME, "game.json"), encoding="utf-8-sig") as f: test = json.load(f).get("startup_test")
    except (OSError, ValueError, AttributeError): test = ""
    return test if isinstance(test, str) and test in STARTUP_TESTS else ""


def startup_mode(detailed):
    """How this start limits connections. On Android: the start-up test Detailed logging picked, else ANDROID_START.
    Elsewhere no limit and no test, whatever game.json says (the menu is Android's only). "" and "none" both mean no
    limit."""
    if edition.name() != "android": return ""
    return (startup_test() if detailed else "") or ANDROID_START


def use_startup_mode(srv, test):
    """Give the server the turns that start-up mode takes."""
    if test == "limit" or test in TABLE_TURNS: srv.turns = threading.Semaphore(TURNS)
    srv.turns_for_all = test not in TABLE_TURNS
    if test in TABLE_TURNS: srv.asset_turns = threading.Semaphore(TURNS)


def detailed_logging(rules=None):
    """The launcher's Detailed logging box (game.json "detailed_logging", engine/gameplay_options.py), or
    "detailed_logging": true in gameplay-settings.json as before the box. Read when the server starts."""
    try:
        with open(os.path.join(HOME, "game.json"), encoding="utf-8-sig") as f: on = json.load(f).get("detailed_logging") is True
    except (OSError, ValueError, AttributeError): on = False
    return on or (getattr(rules, "CFG", None) or {}).get("detailed_logging") is True


def new_session():
    """Each start gets a new record of files the asset source lacked. An asset call of the last session still running
    after Stop (drain does not wait for it) keeps writing to the old one, so it cannot quiet a file the new session's
    source has."""
    Handler._miss = {}


_REFUSED = object()     # TLSServer._take_turn after Stop: no turn, and no wait for one


def _shut_underneath(conn):
    """End a connection another thread may be reading or writing: shut down the OS socket and leave its TLS alone.
    SSLSocket.shutdown first forgets the connection's TLS state, and a sendall in progress on another thread (a
    file on its way to the game) then carries on through the plain socket: bytes in the clear. Shutting down the
    socket underneath ends the same reads and writes with the TLS state in place (as engine/android_assets.py
    _cancel_writes)."""
    try:
        if isinstance(conn, socket.socket): socket.socket.shutdown(conn, socket.SHUT_RDWR)
        else: conn.shutdown(socket.SHUT_RDWR)
    except OSError: pass


class TLSServer(ThreadingHTTPServer):
    daemon_threads = True
    detailed = False           # Detailed logging: timings on each TLS line, and the extra line below once a second
    # With Detailed logging, a function giving one more line for each LOAD line (the Android app's packet counters,
    # engine/android_runtime.py), or None.
    load_extra = None
    turns = None               # the "limit" and "tables" start-ups: a semaphore of TURNS for handshakes and calls
    turns_for_all = True       # False ("tables"): handshakes and MasterData table calls take a turn of turns...
    asset_turns = None         # ...and asset calls one of these (pool_for)
    # The game opens a connection per MasterData table at once (hundreds). A short queue drops the ones the server is
    # too busy to accept, and on a slow phone the game then fails its download (Android: "Unable to connect").
    request_queue_size = 1024
    # On Windows the usual "reuse address" option lets a second program listen on a port another one already has, and
    # then either of them may get the game's calls. There the port is asked for exclusively instead.
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt": self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def __init__(self, addr, ctx):
        self.tls = ctx; super().__init__(addr, Handler)
        # Timing for the TLS log lines: when each connection was accepted, and how many are in their handshake at once.
        # Shows whether a slow device keeps the game waiting at its start-up burst (a connection per MasterData table).
        self._timing = threading.Lock(); self._accepted = {}; self._handshaking = 0; self._handshakes = 0; self._closed = False
        # Requests in progress and the connections that are open, for drain() at Stop.
        self._idle = threading.Condition(self._timing); self._busy = 0; self._live = set(); self._queued = 0
        self._writing = 0; self._waiting = {}     # calls that may write a save; waiters for each pool of turns
        self._shaking = set()     # connections in their handshake (server_close ends them)
        threading.Thread(target=self._watch_load, name="https-load", daemon=True).start()

    def _watch_load(self):
        """Once a second while connections arrive: how late a 10 ms timer woke (Python busy: every thread waits its turn)
        and how much processor time this app used (several cores: the device itself is the limit)."""
        tick, late, cpu, second = 0.01, 0.0, time.process_time(), time.monotonic()
        while not self._closed:
            before = time.monotonic(); time.sleep(tick)
            late = max(late, time.monotonic() - before - tick)
            now = time.monotonic()
            if now - second < 1: continue
            with self._timing:
                done, self._handshakes, waiting = self._handshakes, 0, self._handshaking
                busy, queued = self._busy, self._queued
            used = time.process_time()
            if done or waiting or (self.detailed and (busy or queued)):
                calls = f", {busy} calls in progress" + (f", {queued} waiting for a turn" if self.turns else "") if self.detailed else ""
                log.info("LOAD     %d handshakes done, %d in handshake, a 10 ms timer woke up to %d ms late, app CPU %.1f cores%s%s",
                         done, waiting, round(late * 1000), (used - cpu) / (now - second), calls,
                         _process_use() if self.detailed else "")
                if self.detailed and self.load_extra:
                    try: extra = self.load_extra()
                    except Exception as e: extra, self.load_extra = f"not available ({e!r:.120})", None   # said once
                    if extra: log.info("VPN      %s", extra)
            late, cpu, second = 0.0, used, now

    def get_request(self):
        request, client_address = super().get_request()
        with self._timing: self._accepted[request] = time.monotonic()
        return request, client_address

    def pool_for(self, host):
        """The turns a call on this host takes: every call in "limit"; in "tables" a MasterData table call takes one
        of turns and an asset call one of asset_turns (a slow asset fetch then never holds a table's turn, and no
        more than TURNS of them run at once); other calls none. None with no limit."""
        if self.turns is None: return None
        if self.turns_for_all or host.startswith("client-masterdata"): return self.turns
        if host.startswith("resources-data"): return self.asset_turns
        return None

    def _take_turn(self, pool):
        """Wait for a turn of pool (a semaphore, or None for no wait). The caller stays counted as queued until it
        counts itself busy or in handshake (_got_turn, under self._timing), so drain() never sees a moment where it is
        neither."""
        if pool is None: return None
        with self._timing:     # with server_close's snapshot of waiters: one that comes after Stop never waits
            if self._closed: return _REFUSED
            self._queued += 1; self._waiting[pool] = self._waiting.get(pool, 0) + 1
        try: pool.acquire()
        except BaseException:
            with self._timing: self._got_turn(pool)
            raise
        return pool

    def _got_turn(self, pool):
        """Under self._timing: a turn's waiter is no longer queued."""
        if pool is not None:
            self._queued -= 1; self._waiting[pool] -= 1; self._idle.notify_all()

    def enter(self, pool=True, writes=True):
        """A request starts (Handler.parse_request); False once the server is closing. pool: the turns it takes (True:
        self.turns). writes: it may write a save, so Stop waits for it (drain); MasterData and asset calls only read."""
        pool = self.turns if pool is True else pool or None
        pool = self._take_turn(pool)
        if pool is _REFUSED: return False
        with self._timing:
            self._got_turn(pool)
            if self._closed:
                if pool is not None: pool.release()
                return False
            self._busy += 1; self._writing += bool(writes); return True

    def leave(self, pool=True, writes=True):
        pool = self.turns if pool is True else pool or None
        with self._timing:
            self._busy -= 1; self._writing -= bool(writes)
            if not self._writing: self._idle.notify_all()
        if pool is not None: pool.release()

    def server_close(self):
        with self._timing:
            self._closed = True
            # kept-open connections waiting for their next request, ones in their handshake and ones still waiting
            # for a thread or a turn all end now
            live = list(self._live) + list(self._shaking) + list(self._accepted)
            waiting = dict(self._waiting)
        super().server_close()
        for conn in live: _shut_underneath(conn)
        for pool, count in waiting.items():
            for _ in range(count): pool.release()     # waiters wake, see the server closed and leave

    def drain(self, timeout=30):
        """After server_close: wait until no request that may write a save is in progress, no handshake runs and
        nothing waits for a turn. A MasterData or asset call still working (reading a file, fetching from the asset
        server) does not hold Stop: it writes no save, and its connection is already shut. What it may still touch
        belongs to this session (the files it fetched are written whole by MD5, and its record of missing files is
        this session's: start() makes a new one). False on timeout."""
        with self._timing:
            return self._idle.wait_for(lambda: not (self._writing or self._handshaking or self._queued), timeout)

    def shutdown_request(self, request):
        with self._timing: self._accepted.pop(request, None)
        super().shutdown_request(request)

    def _timings(self, accepted, started, at_once, cpu, conn=None, turn_from=None):
        if not self.detailed: return ""
        now = time.monotonic()
        # cpu: this thread's processor time in the handshake (OpenSSL included); the rest of the handshake was waiting.
        extra = f", reused {'yes' if conn.session_reused else 'no'}, {conn.cipher()[0]}" if conn is not None else ""
        thread = round(((turn_from or started) - accepted) * 1000)
        turn = f", {round((started - turn_from) * 1000)} ms for a turn" if turn_from is not None else ""
        return (f" (waited {thread} ms for a thread{turn}, handshake {round((now - started) * 1000)} ms, "
                f"cpu {round((time.thread_time() - cpu) * 1000)} ms, {at_once} in handshake{extra})")

    HANDSHAKE_WAIT = 15        # seconds a handshake may take in all
    STOP_CHECK = 1             # how often a waiting handshake looks whether Stop came

    def _handshake(self, conn):
        """conn.do_handshake(), in steps of STOP_CHECK seconds so Stop ends a handshake waiting on the game: shutting
        its socket down from another thread does not wake it on every system (Windows)."""
        ends = time.monotonic() + self.HANDSHAKE_WAIT
        conn.settimeout(self.STOP_CHECK)
        while True:
            try:
                conn.do_handshake(); break
            except (socket.timeout, ssl.SSLWantReadError, ssl.SSLWantWriteError):
                if self._closed: raise ConnectionAbortedError("the server is stopping")
                if time.monotonic() >= ends: raise TimeoutError("the handshake took too long")
        conn.settimeout(self.HANDSHAKE_WAIT)

    @staticmethod
    def _drop(sock):
        try: sock.close()
        except OSError: pass

    def finish_request(self, request, client_address):
        turn_from = time.monotonic() if self.turns is not None else None
        turns = self._take_turn(self.turns)  # a handshake always takes a turn when there are turns
        if turns is _REFUSED:                # Stop came first
            try: request.close()
            except OSError: pass
            with self._timing: self._accepted.pop(request, None)
            return
        started = time.monotonic(); cpu = time.thread_time()
        with self._timing:
            self._got_turn(turns)
            accepted = self._accepted.pop(request, started)
            closing = self._closed
            if not closing: self._handshaking += 1; at_once = self._handshaking; self._shaking.add(request)
        if closing:                          # Stop came while this one waited: no handshake starts
            if turns is not None: turns.release()
            try: request.close()
            except OSError: pass
            return
        conn = None
        try:
            request.settimeout(15)
            conn = self.tls.wrap_socket(request, server_side=True, do_handshake_on_connect=False)
            with self._timing:          # from here server_close ends the handshake through conn
                self._shaking.discard(request); self._shaking.add(conn); closing = self._closed
            if closing: raise ConnectionAbortedError("the server is stopping")
            self._handshake(conn)
        except (ssl.SSLEOFError, ConnectionResetError, ConnectionAbortedError):
            # connected and hung up without a word: another program looking whether a server answers here
            if not self._closed:
                log.info("TLS      probe (connected, said nothing) from %s:%s%s", *client_address[:2],
                         self._timings(accepted, started, at_once, cpu, turn_from=turn_from))
            self._drop(conn or request)
            return
        except (OSError, ValueError) as e:
            if not self._closed:
                log.info("TLS      %s from %s:%s%s", repr(e)[:160], *client_address[:2],
                         self._timings(accepted, started, at_once, cpu, turn_from=turn_from))
            self._drop(conn or request)
            return
        finally:
            with self._timing:
                self._handshaking -= 1; self._handshakes += 1; self._shaking.discard(request)
                self._shaking.discard(conn); self._idle.notify_all()
            if turns is not None: turns.release()
        log.info("TLS      ok %s from %s:%s%s", conn.server_hostname or conn.version(), *client_address[:2],
                 self._timings(accepted, started, at_once, cpu, conn, turn_from))
        with self._timing:
            closing = self._closed
            if not closing: self._live.add(conn)
        try:
            if not closing: Handler(conn, client_address, self)
        finally:
            with self._timing: self._live.discard(conn)
            try: conn.close()
            except OSError: pass


def start(cert, key, port=443, bind_host='0.0.0.0', sdk_certificates=None, integrate_steam=True):
    """Load everything and listen on the selected address. Call shutdown() to stop.

    The start is timed stage by stage (engine/startup_timing.py) and the times logged when it listens, or fails. A
    caller that already times its own start (the Android app, which has work before and after this) keeps the
    record open and logs it itself."""
    from engine import startup_timing
    own = startup_timing.begin('server start')
    try:
        srv = _start(cert, key, port, bind_host, sdk_certificates, integrate_steam)
    except BaseException as error:
        startup_timing.finish(log, failed=error, owner=own)
        raise
    startup_timing.finish(log, owner=own, ready='listening')
    return srv


def _start(cert, key, port, bind_host, sdk_certificates, integrate_steam):
    from engine import startup_timing
    timed = startup_timing.stage
    # Complete local client data must be available before rules import/cache tables.
    # The desktop preflight also covers direct CLI starts; mobile uses its own home.
    with timed('modules_data'):          # the first start in a process loads these modules; later ones have them
        from engine.client_ingest import ensure_client_data
        from engine.masterdata_patches import ensure_live_data
    with timed('stock_data'):
        ensure_client_data(HOME)
    from engine import optional_costumes
    optional_costumes.begin_start(HOME)
    with timed('live_data') as stage:
        stage.outcome('rebuilt' if ensure_live_data(HOME) else 'kept')
    with timed('modules_rules'):
        from engine import codec, rules
    # Android keeps this interpreter between Stop/Start. The rebuilt live data
    # (including optional gear and its exchange) must replace prior API lookups.
    rules.MD.clear()
    rules._MDX.clear()
    Handler.codec = codec; Handler.rules = rules
    Handler.integrate_steam = integrate_steam
    Handler.data = Data()
    with timed('saves'):
        Handler.saves = Saves(Handler.data)
    new_session()
    Handler.detailed = detailed_logging(rules)
    startup_timing.set_detailed(Handler.detailed)
    test = startup_mode(Handler.detailed)
    chosen = test if Handler.detailed and test == startup_test() else ""     # a test the tester picked
    if test in EC_TESTS:     # made next to server.crt by the Android app (engine/devicecerts.py ensure_ec)
        ec = [os.path.join(os.path.dirname(cert), "ec-server." + n) for n in ("crt", "key")]
        if all(os.path.isfile(f) for f in ec): cert, key = ec
        else: log.info("start-up test: no EC server key here, so this start is the normal one"); test, chosen = startup_mode(False), ""
    with timed('listener'):
        ctx = tls_context(cert, key, sdk_certificates or p('certs'))
        srv = TLSServer((bind_host, port), ctx)
    srv.detailed = Handler.detailed
    use_startup_mode(srv, test)
    if srv.detailed:
        log.info("detailed logging on: connection timings, and the newest %d game calls in logs/calls (they hold your "
                 "account's data)", Handler.CALLS_KEPT)
    try:        # optional: what built and ran this log, and its crashes (every edition). The port is bound by now,
        from engine import diagnostics      # so nothing here may stop the start and leave it held.
        diagnostics.install_crash_hooks()
        diagnostics.log_header(HOME, edition.name(), srv.detailed, test)
    except Exception: pass
    if chosen and test: log.info("start-up test: %s", STARTUP_TESTS[test])
    elif test: log.info("start-up: %s (normal start on this platform)", STARTUP_TESTS[test])
    threading.Thread(target=srv.serve_forever, name="https", daemon=True).start()
    log.info("listening on %s:%d, %d calls handled", bind_host, port, len(rules.HANDLERS))
    return srv
