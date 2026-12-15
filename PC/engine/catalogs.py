"""Strict per-platform Octo catalogs for the experimental EC Local fork.

Input is *decrypted protobuf* (Octo Database), not encrypted octocacheevai.
This module has no filesystem side-effects other than reading configured files.
"""
from __future__ import annotations

import json
import hashlib
import logging
import os
import re
import secrets
import stat
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
from functools import lru_cache
import threading

MAX_CATALOG_SIZE = 64 * 1024 * 1024

# Lists ECR made itself. The server adds files to the game's asset list and gives the result a higher number; the game
# saves what it is sent (octocacheevai), and that copy can come back here as if it were a new list. 12-09: a player's
# r1366413, r366 with ECR's files, was used over r368 from then on and asked the data server for files only r366 names.
#
# What says where a list comes from:
# - The record of what this install served (SERVED): a list with the number and the records of one of those is that one.
#   This is proof, and not even the data server's word stands against it, unless its list has another download address:
#   ECR and the game never change that, so it is the publisher's correction.
# - The data server, whose lists are noted as they are installed (ORIGIN).
#   Both are kept as empty files whose names say it all. Nobody has to read them, so a program that has one open (a virus
#   scanner, OneDrive) hides nothing, none can be half written, and a note about one list is never taken for another's.
# - ECR's files. Each one ECR adds or puts back is named after its own MD5: two letters for the kind (S, A, I or X for
#   the platform, then R for storyart or V for restored; CP outfits; KW weapons) and four digits of the MD5, the first
#   four unless that name was taken, then the four from the next one on. One such file is enough to set a list aside
#   that only a player's folder vouches for. It is not proof: about one list in a thousand would have one by chance, so
#   the data server may have one (FILES_BY_CHANCE), not several.
# - Its number, when that is one only ECR gives (ECR_REVISION; the last ones the publisher made are Steam 368, Android
#   493 or 524 and iOS 492 or 535). Only a guess: such a list can be installed, but is used when there is no other.
# Anything else is taken for the game's own, also when it holds just what an older one does: a later list may go back.
ECR_OBJECT = re.compile(r'(?:[SAIX][RV]|CP|KW)([0-9a-f]{4})')
ECR_DIGITS = range(29)             # where in the MD5 the digits may start (storyart, restored, costume_poc, kh_buster_sword)
FILES_BY_CHANCE = 1
ECR_REVISION = 10000
SERVED = 'served-lists'            # gameassets/: <platform id>/<number>/<digest of the records>, and the same with the
                                   # digest of the download address after it, for each list ECR served with changes
ORIGIN = 'origin-'                 # beside a catalog.pb: origin-<SHA-256, shortened> of a list the data server gave
LOCK = 'fileindex.lock'            # gameassets/: held while a list is compared and installed
LOCK_WAIT = 30
UNREADABLE = (OSError, ValueError, IndexError, KeyError, TypeError, AttributeError)


class ListRefused(ValueError):
    """A list that is not installed, because of where it comes from or what it would replace."""


class ListUnusable(ValueError):
    """Every list a platform has could not be read."""


def ecr_files(md5s):
    """The objects in {object: md5} that ECR added (see above)."""
    out = []
    for obj, md5 in md5s.items():
        match = ECR_OBJECT.fullmatch(obj)
        if match and any(md5.startswith(match[1], k) for k in ECR_DIGITS):
            out.append(obj)
    return out


def _varint(data: bytes, offset: int):
    val = 0
    for n in range(10):
        if offset >= len(data):
            raise ValueError('Truncated protobuf varint')
        b = data[offset]
        offset += 1
        val |= (b & 127) << (7 * n)
        if b < 128:
            return val, offset
    raise ValueError('Oversized protobuf varint')


def _encode_varint(value: int):
    if value < 0:raise ValueError('Negative varint')
    b = bytearray()
    while value > 127:
        b.append((value & 127) | 128)
        value >>= 7
    b.append(value)
    return bytes(b)


