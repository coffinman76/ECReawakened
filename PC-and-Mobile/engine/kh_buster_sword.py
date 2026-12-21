"""Standalone optional weapons and the Bandaged Blade definition."""

from hashlib import md5, sha256
import json
import sys
from pathlib import Path
from secrets import token_hex

from engine import bandaged_blade, edition, storage

PACK_ID = 'bandaged-blade'
PACK_FOLDER = FOLDER = 'optional-kh-buster-sword'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
KNOWN = 'optional-content-known-bandaged-blade.json'
HEALTH = 'optional-content-health-bandaged-blade.json'
REVISIONS = 'optional-content-revisions-bandaged-blade'
BACKUP = '.optional-bandaged-blade-backup'
STAGE_PREFIX = '.optional-bandaged-blade-stage-'
MAX_PACK = 80 * 1024 * 1024
WEAPON = 1099
STOCK_WEAPON = 1001
OFFER = 302001199
STOCK_OFFER = 302001001
REWARD = 10010993
STOCK_REWARD = 10010013
TEXT_ID = 510000000001099
PARTS_ITEM = 1001099
PARTS_NAME_ID = 551000001001099
PARTS_DESCRIPTION_ID = 552000001001099
NAME = TITLE = 'Bandaged Blade'
# Changes to catalog encoding must also refresh the client's cached list.
CATALOG_FORMAT = b'kh-buster-steam-rarity-release-v1'

def reveal_route(weapon):
    return f'data/gacha/ui/3d/dat_ui_asset_gacha_3d_{weapon // 1000:03d}_{weapon:06d}.a'


# Sailor's Hook and Resounding Megaphone already have newer exchange packs.
DRAW_REVEAL_REVISIONS = {'sailors-hook': 3, 'resounding-megaphone': 4}
DRAW_REVEAL_REVISION = 2
DRAW_REVEAL_TEMPLATE = reveal_route(STOCK_WEAPON)
DRAW_REVEAL_NAME = reveal_route(WEAPON)
ROUTES = {
    'weapon/001/model/001.d': 'weapon/001/model/099.d',
    'weapon/001/pfb_we001_001.a': 'weapon/001/pfb_we001_099.a',
    'data/weapon/3d/001/dat_asset_we001001.a': 'data/weapon/3d/001/dat_asset_we001099.a',
    'data/weaponenhance/dat_ui_asset_weapon_enhance_3d_001_001001.a':
        'data/weaponenhance/dat_ui_asset_weapon_enhance_3d_001_001099.a',
    **{f'data/weapon/ui/001/{kind}/dat_ui_asset_we_{kind}001001.a':
       f'data/weapon/ui/001/{kind}/dat_ui_asset_we_{kind}001099.a'
       for kind in ('square', 'large', 'plate')},
    **{f'sprites/weapon/001/img_thumb_we001_001{suffix}.a':
       f'sprites/weapon/001/img_thumb_we001_099{suffix}.a'
       for suffix in ('', '_detail', '_long')},
    DRAW_REVEAL_TEMPLATE: DRAW_REVEAL_NAME,
}


# The enhancement view is required just as a costume's additional action is.
ACTION_TEMPLATE = 'data/weaponenhance/dat_ui_asset_weapon_enhance_3d_001_001001.a'
ACTION_NAME = ROUTES[ACTION_TEMPLATE]
_PLAN = {old: new for old, new in ROUTES.items() if old != ACTION_TEMPLATE}


