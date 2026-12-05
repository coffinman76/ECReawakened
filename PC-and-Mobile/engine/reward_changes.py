"""ECR's own login bonus and daily/weekly mission rewards (engine/data/reward-changes.json), and its own game
settings in the config row (engine/data/config-changes.json).

The 7-day login bonus 2002 and the daily/weekly missions point at reward sets in the game data. Each row of the data
file edits one row of m_reward_set_reward_rel when the served MasterData is built: column 2 (the reward, an m_reward
id) and column 4 (the count), each checked against the stock value it replaces. A reward set shared with other
missions, login bonuses or shop items changes for all of them, deliberately. The Global and Japan editions use the
same rows. Saves are not touched: only rewards granted after the change are new.

config-changes.json edits columns of the single m_config row the same way, each checked against its stock value. Its
column names are the client's own (the field order of its MasterConfig): 31 ChocoboExpeditionShortenCountMax, the
Chocoboosters a player can use in a day (99), which the client counts against the day's uses the server keeps.
"""
import json
from pathlib import Path

NAME = 'reward-changes.json'
CONFIG_NAME = 'config-changes.json'
TABLE = 'm_reward_set_reward_rel'
CONFIG = 'm_config'
CONFIG_ROW = 1             # m_config holds one row, id 1
REWARD, COUNT = 2, 4


def _int(value):
    return type(value) is int and value > 0


def _file(root, name=NAME):
    # Beside the recipe engine/masterdata_patches.py uses: the install's engine/data when it has one (the Android
    # app unpacks it into its data folder), else beside this module. An install whose recipe has no reward changes
    # file next to it (a test fixture) changes no rewards.
    data = Path(root) / 'engine/data'
    if (data / 'masterdata-patches.json').is_file():
        return data / name
    return Path(__file__).parent / 'data' / name


def cells(root):
    """The recipe cells for the data file: [[rel id], column, [stock value], new value]."""
    path = _file(root)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('rows'), list):
        raise ValueError('Unsupported reward changes file')
    out, seen = [], set()
    for row in data['rows']:
        if (not isinstance(row, dict) or not _int(row.get('rel')) or row['rel'] in seen
                or not isinstance(row.get('was'), list) or not isinstance(row.get('now'), list)
                or len(row['was']) != 2 or len(row['now']) != 2 or not all(map(_int, row['was'] + row['now']))):
            raise ValueError(f'Invalid reward change: {row!r}')
        seen.add(row['rel'])
        # Both columns, changed or not: an unchanged one (was == now) still refuses a row whose stock value differs,
        # so another data version can't keep the stock item with the new amount (or the reverse).
        for column, was, now in zip((REWARD, COUNT), row['was'], row['now']):
            out.append([[row['rel']], column, [was], now])
    return out


def config_cells(root):
    """The recipe cells for config-changes.json: [[1], column, [stock value], new value]."""
    path = _file(root, CONFIG_NAME)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('rows'), list):
        raise ValueError('Unsupported config changes file')
    out, seen = [], set()
    for row in data['rows']:
        if (not isinstance(row, dict) or type(row.get('column')) is not int or not 0 < row['column'] < 1000
                or row['column'] in seen or not _int(row.get('was')) or not _int(row.get('now'))):
            raise ValueError(f'Invalid config change: {row!r}')
        seen.add(row['column'])
        out.append([[CONFIG_ROW], row['column'], [row['was']], row['now']])
    return out


def _add(recipe, table, mine, what):
    if not mine:
        return
    spec = recipe['tables'].setdefault(table, {'key_columns': [0], 'cells': []})
    if spec['key_columns'] != [0]:
        raise ValueError(f'Unexpected key columns for {table}')
    taken = {(tuple(cell[0]), cell[1]) for cell in spec['cells']}
    clash = [cell for cell in mine if (tuple(cell[0]), cell[1]) in taken]
    if clash:
        raise ValueError(f'{what} edit cells the recipe already edits: {clash}')
    spec['cells'] = spec['cells'] + mine


def apply_recipe(root, recipe):
    mine = cells(root)
    _add(recipe, TABLE, mine, 'Reward changes')
    if mine:
        recipe['_reward_changes'] = sorted({cell[3] for cell in mine if cell[1] == REWARD})
    _add(recipe, CONFIG, config_cells(root), 'Config changes')


def check(recipe, rewards):
    """Every reward the changes point at is in m_reward (rewards() gives its rows), or a claim would pay nothing."""
    wanted = recipe.get('_reward_changes') or ()
    if not wanted:
        return
    known = {row[0] for row in rewards()}
    missing = [reward for reward in wanted if reward not in known]
    if missing:
        raise ValueError(f'Reward changes name rewards the game data does not have: {missing}')
