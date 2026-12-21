"""Rebuild offline MasterData from user-supplied tables and engine-owned edits.

No publisher table rows are shipped here. The recipe contains numeric edits;
new offline conditions and shop rows are generated using the user's tables.
Existing valid live files are retained, keeping their catalog URLs stable.

English text is rebuilt the same way when generated rows need names the stock
text lacks: a Gear Exchange costume's name missing from the shop text, and the
names of list cards (live/text/, named by live/x-master-language-path.txt),
unless that reference was set by hand. An added shop item (recipe "shop_item_additions") is named by its
reward's text, copied into the shop text when the shop text lacks it.

Generated Events-list cards and event towers (recipe "list_cards",
"guild_card", "escalation_cards", "event_towers") are built by engine/cards.py, as
are solo copies of co-op fights unless gameplay-settings.json has "coop_as_solo": false.
The Story screen's Crossover Stories and Event Stories titles (recipe "story_titles") are built by
engine/storytitles.py.
The launcher's ECR Rebalancing box (game.json "ecr_rebalancing", recipe "ecr_rebalancing") adds its changes only
while it is on.
"""
import base64
import contextlib
import copy
import gzip
import hashlib
import json
import logging
import marshal
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys
import time

import lz4.frame
import msgpack
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

from engine import cards, codec, edition, reunion_towers, reward_changes, storage, storytitles

PANEL_SHEET_BONUS = 99   # m_mission_bonus id = group * 100 + 99: a panel sheet's bonus of our own (#117)


def _safe_path(path, root):
    """Reject links and paths outside the chosen installation before writes."""
    path = Path(path)
    if not path.resolve().is_relative_to(root):
        raise ValueError(f'MasterData path escapes the installation: {path}')
    for candidate in (path, *path.parents):
        if candidate == root:
            break
        if candidate.is_symlink() or getattr(candidate, 'is_junction', lambda: False)():
            raise ValueError(f'MasterData folder contains a symbolic link or junction: {candidate}')
    return path


def _safe_tree(directory, root):
    _safe_path(directory, root)
    if directory.is_dir():
        for child in directory.iterdir():
            _safe_path(child, root)
            if child.is_dir():
                _safe_tree(child, root)


def _digest(data):
    return base64.b32encode(hashlib.sha256(data).digest()).decode().rstrip('=')


def _encrypt(data):
    # Stable inputs produce stable asset URLs. These are public game resources,
    # not secret messages: deriving an IV here is for reproducible local files.
    iv = hashlib.sha256(b'ECR offline MasterData v1\0' + data).digest()[:16]
    return iv + AES.new(codec.FILE_KEY, AES.MODE_CBC, iv).encrypt(pad(data, 16))


def _go_json(value):
    # the publisher's text files are written the way Go's encoder writes them (these escapes, a final newline);
    # matching it keeps unchanged text identical
    text = json.dumps(value, separators=(',', ':'), ensure_ascii=False)
    for character in '&<>\u2028\u2029':
        text = text.replace(character, '\\u%04x' % ord(character))
    return text.encode() + b'\n'


def _language(root, recipe, source):
    """English text files to serve beside the stock ones: ({live file: bytes}, {served path: live file}).

    Gear Exchange rows name each costume by its costume text id, but the client
    looks shop names up in the m_shop_item text, which lacks some costumes. Their
    names are copied there from the m_character_costume text. Generated cards and
    towers get their names (engine/cards.py), ECR Rebalancing additions theirs
    (recipe "added_texts"). Empty when
    nothing is missing or no English text is installed. The Japan edition's text (ja) is rebuilt the same way.
    """
    stock = Path(storage.path('gamedata', 'stock', 'language_catalog.enc', root=root, legacy_fallback=False))
    if not (recipe.get('gear_exchange_costumes') or recipe.get('shop_item_additions') or recipe.get('added_texts')
            or cards.wanted(recipe) or storytitles.wanted(recipe)) or not stock.is_file():
        return {}, {}
    loaded = {}
    try:      # the stock text's own language (ja for the Japan edition), which the rebuilt text keeps in its names
        reference = Path(storage.path('gamedata', 'language-path.txt', root=root, legacy_fallback=False)).read_text(encoding='utf-8')
        language = 'ja' if reference.strip().startswith('/language_catalogs/ja/') else 'en'
    except (OSError, UnicodeError):
        language = 'en'
    try:
        catalog = json.loads(codec.decrypt_file(_safe_path(stock, root).read_bytes()))
        entries = {entry['name']: entry for entry in catalog['files']}
        def text(name):
            if name not in loaded:
                loaded[name] = json.loads(codec.decrypt_file(
                    _safe_path(stock.parent / 'language' / (name + '.enc'), root).read_bytes()))
            return loaded[name]
        wanted = {}                                        # table -> {text id: value}
        if recipe.get('gear_exchange_costumes') and 'm_shop_item' in entries and 'm_character_costume' in entries:
            present = {entry['id'] for entry in text('m_shop_item')['data']}
            names = {entry['id']: entry['value'] for entry in text('m_character_costume')['data']}
            costumes = {row[0]: row for row in source('m_character_costume')}
            for costume_id in recipe['gear_exchange_costumes']:
                text_id = costumes[costume_id][9]
                if text_id not in present and text_id in names:
                    wanted.setdefault('m_shop_item', {})[text_id] = names[text_id]
        if recipe.get('shop_item_additions') and 'm_shop_item' in entries and 'm_reward' in entries:
            present = {entry['id'] for entry in text('m_shop_item')['data']}
            names = {entry['id']: entry['value'] for entry in text('m_reward')['data']}
            rewards = {row[0]: row for row in source('m_reward')}
            for added in recipe['shop_item_additions']:
                if 'name' in added:
                    wanted.setdefault('m_shop_item', {})[added['text_id']] = added['name']
                    continue
                text_id = rewards[added['reward']][3]
                if text_id not in present and text_id in names:
                    wanted.setdefault('m_shop_item', {})[text_id] = names[text_id]
        stock_text = lambda name: ({entry['id']: entry['value'] for entry in text(name)['data']}
                                   if name in entries else {})
        for table, values in cards.texts(recipe, source, stock_text).items():
            if table in entries:
                wanted.setdefault(table, {}).update(values)
        for table, values in storytitles.texts(recipe, source, stock_text).items():
            if table in entries:
                wanted.setdefault(table, {}).update(values)
        for table, values in recipe.get('added_texts', {}).items():  # ECR Rebalancing (_rebalance)
            if table not in entries:
                raise ValueError(f'no {table} text')
            wanted.setdefault(table, {}).update(values)
        changed = {}
        for name, values in sorted(wanted.items()):
            data = text(name)
            present = {entry['id']: entry['value'] for entry in data['data']}
            new = {text_id: value for text_id, value in values.items() if present.get(text_id) != value}
            for text_id in new:
                if text_id in present:
                    raise ValueError(f'{name} text id {text_id} is already used')
            if new:
                data['data'].extend({'id': text_id, 'value': value} for text_id, value in sorted(new.items()))
                data['data'].sort(key=lambda entry: entry['id'])
                changed[name] = data
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        raise ValueError(f'English text is incomplete or incompatible: {error}') from error
    if not changed:
        return {}, {}
    files, served = {}, {}
    for name, data in changed.items():
        compressed = gzip.compress(_go_json(data), mtime=0)
        payload = _encrypt(compressed)
        entry = entries[name]
        entry.update(hash=_digest(compressed), size=len(payload),
                     path=f"/language_assets/{language}/{entry['name_hash']}/{_digest(payload)}.json")
        files[f'text/{name}.enc'] = payload
        served[entry['path']] = f'text/{name}.enc'
    encoded = _encrypt(_go_json(catalog))
    reference = f'/language_catalogs/{language}/' + _digest(encoded) + '.json'
    files.update({'text/catalog.enc': encoded, 'x-master-language-path.txt': (reference + '\n').encode()})
    served[reference] = 'text/catalog.enc'
    return files, served