class WeaponPack:
    """Asset routes and exchange identifiers shared by standalone weapons."""

    MAX_PACK = 80 * 1024 * 1024
    STOCK_REWARD = STOCK_REWARD

    def __init__(self, slug, name, character, character_name, weapon, donor, parts):
        self.PACK_ID = slug
        self.FOLDER = self.PACK_FOLDER = f'optional-{self.PACK_ID}'
        self.MANIFEST = f'gameassets/{self.FOLDER}/manifest.json'
        self.KNOWN = f'optional-content-known-{self.PACK_ID}.json'
        self.HEALTH = f'optional-content-health-{self.PACK_ID}.json'
        self.REVISIONS = f'optional-content-revisions-{self.PACK_ID}'
        self.BACKUP = f'.optional-{self.PACK_ID}-backup'
        self.STAGE_PREFIX = f'.optional-{self.PACK_ID}-stage-'
        self.WEAPON, self.STOCK_WEAPON, self.STOCK_PARTS = weapon, donor, parts
        self.CHARACTER, self.CHARACTER_NAME = character, character_name
        self.NAME = self.TITLE = name
        self.STOCK_OFFER = 302000001 + character * 1000
        self.OFFER = self.STOCK_OFFER + 189
        self.REWARD = 10000000 + 10 * weapon + 3
        self.PARTS_ITEM = 1000000 + weapon
        self.TEXT_ID = 510000000000000 + weapon
        self.PARTS_NAME_ID = 551000000000000 + self.PARTS_ITEM
        self.PARTS_DESCRIPTION_ID = 552000000000000 + self.PARTS_ITEM
        c, n, m = f'{character:03}', f'{donor % 1000:03}', f'{weapon % 1000:03}'
        model_paths = [
            f'weapon/{c}/model/{{n}}.d', f'weapon/{c}/pfb_we{c}_{{n}}.a',
            f'data/weapon/3d/{c}/dat_asset_we{c}{{n}}.a',
            f'data/weaponenhance/dat_ui_asset_weapon_enhance_3d_{c}_{c}{{n}}.a',
        ]
        model_paths.extend(f'data/weapon/ui/{c}/{kind}/dat_ui_asset_we_{kind}{c}{{n}}.a'
                           for kind in ('square', 'large', 'plate'))
        model_paths.extend(f'sprites/weapon/{c}/img_thumb_we{c}_{{n}}{suffix}.a'
                           for suffix in ('', '_detail', '_long'))
        parts_paths = [f'sprites/item/weaponmedal/img_thumb_item_{{n}}{suffix}.a' for suffix in ('', '_detail')]
        parts_paths.extend(f'data/item/ui/dat_ui_asset_itm000{{n}}{suffix}.a' for suffix in ('', '_s', '_l'))
        self.ROUTES = {path.format(n=n): path.format(n=m) for path in model_paths}
        self.ROUTES.update({path.format(n=parts): path.format(n=self.PARTS_ITEM) for path in parts_paths})
        self.DRAW_REVEAL_TEMPLATE = reveal_route(donor)
        self.DRAW_REVEAL_NAME = reveal_route(weapon)
        self.DRAW_REVEAL_REVISION = DRAW_REVEAL_REVISIONS.get(slug, DRAW_REVEAL_REVISION)
        self.ROUTES[self.DRAW_REVEAL_TEMPLATE] = self.DRAW_REVEAL_NAME
        self.ACTION_TEMPLATE = model_paths[3].format(n=n)
        self.ACTION_NAME = self.ROUTES[self.ACTION_TEMPLATE]
        self._PLAN = {key: value for key, value in self.ROUTES.items() if key != self.ACTION_TEMPLATE}


def _definition(definition):
    return sys.modules[__name__] if definition is None else definition


def _pack(root, platform='steam', definition=None):
    own = _definition(definition)
    folder = Path(root) / 'gameassets' / own.PACK_FOLDER
    manifest_path = folder / 'manifest.json'
    if not manifest_path.is_file():
        return None
    language = Path(storage.path('gamedata', 'language-path.txt', root=root, legacy_fallback=False))
    if language.is_file() and '/ja/' in language.read_text(encoding='utf-8'):
        return None
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    if manifest.get('format') == 1:
        if platform != 'steam':
            return None
        if manifest.get('platform') != 'steam':
            raise ValueError(f'{own.NAME}: unsupported legacy weapon pack')
        assets = manifest['assets']
    else:
        from engine import costume_poc
        costume_poc._validate_manifest(manifest, pack=own.PACK_ID)
        if platform not in manifest.get('platforms', [manifest.get('platform')]):
            return None
        assets = costume_poc._entries(manifest, platform)
    routes = {entry['template']: entry['name'] for entry in assets}
    legacy = {key: value for key, value in own.ROUTES.items() if key != own.DRAW_REVEAL_TEMPLATE}
    if len(assets) != len(routes) or routes not in (own.ROUTES, legacy):
        raise ValueError(f'{own.NAME}: incorrect asset list')
    payloads = {}
    for entry in assets:
        path = (folder / entry['file']).resolve()
        if not path.is_relative_to(folder.resolve()):
            raise ValueError(f'{own.NAME}: asset path outside the test pack')
        payload = path.read_bytes()
        if len(payload) != entry['size'] or md5(payload).hexdigest() != entry['md5']:
            raise ValueError(f'{own.NAME}: failed asset checksum for {entry["name"]}')
        payloads[entry['name']] = payload
    return folder, assets, payloads, sha256(own.CATALOG_FORMAT + b'\0' + raw).hexdigest()