def fields(raw: bytes):
    """Yield (field number, wire type, interpreted value, original encoded field)."""
    pos = 0
    while pos < len(raw):
        begin = pos
        tag, pos = _varint(raw, pos)
        field, wire = tag >> 3, tag & 7
        if not field: raise ValueError('Invalid protobuf field zero')
        if wire == 0:
            value, pos = _varint(raw, pos)
        elif wire == 2:
            length, pos = _varint(raw, pos)
            if length > len(raw) - pos: raise ValueError('Truncated length-delimited field')
            value = raw[pos:pos + length]
            pos += length
        elif wire in (1, 5):
            size = 8 if wire == 1 else 4
            if pos + size > len(raw):raise ValueError('Truncated fixed field')
            value = raw[pos:pos + size]
            pos += size
        else:
            raise ValueError(f'Invalid/unsupported wire type {wire}')
        yield field, wire, value, raw[begin:pos]


def replace_url_format(payload: bytes, new_url: str):
    """Replace only database field 5, preserving every other protobuf field."""
    if not new_url.startswith('https://') or new_url.count('{o}') != 1:
        raise ValueError('url_format_override must be HTTPS and contain {o} once')
    value = new_url.encode('utf8')
    modified = False
    result = bytearray()
    for field, wire, data, original in fields(payload):
        if field == 5:
            if wire != 2:raise ValueError('Unexpected Octo URL field type')
            result.extend(_encode_varint((5 << 3) | 2))
            result.extend(_encode_varint(len(value)))
            result.extend(value)
            modified = True
        else:
            result.extend(original)
    if not modified:raise ValueError('Catalog missing urlFormat field 5')
    return bytes(result)


PACKED = (7, 8)                    # a record's tags and dependencies: numbers, written together or one by one


def _packed(raw):
    out, at = [], 0
    while at < len(raw):
        one, at = _varint(raw, at)
        out.append(one)
    return out


def inspect_catalog(payload: bytes):
    revision = None
    url = None
    md5s = {}
    count = 0
    total = 0
    for f, wire, val, _ in fields(payload):
        if f == 1 and wire == 0:
            revision = val
        elif f == 5 and wire == 2:
            url = val.decode('utf8')
        elif f in (2, 4) and wire == 2:
            item = {}
            for k, kind, v, _raw in fields(val):
                item[k] = v
                if kind == 2 and k in PACKED:
                    _packed(v)
            if item.get(9) == 4:  # DELETE state
                continue
            name, md5 = item.get(11), item.get(10)
            if name is not None and md5 is not None:
                if not isinstance(name, bytes) or not isinstance(md5, bytes) or not isinstance(item.get(4, 0), int):
                    raise ValueError('Octo record has a field of the wrong type')
                key = name.decode('ascii')
                digest = md5.decode('ascii').lower()
                if key in md5s and md5s[key] != digest:
                    raise ValueError(f'Conflicting hashes for Octo object {key}')
                md5s[key] = digest
                count += 1
                total += item.get(4, 0)
    if revision is None or url is None or count == 0:
        raise ValueError('Not a complete Octo database')
    return revision, url, md5s, count, total


_BUILDING = threading.RLock()


def _built(catalog, name, make):
    """catalog's list `name`, made by make() once and kept in its __dict__ (where storyart.extend may already have put
    one). The game asks for many files at once, and functools.cached_property lets every thread asking at the same
    time make its own copy (Python 3.12 and later) or, before 3.12, takes a lock of its own that could deadlock with
    this one; so these are plain properties."""
    found = catalog.__dict__.get(name)
    if found is not None:
        return found
    with _BUILDING:
        if name not in catalog.__dict__:
            catalog.__dict__[name] = make()
        return catalog.__dict__[name]


