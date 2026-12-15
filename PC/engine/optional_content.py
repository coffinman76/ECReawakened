"""Explicit optional-content downloads. No network is used by status or the game server."""
import json
from pathlib import Path
import secrets
import shutil
import threading

from engine import costume_poc as costume
from engine import data_access, remote_data

CATALOG = 'optional-content.json'  # Legacy combined catalog.
MAX_CATALOG = 64 * 1024
SPARE = 256 * 1024 * 1024
PACK = 'sailor-barret'
TITLE = 'Sailor Barret'
PACKS = (*costume.PACKS, *costume.WEAPON_PACKS)

def definition(pack=None):
    return costume.get_pack(pack)


def manifest_path(pack=None):
    return f'optional-content/{definition(pack).PACK_ID}.json'

def claim_message(pack=None):
    own = definition(pack)
    if own.PACK_ID in costume.WEAPON_PACKS:
        character = getattr(own, 'CHARACTER_NAME', 'Cloud')
        return f'{own.TITLE} installed. Start ECR, then exchange one 5-star Weapon Voucher in {character}’s Weapon Exchange.'
    cost = 'once for one 5-star Gear Voucher'
    return own.TITLE + ' installed. Start ECR, then claim it ' + cost + ' in Gear Exchange if the account does not already own it.'


class ContentError(ValueError):
    pass


def platforms(root, edition=None):
    if edition is None:
        from engine import edition as current
        edition = current.name()
    return costume.required_platforms(root, edition)


def parse(raw, pack=None, *, single_pack=False):
    """Only reviewed asset names and definitions are accepted; never code or URLs."""
    own = definition(pack)
    selected = own.PACK_ID
    if not isinstance(raw, bytes) or len(raw) > MAX_CATALOG:
        raise ContentError('The optional-content list is too large.')
    try:
        catalog = json.loads(raw)
        if not isinstance(catalog, dict) or catalog.get('format') != 1 or not isinstance(catalog.get('packs'), list):
            raise ValueError()
        entries = catalog['packs']
        found = [p for p in entries if isinstance(p, dict) and p.get('id') == selected]
        if len(found) > 1 or (single_pack and (len(entries) != 1 or not found)):
            raise ValueError()
        if not found:
            return None
        pack = found[0]
        if (type(pack.get('revision')) is not int or not 1 <= pack['revision'] < 2**31
                or pack.get('definition') != 1 or pack.get('region') != 'gl'
                or not isinstance(pack.get('platforms'), dict) or not pack['platforms']
                or set(pack['platforms']) - {'steam', 'android', 'ios'}):
            raise ValueError()
        clean = {'id': selected, 'revision': pack['revision'], 'definition': 1, 'region': 'gl', 'platforms': {}}
        for platform, entry in pack['platforms'].items():
            if not isinstance(entry, dict):
                raise ValueError()
            manifest = {'format': 2, 'platform': platform, 'revision': clean['revision'],
                        'files': entry.get('files'),
                        **costume.content_identity(selected)}
            costume._validate_manifest(manifest, pack=own.PACK_ID)
            # Filter extra remote fields, especially hosts, paths and display text.
            clean['platforms'][platform] = {'files': [
                {key: row[key] for key in ('template', 'name', 'file', 'md5', 'size', 'crc')}
                for row in manifest['files']]}
        return clean
    except (ValueError, TypeError, KeyError, UnicodeError):
        raise ContentError('The optional-content list is incompatible. Update ECR or ask the server owner.') from None


def _cache(root, pack=None):
    suffix = '' if pack is None else '-' + definition(pack).PACK_ID
    return Path(root) / f'gameassets/optional-content-cache{suffix}.json'


