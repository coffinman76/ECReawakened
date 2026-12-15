"""Game assets live in gameassets; engine templates and personal saves are separate.

Legacy path translation keeps the engine's existing table and save logic intact.
Migration is explicit, restartable and refuses to overwrite existing files.
"""
import contextlib
import errno
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import threading
import time

TEMPLATE_FILES = frozenset(('new-account.json', 'tutorial-register.json', 'tutorial-skip.json',
                            'fresh.pb', 'fresh.json'))   # the last two: older builds' recorded template, still moved if found
ENGINE_DATA_FILES = frozenset(('tablekeys.json', 'materia.json', 'lineups.json', 'laps.json'))

def home():
    return Path(os.environ.get("EC_HOME") or os.getcwd())


def path(*parts, root=None, legacy_fallback=True):
    root = Path(root) if root is not None else home()
    old = root.joinpath(*parts)
    if not parts:
        return str(root)
    if parts[0] == "saves":
        new = root.joinpath("accounts", *parts[1:])
    elif parts[0] == "res":
        name = parts[1] if len(parts) > 1 else ""
        if name in ("replies.bin", "skip.pb"):
            new = root.joinpath("diagnostics", "recording-audit", *parts[1:])
        elif name in TEMPLATE_FILES:
            new = root.joinpath("engine", "account-templates", *parts[1:])
            if not old.exists():
                old = root.joinpath("gameassets", "account-templates", *parts[1:])
        elif name in ENGINE_DATA_FILES or name == "settings.json":
            new = (root / "gameplay-settings.json" if name == "settings.json" else
                   root.joinpath("engine", "data", *parts[1:]))
            if not old.exists():
                old = root.joinpath("gameassets", "game-data", "json", *parts[1:])
        else:
            new = root.joinpath("gameassets", "game-data", "json", *parts[1:])
    elif parts[0] == "gamedata":
        tail = parts[1:]
        if tail and tail[0] in ("live", "stock", "season"):
            if len(tail) > 1 and (tail[1] == "language" or tail[1].startswith("language_catalog")):
                new = root.joinpath("gameassets", "language", *tail)
            else:
                new = root.joinpath("gameassets", "masterdata", *tail)
        elif tail and tail[0] == "assets.list":
            new = root.joinpath("gameassets", "fileindex", "steam", "368", "catalog.pb")
        elif tail and tail[0] == "objects":
            new = root.joinpath("gameassets", "blobs", "steam", "368", *tail[1:])
        elif tail and tail[0] == "web":
            relative = Path(*tail[1:])
            new = root.joinpath("gameassets", "notice-media", relative.name)
            if not old.exists():
                old = root.joinpath("gameassets", "game-data", "images", "web", *tail[1:])
        elif tail and tail[0] == "language-path.txt":
            new = root.joinpath("gameassets", "language", *tail)
        else:
            new = root.joinpath("gameassets", "masterdata", *tail)
    else:
        return str(old)
    return str(new if not legacy_fallback or new.exists() or not old.exists() else old)


