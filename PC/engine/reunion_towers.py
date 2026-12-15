"""ECR's Reunion towers (engine/data/reunion-towers.json): more floors on the stock towers and two new towers.

Recreates the towers of the Reunion private server (bestiary, battle effects and waves read from Dennis's screenshots
and recordings, 2026-11-27): Midgar Falls B101-B150, the six Colosseum towers B51-B60, and two new towers, Temple of
the Ancients (tower 102, 30 floors, in Midgar Falls' group and art) and Rancorous Assault II (tower 350, 100 floors,
beside Rancorous Assault in the Battle Tower: Singularity group and art; 350 keeps clear of the event towers' ids,
which count up from 301). Each floor is cleared once; the client opens a floor when the one before it is cleared
(user_tower_list.clear_floor_seq), so B51 opens after B50.

A floor of the data file names a stock fight with the same enemies in the same waves ("battle"), the level of each
enemy ("levels", by enemy id), the floor's battle effects as the floor panel lists them ("effects": [kind, target,
value] or [kind, target, value, {"duration", "param"}], client BattleFieldEffectType / BattleFieldEffectTargetType),
the recommended strength ("rcmd", 0 shows "?") and the first-clear rewards ("rewards": [m_reward id, count]).

What a floor adds, in the served MasterData (ids from the floor id, tower * 1000 + floor):
- m_tower_floor (0 id, 1 tower, 2 floor, 3 floor group, 4 kind: 3 every 10th and the last, 2 every 5th, 1 others,
  5 battle, 6 first-clear reward set, 9 name, 10 as the tower's last floor, or a new tower's as Midgar Falls' floor);
- m_battle 30000000 + floor id: a copy of the named fight with the floor's recommended strength (12; 11 hides it,
  showing "?", when it is 0), battle effects (21), and the tower's own continue rules, character EXP (13), user-rank
  EXP (14) and hidden levels (22) from the tower's last stock floor. A dungeon's fight names no battlefield (15 is 0:
  the dungeon gives it), and a tower floor without one never finishes loading (environment_0000), so such a floor
  gets that stock floor's battlefield and score settings (18, 19) too, and its music (20) when the fight names none;
  its waves (battle * 10 + n) and enemies at the floor's levels. An enemy stat group without that level gets one,
  scaled from its nearest level by the enemy's own group (as stock grows a level);
- m_battle_field_effect group = battle id, effects battle * 100 + n;
- m_reward_set 44 * 10^9 + floor id * 10 + 1 and its rewards.
A new tower is a copy of its "like" tower (art, model) with its own name and one floor group.
"""
import json
from pathlib import Path

NAME = 'reunion-towers.json'
TABLES = ('m_tower', 'm_tower_floor', 'm_tower_floor_group', 'm_battle', 'm_battle_wave', 'm_battle_enemy',
          'm_battle_field_effect', 'm_battle_field_effect_group', 'm_battle_field_effect_group_rel', 'm_reward_set',
          'm_reward_set_reward_rel', 'm_reward', 'm_enemy_level_parameter_base', 'm_enemy_level_constant')
GIL = 20000001
TOWER_COLUMNS = (3, 4, 5, 6, 13, 14, 22)   # continue rules, recommended sets, character and user-rank EXP, hidden levels
FIELD_COLUMNS = (15, 18, 19)               # battlefield (EnvironmentResource), battle score settings
STATS = range(2, 8)
MODEL_FLOORS = 101                          # a new tower's floors look like Midgar Falls' (col 10), as the event towers                         # m_enemy_level_parameter_base: HP, LB HP, PATK, MATK, PDEF, MDEF


def _file(root):
    data = Path(root) / 'engine/data'
    if (data / 'masterdata-patches.json').is_file():
        return data / NAME
    return Path(__file__).parent / 'data' / NAME


def load(root):
    path = _file(root)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('towers'), list):
        raise ValueError('Unsupported Reunion towers file')
    return data


