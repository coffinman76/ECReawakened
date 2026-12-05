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
import copy
import gzip
import hashlib
import json
import marshal
from pathlib import Path
import re
import shutil
import sys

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
    # follows the game's own numbering for one reward (reward id * 10000 + 1); its name is the reward's text id.
    # "columns" ({column: value}) changes other cells of the copy, such as its price (col 8) or refill (col 17).
    for added in recipe.get('shop_item_additions', []):
        like = next((row for row in tables.get('m_shop_item', []) if row[0] == added['like']), None)
        reward = next((row for row in source('m_reward') if row[0] == added['reward']), None)
        if like is None or reward is None or len(reward) <= 3:
            raise ValueError(f"MasterData is incomplete or incompatible: shop item {added['shop_item']} "
                             f"needs shop item {added['like']} and reward {added['reward']}")
        reward_set = added['reward'] * 10000 + 1
        row = list(like)
        row[0], row[6], row[11], row[13] = added['shop_item'], reward_set, added['order'], reward[3]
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


def _replace_directory(staged, destination, root):
    """Swap a complete tree, rolling back the previous tree if promotion fails."""
    backup = destination.with_name(destination.name + '.previous')
    for directory in (staged, destination, backup):
        _safe_tree(directory, root)
    if backup.exists():
        raise ValueError(f'Previous MasterData recovery folder exists: {backup}; restore it before retrying')
    moved = destination.exists()
    if moved:
        destination.rename(backup)
    try:
        staged.rename(destination)
    except OSError:
        if moved:
            backup.rename(destination)
        raise
    if moved:
        _safe_tree(backup, root)
        shutil.rmtree(backup)


def _recipe_file(root):
    recipe_file = Path(root) / 'engine/data/masterdata-patches.json'
    return recipe_file if recipe_file.is_file() else Path(__file__).parent / 'data/masterdata-patches.json'


def _load_recipe(root):
    recipe = json.loads(_recipe_file(root).read_text(encoding='utf-8-sig'))
    if recipe.get('version') != 1:
        raise ValueError('Unsupported offline MasterData patch recipe version')
    settings = _settings(root)
    recipe['coop_as_solo'] = settings.get('coop_as_solo', True) is not False   # engine/cards.py build_coop_solo
    _rebalance(recipe, *rebalancing(root))
    edition.call('patch_recipe', recipe)
    from engine import optional_costumes, startup_timing
    with startup_timing.stage('outfit_recipe'):
        optional_costumes.apply_recipe(root, recipe)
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
        rarities = [row for row in source('m_weapon_rarity') if row[1] == weapon_id]
        if not rarities:
            raise ValueError(f'MasterData is incomplete or incompatible: weapon {weapon_id} has no rarity rows')
        per_overboost = {0: max(rarities, key=lambda row: row[2])[15]}
        per_overboost.update({row[2]: row[3] for row in source('m_weapon_upgrade_skill')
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
            for level in source('m_skill_base_level'):
                if level[0] == stock_base:
                    add('m_skill_base_level', [new, level[1], new])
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


def ensure_live_data(root):
    """Return True if live data was rebuilt; False when valid live is retained.

    Stock files must already be ingested and validated. Version conflicts are
    reported before touching any installed live table or catalog.
    """
    root = Path(root).resolve()
    stock = _safe_path(Path(storage.path('gamedata', 'stock', root=root, legacy_fallback=False)), root)
    live = _safe_path(Path(storage.path('gamedata', 'live', root=root, legacy_fallback=False)), root)
    _safe_tree(live, root)
    from engine import startup_timing
    timed = startup_timing.stage
    with timed('recipe'):
        recipe = _load_recipe(root)
    # Unchanged inputs and an intact live folder: the last build or check still holds.
    with timed('cache_decision') as stage:
        text_stock = Path(storage.path('gamedata', 'stock', 'language_catalog.enc', root=root, legacy_fallback=False)).parent
        inputs = [p for folder in dict.fromkeys((stock, text_stock)) for p in folder.rglob('*') if p.is_file()]
        marker = live / 'x-master-language-path.txt'
        digest = _fingerprint(root, recipe, inputs + ([marker] if marker.is_file() else []))
        retained = _cached(root, 'live', digest) and _live_intact(live)
        stage.note(inputs=len(inputs)).outcome('unchanged, kept' if retained else 'changed or unknown')
    if retained:
        return False
    with timed('validate_or_rebuild') as stage:
        rebuilt = _ensure_live(root, stock, live, recipe, inputs, marker, digest)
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
    expected = _expected(recipe, source)
    language_reference = live / 'x-master-language-path.txt'
    manual = language_reference.is_file() and not _generated_language(live)
    text = ({}, {}) if manual else _language(root, recipe, source)  # a reference set by hand is left alone
    if _valid_live(live, catalog, expected, text):
        _remember(root, 'live', digest)
        return False
    live.parent.mkdir(parents=True, exist_ok=True)
    staged = storage.new_folder(live.parent, '.live-')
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
        _replace_directory(staged, live, root)
    finally:
        if staged.exists():
            _safe_tree(staged, root)
            shutil.rmtree(staged)
    _remember(root, 'live', _fingerprint(root, recipe, inputs + ([marker] if marker.is_file() else [])))
    return True


def story_titles(root):
    """(recipe, {event scene dungeon: its Story copy}) for engine/storyart.py, from the stock tables; ({}, {}) when the
    recipe has no story titles. The same copies the rebuild gives m_dungeon rows."""
    root = Path(root).resolve()
    recipe = _load_recipe(root)
    if not storytitles.wanted(recipe):
        return {}, {}
    stock = _safe_path(Path(storage.path('gamedata', 'stock', root=root, legacy_fallback=False)), root)
    cache = {}
    def source(table):
        if table not in cache:
            cache[table] = _read_rows(_safe_path(stock / 'tables' / (table + '.enc'), root))
        return cache[table]
    return recipe, storytitles.dungeon_copies(recipe, source)


def _live_intact(live):
    """Every file the live folder serves is still there with the size it was written with."""
    try:
        served = json.loads((live / 'served_paths.json').read_text())
        catalog = json.loads((live / 'catalog.json').read_text(encoding='utf-8-sig'))
        sizes = {f"tables/{entry['table']}.enc": entry['size'] for entry in catalog['tables']}
        for filename in served.values():
            path = live / filename
            if not path.is_file() or (filename in sizes and path.stat().st_size != sizes[filename]):
                return False
        return (live / 'x-master-path.txt').is_file()
    except (OSError, ValueError, TypeError, KeyError):
        return False