def _save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.' + secrets.token_hex(6) + '.tmp')
    try:
        tmp.write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def _status_one(root, edition, selected):
    """Local metadata only, suitable for each launcher poll; never hashes a whole pack."""
    needed = platforms(root, edition)
    own = costume.content_state(root, needed, pack=selected)
    try:
        try:
            raw = _cache(root, selected).read_bytes()
        except FileNotFoundError:
            pack = parse(_cache(root).read_bytes(), selected)
        else:
            pack = parse(raw, selected, single_pack=True)
    except (OSError, ContentError):
        pack = None
    available = pack is not None and all(p in pack['platforms'] for p in needed)
    revision = pack['revision'] if pack else None
    return {'supported': True, 'id': selected, 'title': definition(selected).TITLE, **own,
            'platforms': needed, 'available': available, 'available_revision': revision,
            'download_bytes': sum(row['size'] for p in needed for row in pack['platforms'][p]['files']) if available else 0,
            'update': bool(available and revision > own.get('revision', 0))}


def status(root, edition=None):
    # Keep the original top-level Sailor fields for older launcher integrations.
    packs = [_status_one(root, edition, selected) for selected in PACKS]
    return dict(packs[0], packs=packs)


def check(root, server, stop=None, pack=None):
    own = definition(pack)
    selected = own.PACK_ID
    if stop is not None and stop.is_set():
        raise remote_data.Stopped('Stopped.')
    if data_access.installed_region(root) != 'gl':
        raise ContentError('Optional outfits currently require installed Global game data.')
    if server.region() != 'gl':
        raise ContentError('This data server does not offer the installed Global edition.')
    raw = server.fetch(manifest_path(selected), MAX_CATALOG)
    if stop is not None and stop.is_set():
        raise remote_data.Stopped('Stopped.')
    if raw is not None:
        pack = parse(raw, selected, single_pack=True)
        _save(_cache(root, selected), {'format': 1, 'packs': [pack]})
        return pack

    raw = server.fetch(CATALOG, MAX_CATALOG)
    if stop is not None and stop.is_set():
        raise remote_data.Stopped('Stopped.')
    if raw is None:
        raise ContentError('This data server does not offer optional content yet.')
    pack = parse(raw, selected)
    if pack is None:
        raise ContentError('This data server does not offer the selected outfit yet.')
    clean = []
    for ident in PACKS:
        try: offered = parse(raw, ident)
        except ContentError: offered = None
        if offered is not None: clean.append(offered)
    _save(_cache(root), {'format': 1, 'packs': clean})
    return pack


def _check_indexes(root, needed, stop=None, pack=None, revision=None):
    def check():
        if stop is not None and stop.is_set():
            raise remote_data.Stopped('Stopped.')
    try:
        costume.check_indexes(root, needed, check=check, pack=pack, revision=revision)
        problem = costume.stock_problem(root, pack=pack)
        if problem:
            raise ContentError('The installed game data does not support this optional pack. Update ECR/game data first.')
    except remote_data.Stopped:
        raise
    except ContentError:
        raise
    except (OSError, ValueError, TypeError, StopIteration):
        raise ContentError('Update or import the current Global asset lists before installing optional outfits.') from None