def migrate(root=None):
    """Move legacy data within this project; keep accounts and artifacts separate."""
    root = (Path(root) if root is not None else home()).resolve()
    if (root / "saves").exists() and (root / "accounts").exists():
        raise FileExistsError("Both saves and accounts exist; refusing to merge personal state")
    for name in ('saves', 'accounts', 'res', 'gamedata'):
        candidate = root / name
        if candidate.exists() and not candidate.resolve().is_relative_to(root):
            raise ValueError(f'Migration folder escapes the project: {name}')
    moves = []
    notices = root / "gameassets" / "game-data" / "images" / "web"
    if notices.is_dir():
        for item in notices.rglob('*'):
            if item.is_file():
                moves.append((item, root / "gameassets" / "notice-media" / item.name))
    nested_notices = root / "gameassets" / "notice-media" / "UploadOnlyRawAssets"
    if nested_notices.is_dir():
        for item in nested_notices.iterdir():
            moves.append((item, nested_notices.parent / item.name))
    templates = root / "gameassets" / "account-templates"
    if templates.is_dir():
        if not templates.resolve().is_relative_to(root):
            raise ValueError('Template folder escapes the project')
        for item in templates.iterdir():
            moves.append((item, root / "engine" / "account-templates" / item.name))
    gameplay = root / "gameassets" / "game-data" / "json"
    if gameplay.is_dir():
        if not gameplay.resolve().is_relative_to(root):
            raise ValueError('Gameplay data folder escapes the project')
        for item in gameplay.iterdir():
            if item.name in ENGINE_DATA_FILES or item.name == "settings.json":
                moves.append((item, Path(path('res', item.name, root=root, legacy_fallback=False))))
    for base in ("res", "gamedata"):
        source = root / base
        if not source.is_dir():
            continue
        for item in list(source.iterdir()):
            if base == "gamedata" and item.name in ("live", "stock", "season"):
                for child in list(item.iterdir()):
                    moves.append((child, Path(path(base, item.name, child.name, root=root, legacy_fallback=False))))
            else:
                moves.append((item, Path(path(base, item.name, root=root, legacy_fallback=False))))
    destinations = set()
    for source, dest in moves:
        if not source.resolve().is_relative_to(root) or not dest.resolve().is_relative_to(root):
            raise ValueError('Migration paths must remain inside the project')
        if dest.resolve() in destinations:
            raise FileExistsError(f'Multiple legacy files target {dest}; resolve them before retrying')
        destinations.add(dest.resolve())
        if dest.exists():
            raise FileExistsError(f"Migration would overwrite {dest}; resolve it before retrying")
    moved = 0
    for source, dest in moves:
        dest.parent.mkdir(parents=True, exist_ok=True)
        source.rename(dest)
        moved += 1
    if templates.is_dir() and not any(templates.iterdir()):
        templates.rmdir()
    if gameplay.is_dir() and not any(gameplay.iterdir()):
        gameplay.rmdir()
    if nested_notices.is_dir() and not any(nested_notices.iterdir()):
        nested_notices.rmdir()
    for base in ("res", "gamedata"):
        source = root / base
        if source.exists():
            for item in list(source.iterdir()):
                if item.is_dir() and not any(item.iterdir()):
                    item.rmdir()
            if not any(source.iterdir()):
                source.rmdir()
    if (root / "saves").exists():
        if (root / "accounts").exists():
            raise FileExistsError("Both saves and accounts exist; refusing to merge personal state")
        (root / "saves").rename(root / "accounts")
        moved += 1
    for folder in ("fileindex/ingest/steam", "fileindex/ingest/android", "fileindex/ingest/ios", "blobs", "masterdata", "language",
                   "notice-media"):
        (root / "gameassets" / folder).mkdir(parents=True, exist_ok=True)
    (root / "engine" / "account-templates").mkdir(parents=True, exist_ok=True)
    (root / "engine" / "data").mkdir(parents=True, exist_ok=True)
    return moved


def new_folder(parent, prefix):
    """A new empty folder in `parent` that takes `parent`'s permissions, like any folder made with mkdir.

    Not tempfile.mkdtemp: from Python 3.12.4 on Windows that gives its folder an access list of its own (SYSTEM,
    Administrators and the folder's owner only). Made by the elevated server, the owner is Administrators, so a folder
    staged that way and renamed into gameassets refuses everyone not running as admin, the account editor included.
    """
    parent = Path(parent)
    for _ in range(100):
        folder = parent / (prefix + secrets.token_hex(6))
        try:
            folder.mkdir()
            return folder
        except FileExistsError:
            continue
    raise FileExistsError(f'No free staging folder name in {parent}')