@dataclass(frozen=True)
class Catalog:
    platform_id: str
    label: str
    data: bytes
    revision: int
    url_format: str
    md5s: Mapping[str, str]
    count: int
    total_bytes: int

    @property
    def platform(self):
        return self.label

    def entries(self):
        return self._entries

    @property
    def ecr_files(self):
        """The files in this list that ECR added."""
        return _built(self, 'ecr_files', lambda: ecr_files(self.md5s))

    @property
    def records(self):
        """A digest of every record in use: two lists share it only when they differ in nothing but their number, address,
        deleted records and the way they were written. (The game writes the list it was sent its own way.)"""
        return _built(self, 'records', self._records)

    def _records(self):
        rows = []
        for field, wire, value, _ in fields(self.data):
            if field == 3:
                rows.append(repr((field, value)))
            elif field in (2, 4) and wire == 2:
                items = []
                for number, kind, item, _ in fields(value):
                    if kind == 2 and number in PACKED:
                        items += [(number, one) for one in _packed(item)]
                    elif kind != 0 or item:                    # zero is what leaving it out means
                        items.append((number, item))
                if (9, 4) not in items:
                    items.sort(key=lambda item: item[0])
                    rows.append(repr((field, items)))
        rows.sort()
        return hashlib.sha256('\n'.join(rows).encode()).hexdigest()

    # The lists below are worked out from the whole asset list the first time they are asked for, which takes
    # seconds on a phone. Each is made once: a call asking while another makes it waits for that one (_built).
    @property
    def contents(self):
        """Every MD5 the list holds (lower case)."""
        return _built(self, 'contents', lambda: frozenset(md5.lower() for md5 in self.md5s.values()))

    @property
    def sizes(self):
        """object name -> its size in bytes, as the index gives it."""
        def make():
            by_md5 = {md5: size for _, md5, size in self._entries}     # entries keep one object per MD5
            return {obj: by_md5[md5.lower()] for obj, md5 in self.md5s.items() if md5.lower() in by_md5}
        return _built(self, 'sizes', make)

    @property
    def local_keys(self):
        """object name -> the key a game client caches it under: 'A<id>' for asset bundles, 'R<id>' for resources
        (folder octo/v1/<app>/<last digit>/<hex of the key>/<md5> in an installed client, see files.py)."""
        return _built(self, 'local_keys', self._local_keys)

    def _local_keys(self):
        out = {}
        for field, wire, value, _ in fields(self.data):
            if field in (2, 4) and wire == 2:
                item = {k: v for k, _, v, _ in fields(value)}
                if isinstance(item.get(1), int) and 11 in item:
                    out[item[11].decode('ascii')] = ('A' if field == 2 else 'R') + str(item[1])
        return out

    @property
    def md5_keys(self):
        """md5 -> the client cache keys holding that content. Phones and Steam list the same sound and video files
        under different ids, so a phone's file can be found in Steam's cache by its checksum."""
        return _built(self, 'md5_keys', self._md5_keys)

    def _md5_keys(self):
        out = {}
        for obj, key in self.local_keys.items():
            md5 = self.md5s.get(obj)
            if md5:
                out.setdefault(md5.lower(), []).append(key)
        return out

    @property
    def _entries(self):
        return _built(self, '_entries', self._read_entries)

    def _read_entries(self):
        out = {}
        for field, wire, value, _ in fields(self.data):
            if field in (2, 4) and wire == 2:
                item = {k: v for k, _, v, _ in fields(value)}
                if item.get(9) == 4 or 10 not in item or 11 not in item:
                    continue
                obj, md5 = item[11].decode('ascii'), item[10].decode('ascii').lower()
                if not re.fullmatch(r'[A-Za-z0-9]{1,16}', obj) or not re.fullmatch(r'[0-9a-f]{32}', md5):
                    raise ValueError('Invalid Octo object or MD5')
                size = item.get(4, 0)
                if not isinstance(size, int) or size < 0:
                    raise ValueError('Invalid Octo object size')
                if md5 in out and out[md5][2] != size:
                    raise ValueError('Conflicting sizes for the same MD5')
                out[md5] = (obj, md5, size)
        return list(out.values())


