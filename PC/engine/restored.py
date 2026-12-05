"""Game files the publisher pulled, put back from copies saved before (2026-10-21).

The game's asset lists still carry some files only as stand-ins: the REBIRTH crossover's battle wave movies
battle_wave_end2_001_01.usm to end2_011_02 are 6 KB, 1-second black clips (state 2 in the list; the real movies have 1),
and the battle waits on its movie before and after the fight. Copies of the real files saved while the event ran are
kept in gameassets/restored/ (other files go there the same way), named as the list names them
(battle_wave_end2_001_01.usm; a list name with folders, such as data/story/..., in those folders).

A file under a platform's own folder (gameassets/restored/steam/..., android/..., ios/...) goes on that platform's list
only, and takes the place of a shared file of the same name there: a Unity bundle is built for one platform (its texture
format), so a PC copy must not reach phones. A bundle (an object that unwraps to UnityFS under its list name, as the
game stores bundles) also gets the CRC the list carries for it (internaltools/eventart.py writes such files).

At start each list entry with a file there gets that file instead: its size, its checksum, a new object name and
state 1, on every platform's list that names it (phones list the same movies), and the file goes into the shared store.
The list's revision goes up whenever the set of files there changes (gameassets/restored-state.json counts the changes),
so games read the list again: a phone keeps the list it has until the revision passes it. Once files were put back,
the revision stays raised even after the folder is emptied, so a phone also reads the list again then. Nothing changes
while there never was a folder.

ECR Android has no folder a player can copy into, so it takes a zip (import_zip, Import restored files on its page):
its files, loose or under restored/ or gameassets/restored/, go into the folder as the list names them; files in another
platform's folder, and names the phone's asset list doesn't have, are skipped and named."""
import hashlib
import json
import os
import shutil
import time
import zipfile
from pathlib import Path

from engine import files

FOLDER = ('gameassets', 'restored')
STATE = ('gameassets', 'restored-state.json')
MAX_STEP = 99                  # changes counted in the revision (rev * 100 + step); more keep the last
MAX_ZIP_FILES = 20000
MAX_ZIP_EXPANDED = 2 * 1024 ** 3
MARK = {'steam': 'S', 'android': 'A', 'ios': 'I'}
STAGING = '.restored-download'     # the restored-files download's work folder inside the folder: never a restored file
CHUNK = 1024 * 1024
MAX_BUNDLE = 32 * 1024 * 1024     # a bundle is read whole for its CRC: larger ones are not put back
MAX_BLOCK = 16 * 1024 * 1024      # what one bundle block may unpack to (Unity writes 128 KB blocks)


def found(root, platform=None):
    """{list name: file} for the files in gameassets/restored: the shared ones, then (with platform) that platform's
    own folder over them. Without platform, every name in any folder."""
    base = Path(root).joinpath(*FOLDER)
    try:
        every = {p.relative_to(base).as_posix(): p for p in sorted(base.rglob('*')) if p.is_file()}
    except OSError:
        return {}
    every = {name: p for name, p in every.items() if name.split('/', 1)[0].lower() != STAGING}
    split = lambda name: name.split('/', 1) if name.split('/', 1)[0] in MARK and '/' in name else (None, name)
    out = {name: p for name, p in every.items() if split(name)[0] is None}
    for name, p in every.items():
        own, rest = split(name)
        if own is not None and (platform is None or own == platform):
            out[rest] = p
    return out


def _md5_size(path):
    """(MD5, size) of a file, read a chunk at a time: a restored movie can be a hundred MB (phones too)."""
    digest, size = hashlib.md5(), 0
    with open(path, 'rb') as stream:
        while chunk := stream.read(CHUNK):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


class _TooBig(Exception):
    """A bundle too large to read for its CRC."""