def apply_recipe(root, recipe):
    data = load(root)
    if not data:
        return
    recipe['reunion_towers'] = data['towers']
    for table in TABLES:
        recipe['tables'].setdefault(table, {'key_columns': [0], 'cells': []})


def build(b):
    from engine.cards import conflict, incomplete, text_id, EFFECT_COUNTS
    towers_spec = b.recipe.get('reunion_towers')
    if not towers_spec:
        return
    b.need('the Reunion towers', *TABLES)
    towers, battles, rewards = b.ids('m_tower'), b.ids('m_battle'), b.ids('m_reward')
    enemies = {row[0]: row for row in b.source('m_enemy')}
    floors_of = {}
    for floor in b.tables['m_tower_floor']:
        floors_of.setdefault(floor[1], []).append(floor)
    waves_of, members_of = {}, {}
    for wave in b.tables['m_battle_wave']:
        waves_of.setdefault(wave[0], []).append(wave)
    for member in b.tables['m_battle_enemy']:
        members_of.setdefault(member[0], []).append(member)
    levels = {(row[0], row[1]): row for row in b.tables['m_enemy_level_parameter_base']}
    by_group = {}
    for group, level in levels:
        by_group.setdefault(group, []).append(level)
    moves = {}
    for row in b.tables['m_enemy_level_constant']:
        moves.setdefault(row[0], []).append(row[1])
    taken = {table: set(b.ids(table)) for table in ('m_tower_floor', 'm_battle', 'm_reward_set',
                                                    'm_battle_field_effect_group', 'm_battle_wave')}

    def stats_at(enemy, group, level):
        if (group, level) in levels:
            return
        if not by_group.get(group):
            raise incomplete(f'enemy stat group {group} is missing')
        near = min(by_group[group], key=lambda lv: (abs(lv - level), -lv))
        row = list(levels[(group, near)])
        own = enemies[enemy][15]
        if own != group and (own, level) in levels and (own, near) in levels:
            for column in STATS:
                if levels[(own, near)][column]:
                    row[column] = round(row[column] * levels[(own, level)][column] / levels[(own, near)][column])
        row[1] = level
        b.tables['m_enemy_level_parameter_base'].append(row)
        levels[(group, level)] = row
        by_group[group].append(level)

    for spec in towers_spec:
        tid = spec['tower']
        if spec.get('like'):
            if tid in towers:
                raise conflict(f'tower {tid} already exists')
            if spec['like'] not in towers:
                raise incomplete(f'tower {spec["like"]} is missing')
            tower = list(towers[spec['like']])
            tower[0], tower[1], tower[2] = tid, spec['group'], text_id('tower', tid)
            tower[6] = len(spec['floors'])
            b.tables['m_tower'].append(tower)
            towers[tid] = tower
            b.name('m_tower', 'tower', tid, spec['name'])
            b.tables['m_tower_floor_group'].append([tid * 100 + 1, tid, 0, 0])
            model_floors = sorted(floors_of.get(MODEL_FLOORS, ()), key=lambda f: f[2])
            group = tid * 100 + 1
            last = 0
        else:
            if tid not in towers:
                raise incomplete(f'tower {tid} is missing')
            model_floors = sorted(floors_of.get(tid, ()), key=lambda f: f[2])
            group, last = model_floors[-1][3], model_floors[-1][2]
            towers[tid][6] = max(towers[tid][6], max(f['floor'] for f in spec['floors']))
        if not model_floors:
            raise incomplete(f'tower {spec.get("like", tid)} has no floors')
        like_floors = sorted(floors_of.get(spec.get('like', tid), ()), key=lambda f: f[2])
        reference = battles[like_floors[-1][5]]
        count = max(f['floor'] for f in spec['floors'])
        for f in spec['floors']:
            seq = f['floor']
            if seq != last + 1:
                raise ValueError(f'Reunion tower {tid}: floor {seq} does not follow floor {last}')
            last = seq
            fid, bid = tid * 1000 + seq, 30000000 + tid * 1000 + seq
            reward_set = 44 * 10 ** 9 + fid * 10 + 1
            for table, key in (('m_tower_floor', fid), ('m_battle', bid), ('m_reward_set', reward_set),
                               ('m_battle_field_effect_group', bid)):
                if key in taken[table]:
                    raise conflict(f'{table} {key} already exists')
            if f['battle'] not in battles:
                raise incomplete(f'battle {f["battle"]} is missing')
            # the floor
            model = model_floors[min(seq, len(model_floors)) - 1] if spec.get('like') else model_floors[-1]
            floor = list(model)
            kind = 3 if seq % 10 == 0 or seq == count else 2 if seq % 5 == 0 else 1
            floor[0:10] = [fid, tid, seq, group, kind, bid, reward_set, 0, 0, text_id('floor', fid)]
            b.tables['m_tower_floor'].append(floor)
            b.name('m_tower_floor', 'floor', fid, f'B{seq}')
            # the fight
            like = battles[f['battle']]
            battle = list(like)
            battle[0] = battle[1] = battle[2] = bid
            for column in TOWER_COLUMNS:
                battle[column] = reference[column]
            if not like[15]:
                if not reference[15]:
                    raise incomplete(f'tower {spec.get("like", tid)} has no battlefield')
                for column in FIELD_COLUMNS:
                    battle[column] = reference[column]
                battle[20] = battle[20] or reference[20]
            battle[11], battle[12], battle[21] = f['rcmd'] == 0, f['rcmd'], 0   # 11 IsHideRecommendedCombatPower
            waves = sorted(waves_of.get(like[2], ()), key=lambda w: w[1])
            if not waves:
                raise incomplete(f'battle {f["battle"]} has no waves')
            wanted = {int(enemy): level for enemy, level in f['levels'].items()}
            found = set()
            for n, wave in enumerate(waves, 1):
                wave = list(wave)
                old, wave[0], wave[2] = wave[2], bid, bid * 10 + n
                b.tables['m_battle_wave'].append(wave)
                for member in members_of.get(old, ()):
                    member = list(member)
                    enemy = member[2]
                    if enemy not in wanted:
                        raise ValueError(f'Reunion tower floor {fid}: battle {f["battle"]} has enemy {enemy}')
                    found.add(enemy)
                    level = wanted[enemy]
                    group_id = member[9] or enemies[enemy][15]
                    stats_at(enemy, group_id, level)
                    if not any(lv <= level for lv in moves.get(enemies[enemy][16], ())):
                        raise incomplete(f'enemy {enemy} has no moves at level {level}')
                    member[0], member[3] = bid * 10 + n, level
                    b.tables['m_battle_enemy'].append(member)
            if found != set(wanted):
                raise ValueError(f'Reunion tower floor {fid}: battle {f["battle"]} lacks {sorted(set(wanted) - found)}')
            if f['effects']:
                b.tables['m_battle_field_effect_group'].append([bid])
                for k, (kind_, target, value, *extra) in enumerate(f['effects'], 1):
                    extra = extra[0] if extra else {}
                    permil = not any(kind_ in r for r in EFFECT_COUNTS)
                    b.tables['m_battle_field_effect'].append([bid * 100 + k, kind_, target, permil, value,
                                                              extra.get('duration', 0), False, extra.get('param', 0), 0])
                    b.tables['m_battle_field_effect_group_rel'].append([bid, bid * 100 + k, k])
                battle[21] = bid
            b.tables['m_battle'].append(battle)
            # the first-clear rewards
            if any(type(number) is not int or number <= 0 for _, number in f['rewards']):
                raise ValueError(f'Reunion tower floor {fid}: a reward count is not a positive whole number')
            missing = sorted(reward for reward, _ in f['rewards'] if reward not in rewards)
            if missing:
                raise incomplete(f'reward {missing} is missing')
            b.tables['m_reward_set'].append([reward_set, 1, 0, 0, 0])
            for k, (reward, number) in enumerate(f['rewards'], 1):
                b.tables['m_reward_set_reward_rel'].append([reward_set * 100 + k, reward_set, reward,
                                                            99 if reward == GIL else k, number, 0, reward != GIL])