class CatalogRegistry:
    def __init__(self, catalogs: dict[str, Catalog]):
        self.catalogs = catalogs
        self.ignored = []              # (Installed, why): newer lists passed over for the one in use
        self.failed = []               # (path, error): installed lists that could not be read
        self.unusable = {}             # platform -> ListUnusable: it has lists, and none can be read
        self.objects = {}
        self.locations = {}
        for c in catalogs.values():
            c.entries()  # validate identifiers before using them as paths
            for obj, md5 in c.md5s.items():
                old = self.objects.get(obj)
                if old is not None and old != md5:
                    raise ValueError(f'Object name collision across platforms: {obj}')
                self.objects[obj] = md5
                self.locations.setdefault(obj, []).append(c)

    def get(self, platform_id: str):
        return self.catalogs.get(platform_id)

    @classmethod
    def from_config(cls, root: Path, config_path: Path):
        config = json.loads(config_path.read_text(encoding='utf8'))
        catalogs = {}
        for ident, entry in config['platforms'].items():
            if not ident.isdecimal() or len(ident) > 20:
                raise ValueError(f'Invalid numeric platform identifier {ident!r}')
            relative = Path(entry['file'])
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('Catalog file paths must remain within the fork directory')
            resolved = (root / relative).resolve()
            if not resolved.is_relative_to(root.resolve()):
                raise ValueError('Catalog symlink escapes the fork directory')
            if resolved.stat().st_size > MAX_CATALOG_SIZE:
                raise ValueError(f'Catalog is too large: {ident}')
            raw = resolved.read_bytes()
            # SecureFile mode 0 is NOT a protobuf; require already-extracted database.
            override = entry.get('url_format_override')
            if override:raw = replace_url_format(raw, override)
            rev, url, md5, count, total = inspect_catalog(raw)
            expected = entry.get('expected_revision')
            if expected is not None and rev != expected:
                raise ValueError(f'Catalog {ident} revision {rev} != expected {expected}')
            catalogs[ident] = Catalog(ident, entry.get('label', ident), raw, rev, url, md5, count, total)
        return cls(catalogs)


# The platform ids the clients put in their Octo requests (/v1/list/<id>/...), as recorded from each client.
DEFAULT_IDS = {'steam': '323173179', 'android': '223173179', 'ios': '123173179'}

# File-serving options in gameassets/fileindex/platforms.json (all optional).
#   "steam_cache": true     serve files from the installed game client's own download cache (default on)
SETTING_DEFAULTS = {'steam_cache': True}


def _platforms_json(root):
    from engine import storage
    root = Path(root) if root is not None else storage.home()
    return root, root / 'gameassets' / 'fileindex' / 'platforms.json'


def settings(root=None):
    """The file-serving options above, defaults filled in. Unreadable or invalid values fall back to the defaults."""
    root, path = _platforms_json(root)
    try:
        config = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        config = {}
    out = dict(SETTING_DEFAULTS)
    for key, default in SETTING_DEFAULTS.items():
        if isinstance(config.get(key), type(default)):
            out[key] = config[key]
    return out


def save_settings(root=None, **changes):
    """Update the file-serving options in platforms.json, keeping everything else in the file."""
    root, path = _platforms_json(root)
    try:
        config = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        config = {}
    for key, value in changes.items():
        if key not in SETTING_DEFAULTS:
            raise ValueError(f'Unknown setting {key}')
        if not isinstance(value, bool):
            raise ValueError(f'{key} must be true or false')
        config[key] = value
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
    return settings(root)


def _bytes(path):
    with open(path, 'rb') as file:
        raw = file.read(MAX_CATALOG_SIZE + 1)
    if len(raw) > MAX_CATALOG_SIZE:
        raise ValueError('Catalog exceeds 64 MiB')
    return raw


# Kept by what is in the file: another one in its place may have the same size and time.
@lru_cache(maxsize=12)
def _read_catalog(filename, raw, ident, platform):
    candidate = Path(filename)
    rev, url, md5s, count, total = inspect_catalog(raw)
    if not url.startswith('https://') or url.count('{o}') != 1:
        raise ValueError('Invalid catalog URL format')
    if candidate.name == 'catalog.pb' and candidate.parent.name != str(rev):
        raise ValueError(f'Catalog revision does not match folder: {candidate}')
    return Catalog(ident, platform, raw, rev, url, md5s, count, total)


def _is_noted(path):
    """The note is there. (lstat: that also works while another program has the file open for itself.)"""
    try:
        os.lstat(path)
        return True
    except (FileNotFoundError, NotADirectoryError):
        return False


