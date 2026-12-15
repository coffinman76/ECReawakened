"""Optional weapons in Festival of Gratitude Limit Break Draw Vol. 2 (12-13).

Installed optional weapons with verified reveal assets join this draw's 3-star and 4-star pools, wish list
choices and 5-star odds. Each rarity keeps its stock total and the displayed rates follow the adjusted weights.
"""

from pathlib import Path

from engine import storage

GACHA = 10189                 # Festival of Gratitude Limit Break Draw Vol. 2
WEAPON_SET = 101891           # its weapon list (m_gacha col 26)
WISH_GROUP = 1890001          # its wish list's choices (m_gacha_wish_weapon_group_rel, wish 189)
NORMAL_LOT = 1                # m_auto_gacha_weapon_probability col 1: the pool's own rolls
POOL_RARITIES = (1, 2)        # 3★, 4★ (5★ comes from the wish list, Legendaries stay as they are)
FIVE_STAR = 3
POOL = 'm_auto_gacha_weapon_probability'        # set, lot, rarity, weapon, weight, 0, percent text
WISH_ODDS = 'm_auto_gacha_wish_weapon_probability'  # gacha, set, lot, weapon, weight, 0, percent text
WISH_CHOICES = 'm_gacha_wish_weapon'             # id, group, weapon, sort
PAID = 'm_weapon_paid'                           # every weapon in a draw's 3-star to 5-star pool
KEYS = {POOL: [0, 1, 2, 3], WISH_ODDS: [0, 1, 2, 3], WISH_CHOICES: [0], PAID: [0]}


def percent(weight):
    """A weight's rates-screen text: weights are millionths of a percent x10 (119200 -> '0.01192')."""
    return f'{weight / 10_000_000:.5f}'


def _spread(group, extra):
    """Give new weapons the pre-scale mean weight and preserve the exact pool total."""
    count = len(group)
    divisor = count + extra
    total = sum(row[4] for row in group)
    shares = [divmod(row[4] * count, divisor) for row in group] + [divmod(total, divisor)] * extra
    weights = [share for share, _ in shares]
    # Distribute the leftover units to the largest remainders, in stock order on ties.
    order = sorted(range(len(shares)), key=lambda index: -shares[index][1])
    for index in order[:total - sum(weights)]:
        weights[index] += 1
    return zip(group, weights[:count]), weights[count:]


def apply_recipe(root, recipe):
    weapons = recipe.get('draw_reveal_weapons') or []
    if not weapons:
        return
    from engine import masterdata_patches as patches
    stock = Path(storage.path('gamedata', 'stock', 'tables', root=root, legacy_fallback=False))
    try:
        rows = {table: patches._read_rows(stock / (table + '.enc')) for table in KEYS}
    except ValueError:
        return
    added = recipe.get('added_rows', {})
    tiers = {}
    for row in added.get('m_weapon_rarity', ()):
        tiers.setdefault(row[1], set()).add(row[2])
    character = {row[0]: row[2] for row in added.get('m_weapon', ())}
    pool = {}
    for row in rows[POOL]:
        if row[0] == WEAPON_SET:
            pool.setdefault((row[1], row[2]), []).append(row)
    odds = {}
    for row in rows[WISH_ODDS]:
        if row[0] == GACHA and row[1] == WEAPON_SET:
            odds.setdefault(row[2], []).append(row)
    choices = [row for row in rows[WISH_CHOICES] if row[1] == WISH_GROUP]
    if not choices or not odds or not all(pool.get((NORMAL_LOT, r)) for r in POOL_RARITIES):
        return                                         # not this game data (the Japan edition, an old build)
    have = {row[3] for group in pool.values() for row in group} | {row[2] for row in choices}
    weapons = [w for w in dict.fromkeys(weapons) if w not in have and w in character]
    if not weapons:
        return
    cells, new = {table: [] for table in KEYS}, {table: [] for table in KEYS}

    def reweigh(table, group, joining, make):
        shares, each = _spread(group, len(joining))
        for row, weight in shares:
            key = [row[i] for i in KEYS[table]]
            cells[table] += [[key, 4, [row[4]], weight], [key, 6, [row[6]], percent(weight)]]
        new[table] += [make(group[0], weapon, weight) for weapon, weight in zip(joining, each)]

    def same_shape(row, weapon, weight):
        return [row[0], row[1], row[2], weapon, weight, row[5], percent(weight)]

    for rarity in POOL_RARITIES:
        joining = [w for w in weapons if rarity in tiers.get(w, ())]
        if joining:
            reweigh(POOL, pool[NORMAL_LOT, rarity], joining, same_shape)
    wishable = [w for w in weapons if FIVE_STAR in tiers.get(w, ())]
    if wishable:
        for lot, group in sorted(odds.items()):
            reweigh(WISH_ODDS, group, wishable, same_shape)
    paid = {row[0] for row in rows[PAID]}
    new[PAID] += [[weapon] for weapon in weapons if weapon not in paid]
    for weapon in wishable:                            # id: group, character, place; sort: a character's last
        mine = [row for row in choices if row[0] // 100 % 100 == character[weapon]]
        place = max((row[0] % 100 for row in mine), default=0) + 1
        sort = min((row[3] for row in mine), default=character[weapon] * 1000 + 1000) - 1
        row = [WISH_GROUP * 10000 + character[weapon] * 100 + place, WISH_GROUP, weapon, sort]
        choices.append(row)
        new[WISH_CHOICES].append(row)
    for table, columns in KEYS.items():
        if not (cells[table] or new[table]):
            continue
        spec = recipe['tables'].setdefault(table, {'key_columns': columns, 'cells': []})
        if spec['key_columns'] != columns:
            raise ValueError(f'Festival of Gratitude draw: incompatible key columns in {table}')
        spec['cells'] = spec['cells'] + cells[table]
        recipe.setdefault('added_rows', {}).setdefault(table, []).extend(new[table])
    print(f'Festival of Gratitude draw: {len(weapons)} optional weapon(s) join draw {GACHA}')