def _unwrapped(stream, size, name):
    """The plain bundle of a stored object, unwrapped in place a chunk at a time (one copy of the file in memory)."""
    from engine.storyart import _mask
    plain, got = bytearray(size), 0
    view = memoryview(plain)
    while got < size and (n := stream.readinto(view[got:])):
        got += n
    if got != size:
        raise ValueError('the file changed while read')
    mask = _mask(name)
    step = len(mask) * max(1, CHUNK // len(mask))       # whole masks: each chunk starts where the mask does
    rep = mask * (step // len(mask))
    for i in range(0, size, step):
        n = min(step, size - i)
        mixed = int.from_bytes(plain[i:i + n], 'little') ^ int.from_bytes(rep[:n], 'little')
        plain[i:i + n] = mixed.to_bytes(n, 'little')
    plain[0] = ord('U')
    return plain


def _crc_by_block(plain):
    """storyart.crc of a plain bundle, unpacking one block at a time: a small bundle can unpack to hundreds of MB.
    A block (or the block list) that unpacks to more than MAX_BLOCK, or an LZMA one asking for a larger dictionary
    (the decoder allocates it up front), raises _TooBig."""
    import struct
    import zlib
    from engine.storyart import _decompress

    def unpack(data, kind, size):
        if kind == 1 and int.from_bytes(data[1:5], 'little') > MAX_BLOCK:
            raise _TooBig('LZMA dictionary')
        return _decompress(data, kind, size)
    view = memoryview(plain)
    i = 8
    version = struct.unpack('>I', plain[i:i + 4])[0]; i += 4
    i = plain.index(b'\x00', i) + 1
    i = plain.index(b'\x00', i) + 1
    _, csize, usize, flags = struct.unpack('>qIII', plain[i:i + 20]); i += 20
    if version >= 7:
        i = (i + 15) & ~15
    if flags & 0x80:
        info, start = bytes(view[len(plain) - csize:]), i
    else:
        info, start = bytes(view[i:i + csize]), i + csize
    if flags & 0x200:
        start = (start + 15) & ~15
    if usize > MAX_BLOCK:
        raise _TooBig('block list')
    info = unpack(info, flags & 0x3F, usize)
    k = 16
    blocks = struct.unpack('>i', info[k:k + 4])[0]; k += 4
    crc, pos = 0, start
    for _ in range(blocks):
        u, c, block_flags = struct.unpack('>IIH', info[k:k + 10]); k += 10
        if u > MAX_BLOCK:
            raise _TooBig('block')
        crc = zlib.crc32(unpack(bytes(view[pos:pos + c]), block_flags & 0x3F, u), crc)
        pos += c
    return crc & 0xFFFFFFFF


def _bundle_crc(path, name):
    """The list's CRC for a bundle stored as the game stores it, or None for any other file. Only a file whose first
    bytes unwrap to UnityFS is read whole, only up to MAX_BUNDLE, and unpacked a block at a time (_crc_by_block): a
    larger one raises _TooBig. A movie is never read whole."""
    from engine.storyart import unwrap
    try:
        with open(path, 'rb') as stream:
            head = stream.read(8)
            if len(head) < 8 or not unwrap(head, name).startswith(b'UnityFS\x00'):      # the mask repeats from byte 0
                return None
            size = os.fstat(stream.fileno()).st_size
            if size > MAX_BUNDLE:
                raise _TooBig(name)
            stream.seek(0)
            plain = _unwrapped(stream, size, name)
        return _crc_by_block(plain)
    except _TooBig:
        raise _TooBig(name) from None
    except Exception:
        return None


def _holds(target, md5, size):
    """Whether the store object target holds exactly the bytes with this MD5 and size (checked, not assumed)."""
    try:
        return target.is_file() and target.stat().st_size == size and _md5_size(target) == (md5, size)
    except OSError:
        return False


def _snapshot(path, name, root):
    """(MD5, size, CRC) of the file as copied into the store: the list must describe the bytes the store serves,
    even when the file changes while it is read. A store object is used as it is only once its own bytes are checked;
    otherwise the copy is hashed as it is written and stored under the checksum of what was written (replacing a
    damaged object). The CRC comes from the stored copy too."""
    md5, size = _md5_size(path)
    target = Path(files.store_path(md5, root))
    if not _holds(target, md5, size):
        target.parent.mkdir(parents=True, exist_ok=True)
        for left in target.parent.glob('*.restored.part'):
            try:
                if time.time() - left.stat().st_mtime > 3600:
                    left.unlink()                           # a Start killed while copying (not one still running)
            except OSError:
                pass
        tmp = target.parent / f'{md5}.{os.getpid()}.{os.urandom(4).hex()}.restored.part'
        try:
            digest, size = hashlib.md5(), 0
            with open(path, 'rb') as source, open(tmp, 'wb') as out:
                while chunk := source.read(CHUNK):
                    digest.update(chunk)
                    size += len(chunk)
                    out.write(chunk)
            md5 = digest.hexdigest()
            target = Path(files.store_path(md5, root))
            if not _holds(target, md5, size):
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(tmp, target)
        finally:
            tmp.unlink(missing_ok=True)
    return md5, size, _bundle_crc(target, name)


def restore_catalog(raw, platform, available, root, used, skipped=None):
    """(list bytes with each entry named in available pointing at that file, {object: md5}); every new object is saved
    in the store. used: object names already taken. A bundle over MAX_BUNDLE keeps its list entry (its CRC could not be
    worked out) and its name goes into skipped."""
    from engine.storyart import _encode, _frames
    out, added, done = [], {}, {}
    for f, w, v in _frames(raw):
        if f in (2, 4) and w == 2:
            sub = _frames(v)
            name = next((x for ff, _, x in sub if ff == 3), b'').decode('utf-8', 'replace')
            if name in available:
                if name not in done:
                    try:
                        done[name] = _snapshot(available[name], name, root)
                    except _TooBig:
                        done[name] = None
                if done[name] is None:
                    if skipped is not None:
                        skipped.add(name)
                    out.append((f, w, v))
                    continue
                md5, size, bundle_crc = done[name]
                obj = next(o for o in (MARK.get(platform, 'X') + 'V' + md5[k:k + 4] for k in range(0, 29))
                           if o not in used and o not in added)
                added[obj] = md5
                put = {4: size, 9: 1, 10: md5.encode(), 11: obj.encode()}
                if bundle_crc is not None:
                    put[5] = bundle_crc
                v = _encode([(ff, ww, put.get(ff, x)) for ff, ww, x in sub])
        out.append((f, w, v))
    return _encode(out), added


def revision(rev, step=1):
    """The list's revision with files put back: above the list's own, and higher with each change of the folder."""
    return rev * 100 + max(1, min(step, MAX_STEP))


def _fingerprint(available):
    digest = hashlib.sha256()
    for name, path in sorted(available.items()):
        digest.update(name.encode() + b'\0' + bytes.fromhex(_md5_size(path)[0]))
    return digest.hexdigest()


def _step(root, available):
    """How many times the folder's files changed (0: never had any). Saved in gameassets/restored-state.json."""
    path = Path(root).joinpath(*STATE)
    try:
        state = json.loads(path.read_text(encoding='utf-8'))
        step, known = int(state.get('step', 0)), state.get('files')
    except (OSError, ValueError, TypeError, AttributeError):
        step, known = 0, None
    now = _fingerprint(available) if available else None
    if now != known and (available or step):
        step += 1
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            part = path.with_name(path.name + '.part')
            part.write_text(json.dumps({'step': step, 'files': now}) + '\n', encoding='utf-8')
            os.replace(part, path)
        except OSError:
            pass
    return step


def extend(registry, root, log=None):
    """The registry with the files in gameassets/restored put back in every list that names them."""
    from engine.catalogs import Catalog, CatalogRegistry, inspect_catalog
    from engine.storyart import _set_revision
    available = found(root)
    step = _step(root, available)
    if not step:
        return registry
    used = set(registry.objects)
    catalogs, named, skipped = {}, set(), set()
    for ident, catalog in registry.catalogs.items():
        raw, added = restore_catalog(catalog.data, catalog.platform, found(root, catalog.platform), root, used,
                                     skipped)
        raw = _set_revision(raw, revision(catalog.revision, step))
        rev, url, md5s, count, total = inspect_catalog(raw)
        catalogs[ident] = Catalog(ident, catalog.label, raw, rev, url, md5s, count, total)
        used |= set(added)
        if log and added:
            log.info('restored files: %s list, %d entries put back', catalog.platform, len(added))
    for catalog in catalogs.values():
        named.update(n for n in available if n.encode() in catalog.data)
    if skipped and log:
        log.warning('restored files: bundles over %d MB not put back: %s', MAX_BUNDLE // 1024 ** 2,
                    ', '.join(sorted(skipped)[:6]) + (' ...' if len(skipped) > 6 else ''))
    left = sorted(set(available) - named)
    if left and log:
        log.warning('restored files: no list names %s', ', '.join(left[:6]) + (' ...' if len(left) > 6 else ''))
    return CatalogRegistry(catalogs)


def list_names(raw):
    """Every file name an asset list names (entry field 3)."""
    from engine.storyart import _frames
    names = set()
    for f, w, v in _frames(raw):
        if f in (2, 4) and w == 2:
            name = next((x for ff, _, x in _frames(v) if ff == 3), b'')
            if name:
                names.add(name.decode('utf-8', 'replace'))
    return names


def _member(name):
    """The name a zip member has in the restored folder: without a restored/ or gameassets/restored/ prefix."""
    lowered = name.lower()
    for prefix in ('gameassets/restored/', 'restored/'):
        if lowered.startswith(prefix):
            return name[len(prefix):]
    return name


def import_zip(root, file, platform, names):
    """Put a zip's restored files into gameassets/restored. names: what the platform's asset list names.
    -> {'added', 'replaced', 'other_platform', 'unknown': [names not in the list]}. Nothing is written on an error."""
    try:
        archive = zipfile.ZipFile(file)
    except zipfile.BadZipFile:
        raise ValueError('That file is not a zip.') from None
    with archive:
        keep, seen, expanded = [], set(), 0
        result = {'added': 0, 'replaced': 0, 'other_platform': 0, 'unknown': []}
        for info in archive.infolist():
            name = info.filename
            if info.is_dir():
                continue
            if (name.startswith('/') or '\\' in name or ':' in name or
                    any(part in ('', '.', '..') for part in name.split('/'))):
                raise ValueError(f'The zip has an unsafe file name: {name!r}')
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f'The zip has a link: {name!r}')
            inside = _member(name)
            own, rest = inside.split('/', 1) if '/' in inside else (None, inside)
            if own not in MARK:
                own, rest = None, inside
            if own is not None and own != platform:
                result['other_platform'] += 1
                continue
            if rest not in names:
                result['unknown'].append(rest)
                continue
            if inside.lower() in seen:
                raise ValueError(f'The zip has {inside!r} twice.')
            seen.add(inside.lower())
            expanded += info.file_size
            if expanded > MAX_ZIP_EXPANDED or len(keep) >= MAX_ZIP_FILES:
                raise ValueError('The zip is too large.')
            keep.append((info, inside))
        if not keep:
            return result
        base = Path(root).joinpath(*FOLDER)
        stage = Path(root) / 'gameassets' / ('.restored-import-' + os.urandom(6).hex())
        try:
            written = 0
            for info, inside in keep:
                target = stage.joinpath(*inside.split('/'))
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, open(target, 'wb') as out:
                    while chunk := source.read(1 << 20):
                        written += len(chunk)
                        if written > MAX_ZIP_EXPANDED:
                            raise ValueError('The zip is too large.')
                        out.write(chunk)
            for info, inside in keep:
                target = base.joinpath(*inside.split('/'))
                result['replaced' if target.is_file() else 'added'] += 1
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(stage.joinpath(*inside.split('/')), target)
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    return result


def remove(root):
    """Delete gameassets/restored. -> how many files it held. The next start raises the lists' revision once more."""
    base = Path(root).joinpath(*FOLDER)
    count = sum(1 for p in base.rglob('*') if p.is_file()) if base.is_dir() else 0
    shutil.rmtree(base, ignore_errors=True)
    return count