def _note(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'ab') as out:
        os.fsync(out.fileno())


def _origin(folder, raw):
    return folder / (ORIGIN + hashlib.sha256(raw).hexdigest()[:32])


def served_folder(root, ident, revision):
    """Where the lists this install served under that number are noted."""
    return Path(root) / 'gameassets' / SERVED / str(ident) / str(revision)


def _served_notes(root, catalog):
    """(the note for these records, the one for these records with this download address, the one that says an address
    they were served with may not be noted)"""
    note = served_folder(root, catalog.platform_id, catalog.revision) / catalog.records[:32]
    return (note, note.with_name(f'{note.name}-{hashlib.sha256(catalog.url_format.encode()).hexdigest()[:16]}'),
            note.with_name(f'{note.name}-unfinished'))


class Installed:
    """One list on disk and what is known of where it comes from."""

    def __init__(self, path, catalog, root):
        self.path, self.catalog, self._root = Path(path), catalog, root
        self._trusted = self._known = None

    @property
    def revision(self):
        return self.catalog.revision

    @property
    def trusted(self):
        """The data server gave this very list."""
        if self._trusted is None:
            self._trusted = _is_noted(_origin(self.path.parent, self.catalog.data))
        return self._trusted

    @property
    def served(self):
        """This install served this very list, with changes of its own."""
        if self._known is None:
            # (the folder first: most numbers were never served, and the digest of all records takes a while)
            if not _is_noted(served_folder(self._root, self.catalog.platform_id, self.revision)):
                self._known = False
            else:
                # The data server may correct the address of the same records, so for its lists the records alone say
                # nothing, unless the address they were served with could not be noted.
                records, with_address, unfinished = _served_notes(self._root, self.catalog)
                self._known = (_is_noted(with_address) or _is_noted(unfinished)
                               or not self.trusted and _is_noted(records))
        return self._known

    @property
    def ecr_made(self):
        return self.served or bool(self.catalog.ecr_files) and not self.trusted

    @property
    def unproven(self):
        """Nothing says where it comes from, and its number is one only ECR gives."""
        return self.revision >= ECR_REVISION and not self.trusted

    @property
    def standing(self):
        return 0 if self.ecr_made else 1 if self.unproven else 2


def _writing(root):
    """Alone at the installed lists, among every ECR on this PC (storage.exclusive)."""
    from engine import storage
    return storage.exclusive(Path(root) / 'gameassets' / LOCK, LOCK_WAIT)


def remember_served(root, registry, native):
    """Note every served list whose number is not its own ({platform id: number} in native), so a copy the game saves is
    known if it comes back. One with several of ECR's files shows it by those. Any one of the notes is enough to know
    the list by, so when one cannot be written the others still are, and then the error is raised."""
    failed = None
    for ident, catalog in registry.catalogs.items():
        if catalog.revision != native.get(ident) and len(catalog.ecr_files) <= FILES_BY_CHANCE:
            try:
                records, with_address, unfinished = _served_notes(root, catalog)
                if _is_noted(records) and _is_noted(with_address) and not _is_noted(unfinished):
                    continue
            except OSError as error:
                failed = failed or error
                continue
            whole = True
            for note in (unfinished, with_address, records):
                try:
                    _note(note)
                except OSError as error:
                    failed = failed or error
                    whole = whole and note == unfinished
            if whole:
                try:
                    unfinished.unlink(missing_ok=True)
                except OSError as error:   # (the next start does it)
                    failed = failed or error
    if failed:
        raise failed


def _publish(path, data):
    """Write data as path, all of it or nothing: what is there stays when that fails."""
    part = path.with_name(f'{path.name}.{secrets.token_hex(6)}.part')
    try:
        with open(part, 'wb') as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        for delay in (0.1, 0.2, 0.4, 0.8, None):
            try:
                os.replace(part, path)
                return
            except PermissionError:        # held open for a moment by a sync program or a virus scanner
                if delay is None:
                    raise
                time.sleep(delay)
    finally:
        try:
            part.unlink(missing_ok=True)
        except OSError:
            pass