def _configured_packs(root, definition=None):
    own = _definition(definition)
    from engine import costume_poc
    if costume_poc._japanese(root):        # the Japan edition, read as the other packs do
        return None
    assets = Path(root) / 'gameassets'
    known = (assets / own.KNOWN).is_file()
    if not known and not (assets / own.FOLDER / 'manifest.json').is_file() and not (assets / own.BACKUP).exists():
        return None
    if known or (assets / own.BACKUP).exists():
        with costume_poc.content_lock(root):
            costume_poc._recover(root, pack=own.PACK_ID)
    needed = costume_poc.required_platforms(root, edition.name())
    try:
        packs = {platform: _pack(root, platform, definition) for platform in needed}
        if all(packs.values()):
            if not known:
                manifest = json.loads((assets / own.FOLDER / 'manifest.json').read_bytes())
                if manifest.get('format') == 3:
                    with costume_poc.content_lock(root):
                        costume_poc._register(root, pack=own.PACK_ID)
            return packs
    except (OSError, ValueError, KeyError):
        if not known:
            raise
    return {} if known else None


def apply_recipe(root, recipe, rebalance_changes=(), definition=None):
    """Add an installed standalone weapon and its repeatable voucher exchange."""
    own = _definition(definition)
    packs = _configured_packs(root, definition)
    if packs is None:
        return
    from engine import catalogs, costume_poc, masterdata_patches as patches

    if costume_poc.stock_problem(root, pack=own.PACK_ID):
        return
    ready = bool(packs)
    try:
        for platform, installed in packs.items():
            _templates(catalogs.select(platform, root).data, definition, entries=installed[1])
    except (OSError, ValueError):
        ready = False

    stock = Path(storage.path('gamedata', 'stock', 'tables', root=root, legacy_fallback=False))

    def rows(table):
        return patches._read_rows(stock / (table + '.enc'))

    def copy_row(table, key):
        return list(next(row for row in rows(table) if row[0] == key))

    progression = getattr(own, 'PROGRESSION', own.STOCK_WEAPON)
    weapon = copy_row('m_weapon', progression)
    parts = copy_row('m_item', getattr(own, 'STOCK_PARTS', weapon[18]))
    # The client resolves a parts item for every weapon. Reuse the stock
    # parts icon and give this weapon a separate item and localized name.
    parts[0], parts[5], parts[6] = own.PARTS_ITEM, own.PARTS_NAME_ID, own.PARTS_DESCRIPTION_ID
    weapon[0], weapon[16], weapon[17], weapon[18] = own.WEAPON, own.WEAPON if ready else own.STOCK_WEAPON, own.TEXT_ID, own.PARTS_ITEM
    if definition is not None:
        parts[4] = own.PARTS_ITEM if ready else parts[4]
    stock_rarities = [row for row in rows('m_weapon_rarity') if row[1] == progression]
    rarity_ids = {row[0]: own.WEAPON * 10 + row[2] for row in stock_rarities}
    rarity = [[rarity_ids[row[0]], own.WEAPON, *row[2:]] for row in stock_rarities]
    rarity_releases = [[rarity_ids[row[0]], *row[1:]]
                       for row in rows('m_weapon_rarity_release_skill') if row[0] in rarity_ids]
    upgrades = [[own.WEAPON, *row[1:]] for row in rows('m_weapon_upgrade_skill') if row[0] == progression]
    release_limits = {row[1]: row[3] for row in rows('m_weapon_rarity_setting') if row[0] == weapon[11]}
    required = {(row[0], stage) for row in rarity for stage in range(release_limits.get(row[2], -1) + 1)}
    if not rarity or not upgrades or {(row[0], row[1]) for row in rarity_releases} != required:
        raise ValueError(f'{own.NAME}: stock skill progression is missing')
    if {row[2] for row in rarity} != release_limits.keys():
        raise ValueError(f'{own.NAME}: stock rarity settings are missing')

    offer = copy_row('m_shop_item', own.STOCK_OFFER)
    reward = copy_row('m_reward', own.STOCK_REWARD)
    reward[0], reward[2], reward[3] = own.REWARD, own.WEAPON, own.TEXT_ID
    reward_weapon = copy_row('m_reward_weapon', own.STOCK_REWARD)
    reward_weapon[0] = own.REWARD
    reward_set = own.REWARD * 10000 + 1
    offer[0], offer[6], offer[11], offer[13], offer[17] = own.OFFER, reward_set, 9910, own.TEXT_ID, 0
    offer[3], offer[12] = 0, False  # Infinite stock, one weapon per voucher checkout.
    additions = {
        'm_weapon': [weapon],
        'm_item': [parts],
        'm_weapon_rarity': rarity,
        'm_weapon_rarity_release_skill': rarity_releases,
        'm_weapon_upgrade_skill': upgrades,
        'm_shop_item': [offer],
        'm_reward': [reward],
        'm_reward_weapon': [reward_weapon],
        'm_reward_set': [[reward_set, 1, 0, 0, 0]],
        'm_reward_set_reward_rel': [[reward_set * 100 + 1, reward_set, own.REWARD, 1, 1, 0, False]],
    }
    if not ready:  # Keep the owned weapon usable with stock visuals if its pack needs repair.
        for table in ('m_shop_item', 'm_reward', 'm_reward_weapon', 'm_reward_set', 'm_reward_set_reward_rel'):
            additions.pop(table)
    elif all(own.DRAW_REVEAL_NAME in installed[2] for installed in packs.values()):
        recipe.setdefault('draw_reveal_weapons', []).append(own.WEAPON)
    if definition is None:
        bandaged_blade.apply(recipe, additions, rows, rebalance_changes)
    else:
        own.apply(recipe, additions, rows, ready=ready, rebalance_changes=rebalance_changes)
    for table, values in additions.items():
        columns = {
            'm_weapon_rarity_release_skill': [0, 1],
            'm_weapon_upgrade_skill': [0, 1, 2],
            'm_skill_notes_set': [0, 1],
            'm_weapon_evolve_weapon_skill': [0, 1],
        }.get(table, costume_poc.COMPOSITE_KEYS.get(table, [0]))
        spec = recipe['tables'].setdefault(table, {'key_columns': columns, 'cells': []})
        if spec['key_columns'] != columns:
            raise ValueError(f'{own.NAME}: incompatible key columns in {table}')
        recipe.setdefault('added_rows', {}).setdefault(table, []).extend(values)
    for table in ('m_weapon', 'm_shop_item', 'm_reward'):
        recipe.setdefault('added_texts', {}).setdefault(table, {})[own.TEXT_ID] = own.NAME
    recipe['added_texts'].setdefault('m_item', {}).update({
        own.PARTS_NAME_ID: f'{own.NAME} Parts',
        own.PARTS_DESCRIPTION_ID: (
            f'Used to <command_color=common_03>increase the rarity</color> of the weapon '
            f'<command_color=common_03>{own.NAME}</color>.'
        ),
    })


