"""Putting new stock game data (MasterData and LocalizeText) in place of the old: several renames, so every step is
written down first and can be undone, also by the next start.

A stage folder holds the new files under the paths they go to. Beside them:
  swap.json    written whole before the first rename: the parts, and whether each was there before
  replaced/    the old parts, moved here
  swap-done    the swap is through. Both files are renamed into place, so each is there whole or not at all, and whether
               swap-done is there is all that says whether the swap counts.
A stage with a swap.json is never just deleted: it may hold the only copy of the old data. recover() puts that back, or
ends a swap that was through, whoever made it: a phone import's stage also has asset lists to add (_finish). A swap that
counts keeps its stage until the journals of all older ones are gone, as undoing one of those would undo it too. All of it
runs under masterdata_patches.live_lock, so no live data is made from half of each.

Used by the phone's Import game data (engine/android_runtime.py) and by engine/client_ingest.py (downloads, PC imports).
"""
import json
import logging
import os
from pathlib import Path
import shutil

JOURNAL, DONE, REPLACED = 'swap.json', 'swap-done', 'replaced'
IMPORT = '.import-game-data-'                                          # the phone's Import game data
STAGES = (IMPORT + '*', 'gameassets/.client-ingest-*')                 # under the install's folder
ALLOWED = ('gameassets/masterdata/', 'gameassets/language/')


class RecoveryFailed(ValueError):
    """Old game data could not be put back yet; its stage folder is kept."""


def _write(path, data):
    """The whole file or none of it, on the disk when this returns."""
    part = path.with_name(path.name + '.part')
    with open(part, 'wb') as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    os.replace(part, path)
    if os.name != 'nt':                   # (Windows cannot open a folder for this)
        try:
            folder = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(folder)
            finally:
                os.close(folder)
        except OSError:
            pass


def _done(stage):
    return os.path.lexists(stage / DONE)


def _journal(stage):
    """(its number, [[part, whether it was there before]]). ValueError when it is not one."""
    journal = json.loads((stage / JOURNAL).read_text(encoding='utf-8'))
    try:
        number, parts = int(journal.get('number', 0)), [(str(part), bool(existed)) for part, existed in journal['parts']]
    except (AttributeError, KeyError, TypeError) as error:
        raise ValueError(f'{JOURNAL} is damaged') from error
    if any(not part.startswith(ALLOWED) or '\\' in part or '..' in part.split('/') for part, _ in parts):
        raise ValueError(f'{JOURNAL} names other files than game data')
    return number, parts


def pending(home):
    """The stage folders whose swap is not settled, the newest first."""
    def order(stage):
        try:
            return _journal(stage)[0], (stage / JOURNAL).stat().st_mtime_ns
        except (OSError, ValueError):
            return float('inf'), 0
    return sorted((stage for pattern in STAGES for stage in Path(home).glob(pattern) if os.path.lexists(stage / JOURNAL)),
                  key=order, reverse=True)


def discard(stage):
    """Delete a stage that is settled. Its journal goes first, so what may be left of it is never taken for a swap to
    undo. -> None, or the error that kept the journal there."""
    try:
        (stage / JOURNAL).unlink(missing_ok=True)
    except OSError as error:
        return error
    shutil.rmtree(stage, ignore_errors=True)
    return None


def leave(stage):
    """Done with a stage, however it went: deleted, unless its swap is not settled. -> whether it was deleted"""
    if os.path.lexists(stage / JOURNAL):
        return False
    shutil.rmtree(stage, ignore_errors=True)
    return True


def roll_back(home, stage):
    """Put back what a swap replaced, whichever of its renames ran. Can be run again when it fails part way."""
    for part, existed in reversed(_journal(stage)[1]):
        target, previous = Path(home) / part, stage / REPLACED / part
        if existed and not os.path.lexists(previous):
            continue                     # never moved, or back already: target is the old one
        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
        elif os.path.lexists(target):
            target.unlink()
        if existed:
            os.replace(previous, target)
    (stage / JOURNAL).unlink()           # undone: nothing left for recover


def _swap(home, stage, parts):
    number = max((n for n in (_number(other) for other in pending(home)) if n is not None), default=0) + 1
    journal = {'number': number, 'parts': [[part, os.path.lexists(home / part)] for part in parts]}
    _write(stage / JOURNAL, json.dumps(journal).encode('utf-8'))
    try:
        for part in parts:
            target, previous = home / part, stage / REPLACED / part
            if os.path.lexists(target):
                previous.parent.mkdir(parents=True, exist_ok=True)
                os.replace(target, previous)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(stage / part, target)
        _write(stage / DONE, b'')
    except BaseException:
        if not _done(stage):             # (stopped just after it was: recover ends it)
            roll_back(home, stage)
        raise


def _number(stage):
    try:
        return _journal(stage)[0]
    except (OSError, ValueError):
        return None


def _finish(home, stage):
    """The last steps of a swap that is through, which can be taken again. A phone import: take the live MasterData built
    from the old data out of use (made again at the next start, engine/net.py start) and add the zip's phone asset lists
    to those already here. The others have none."""
    if not stage.name.startswith(IMPORT):
        return
    from engine import masterdata_patches
    masterdata_patches.retire_live(home)
    for platform in ('android', 'ios'):
        index = stage / 'gameassets/fileindex' / platform
        if index.is_dir():
            for revision in index.iterdir():
                destination = home / 'gameassets/fileindex' / platform / revision.name
                if revision.is_dir() and not destination.exists():
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(revision, destination)


def _settle(home, stage, older):
    """The swap of stage is through: its last steps, and then the stages go. Older swaps that could not be undone go
    first: what they hold was replaced, and stage is what tells the next start so."""
    for one in (*older, stage):
        if _done(one):
            _finish(home, one)
    if all([discard(one) is None for one in older]):
        discard(stage)


def install(home, stage, parts):
    """Swap stage's parts in. When that fails the old ones are put back, or stay in the stage for recover. The caller
    holds live_lock."""
    home, stage = Path(home), Path(stage)
    try:
        recover(home)
    except (OSError, ValueError) as error:          # it is replaced as a whole now
        logging.getLogger('svc').warning('game data: %s', error)
    _swap(home, stage, parts)
    _settle(home, stage, [one for one in pending(home) if one != stage])


def recover(home):
    """Settle what swaps that were cut off left: one that was through gets its last steps, any other is undone.
    RecoveryFailed when that does not work now; its stage stays for another try."""
    home = Path(home)
    if pending(home):
        from engine import masterdata_patches
        with masterdata_patches.live_lock(home):
            stages = pending(home)                  # again: another one may have settled them meanwhile
            for at, stage in enumerate(stages):
                try:
                    if _done(stage):
                        _settle(home, stage, stages[at + 1:])
                        break
                    if _number(stage) is None and not os.path.lexists(stage / REPLACED):
                        (stage / JOURNAL).read_bytes()         # (it can be read, and older versions wrote it in place)
                        logging.getLogger('svc').info('game data: an update stopped before it changed anything')
                    else:
                        roll_back(home, stage)
                        logging.getLogger('svc').warning('game data: an update was cut off part way; the previous game '
                                                         'data was put back')
                    discard(stage)
                except (OSError, ValueError) as error:        # the older ones wait: they are undone in order
                    raise RecoveryFailed(f'{stage.name}: {error}') from error
    for pattern in STAGES:                          # what a settled one left
        for stage in home.glob(pattern):
            if _done(stage) and not os.path.lexists(stage / JOURNAL):
                shutil.rmtree(stage, ignore_errors=True)