def platform_ids(root):
    """{platform: the id its game asks with}: DEFAULT_IDS, or what platforms.json says instead."""
    path = Path(root) / 'gameassets' / 'fileindex' / 'platforms.json'
    config = json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
    ids = dict(DEFAULT_IDS, **config.get('platform_ids', {}))
    for platform, ident in ids.items():
        if platform not in DEFAULT_IDS or not isinstance(ident, str) or not ident.isdecimal():
            raise ValueError('Invalid platform ID configuration')
    return ids


def list_files(platform, root):
    """([the file of every list a platform has here], [(folder or file, error)] for what could not be looked at)."""
    root = Path(root)
    folder = root / 'gameassets' / 'fileindex' / platform
    names, paths, failed = [], [], []
    try:
        names = sorted(os.listdir(folder))             # not glob, which passes over a folder it may not read
    except FileNotFoundError:
        pass
    except OSError as error:
        failed.append((folder, error))
    candidates = [folder / name / 'catalog.pb' for name in names]
    if platform == 'steam':                # where an old install kept it (storage.migrate moves it to r368's folder)
        candidates.append(root / 'gamedata' / 'assets.list')
    for path in candidates:
        try:
            if not stat.S_ISREG(os.stat(path).st_mode):
                raise ValueError('not a file')
            paths.append(path)
        except (FileNotFoundError, NotADirectoryError):
            if os.path.islink(path):
                failed.append((path, ValueError('a link to nothing')))
        except ValueError as error:
            failed.append((path, error))
        except OSError as error:
            failed.append((path, error))
    return paths, failed


def has_list(platform, root):
    """Whether a platform has a list here, readable or not."""
    return any(list_files(platform, root))


def installed(platform, root):
    """([Installed], [(path, error)]): every list a platform has here, and those that could not be read. A bad one
    never hides the others."""
    ident = platform_ids(root)[platform]
    paths, failed = list_files(platform, root)
    usable = []
    for path in paths:
        try:
            one = Installed(path, _read_catalog(str(path), _bytes(path), ident, platform), root)
            one.standing                       # worked out here, where what is wrong with it only costs this one
            usable.append(one)
        except UNREADABLE as error:
            failed.append((path, error))
    return usable, failed


def read_now(platform, root):
    """[Installed], each list checked to the last record, for work that has to know them all: raises for anything that
    cannot be read or is not right, also in what tells where they come from."""
    ident = platform_ids(root)[platform]
    paths, failed = list_files(platform, root)
    if failed:
        raise failed[0][1]
    out = []
    for path in paths:
        one = Installed(path, _read_catalog(str(path), _bytes(path), ident, platform), root)
        one.standing
        one.catalog.entries()
        out.append(one)
    return out


def choose(lists):
    """(the Installed to use, [(Installed, why)] for the newer ones passed over), from a list that is not empty. The
    game's own come first, then those only their number speaks against, then ECR's; the newest of the best kind is
    used."""
    if len(lists) == 1:
        return lists[0], []
    best = max(one.standing for one in lists)
    chosen = max((one for one in lists if one.standing == best), key=lambda one: (one.revision, one.trusted))
    return chosen, [(one, 'ECR made it for the game' if one.ecr_made else
                     f'its number is one only ECR gives ({ECR_REVISION} and up), and it did not come from the data server')
                    for one in lists if one.standing < best and one.revision > chosen.revision]


def active(platform, root):
    """(the Installed this platform uses or None when it has no list, newer ones passed over, ones that failed). Every
    part of ECR that needs to know asks here."""
    usable, failed = installed(platform, root)
    while usable:
        chosen, passed = choose(usable)
        try:
            chosen.catalog.entries()       # its names are used as paths
            return chosen, passed, failed
        except UNREADABLE as error:
            usable.remove(chosen)
            failed.append((chosen.path, error))
    if failed:
        raise ListUnusable(f'The {platform} asset list could not be read: '
                           + '; '.join(f'{path} ({error})' for path, error in failed)) from failed[0][1]
    return None, [], []