@contextlib.contextmanager
def staging(parent, prefix):
    """new_folder() for a with block, removed with its contents afterwards."""
    folder = new_folder(parent, prefix)
    try:
        yield str(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


class LockBusy(RuntimeError):
    """Another ECR held a lock (exclusive) for as long as the caller would wait."""


class _Lock:
    """A lock file in use in this process: whichever names it goes by, one thread at a time."""

    def __init__(self):
        self.thread, self.depth, self.users, self.names = threading.RLock(), 0, 0, set()
        self.native = None            # the open file that has the system's lock, until the last one inside is out


_LOCKS, _LOCKS_GUARD = [], threading.Lock()


def _lock_names(path, stream):
    """What tells that two paths are one lock file: the file's identity on its disk where it has one, and its path with
    links, short names and the \\\\?\\ spelling worked out."""
    name = os.path.normcase(os.path.realpath(path))
    for prefix, plain in (('\\\\?\\unc\\', '\\\\'), ('\\\\?\\', '')):
        if name.startswith(prefix):
            name = plain + name[len(prefix):]
            break
    info = os.fstat(stream.fileno())
    return {name, (info.st_dev, info.st_ino)} if info.st_ino else {name}


def _take(stream):
    if os.name == 'nt':
        import msvcrt
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextlib.contextmanager
def exclusive(path, wait):
    """Only one thread of one process at a time inside, for everyone using this lock file; LockBusy after `wait`
    seconds. The system lets go of it when a process ends in any way. A thread that is inside may enter again."""
    path, until = Path(path), time.monotonic() + wait
    path.parent.mkdir(parents=True, exist_ok=True)
    stream, lock = open(path, 'a+b'), None    # closing it lets go of the file's lock
    try:
        names = _lock_names(path, stream)     # (kept only while the file is open, so no later file can have them)
        with _LOCKS_GUARD:
            lock = next((one for one in _LOCKS if one.names & names), None)
            if lock is None:
                lock = _Lock()
                _LOCKS.append(lock)
            lock.names |= names
            lock.users += 1
        try:
            if not lock.thread.acquire(timeout=max(0, until - time.monotonic())):
                raise LockBusy(str(path))
            try:
                while lock.native is None:
                    try:
                        stream.seek(0)
                        _take(stream)
                        lock.native = stream
                    except OSError as error:
                        if error.errno in (errno.ENOSYS, getattr(errno, 'EOPNOTSUPP', None), getattr(errno, 'ENOTSUP', None)):
                            lock.native = stream      # a phone's shared storage has no file locks; the app is one process there
                            break
                        if error.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                            raise
                        if time.monotonic() >= until:
                            raise LockBusy(str(path)) from error
                        time.sleep(0.05)
                lock.depth += 1
                try:
                    yield
                finally:
                    lock.depth -= 1
            finally:
                if not lock.depth and lock.native:
                    lock.native.close()       # before the next thread tries the file
                    lock.native = None
                lock.thread.release()
        finally:
            with _LOCKS_GUARD:
                lock.users -= 1
                if not lock.users:
                    _LOCKS.remove(lock)
    finally:
        if lock is None or lock.native is not stream:
            stream.close()


ADMIN_ONLY = ('gameassets/masterdata', 'gameassets/language')
WINDOWS = os.name == 'nt'


def reset_permissions(root=None):
    """Windows: give the folders older versions staged with tempfile (see new_folder) their parent's permissions again,
    so users who do not run as admin can read and change them. Needs admin when such a folder is there; harmless
    otherwise. -> [(folder, ok, output)] for each folder present"""
    if not WINDOWS:
        return []
    root = Path(root) if root is not None else home()
    results = []
    for relative in ADMIN_ONLY:
        folder = root.joinpath(*relative.split('/'))
        if folder.is_dir():
            r = subprocess.run(['icacls', str(folder), '/reset', '/T', '/C', '/Q'], capture_output=True, text=True,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            results.append((relative, r.returncode == 0, (r.stdout + r.stderr).strip()))
    return results