def _generated_language(live):
    """The language reference in live, when the last rebuild wrote it (an older text build), else None."""
    try:
        reference = (live / 'x-master-language-path.txt').read_text(encoding='utf-8').strip()
        served = json.loads((live / 'served_paths.json').read_text())
        return reference if served.get(reference) == 'text/catalog.enc' else None
    except (OSError, ValueError, AttributeError):
        return None


def _table_payload(rows):
    compressed = lz4.frame.compress(msgpack.packb(rows, use_bin_type=True),
        block_size=lz4.frame.BLOCKSIZE_MAX64KB, block_linked=False,
        content_checksum=False, block_checksum=False, store_size=False)
    return _encrypt(compressed), _digest(compressed)


def _read_rows(path):
    try:
        rows = msgpack.unpackb(codec.decrypt_file(path.read_bytes()),
                              raw=False, strict_map_key=False)
        if not isinstance(rows, list) or any(not isinstance(row, list) for row in rows):
            raise ValueError('expected an array of table rows')
        return rows
    except (OSError, ValueError, TypeError, RuntimeError, msgpack.UnpackException) as error:
        raise ValueError(f'MasterData is incomplete or incompatible: {path.name}: {error}') from error


def _key(row, columns, table):
    try:
        return tuple(row[column] for column in columns)
    except IndexError as error:
        raise ValueError(f'Incompatible MasterData row in {table}: missing key column') from error


def _apply_cells(rows, table, spec):
    columns = spec['key_columns']
    lookup = {}
    for row in rows:
        key = _key(row, columns, table)
        if key in lookup:
            raise ValueError(f'Incompatible MasterData: duplicate row {key} in {table}')
        lookup[key] = row
    for key, column, originals, replacement in spec['cells']:
        row = lookup.get(tuple(key))
        if row is None or column >= len(row):
            raise ValueError(f'MasterData is incomplete or incompatible: {table}, row {key}, column {column} is missing')
        value = row[column]
        if value == replacement:
            continue
        if value not in originals:
            raise ValueError(f'MasterData version conflict: {table}, row {key}, column {column}: '
                             f'found {value!r}, expected {originals!r} or {replacement!r}')
        row[column] = replacement


def _add_offline_rows(tables, recipe, source):
    indexes = {table: {_key(row, recipe['tables'][table]['key_columns'], table): row
                       for row in rows} for table, rows in tables.items()}
    def add(table, row):
        if table in tables:
            key = _key(row, recipe['tables'][table]['key_columns'], table)
            existing = indexes[table].get(key)
            if existing is not None:
                if existing != row:
                    raise ValueError(f'MasterData version conflict: generated offline row {key} in {table} already differs')
            else:
                tables[table].append(row)
                indexes[table][key] = row

    for table, rows in recipe.get('added_rows', {}).items():     # "ecr_rebalancing" (_rebalance)
        if table not in tables:
            raise ValueError(f'Offline MasterData patch recipe adds rows to {table} but lists no such table')
        for row in rows:
            add(table, row)
    _add_customizations(tables, recipe, source, add)
    for condition, group, end in ((10029999001, 620009999001, 1000),
                                   (10029999002, 620009999002, 32503593600000)):
        add('m_condition', [condition, 2, 0, 0, 0, 0, end] + [0] * 12)
        add('m_condition_set', [group, 1, 0])
        add('m_condition_set_rel', [group, condition])
    # #93: the home screen's banner slide-show advertised Square's draws and events. With "hide_home_banners" every
    # m_banner row (col 3 = display condition set) gets the never-true set above, so the strip shows nothing.
    # gameplay-settings.json "home_banners": true brings them back.
    if recipe.get('hide_home_banners') and 'm_banner' in tables:
        for row in tables['m_banner']:
            if len(row) <= 3:
                raise ValueError('MasterData is incomplete or incompatible: m_banner row without a display condition')
            row[3] = 620009999001
    # #117: a mission panel moves on to its next sheet only once the sheet before is complete, which the game reads as
    # that sheet's highest bonus (m_mission_bonus) being received. The oldest panels (the Monster Hunter crossover, the
    # 1st Anniversary) have no bonuses: each sheet ends on a "Clear the other missions" mission (MissionType 5, its
    # target the sheet's group) that unlocks the next sheet, so the panel stays on its first sheet. With
    # "panel_sheet_bonuses" each such sheet gets one bonus (id group * 100 + PANEL_SHEET_BONUS) worth the 1 bonus point
    # that mission now gives, showing the mission's reward. engine/rules.py marks it received when the mission is
    # claimed and pays nothing more for it.
    needed = ('m_mission', 'm_mission_bonus', 'm_mission_bonus_group', 'm_mission_group')
    if recipe.get('panel_sheet_bonuses') and all(table in tables for table in needed):
        with_bonus = {row[1] for row in tables['m_mission_bonus']}
        groups = {row[0]: row for row in tables['m_mission_group']}
        set_group = {row[0]: row[1] for row in source('m_mission_set')}
        steps = {}
        for row in source('m_mission_progress'):
            steps.setdefault(row[0], []).append(row)
        for panel in source('m_mission_panel_mission_group_rel'):
            group = groups.get(panel[2])
            if group is None or group[0] in with_bonus or group[2] not in (0, group[0]):
                continue
            lasts = [row for row in tables['m_mission'] if set_group.get(row[1], row[1]) == group[0]
                     and row[4] == 5 and row[5] == group[0]]
            if len(lasts) != 1:
                continue
            last = lasts[0]
            reward = max(steps.get(last[0], ()), key=lambda row: row[1], default=[0, 0, 0])[2] or last[9]
            group[2], last[11] = group[0], 1
            add('m_mission_bonus_group', [group[0]])
            add('m_mission_bonus', [group[0] * 100 + PANEL_SHEET_BONUS, group[0], 0, 1, 1, 0, reward, 0])
    if 'm_gacha_appeal2' in tables:
        existing = {row[0] for row in tables['m_gacha_appeal2']}
        for row in source('m_gacha_appeal'):
            if row[0] not in existing:
                add('m_gacha_appeal2', [row[0], 0, row[0]])
                existing.add(row[0])
    if recipe.get('gear_exchange_costumes'):
        costumes = {row[0]: row for row in source('m_character_costume')}
        for position, costume_id in enumerate(recipe['gear_exchange_costumes']):
            costume = costumes.get(costume_id)
            if costume is None or len(costume) <= 9:
                raise ValueError(f'MasterData is incomplete or incompatible: costume {costume_id} is missing')
            item = 301001016 + position
            reward = 160000000000 + item
            name = recipe.get('gear_exchange_name_overrides', {}).get(str(costume_id), costume[9])
            add('m_shop_item', [item, 301001, 0, 1, 0, 0, reward, 0, 200000210001,
                0, 0, 1000 + position * 10, False, name, 0, 2, 0, 0, 0, 0, False, 0])
            add('m_reward_set', [reward, 1, 0, 0, 0])
            add('m_reward_set_reward_rel', [reward * 100 + 1, reward,
                                          1000000 + costume_id, 1, 1, 0, False])
    # #94: one reward list for the Chocobo Farm's chests and event visitors ("farm_rewards", [reward, min, max] each), as
    # the game's farm lists are: one entry at random per claim (m_reward_set column 1 = 2), its count between min and max.
    farm = recipe.get('farm_rewards')
    if farm:
        rewards = {row[0] for row in source('m_reward')}
        set_id = farm['reward_set']
        add('m_reward_set', [set_id, 2, 0, 0, 0])
        for seq, (reward, low, high) in enumerate(farm['rewards']):
            if reward not in rewards:
                raise ValueError(f'MasterData is incomplete or incompatible: farm reward {reward} is missing')
            add('m_reward_set_reward_rel', [set_id * 100 + seq + 1, set_id, reward, seq, low, high, False])
        for table, column in (('m_chocobo_farm_treasure', 3), ('m_chocobo_event_farm_treasure', 2)):
            for row in tables.get(table, ()):
                row[column] = set_id
    # A price the game has no set for ("consumption_set_additions", [set id, reward, count] each), numbered as the
    # game's own Minor Guild Medal prices are: reward id * 10000 + count (200000522000 = 2,000 Minor Guild Medals).
    rewards = {row[0] for row in source('m_reward')} if recipe.get('consumption_set_additions') else set()
    for set_id, reward, count in recipe.get('consumption_set_additions', []):
        if reward not in rewards:
            raise ValueError(f'MasterData is incomplete or incompatible: price {set_id} needs reward {reward}')
        add('m_consumption_set', [set_id])
        add('m_consumption_set_consumption_rel', [set_id, set_id, reward, count])
    # A shop item copied from a neighbour in the same exchange ("like"), selling another reward. Its reward set
    # normally uses the game's one-reward numbering (reward id * 10000 + 1) and the reward's text id.
    # "reward_set" sets a different reward-set ID, and "text_id" with "name" gives the listing its own text.
    # "columns" ({column: value}) changes other cells of the copy, such as its price (col 8) or refill (col 17).
    for added in recipe.get('shop_item_additions', []):
        like = next((row for row in tables.get('m_shop_item', []) if row[0] == added['like']), None)
        reward = next((row for row in source('m_reward') if row[0] == added['reward']), None)
        if like is None or reward is None or len(reward) <= 3:
            raise ValueError(f"MasterData is incomplete or incompatible: shop item {added['shop_item']} "
                             f"needs shop item {added['like']} and reward {added['reward']}")
        reward_set = added.get('reward_set', added['reward'] * 10000 + 1)
        row = list(like)
        row[0], row[6], row[11] = added['shop_item'], reward_set, added['order']
        row[13] = added.get('text_id', reward[3])
        for column, value in added.get('columns', {}).items():
            if not 0 <= int(column) < len(row) or int(column) in (0, 6, 11, 13):
                raise ValueError(f"shop item {added['shop_item']}: column {column} can't be set")
            row[int(column)] = value
        add('m_shop_item', row)
        add('m_reward_set', [reward_set, 1, 0, 0, 0])
        add('m_reward_set_reward_rel', [reward_set * 100 + 1, reward_set, added['reward'], 1, added['count'], 0, False])