def load(root=None):
    """The list each platform uses (active). Those passed over or unreadable are in the registry's ignored and failed. A
    platform with lists of which none can be read is in unusable and does not stop the others; it is raised when there
    is nothing else."""
    from engine import storage
    root = Path(root) if root is not None else storage.home()
    catalogs, ignored, failed, unusable = {}, [], [], {}
    for platform, ident in platform_ids(root).items():
        try:
            chosen, passed, bad = active(platform, root)
        except ListUnusable as error:
            unusable[platform] = error
            continue
        if chosen:
            catalogs[ident] = chosen.catalog
            ignored += passed
            failed += bad
    if unusable and not catalogs:
        raise next(iter(unusable.values()))
    registry = CatalogRegistry(catalogs)
    registry.ignored, registry.failed, registry.unusable = ignored, failed, unusable
    return registry


def select(platform='steam', root=None):
    registry = load(root)
    for catalog in registry.catalogs.values():
        if catalog.platform == platform:
            return catalog
    if platform in registry.unusable:
        raise registry.unusable[platform]
    raise ValueError(f'No {platform} catalog supplied. Place an existing catalog in gameassets/fileindex/ingest/{platform}.')


def _securefile_payload(raw):
    """Read the client's existing SecureFile wrapper; no standalone parser needed."""
    if raw[:1] == b'\x00':
        return raw[1:]
    if raw[:1] != b'\x01':
        return raw
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import unpad
    ciphertext = raw[1:]
    if not ciphertext or len(ciphertext) % 16:
        raise ValueError('Invalid encrypted Octo catalog length')
    iv = hashlib.md5(b'LvAUtf+tnz').digest()
    for seed in ('132mfd8uvkum78h6', '57lk6xzzeqmy4qay', '2heo6veklua365wl',
                 'bqra7ocyyu7he9b5', 'LkFwaWIGcHJvdG8z', 'bnVtc2IGcHJvdG8z',
                 'dGl0eWIGcHJvdG8z', 'v14uh2c77pv8xkfe'):
        key = hashlib.md5(seed.encode()).digest()
        head = AES.new(key, AES.MODE_CBC, iv).decrypt(ciphertext[:32])
        if len(head) < 17 or head[16] != 8:
            continue
        try:
            tagged = unpad(AES.new(key, AES.MODE_CBC, iv).decrypt(ciphertext), 16)
        except ValueError:
            continue
        if len(tagged) > 16 and hashlib.md5(tagged[16:]).digest() == tagged[:16]:
            return tagged[16:]
    raise ValueError('The supplied Octo catalog is corrupt or uses an unsupported format')


def ingest(platform, source, root=None, skip_unchanged=False, trusted=False):
    """Accept encrypted/plain SecureFile or a decrypted Octo database; never modify input. With skip_unchanged, a list
    already installed byte for byte is not checked or written again (-> {'unchanged': True, ...}). trusted: it comes
    from the data server, which settles what its number and contents leave open, and it may replace a list of the same
    number. Any other one is refused (ListRefused) when it would replace a different list, or when ECR made it and there
    is another to use. 'used' in the result is whether it is the list now in use."""
    from engine import storage
    root = Path(root) if root is not None else storage.home()
    if platform not in DEFAULT_IDS:
        raise ValueError('Platform must be steam, android, or ios')
    source = Path(source)
    if source.stat().st_size > MAX_CATALOG_SIZE:
        raise ValueError('Catalog exceeds 64 MiB')
    raw = source.read_bytes()
    raw = _securefile_payload(raw)
    if skip_unchanged and not trusted:
        # Already installed byte for byte (the ingest folder keeps its file): nothing to check or write again.
        for present in list_files(platform, root)[0]:
            try:
                if present.name == 'catalog.pb' and present.stat().st_size == len(raw) and present.read_bytes() == raw:
                    name = present.parent.name
                    return {'platform': platform, 'revision': int(name) if name.isdigit() else name, 'unchanged': True,
                            'path': str(present)}
            except OSError:
                continue                   # another one may still match; the rest is checked below
    candidate = Catalog(platform_ids(root)[platform], platform, raw, *inspect_catalog(raw))
    candidate.entries()
    if not candidate.url_format.startswith('https://') or candidate.url_format.count('{o}') != 1:
        raise ValueError('Catalog download URL must be HTTPS with one {o} placeholder')
    try:
        with _writing(root):               # what it is compared with is still there when it is written
            return _install(platform, root, source, candidate, trusted)
    except storage.LockBusy as error:
        raise ListRefused(f'the {platform} list r{candidate.revision} was not installed, as another ECR is installing one; '
                          'try again') from error
    except OSError as error:               # what is installed, or noted, cannot be looked at
        raise ListRefused(f'the {platform} list r{candidate.revision} cannot be checked now ({error}); try again') from error