def _wanted(definition=None, entries=None):
    """(the stock templates a weapon copies, those and the names it gives its copies)."""
    own = _definition(definition)
    routes = own.ROUTES if entries is None else {entry['template']: entry['name'] for entry in entries}
    supplemental = getattr(own, 'SUPPLEMENTAL_DEPENDENCIES', {})
    extra = {dependency for template in routes for dependency in supplemental.get(template, ())}
    required = routes.keys() | extra
    return required, required.union(routes.values())


def _templates(raw, definition=None, *, entries=None):
    from engine import storyart

    required, wanted = _wanted(definition, entries)
    templates, top = storyart._entries(raw, wanted)
    if templates.keys() != required:
        raise ValueError(f'{_definition(definition).NAME}: the active asset list is missing weapon templates or already uses a custom asset name')
    return templates, top


def _write(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_name(f'{path.name}.{token_hex(6)}.tmp')
    try:
        staging.write_bytes(contents)
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def _revision(folder, platform_id, base, fingerprint, definition=None):
    """The list's revision with this weapon added to a list at revision base."""
    own = _definition(definition)
    path = folder / f'{platform_id}-revision.json'
    if (folder.parent / own.KNOWN).is_file():
        path = folder.parent / f'{own.REVISIONS}-{platform_id}.json'
    try:
        old = json.loads(path.read_bytes())
    except FileNotFoundError:
        old = {}
    if old.get('base') == base and old.get('fingerprint') == fingerprint:
        return old['revision']
    revision = max(base, old.get('revision', 0)) + 1
    if revision >= 2 ** 31:
        raise ValueError(f'{own.NAME}: asset list revision out of range')
    _write(path, json.dumps({'base': base, 'fingerprint': fingerprint, 'revision': revision}).encode())
    return revision


class _Lists:
    """The asset lists while weapons are added to them, one after another. Each list is read once for all of them:
    its templates and highest entry id are found in one pass, and the list is put together and checked once at the
    end. Reading and checking it again for every weapon took about 3 s each on a tablet (start-up timing:
    weapon_lists). The lists that come out are byte for byte the ones adding the weapons one at a time gives."""

    def __init__(self, registry, definitions):
        self.start = registry
        self.used = set(registry.objects)
        self.names = set().union(*(_wanted(definition)[1] for definition in definitions))
        self.lists = {}         # ident: _List

    def templates(self, catalog, definition, entries):
        from engine import storyart

        state = self.lists.get(catalog.platform_id)
        if state is None:
            found, top = storyart._entries(catalog.data, self.names)
            state = self.lists[catalog.platform_id] = _List(found, top, catalog.revision)
        required, wanted = _wanted(definition, entries)
        templates = {name: state.found[name] for name in wanted if name in state.found}
        if templates.keys() != required or wanted & state.names:
            raise ValueError(f'{_definition(definition).NAME}: the active asset list is missing weapon templates or '
                             'already uses a custom asset name')
        return templates, state.top

    def registry(self):
        from engine import catalogs, storyart

        changed = {ident: state for ident, state in self.lists.items() if state.added}
        if not changed:
            return self.start
        lists = dict(self.start.catalogs)
        for ident, state in changed.items():
            catalog = lists[ident]
            raw = storyart._set_revision(catalog.data, state.revision) + b''.join(state.added)
            lists[ident] = catalogs.Catalog(ident, catalog.label, raw, *catalogs.inspect_catalog(raw))
        return catalogs.CatalogRegistry(lists)


class _List:
    def __init__(self, found, top, revision):
        self.found, self.top, self.revision = found, top, revision
        self.added = []         # each weapon's entries, encoded
        self.names = set()      # the names they were given


def extend(registry, root, log, definition=None):
    """Add the installed weapon bundles to the corresponding native catalogs."""
    return extend_all(registry, root, log, [definition])


def extend_all(registry, root, log, definitions=None):
    """extend() for each weapon in turn (definitions: every weapon pack, in costume_poc.WEAPON_PACKS order)."""
    from engine import costume_poc

    if definitions is None:
        definitions = [None if pack == PACK_ID else costume_poc.get_pack(pack) for pack in costume_poc.WEAPON_PACKS]
    lists = _Lists(registry, definitions)
    for definition in definitions:
        _add(lists, root, log, definition)
    return lists.registry()


def _add(lists, root, log, definition):
    own = _definition(definition)
    packs = _configured_packs(root, definition)
    if not packs:
        return
    from engine import costume_poc, files, storyart

    if costume_poc.stock_problem(root, pack=own.PACK_ID):
        return
    catalogs_used = [catalog for catalog in lists.start.catalogs.values() if catalog.platform in packs]
    try:
        templates_by_platform = {catalog.platform: lists.templates(catalog, definition, packs[catalog.platform][1])
                                 for catalog in catalogs_used}
    except ValueError as error:
        log.warning('%s: using stock visuals (%s)', own.TITLE, error)
        return
    used = lists.used
    for catalog in catalogs_used:
        state = lists.lists[catalog.platform_id]
        folder, entries, payloads, fingerprint = packs[catalog.platform]
        templates, top = templates_by_platform[catalog.platform]
        ids = {entry['template']: top + index for index, entry in enumerate(entries, 1)}
        stock_ids = {name: next(value for field, _, value in fields if field == 1)
                     for name, (_, fields) in templates.items()}
        remap = {stock_ids[name]: entry_id for name, entry_id in ids.items()}
        supplemental = getattr(own, 'SUPPLEMENTAL_DEPENDENCIES', {})
        added = []
        for entry in entries:
            name, template, digest = entry['name'], entry['template'], entry['md5']
            obj = next(key for offset in range(29) if (key := 'KW' + digest[offset:offset + 4]) not in used)
            used.add(obj)
            stored = Path(files.store_path(digest, root))
            if not stored.is_file() or md5(stored.read_bytes()).hexdigest() != digest:
                _write(stored, payloads[name])
            field, source = templates[template]
            replacements = {1: ids[template], 3: name.encode(), 4: entry['size'], 5: entry['crc'],
                            10: digest.encode(), 11: obj.encode()}
            # Stock entries may be UPDATE records. A new name must be added
            # even if the client is merging into a catalog that lacks it.
            parts = [(f, wire, remap.get(value, value) if f == 8 and wire == 0 else replacements.get(f, value))
                     for f, wire, value in source if f != 9]
            existing_deps = {value for f, wire, value in parts if f == 8 and wire == 0}
            parts.extend((8, 0, stock_ids[dep]) for dep in supplemental.get(template, ())
                         if stock_ids[dep] not in existing_deps)
            parts.append((9, 0, 1))  # Octo ADD
            added.append((field, 2, storyart._encode(parts)))
        state.revision = _revision(folder, catalog.platform_id, state.revision, fingerprint, definition)
        state.added.append(storyart._encode(added))
        state.top = max(state.top, *ids.values())
        state.names.update(entry['name'] for entry in entries)
        log.info('%s: %d %s weapon assets at revision %d', own.TITLE, len(added), catalog.platform, state.revision)
