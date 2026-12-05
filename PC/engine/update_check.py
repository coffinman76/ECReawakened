"""Tells the player when a newer public release is out: every launcher (desktop ECR, Pro, Mobile and the Android app)
shows it through engine/gameplay_options.py status "update".

Notify only. Once a day at most, in the background, this asks GitHub for the public repository's latest release
(drafts and prereleases are never "latest") and compares its tag with the version this build was made as. Nothing is
downloaded or installed: the page only shows the version and a link to the release page. The check sends nothing but
the request itself (no account, key or device data) and stays silent when GitHub can't be reached.

The build's own version is engine/version.json, which only CI writes ({"version": "v0.3.4"} for a version tag,
"dev-<commit>" otherwise). A build without it, or with a version that isn't vX.Y.Z (a source checkout, a branch build),
never checks. Internal versions run ahead of the public releases, so a tester's build just sees nothing newer.

game.json holds the player's two choices ("update_check": false turns the check off; "update_dismissed" is the release
whose notice they closed, so only a later one shows). The last answer is kept in update-check.json beside it, written
only here, so the background check never writes game.json while a launcher saves it."""
import functools
import json
import pkgutil
import re
import threading
import time
from pathlib import Path

REPOSITORY = 'coffinman76/ECReawakened'
API = f'https://api.github.com/repos/{REPOSITORY}/releases/latest'
PAGE = f'https://github.com/{REPOSITORY}/releases'
INTERVAL = 24 * 60 * 60      # seconds between checks, also after a failed one
TIMEOUT = 5                  # seconds for GitHub to answer
CACHE = 'update-check.json'
_TAG = re.compile(r'(?:release-)?v?([0-9]+)\.([0-9]+)\.([0-9]+)')     # whole tag only (fullmatch)

_lock = threading.Lock()
_running = set()             # folders whose check is under way
_cache = {}                  # folder -> its update-check.json, read once


def parse(tag):
    """(major, minor, patch) of a tag such as "v0.3.4" or GitHub's "release-v0.3.4"; None for anything else."""
    match = _TAG.fullmatch(tag) if isinstance(tag, str) else None
    return tuple(int(part) for part in match.groups()) if match else None


@functools.lru_cache(maxsize=None)
def current_version():
    """The version CI stamped into this build (engine/version.json), or None without one. Read through pkgutil so it
    works from the Android app's packed engine as well as from a folder."""
    try:
        data = pkgutil.get_data('engine', 'version.json')
        value = json.loads(data.decode('utf-8-sig')).get('version') if data else None
    except (OSError, ValueError, AttributeError):
        return None
    return value if isinstance(value, str) and value else None


def release_page(tag):
    """The link the page may open: built here from a release tag (letters "release-v", digits and dots only, which
    parse checks), so it is always PAGE/tag/<tag> or PAGE itself. GitHub's own html_url is never used: no answer,
    cache file or page value can make it lead anywhere else (a "/../" in a URL would)."""
    return f'{PAGE}/tag/{tag}' if parse(tag) else PAGE


def enabled(state):
    return state.get('update_check') is not False


def _read(folder):
    if folder not in _cache:
        try:
            value = json.loads((folder / CACHE).read_text(encoding='utf-8-sig'))
        except (OSError, ValueError):
            value = {}
        _cache[folder] = value if isinstance(value, dict) else {}
    return _cache[folder]


def _save(folder, value):
    """update-check.json, from the check's own thread (one per folder at a time, see _running)."""
    try:
        temporary = folder / (CACHE + '.tmp')
        temporary.write_text(json.dumps(value, indent=2), encoding='utf-8')
        temporary.replace(folder / CACHE)
    except OSError:
        pass                 # kept in memory: the next start checks again


def _fetch():
    """GitHub's latest release's tag, or None when it can't be had."""
    import urllib.request
    request = urllib.request.Request(API, headers={'Accept': 'application/vnd.github+json',
                                                   'User-Agent': 'ECReawakened-update-check'})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            release = json.loads(response.read(1 << 20).decode('utf-8'))
    except Exception:        # offline, blocked, rate-limited, a proxy page: say nothing, try again tomorrow
        return None
    if not isinstance(release, dict) or release.get('draft') or release.get('prerelease'):
        return None
    tag = release.get('tag_name')
    return tag if parse(tag) else None


def _check(folder):
    try:
        found = _fetch()
        with _lock:          # the answer is published in memory at once; saving it happens outside the lock, so a
            value = dict(_read(folder), checked=time.time())       # slow disk never holds up status
            value.pop('url', None)
            if found:
                value['tag'] = found
            _cache[folder] = value
        _save(folder, value)
    finally:
        with _lock:
            _running.discard(folder)


def poll(folder, state, now=None):
    """Start the day's check in the background if it is due, and return what the page shows: None, or
    {"current", "latest", "url"} while a newer release than this build is out and not dismissed."""
    folder = Path(folder)
    current = parse(current_version())
    if not current or not enabled(state):
        return None
    now = time.time() if now is None else now
    with _lock:
        checked = _read(folder).get('checked')
        start = (not isinstance(checked, (int, float)) or not 0 <= now - checked < INTERVAL) and folder not in _running
        if start:
            _running.add(folder)
    if start:                # outside the lock, which the check itself takes to save its answer
        threading.Thread(target=_check, args=(folder,), name='update-check', daemon=True).start()
    with _lock:
        cached = dict(_read(folder))
    latest = parse(cached.get('tag'))
    if not latest or latest <= current or parse(state.get('update_dismissed')) == latest:
        return None
    return {'current': current_version(), 'latest': 'v' + '.'.join(map(str, latest)), 'tag': cached['tag'],
            'url': release_page(cached['tag'])}