def _install(platform, root, source, candidate, trusted):
    """ingest for a list that is whole; the caller is alone at the installed ones (_writing)."""
    rev, raw = candidate.revision, candidate.data
    folder = root / 'gameassets' / 'fileindex' / platform / str(rev)
    target = folder / 'catalog.pb'
    usable, failed = installed(platform, root)
    new = Installed(source, candidate, root)
    new._trusted = trusted
    if trusted and new.served:
        raise ListRefused(f'the {platform} list r{rev} is one this ECR made and served, not an original one')
    if trusted and len(candidate.ecr_files) > FILES_BY_CHANCE:
        raise ListRefused(f'the {platform} list r{rev} has files ECR added for the game: it is a copy of a served list, '
                          'not an original one')
    if new.ecr_made and any(not one.ecr_made for one in usable):
        raise ListRefused(f'the {platform} list r{rev} is one ECR made for the game, not a list to install')
    if trusted and candidate.ecr_files:
        logging.getLogger('svc').warning("asset index: the data server's %s r%s has a file named the way ECR names its own "
                                         '(%s); taken for chance', platform, rev, candidate.ecr_files[0])

    def done(**more):
        return {'platform': platform, 'revision': rev, 'records': candidate.count, 'objects': len(candidate.entries()),
                'path': str(target), 'used': active(platform, root)[0].path == target, **more}
    same = next((one for one in usable if one.path == target), None)
    if same and same.catalog.data == raw:
        if trusted and not same.trusted:
            try:
                _note(_origin(folder, raw))
            except OSError as error:
                if same.standing < 2:      # without the note it would not be used
                    raise ListRefused(f"the {platform} list r{rev} could not be noted as the data server's ({error}). "
                                      'Close any program using it, or let it finish syncing, and try again') from error
        return done(unchanged=True)
    if not trusted:
        if same and not same.ecr_made:
            # The game writes a list its own way: the same one written differently is no other list.
            if same.catalog.url_format == candidate.url_format and same.catalog.records == candidate.records:
                return done(unchanged=True)
            raise ListRefused(f'another {platform} list r{rev} is installed, and this one differs from it')
        locked = next((error for path, error in failed
                       if path in (target, folder.parent) and isinstance(error, OSError)), None)
        if locked:
            raise ListRefused(f'the {platform} list r{rev} that is installed cannot be read to compare them now '
                              f'({locked}); try again') from locked
    registry = {}
    for other in DEFAULT_IDS:
        if other != platform:
            try:
                chosen = active(other, root)[0]
            except ListUnusable:
                continue                   # that platform's own trouble
            if chosen:
                registry[other] = chosen.catalog
    CatalogRegistry({**registry, platform: candidate})
    made, origin = not folder.exists(), _origin(folder, raw)
    noted = trusted and not _is_noted(origin)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        if noted:                              # first, so the list is never there without it
            _note(origin)
        _publish(target, raw)
    except OSError as error:
        try:
            if noted:
                origin.unlink(missing_ok=True)
            if made:
                folder.rmdir()
        except OSError:
            pass                               # (a note says nothing about any other list)
        raise ListRefused(f'the {platform} list r{rev} could not be saved ({error}); what was installed is unchanged. '
                          'Close any program using it, or let it finish syncing, and try again') from error
    for old in folder.glob(ORIGIN + '*'):      # of the lists before this one
        if old != origin:
            try:
                old.unlink()
            except OSError:
                pass
    return done()