def _load_catalog(path):
    try:
        result = json.loads(codec.decrypt_file(path.read_bytes()))
        entries = result['tables']
        names = [entry['table'] for entry in entries]
        if len(set(names)) != len(names):
            raise ValueError('duplicate table names')
        for entry in entries:
            if not isinstance(entry['table'], str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', entry['table']):
                raise ValueError('invalid table name')
        return result
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        raise ValueError(f'MasterData catalog is incomplete or incompatible: {error}') from error


def _valid_live(live, stock_catalog, expected, text=({}, {})):
    """Check every generated table and text file and its references before retaining it."""
    try:
        files, text_served = text
        for filename, data in files.items():
            if (live / filename).read_bytes() != data:
                return False
        encoded = (live / 'catalog.enc').read_bytes()
        catalog = _load_catalog(live / 'catalog.enc')
        if catalog != json.loads((live / 'catalog.json').read_text(encoding='utf-8-sig')):
            return False
        reference = '/catalogs/' + _digest(encoded) + '.json'
        if (live / 'x-master-path.txt').read_text().strip() != reference:
            return False
        served = json.loads((live / 'served_paths.json').read_text())
        if served.get(reference) != 'catalog.enc':
            return False
        if any(served.get(path) != filename for path, filename in text_served.items()):
            return False
        if not files and _generated_language(live):
            return False
        for filename in served.values():
            if not isinstance(filename, str) or not _safe_path(live / filename, live.resolve()).is_file():
                return False
        current = {entry['table']: entry for entry in catalog['tables']}
        stock = {entry['table']: entry for entry in stock_catalog['tables']}
        if current.keys() != stock.keys():
            return False
        for table, entry in current.items():
            if table not in expected:
                if entry != stock[table]:
                    return False
                continue
            filename = f'tables/{table}.enc'
            payload = (live / filename).read_bytes()
            compressed = codec.aes_decrypt(payload, codec.FILE_KEY)
            if (entry['size'] != len(payload) or entry['hash'] != _digest(compressed)
                    or entry['path'] != f"/assets/{entry['table_hash']}/{_digest(payload)}.dat"
                    or served.get(entry['path']) != filename
                    or _read_rows(live / filename) != expected[table]):
                return False
        return True
    except (OSError, ValueError, TypeError, KeyError):
        return False


# Swapping the live folder. The old one is renamed aside, the new one renamed in, and only then the old one deleted, so
# at every moment one whole folder is there. One ECR at a time does any of it (live_lock, gameassets/masterdata/live.lock).
#   .live-<12 hex>           the new one, being made
#   live.previous-<16 hex>   the old one, aside
#   live.swap.json           written before each step: "owned" names the folders above that ECR still has to delete, and
#                            "previous" the one a swap has aside just now. "making" and "kept" are written before the
#                            folder has its name, so they say what ECR was about to do, not that it did;
#   .ecr-folder              inside the folder (MARK) says that: the name ECR gave it. "deleting" is written once that was
#                            read, as a delete cut short may have taken the mark.
# Only a folder with both is ever deleted or renamed back: a name alone says nothing about who made it. Versions up to
# 12-10 made a plain live.previous and no record. That one, and any other that looks like ECR's, can be copied back when
# live is missing, and stays where it is for the player to delete.
MARK = '.ecr-folder'
PREVIOUS = re.compile(r'live\.previous(?:-[0-9a-f]{16})?')
OWNED = re.compile(r'live\.previous-[0-9a-f]{16}|\.live-[0-9a-f]{12}')
RETRY_DELAYS = (0.1, 0.2, 0.4, 0.8)
LOCK_WAIT = 120                     # seconds another ECR may take to make its game data


class GameDataBusy(ValueError):
    """The game data folder cannot be used just now; nothing was lost, and the message says what to do."""


def _refused(error):
    """Windows would not let us: a sharing or lock violation (32, 33: another program has it open), or access denied (5),
    which is either that or a folder this account may not change. open() gives a PermissionError without the number."""
    return os.name == 'nt' and (isinstance(error, PermissionError) or getattr(error, 'winerror', None) in (5, 32, 33))


def _patiently(action, what, kept):
    """action(), tried again for a moment while Windows refuses it."""
    for delay in (*RETRY_DELAYS, None):
        try:
            return action()
        except OSError as error:
            if not _refused(error):
                raise
            if delay is None:
                if getattr(error, 'winerror', None) in (32, 33):
                    why = 'another program, such as OneDrive or a virus scanner, has it open'
                    todo = 'Pause syncing or close that program, then open the launcher again'
                else:
                    why = ('Windows denied access: another program, such as OneDrive or a virus scanner, may have it open, '
                           'or this Windows account may not be allowed to change it')
                    todo = ('Pause syncing or close that program, then open the launcher again. If it stays, check the '
                            "permissions of ECR's gameassets folder")
                raise GameDataBusy(f'The game data folder could not be {what}: {why} ({error}). {kept} {todo}') from error
            time.sleep(delay)


def patiently_read(action):
    """action(), which reads the game data, tried again for a moment while Windows refuses it (_patiently)."""
    return _patiently(action, 'read', 'Nothing was changed.')


@contextlib.contextmanager
def live_lock(root, wait=None):
    """Held while the live folder is checked, swapped, cleaned up after or read as a whole, and while the stock data it is
    made from is replaced (engine/stock_swap.py). wait: seconds, LOCK_WAIT if not given."""
    live = Path(storage.path('gamedata', 'live', root=Path(root).resolve(), legacy_fallback=False))

    def enter():                          # a new one for each try: a context manager can be entered only once
        lock = storage.exclusive(live.with_name('live.lock'), LOCK_WAIT if wait is None else wait)
        lock.__enter__()
        return lock
    try:
        lock = _patiently(enter, 'used', 'Nothing was changed.')
    except storage.LockBusy as error:
        raise GameDataBusy('Another ECR is still preparing the game data. Wait for it to finish, or close it, then open '
                           'the launcher again') from error
    try:
        yield
    finally:
        lock.__exit__(None, None, None)


def _swap_note(live):
    return live.with_name('live.swap.json')


def _mark(folder, name):
    """Say inside a folder that is ECR's which name ECR gives it."""
    (folder / MARK).write_text(name + '\n', encoding='utf-8')


def _ours(folder):
    """ECR gave this folder its name: what is inside says so. GameDataBusy or OSError when that cannot be read now."""
    try:
        return _patiently((folder / MARK).read_bytes, 'read', 'Nothing was changed.').strip() == folder.name.encode()
    except (FileNotFoundError, NotADirectoryError):
        return False


def _read_note(live):
    """(the folder a swap has aside or None, {folder ECR still has to delete: 'making', 'kept' or 'deleting'}). A note that
    is damaged says nothing, so nothing is deleted on its word."""
    try:
        note = json.loads(_patiently(lambda: _swap_note(live).read_text(encoding='utf-8'), 'read', 'Nothing was changed.'))
        previous, owned = note.get('previous'), note.get('owned', {})
        return (previous if isinstance(previous, str) and PREVIOUS.fullmatch(previous) else None,
                {name: state for name, state in owned.items() if OWNED.fullmatch(name) and state in ('kept', 'deleting', 'making')})
    except FileNotFoundError:
        return None, {}
    except GameDataBusy:
        raise
    except (ValueError, AttributeError):
        logging.getLogger('svc').warning('game data: %s is damaged; folders from earlier updates are left as they are',
                                         _swap_note(live).name)
        return None, {}


def _write_note(live, previous, owned):
    """The whole note or none of it: what was there stays when this fails or the process ends."""
    note = _swap_note(live)
    if not previous and not owned:
        note.unlink(missing_ok=True)
        return
    part = note.with_name(note.name + '.part')          # one name: the lock lets one writer in
    with open(part, 'w', encoding='utf-8') as out:
        out.write(json.dumps({'previous': previous, 'owned': owned}, indent=1) + '\n')
        out.flush()
        os.fsync(out.fileno())
    os.replace(part, note)


def _tidy_note(live):
    """Drop what is no longer there from the note, after a swap that did not go through."""
    try:
        before = noted, owned = _read_note(live)
        owned = {name: state for name, state in owned.items() if os.path.lexists(live.with_name(name))}
        after = None if os.path.lexists(live) else noted, owned
        if after != before:
            _write_note(live, *after)
    except (OSError, ValueError):
        pass                              # the next start does it


def _set_aside(live):
    """The folders beside live that hold an earlier one, the one the note has aside first and then the newest."""
    noted, owned = _read_note(live)
    found = []
    for name in os.listdir(live.parent) if live.parent.is_dir() else ():
        path = live.with_name(name)
        if PREVIOUS.fullmatch(name) and owned.get(name) != 'deleting':
            try:
                if stat.S_ISDIR(path.lstat().st_mode):
                    found.append((name == noted, path.stat().st_mtime_ns, path))
            except OSError:
                pass
    return [path for _, _, path in sorted(found, reverse=True)]


def _reference(folder, root):
    """(its language reference or None, 'ours', 'manual' or 'unknown'): who set it. Ours names the text ECR made, which
    the folder serves as text/catalog.enc. 'unknown': what would tell is gone or cannot be read."""
    try:
        reference = (folder / 'x-master-language-path.txt').read_text(encoding='utf-8').strip()
    except FileNotFoundError:
        return None, 'ours'
    except (OSError, ValueError):
        return None, 'unknown'
    try:
        served = json.loads((folder / 'served_paths.json').read_text())
        if isinstance(served, dict) and '/catalogs/' in ''.join(served):      # (not one emptied by damage)
            return reference, 'ours' if served.get(reference) == 'text/catalog.enc' else 'manual'
    except (OSError, ValueError, TypeError):
        pass
    # No list of what the folder serves. ECR's and the publisher's are named after the text catalog's own digest.
    name = re.fullmatch(r'/language_catalogs/[^/]+/([A-Z2-7]{52})\.json', reference)
    if not name:
        return reference, 'manual'
    try:
        if _digest((folder / 'text/catalog.enc').read_bytes()) == name[1]:
            return reference, 'ours'
    except OSError:
        pass
    for pointer in ('language-path.txt', 'language-path-ja.txt'):
        try:
            if (root / 'gameassets/language' / pointer).read_text(encoding='utf-8').strip() == reference:
                return reference, 'manual'
        except (OSError, ValueError):
            pass
    return reference, 'unknown'


def _reference_set_aside(live, root):
    """The file with a language reference set by hand in a folder set aside, for a live folder that has to be made again
    from nothing; None when there is none. One that may be ECR's own old one is not used: it would name text that is
    gone. Its folder stays (_clean_up)."""
    unknown = []
    for path in _set_aside(live):
        reference, kind = _patiently(lambda: _reference(path, root), 'read', 'Nothing was changed.')
        if kind == 'manual':
            return path / 'x-master-language-path.txt'
        if kind == 'unknown':
            unknown.append(path.name)
    if unknown:
        logging.getLogger('svc').warning('game data: the language reference in %s was not used, as nothing says whether it '
                                         'was set by hand; the folder is kept', ', '.join(unknown))
    return None


def _recover_live(live, root):
    """Put a folder set aside back when live is missing: a swap stopped between its two renames."""
    if os.path.lexists(live):
        return
    kept = 'Nothing was changed: the game data is in the folder beside it named live.previous.'
    found = _set_aside(live)
    if not found:
        return
    noted, owned = _read_note(live)
    blocked = None
    for path in found:
        try:
            whole = _patiently(lambda: _live_intact(path, strict=True), 'checked', kept)
        except GameDataBusy as error:
            blocked = blocked or error
            if path.name == noted:
                break                         # the one that was live: wait for it
            continue
        if whole:
            break
        if path.name == noted and _reference(path, root)[1] == 'manual':
            return                            # damaged, which is why it was being replaced; the rebuild takes its reference
    else:
        path = None
    if path is None or blocked and path.name == noted:
        if blocked:
            raise blocked
        return
    _patiently(lambda: _safe_tree(path, root), 'checked', kept)
    if path.name in owned and _ours(path):
        _patiently(lambda: path.rename(live), 'put back', kept)
    else:                                     # not surely ECR's to take: a copy
        staged = _new_staged(live)
        try:
            _patiently(lambda: _copy_tree(path, staged), 'put back', kept)
            if not _live_intact(staged):
                raise GameDataBusy(f'{path.name} changed while it was copied. {kept} Open the launcher again')
            _patiently(lambda: staged.rename(live), 'put back', kept)
        except BaseException:
            try:
                _delete(live, staged)
            except (OSError, ValueError):
                pass                      # (what stays is in the note)
            _tidy_note(live)
            raise
    logging.getLogger('svc').info('game data: an interrupted update was undone (%s put back)', path.name)


def _copy_tree(source, target):
    """shutil.copytree into a folder that is there, with a refused file raised as it is (copytree collects them)."""
    for child in source.iterdir():
        if child.name == MARK:
            continue                      # the target has its own
        if child.is_dir():
            (target / child.name).mkdir(exist_ok=True)
            _copy_tree(child, target / child.name)
        else:
            shutil.copy2(child, target / child.name)


def _new_staged(live):
    """A new folder to build in, in the note before it is there: a later start deletes it if this one ends before it is
    used. A folder that has the name already is not ECR's, whether or not the note can be put right again: it has no mark.
    (mkdir, so it takes its parent's permissions: see storage.new_folder.)"""
    def note(owned):
        _patiently(lambda: _write_note(live, noted, owned), 'prepared', 'Nothing was changed.')
    for _ in range(100):
        staged = live.with_name('.live-' + secrets.token_hex(6))
        noted, owned = _read_note(live)
        if staged.name in owned or os.path.lexists(staged):
            continue
        note({**owned, staged.name: 'making'})
        try:
            staged.mkdir()
        except FileExistsError:
            note(owned)
            continue
        try:
            _mark(staged, staged.name)
        except BaseException:
            shutil.rmtree(staged, ignore_errors=True)
            _tidy_note(live)
            raise
        return staged
    raise FileExistsError(f'No free staging folder name in {live.parent}')


def _remove(folder):
    """Delete a folder that is ECR's, its mark last: cut short, what is left still says whose it is."""
    for child in list(folder.iterdir()):
        if child.name == MARK:
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    (folder / MARK).unlink(missing_ok=True)
    try:
        folder.rmdir()
    except OSError:
        try:
            _mark(folder, folder.name)
        except OSError:
            pass                          # (an empty folder without it is left there)
        raise


def _delete(live, folder):
    """Delete a folder that is ECR's. The note says so first: cut short, what is left is not to be put back."""
    noted, owned = _read_note(live)
    if owned.get(folder.name) != 'deleting':
        _write_note(live, None if noted == folder.name else noted, {**owned, folder.name: 'deleting'})
    _remove(folder)


def _move_aside(live, what, kept):
    """Rename live to a new live.previous-*, noted first, and marked so that it can be told from a folder of somebody's
    that has the name when the rename fails. -> that folder"""
    noted, owned = _read_note(live)
    backup = None
    while backup is None or backup.name in owned or os.path.lexists(backup):
        backup = live.with_name(f'live.previous-{secrets.token_hex(8)}')
    if live.is_dir():
        _patiently(lambda: _mark(live, backup.name), what, kept)
    _patiently(lambda: _write_note(live, backup.name, {**owned, backup.name: 'kept'}), what, kept)
    try:
        _patiently(lambda: live.rename(backup), what, kept)
    except (OSError, ValueError):
        try:
            _write_note(live, noted, owned)
        except OSError:
            pass                          # (without the mark nothing is done to it)
        raise
    return backup


def retire_live(root):
    """New stock data was installed: take the live folder, made from the old, out of use. It stays aside: the next start
    puts it back, finds it out of date and replaces it, so it is still there when nothing can be made from the new data,
    and so is a language reference set by hand. When it cannot be moved it stays in place, which comes to the same."""
    root = Path(root).resolve()
    try:
        with live_lock(root):
            live = Path(storage.path('gamedata', 'live', root=root, legacy_fallback=False))
            if os.path.lexists(live):
                _safe_tree(live, root)
                _move_aside(live, 'set aside', 'It is checked again at the next start.')
    except (OSError, ValueError) as error:
        logging.getLogger('svc').warning('game data: the live folder of the old game data stays until the next start (%s)',
                                         error)


def _clean_up(live, root, stock=None):
    """Delete what earlier swaps left, once live itself is whole. Nothing here is needed any more, so whatever is in the
    way only leaves it for the next start."""
    log = logging.getLogger('svc')
    try:
        if not _live_intact(live, stock):
            log.warning('game data: the live folder is not whole; folders from earlier updates are kept')
            return
        before = noted, owned = _read_note(live)
        owned = dict(owned)
        for name, state in list(owned.items()):
            path = live.with_name(name)
            if not os.path.lexists(path):
                del owned[name]
                continue
            try:
                ours = _ours(path)
            except (OSError, ValueError) as error:
                log.warning('game data: %s is no longer needed but could not be deleted yet (%s)', name, error)
                continue
            if not ours:                  # also one that took the name of a folder deleted in part
                log.info('game data: %s was not made by ECR, so it is left as it is', name)
                del owned[name]
                continue
            if state == 'kept':
                reference, kind = _reference(path, root)
                if kind == 'unknown' or kind == 'manual' and reference != _reference(live, root)[0]:
                    log.warning('game data: %s is kept: its x-master-language-path.txt may have been set by hand and is not '
                                'the one in use. Delete the folder if it is not needed', name)
                    continue
            if state != 'deleting':
                owned[name] = 'deleting'
                _write_note(live, None, owned)        # from here on what is left of it is not to be put back
            try:
                _safe_tree(path, root)
                _remove(path)
                del owned[name]
            except (OSError, ValueError) as error:
                log.warning('game data: %s is no longer needed but could not be deleted yet (%s)', name, error)
        if (None, owned) != before or not owned and os.path.lexists(_swap_note(live)):
            _write_note(live, None, owned)
        others = [path.name for path in _set_aside(live) if path.name not in owned]
        if others:
            log.info('game data: %s not needed by ECR and not known to be its own, so left as it is; it can be deleted',
                     ', '.join(others))
    except (OSError, ValueError) as error:
        log.warning('game data: folders from earlier updates could not be cleaned up yet (%s)', error)


def _replace_directory(staged, live, root, stock=None):
    """Swap a complete tree, rolling back the previous tree if promotion fails. Nothing is deleted before the new tree is
    in place. The caller holds live_lock."""
    kept = 'The game data that was there is unchanged.'
    _safe_tree(staged, root)
    _patiently(lambda: _safe_tree(live, root), 'checked', kept)
    backup = _move_aside(live, 'replaced', kept) if os.path.lexists(live) else None
    try:
        _patiently(lambda: staged.rename(live), 'put in place', kept)
    except (OSError, ValueError):
        if backup:
            # Left as it is when this fails too: the note tells the next start to put it back.
            _patiently(lambda: backup.rename(live), 'put back',
                       f'It is kept in {backup.name}, and the next start puts it back.')
        raise
    _clean_up(live, root, stock)


def _recipe_file(root):
    recipe_file = Path(root) / 'engine/data/masterdata-patches.json'
    return recipe_file if recipe_file.is_file() else Path(__file__).parent / 'data/masterdata-patches.json'


def _load_recipe(root):
    recipe = json.loads(_recipe_file(root).read_text(encoding='utf-8-sig'))
    if recipe.get('version') != 1:
        raise ValueError('Unsupported offline MasterData patch recipe version')
    settings = _settings(root)
    recipe['coop_as_solo'] = settings.get('coop_as_solo', True) is not False   # engine/cards.py build_coop_solo
    rebalance_changes = recipe.get('ecr_rebalancing', {}).get('changes', ())
    _rebalance(recipe, *rebalancing(root))
    edition.call('patch_recipe', recipe)
    from engine import optional_costumes, startup_timing
    with startup_timing.stage('outfit_recipe'):
        optional_costumes.apply_recipe(root, recipe)
    from engine import costume_poc, kh_buster_sword
    for pack in costume_poc.WEAPON_PACKS:
        definition = None if pack == kh_buster_sword.PACK_ID else costume_poc.get_pack(pack)
        kh_buster_sword.apply_recipe(root, recipe, rebalance_changes, definition=definition)
    from engine import festival_draw
    festival_draw.apply_recipe(root, recipe)
    reward_changes.apply_recipe(root, recipe)          # ECR's login bonus and daily/weekly mission rewards
    reunion_towers.apply_recipe(root, recipe)          # the Reunion towers' floors (engine/reunion_towers.py)
    if settings.get('home_banners') is True:                                       # #93: Square's home banners back
        recipe['hide_home_banners'] = False
    return recipe


def rebalancing(root):
    """The launcher's ECR Rebalancing box, from game.json: (on, {change id: picked option}, {group ids turned off}).
    "ecr_rebalancing": true turns it on; "ecr_rebalancing_choices" holds the picks and "ecr_rebalancing_groups"
    {group: false} the groups turned off (recipe "ecr_rebalancing"). A group not named there is on."""
    try:
        config = json.loads((Path(root) / 'game.json').read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return False, {}, set()
    if not isinstance(config, dict):
        return False, {}, set()
    choices, groups = config.get('ecr_rebalancing_choices'), config.get('ecr_rebalancing_groups')
    off = {group for group, on in groups.items() if on is False} if isinstance(groups, dict) else set()
    return config.get('ecr_rebalancing') is True, choices if isinstance(choices, dict) else {}, off


def rebalancing_list(root):
    """Recipe "ecr_rebalancing" as the launcher shows it: {groups: [{id, name}], changes: [{id, group, name, text,
    choice?}]} (choice: label, default, options [[value, label]])."""
    section = json.loads(_recipe_file(root).read_text(encoding='utf-8-sig')).get('ecr_rebalancing', {})
    return {'groups': [dict(group) for group in section.get('groups', ())],
            'changes': [{key: change[key] for key in ('id', 'group', 'name', 'text', 'choice') if key in change}
                        for change in section.get('changes', ())]}


def _rebalance(recipe, on, choices, off):
    """Recipe "ecr_rebalancing" joins the recipe only when the box is on: each change of a group that is on adds its
    cells to the tables' cells and its rows to "added_rows" (_add_offline_rows), a change's "choice" writing the picked
    option (or its default) into its row. Off, those tables stay as they are in the game data, so unticking the box or
    a group puts back stock values. A change's "texts" ({text table: {id: English text}}) name what it adds."""
    section = recipe.pop('ecr_rebalancing', None)
    if not section or not on:
        return
    groups = {group['id'] for group in section['groups']}
    for change in section['changes']:
        if change['group'] not in groups:
            raise ValueError(f'ECR Rebalancing change {change["id"]} is in an unknown group {change["group"]}')
        if change['group'] in off:
            continue
        for table, spec in change.get('tables', {}).items():
            own = recipe['tables'].setdefault(table, {'key_columns': spec['key_columns'], 'cells': []})
            if own['key_columns'] != spec['key_columns']:
                raise ValueError(f'Offline MasterData patch recipe lists {table} with two different keys')
            own['cells'] = own['cells'] + spec['cells']
        rows = copy.deepcopy(change.get('rows', {}))
        choice = change.get('choice')
        if choice:
            options = [value for value, _ in choice['options']]
            picked = choices.get(change['id'], choice['default'])
            picked = next((value for value in options if str(value) == str(picked)), choice['default'])
            table, row_id, column = choice['row']
            next(row for row in rows[table] if row[0] == row_id)[column] = picked
        for table, added in rows.items():
            recipe.setdefault('added_rows', {}).setdefault(table, []).extend(added)
        recipe.setdefault('customizations', []).extend(copy.deepcopy(change.get('customizations', [])))
        for table, values in change.get('texts', {}).items():       # names of what it adds (_language)
            recipe.setdefault('added_texts', {}).setdefault(table, {}).update(
                {int(text_id): value for text_id, value in values.items()})


# skill effect type -> the table of its detail row (Command.Enums.SkillEffectType)
EFFECT_DETAIL = {1: 'm_skill_damage_effect', 2: 'm_skill_status_condition_effect', 3: 'm_skill_buff_debuff',
                 5: 'm_skill_status_change_effect', 7: 'm_skill_additional_effect', 16: 'm_skill_atb_change_effect',
                 26: 'm_skill_special_gauge_change_effect', 31: 'm_skill_buff_debuff_enhance'}
# and the kinds only a customization adds (SkillEffectType 6 Cancel, 30 TacticsGaugeChange, 37 SkillCostumeCountChange)
CUSTOMIZATION_DETAIL = {**EFFECT_DETAIL, 6: 'm_skill_cancel_effect', 30: 'm_skill_tactics_gauge_change_effect',
                        37: 'm_skill_costume_count_change_effect'}
CUSTOM_SKILL = 10 ** 7      # a customization's C. Ability: the stock one's id + this, as the game's own (1010070x -> 2010070x)


def _add_customizations(tables, recipe, source, add):
    """ECR Rebalancing weapon customizations (recipe "customizations", from _rebalance), built the way the game's own
    are: m_weapon col 22 names the weapon's customization group (the weapon id); an m_weapon_evolve row (weapon * 10 +
    type: 1 Heart, 2 Spade, 3 Diamond, 4 Club) with its cost, whose m_weapon_evolve_effect (type 1, WeaponSkill) points
    at m_weapon_evolve_weapon_skill rows giving the C. Ability at each overboost (0 to 10). Each step of the weapon's
    stock C. Ability (its top rarity's skill at overboost 0, m_weapon_upgrade_skill after) gets a copy (skill id +
    CUSTOM_SKILL, and 10 more for the weapon's second such customization) with the C. Ability's effects as the game data has them after this recipe's own edits ("keep",
    reusing their detail rows as the game's copies do) and then that step's effects from "tiers", each [target, effect
    type, detail row without its id] or [target, effect type, detail row, extra]: extra is the trigger permil of an
    effect that only sometimes triggers, or {"hp": [min, max]} for one that only applies while the user's HP permil is
    in that range (an m_skill_trigger_condition_hp row of the effect's id, as the game's own), or {"first_use": true}
    for one only on the C. Ability's first use (Super Sleuth Collar's extra Gear uses), or {"weakness": true} for one
    only when it hits a weakness (Shinra Ceremonial Rifle's Phys. Weapon Boost), or {"critical": true} for one only on
    a critical hit (Gold Megaphone's stock MATK Down), or {"single": true} for one only when the C. Ability hits a
    single target (Chevron Blade's "Against a single target" 1.3x), or {"defeat": true} for one only when the
    hit defeats an enemy (trigger 15, which no stock skill uses), or {"statuses": [min, max, flags...]}
    for one that needs that many statuses on the target (an m_skill_trigger_condition_status_count row, as Ghost Ensis's
    Earth Damage Up while the enemy has a debuff). "attack" (1 Phys., 2 Mag.) sets the copy's attack type (m_skill_base
    col 1), as a Club that turns a Phys. C. Ability into Mag. damage. "replace" (with "keep") lists for each step [position, detail row without its id] pairs: that
    kept effect gets its own new detail row, as a stock Heart Customization's damage does. A customization with
    "passive" instead (a Diamond) adds that R Ability (m_weapon_evolve_effect type 3); the weapon's points for it are
    cells of its own."""
    needed = {'m_weapon', 'm_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill', 'm_skill_weapon',
              'm_skill_active', 'm_skill_base', 'm_skill_base_level', 'm_skill_effect_group', 'm_skill_effect'}
    added_weapons = {row[0] for row in recipe.get('added_rows', {}).get('m_weapon', ())}
    copies = {}                           # a weapon's second C. Ability customization takes +10 more, as the game's own
    for row in source('m_weapon_evolve_effect') if recipe.get('customizations') else ():  # a stock one (Dragoon
        if row[2] == 1:                   # Lance's Spade) counts: ours comes after it
            copies[row[0] // 10] = copies.get(row[0] // 10, 0) + 1
    for spec in recipe.get('customizations', ()):
        weapon_id, etype = spec['weapon'], spec['type']
        evolve = weapon_id * 10 + etype
        tiers = spec.get('tiers', ())
        uses = {CUSTOMIZATION_DETAIL[kind] for tier in tiers for _, kind, *_ in tier}
        if any(isinstance(extra, dict) for tier in tiers for _, _, _, *extras in tier for extra in extras):
            uses.add('m_skill_trigger_condition_hp')
        if any(isinstance(extra, dict) and 'statuses' in extra for tier in tiers for _, _, _, *extras in tier
               for extra in extras):
            uses.add('m_skill_trigger_condition_status_count')
        missing = sorted(((needed if tiers else {'m_weapon', 'm_weapon_evolve', 'm_weapon_evolve_effect'}) | uses)
                         - set(tables))
        if missing:
            raise ValueError(f'ECR Rebalancing: the customization of weapon {weapon_id} lists no {missing}')
        weapon = next((row for row in tables['m_weapon'] if row[0] == weapon_id), None)
        if weapon is None or weapon[22] != weapon_id:
            raise ValueError(f'ECR Rebalancing: weapon {weapon_id} needs its customization group set (m_weapon col 22)')
        if 'passive' in spec:
            add('m_weapon_evolve', [evolve, weapon_id, etype, spec['gil'], spec['ingredients']])
            add('m_weapon_evolve_effect', [evolve, evolve, 3, spec['passive']])
            continue
        # Standalone weapons are registered in the generated tables above.
        progression = tables.__getitem__ if weapon_id in added_weapons else source
        rarities = [row for row in progression('m_weapon_rarity') if row[1] == weapon_id]
        if not rarities:
            raise ValueError(f'MasterData is incomplete or incompatible: weapon {weapon_id} has no rarity rows')
        per_overboost = {0: max(rarities, key=lambda row: row[2])[15]}
        per_overboost.update({row[2]: row[3] for row in progression('m_weapon_upgrade_skill')
                              if row[0] == weapon_id and row[1] == 1})
        steps = sorted(set(per_overboost.values()))
        if len(steps) != len(spec['tiers']):
            raise ValueError(f'ECR Rebalancing: weapon {weapon_id} has {len(steps)} C. Ability steps, '
                             f'the customization lists {len(spec["tiers"])}')
        index = {table: {row[0]: row for row in tables[table]}
                 for table in ('m_skill_weapon', 'm_skill_active', 'm_skill_base', 'm_skill_effect')}
        custom = CUSTOM_SKILL + 10 * copies.get(weapon_id, 0)
        copies[weapon_id] = copies.get(weapon_id, 0) + 1
        replaced = spec.get('replace', [[]] * len(steps))
        if len(replaced) != len(steps) or (any(replaced) and not spec['keep']):
            raise ValueError(f'ECR Rebalancing: the customization of weapon {weapon_id} replaces effects it does not keep')
        for stock_id, added, replace in zip(steps, spec['tiers'], replaced):
            new = stock_id + custom
            weapon_skill = list(index['m_skill_weapon'][stock_id])
            active = list(index['m_skill_active'][weapon_skill[1]])
            base = list(index['m_skill_base'][active[1]])
            stock_base, stock_group = base[0], base[4]
            weapon_skill[0] = weapon_skill[1] = weapon_skill[4] = new
            active[0] = active[1] = new           # its ResourceId (col 2) stays the stock one: the same animation
            base[0] = base[4] = new
            if 'attack' in spec:                  # "attack" (1 Phys, 2 Mag): the customized C. Ability's attack type
                base[1] = spec['attack']
            if 'element' in spec:                 # "element" (8 Holy, ...): the customized C. Ability's element icon
                base[2] = spec['element']
            add('m_skill_weapon', weapon_skill)
            add('m_skill_active', active)
            add('m_skill_base', base)
            levels = [row[1] for row in progression('m_skill_base_level') if row[0] == stock_base]
            for level in levels:
                add('m_skill_base_level', [new, level, new])
            effects = []
            if spec['keep']:
                for member in sorted((row for row in tables['m_skill_effect_group'] if row[0] == stock_group),
                                     key=lambda row: row[1]):
                    effects.append(list(index['m_skill_effect'][member[2]]))
            effects = [(effect, None) for effect in effects]
            for position, detail in replace:
                if EFFECT_DETAIL.get(effects[position][0][2]) not in tables:
                    raise ValueError(f'ECR Rebalancing: the customization of weapon {weapon_id} replaces an effect '
                                     f'whose detail table it does not list')
                effects[position] = (effects[position][0], detail)
            hp, statuses = {}, {}
            for target, kind, detail, *extras in added:
                extra = extras[0] if extras else {}
                extra = extra if isinstance(extra, dict) else {'rate': extra}
                effect = [None, target, kind, None, *[extra.get('rate', 1000)] * 2, 1, 0, 0, False, 0, 0]
                if 'hp' in extra:
                    effect[6], effect[8] = 4, 5               # HpRangeHit on the user, as the game's own
                    hp[len(effects)] = extra['hp']
                if extra.get('first_use'):
                    effect[6] = 16                            # only on the C. Ability's first use, as the game's own
                if extra.get('weakness'):
                    effect[6] = 8                             # only when the hit lands on a weakness, as the game's own
                if extra.get('critical'):
                    effect[6] = 2                             # only on a critical hit, as Gold Megaphone's MATK Down
                if extra.get('single'):
                    effect[6] = 14                            # only against a single target, as Chevron Blade's 1.3x
                if extra.get('defeat'):
                    effect[6] = 15                            # only when the hit defeats an enemy (Defeat; unused by stock)
                if 'statuses' in extra:
                    effect[6], effect[8] = 7, 5               # StatusesCount (Ghost Ensis's "debuff on the target")
                    statuses[len(effects)] = extra['statuses']
                effects.append((effect, detail))
            for seq, (effect, detail) in enumerate(effects):
                effect_id = new * 10 + seq + 1
                if detail is not None:                     # a new or replaced effect: its detail row takes the effect's id
                    effect[3] = effect_id
                    add(CUSTOMIZATION_DETAIL[effect[2]], [effect_id, *detail])
                effect[0] = effect_id
                if seq in hp:
                    effect[7] = effect_id
                    add('m_skill_trigger_condition_hp', [effect_id, *hp[seq]])
                if seq in statuses:
                    effect[7] = effect_id
                    add('m_skill_trigger_condition_status_count', [effect_id, *statuses[seq]])
                add('m_skill_effect', effect)
                add('m_skill_effect_group', [new, seq, effect_id, 0])
        add('m_weapon_evolve', [evolve, weapon_id, etype, spec['gil'], spec['ingredients']])
        add('m_weapon_evolve_effect', [evolve, evolve, 1, evolve])
        for overboost, stock_id in sorted(per_overboost.items()):
            add('m_weapon_evolve_weapon_skill', [evolve, overboost, stock_id + custom])


def _settings(root):
    """gameplay-settings.json, or {} when it is missing or unreadable (engine/rules.py reports that)."""
    try:
        settings = json.loads(Path(storage.path('res', 'settings.json', root=root)).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return {}
    return settings if isinstance(settings, dict) else {}


def _expected(recipe, source):
    expected = {}
    for table, spec in recipe['tables'].items():
        expected[table] = copy.deepcopy(source(table))
        _apply_cells(expected[table], table, spec)
    _add_offline_rows(expected, recipe, source)
    reward_changes.check(recipe, lambda: expected['m_reward'] if 'm_reward' in expected else source('m_reward'))
    edition.call('patch_tables', expected, source)
    cards.build(recipe, source, expected)
    storytitles.build(recipe, source, expected)
    for rows in expected.values():
        rows.sort(key=lambda row: row[0])
    return expected


CACHE = 'patch-cache.json'


def _code(module):
    """A module's source, or its compiled code where only that ships (the Android app has no .py files)."""
    try:
        return Path(module.__file__).read_bytes()
    except OSError:
        spec = module.__spec__
        return marshal.dumps(spec.loader.get_code(spec.name))


def _fingerprint(root, recipe, paths):
    """Digest of everything a build depends on: the files' names, sizes and times, the recipe and settings it was
    loaded with, and this module's, cards.py's and the edition's code. Equal digests mean an equal result."""
    h = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode())
    h.update(edition.source())
    for module in (sys.modules[__name__], cards, storytitles, reunion_towers):
        h.update(_code(module))
    for path in sorted(paths, key=str):
        stat = Path(path).stat()
        h.update(f'{path}|{stat.st_size}|{stat.st_mtime_ns}\n'.encode())
    return h.hexdigest()


def _cache(root):
    return Path(storage.path('gamedata', CACHE, root=root, legacy_fallback=False))


def _cached(root, key, digest):
    try:
        return json.loads(_cache(root).read_text(encoding='utf-8')).get(key) == digest
    except (OSError, ValueError, AttributeError):
        return False


def _remember(root, key, digest):
    path = _cache(root)
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        data = data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        data = {}
    data[key] = digest
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, indent=1), encoding='utf-8')
        tmp.replace(path)
    except OSError:
        pass                      # only a speed-up: the next start checks everything again


def check_tables(root, files):
    """Raise ValueError unless the offline edits apply to these tables ({table: encrypted file}). Writes nothing
    but the record of tables that passed, so unchanged tables aren't checked again on every start."""
    root = Path(root).resolve()
    recipe = _load_recipe(root)
    digest = _fingerprint(root, recipe, files.values())
    if _cached(root, 'checked', digest):
        return
    cache = {}
    def source(table):
        if table not in files:
            raise ValueError(f'MasterData is incomplete or incompatible: catalog has no {table}')
        if table not in cache:
            cache[table] = _read_rows(Path(files[table]))
        return cache[table]
    _expected(recipe, source)
    _remember(root, 'checked', digest)


_START_RECIPE = {}      # {home: the recipe ensure_live_data last built or checked the live data with}


def ensure_live_data(root):
    """Return True if live data was rebuilt; False when valid live is retained.

    Stock files must already be ingested and validated. Version conflicts are
    reported before touching any installed live table or catalog.
    """
    with live_lock(root):
        return _ensure_live_data(Path(root).resolve())


def _ensure_live_data(root):
    stock = _safe_path(Path(storage.path('gamedata', 'stock', root=root, legacy_fallback=False)), root)
    live = _safe_path(Path(storage.path('gamedata', 'live', root=root, legacy_fallback=False)), root)
    _recover_live(live, root)
    _patiently(lambda: _safe_tree(live, root), 'checked', 'Nothing was changed.')
    from engine import startup_timing
    timed = startup_timing.stage
    with timed('recipe'):
        recipe = _load_recipe(root)
    _START_RECIPE[root] = copy.deepcopy(recipe)
    # Unchanged inputs and an intact live folder: the last build or check still holds.
    with timed('cache_decision') as stage:
        text_stock = Path(storage.path('gamedata', 'stock', 'language_catalog.enc', root=root, legacy_fallback=False)).parent
        inputs = [p for folder in dict.fromkeys((stock, text_stock)) for p in folder.rglob('*') if p.is_file()]
        marker = live / 'x-master-language-path.txt'
        digest = _fingerprint(root, recipe, inputs + ([marker] if marker.is_file() else []))
        retained = _cached(root, 'live', digest) and _live_intact(live, stock)
        stage.note(inputs=len(inputs)).outcome('unchanged, kept' if retained else 'changed or unknown')
    if retained:
        _clean_up(live, root, stock)         # what a program held open last time
        return False
    with timed('validate_or_rebuild') as stage:
        rebuilt = _ensure_live(root, stock, live, recipe, inputs, marker, digest)
        if not rebuilt:
            _clean_up(live, root, stock)
        stage.outcome('rebuilt' if rebuilt else 'checked, kept')
    return rebuilt


def _ensure_live(root, stock, live, recipe, inputs, marker, digest):
    """ensure_live_data once its record of the last build no longer answers: check the live folder against what the
    recipe gives now, and build it again unless it already holds exactly that."""
    catalog = _load_catalog(_safe_path(stock / 'catalog.enc', root))
    entries = {entry['table']: entry for entry in catalog['tables']}
    cache = {}
    def source(table):
        if table not in entries:
            raise ValueError(f'MasterData is incomplete or incompatible: catalog has no {table}')
        if table not in cache:
            cache[table] = _read_rows(_safe_path(stock / 'tables' / (table + '.enc'), root))
        return cache[table]
    before = _fingerprint(root, recipe, inputs)
    expected = _expected(recipe, source)
    language_reference = live / 'x-master-language-path.txt'
    if not os.path.lexists(live):
        language_reference = _reference_set_aside(live, root) or language_reference
    # Read here first: a file held open would hide whose reference it is.
    for file in (language_reference, language_reference.with_name('served_paths.json')):
        if file.is_file():
            _patiently(file.read_bytes, 'read', 'Nothing was changed.')
    manual = language_reference.is_file() and _reference(language_reference.parent, root)[1] == 'manual'
    text = ({}, {}) if manual else _language(root, recipe, source)  # a reference set by hand is left alone
    if _valid_live(live, catalog, expected, text):
        _remember(root, 'live', digest)
        return False
    live.parent.mkdir(parents=True, exist_ok=True)
    staged = _new_staged(live)
    try:
        (staged / 'tables').mkdir()
        output_catalog = copy.deepcopy(catalog)
        output_entries = {entry['table']: entry for entry in output_catalog['tables']}
        served = {}
        for table, rows in expected.items():
            payload, compressed_hash = _table_payload(rows)
            entry = output_entries[table]
            entry.update(hash=compressed_hash, size=len(payload),
                         path=f"/assets/{entry['table_hash']}/{_digest(payload)}.dat")
            relative = f'tables/{table}.enc'
            (staged / relative).write_bytes(payload)
            served[entry['path']] = relative
        catalog_bytes = json.dumps(output_catalog, separators=(',', ':'), ensure_ascii=False).encode()
        encoded = _encrypt(catalog_bytes)
        reference = '/catalogs/' + _digest(encoded) + '.json'
        served[reference] = 'catalog.enc'
        (staged / 'catalog.enc').write_bytes(encoded)
        (staged / 'catalog.json').write_text(json.dumps(output_catalog, indent=1) + '\n', encoding='utf-8')
        (staged / 'x-master-path.txt').write_text(reference + '\n', encoding='utf-8')
        files, text_served = text
        if files:
            (staged / 'text').mkdir()
        for filename, data in files.items():
            (staged / filename).write_bytes(data)
        served.update(text_served)
        if manual:
            (staged / language_reference.name).write_bytes(language_reference.read_bytes())
        (staged / 'served_paths.json').write_text(json.dumps(served, indent=1) + '\n', encoding='utf-8')
        _replace_directory(staged, live, root, stock)
    finally:
        if staged.exists():
            try:
                _safe_tree(staged, root)
                _delete(live, staged)
            except (OSError, ValueError) as error:         # never instead of what went wrong above
                logging.getLogger('svc').warning('game data: %s could not be deleted (%s)', staged.name, error)
        _tidy_note(live)
    if _fingerprint(root, recipe, inputs) == before:         # else the stock data was replaced meanwhile: checked next time
        _remember(root, 'live', _fingerprint(root, recipe, inputs + ([marker] if marker.is_file() else [])))
    return True


def story_titles(root, after_live_data=False):
    """(recipe, {event scene dungeon: its Story copy}) for the startup artwork overlay.
    The same copies the rebuild gives m_dungeon rows. after_live_data (a server start): use the recipe
    ensure_live_data has just loaded, once, instead of loading it again (about 20 s on a tablet with many outfits
    and weapons installed)."""
    root = Path(root).resolve()
    recipe = _START_RECIPE.pop(root, None) if after_live_data else None
    if recipe is None:
        recipe = _load_recipe(root)
    if not storytitles.wanted(recipe):
        return recipe, {}
    stock = _safe_path(Path(storage.path('gamedata', 'stock', root=root, legacy_fallback=False)), root)
    cache = {}
    def source(table):
        if table not in cache:
            cache[table] = _read_rows(_safe_path(stock / 'tables' / (table + '.enc'), root))
        return cache[table]
    return recipe, storytitles.dungeon_copies(recipe, source)


def _live_intact(live, stock=None, strict=False):
    """The folder is whole: its catalog is the one its own reference names, and every file it serves is there with the
    size and the content it was written with (each address ends in its file's digest). stock: also that it serves every
    table that is not the stock one. strict: an OSError other than a missing file is raised, not taken for damage."""
    try:
        served = json.loads((live / 'served_paths.json').read_text())
        catalog = json.loads((live / 'catalog.json').read_text(encoding='utf-8-sig'))
        reference = (live / 'x-master-path.txt').read_text(encoding='utf-8').strip()
        if (served.get(reference) != 'catalog.enc'
                or reference != '/catalogs/' + _digest((live / 'catalog.enc').read_bytes()) + '.json'
                or _load_catalog(live / 'catalog.enc') != catalog):
            return False
        sizes = {f"tables/{entry['table']}.enc": entry['size'] for entry in catalog['tables']}
        for address, filename in served.items():
            data = (live / filename).read_bytes()
            digest = re.fullmatch(r'.*/([A-Z2-7]{52})\.\w+', address)
            if sizes.get(filename, len(data)) != len(data) or digest and digest[1] != _digest(data):
                return False
        if stock is not None:
            paths = {entry['path'] for entry in _load_catalog(stock / 'catalog.enc')['tables']}
            if any(entry['path'] not in paths and entry['path'] not in served for entry in catalog['tables']):
                return False
        return True
    except FileNotFoundError:
        return False
    except OSError:
        if strict:
            raise
        return False
    except (ValueError, TypeError, KeyError, AttributeError):
        return False