def install(root, server, needed, stop=None, progress=None, pack=None):
    """Publish only a complete, verified set. A failed/aborted update keeps the old set."""
    own = definition(pack)
    selected = own.PACK_ID
    root = Path(root)
    stop = stop or threading.Event()
    report = progress or (lambda update: None)
    needed = sorted(set(needed))
    if not needed or set(needed) - {'steam', 'android', 'ios'}:
        raise ContentError('No supported asset platform was selected.')
    with costume.content_lock(root):
        pack = check(root, server, stop, pack=selected)
        if any(p not in pack['platforms'] for p in needed):
            raise ContentError('The data server does not have every platform this host needs yet.')
        folder, _ = costume._recover(root, pack=selected)
        current = costume.content_state(root, needed, pack=selected)
        if pack['revision'] < current.get('revision', 0):
            raise ContentError('The data server has an older optional-content revision. Ask its owner to update it.')
        _check_indexes(root, needed, stop, pack=selected, revision=pack['revision'])
        manifest = {'format': 3, **costume.content_identity(selected),
                    'revision': pack['revision'], 'definition': 1, 'platforms': needed,
                    'files': [row for p in needed for row in pack['platforms'][p]['files']]}
        costume._validate_manifest(manifest, pack=selected)
        total = sum(row['size'] for row in manifest['files'])
        if shutil.disk_usage(root).free < total + SPARE:
            raise ContentError('Not enough free storage for optional content and 256 MB of spare space.')
        stage = folder.parent / (own.STAGE_PREFIX + secrets.token_hex(6))
        stage.mkdir()
        done = count = 0
        try:
            report({'phase': 'downloading', 'done': 0, 'total': len(manifest['files']),
                    'bytes': 0, 'total_bytes': total})
            for row in manifest['files']:
                if stop.is_set():
                    raise remote_data.Stopped('Stopped.')
                target = stage / row['file']
                target.parent.mkdir(parents=True, exist_ok=True)
                local = folder / row['file']
                if local.is_file() and costume._safe_asset(local, folder) and costume._hash_file(local) == (row['md5'], row['size']):
                    costume._store(local, target, row['md5'], row['size'])
                else:
                    got = server.fetch('blobs/by-md5/' + row['md5'][:2] + '/' + row['md5'],
                                       row['size'], into=target, stop=stop)
                    if got is None or costume._hash_file(target) != (row['md5'], row['size']):
                        raise ContentError('An optional-content asset is missing or damaged. Try Repair later.')
                done += row['size']
                count += 1
                report({'phase': 'downloading', 'done': count, 'total': len(manifest['files']),
                        'bytes': done, 'total_bytes': total})
            if stop.is_set():
                raise remote_data.Stopped('Stopped.')
            (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
            costume.publish_staged(root, stage, manifest, pack=selected)
            return {'installed': True, 'revision': pack['revision'], 'platforms': needed, 'files': count}
        finally:
            if stage.exists():
                shutil.rmtree(stage)


def message(error, server=None):
    """No remote free text or filesystem paths go to the page/log."""
    if isinstance(error, ContentError):
        return str(error)
    if isinstance(error, remote_data.Stopped):
        return 'Optional-content operation stopped. The previous installation is kept.'
    if isinstance(error, (remote_data.AccessFailed, data_access.AccessError)):
        return data_access.scrub(str(error))
    if isinstance(error, TimeoutError):
        return 'The optional-content source did not answer in time. Check the connection and try again; '\
               'the previous installation is kept.'
    from engine.logtext import error_kind
    return 'Optional content could not be downloaded (' + error_kind(error) + '). Check the source and try again.'


def main(argv=None):
    """Desktop child entry point: configuration is read locally, never from arguments."""
    import argparse
    import os
    parser = argparse.ArgumentParser(description='Check/install reviewed optional ECR content.')
    parser.add_argument('operation', choices=('content_check', 'content_install'))
    parser.add_argument('--pack', choices=PACKS, default=PACK)
    args = parser.parse_args(argv)
    root = Path(os.environ.get('EC_HOME') or os.getcwd())
    access = None
    try:
        saved = data_access.load(root)
        region = data_access.installed_region(root)
        if region != 'gl':
            raise ContentError('Optional outfits currently require installed Global game data.')
        if saved:
            access = data_access.Access(saved['server'], saved['key'])
            server = remote_data.DataServer(access=access, region=region)
        else:
            address = os.environ.get('EC_DATA_SERVER') or remote_data.saved_address(root)
            if not address:
                raise ContentError('Set a data server or save an access key first.')
            server = remote_data.DataServer(address)
        if args.operation == 'content_check':
            check(root, server, pack=args.pack)
            print('Optional-content availability checked.', flush=True)
        else:
            def progress(update):
                print(json.dumps({'optional_progress': update}), flush=True)
            install(root, server, platforms(root), progress=progress, pack=args.pack)
            print(claim_message(args.pack), flush=True)
        return 0
    except Exception as error:
        print(message(error), flush=True)
        return 3 if isinstance(error, (remote_data.AccessFailed, data_access.AccessError)) else 2
    finally:
        if access is not None:
            access.forget()


if __name__ == '__main__':
    raise SystemExit(main())
