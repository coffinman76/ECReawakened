"""Read a Never Crisis account.json (the other offline server's save) into this server's accounts.

Never Crisis keeps each table as {table number: {row key: row as hex protobuf}}. The rows are the game's own
messages, the same ones this server stores, so they are copied over as they are. Only the table names are missing:
Never Crisis numbers its tables, and TABLES below says which of ours each number is. The numbers were matched from
the rows' fields and ids. Tables left out are guild data (Never Crisis's guild, not this server's), crafts still in
progress (stored differently), a battle in progress, and a few of its own bookkeeping tables.

A few of its tables come from an older version of the game's messages, where one field further up did not exist yet,
so every field after it sits one number lower. FIELD_MOVES puts those back where this game reads them. Without it a
Battle Ranking row read its last point-boost time (about 1.7 trillion milliseconds) as its high score (#73), Max
Battle Damage read its play count as its last score time, and missions lost their special-mission flag.

Three ways in, all with the server stopped:
  new        a new account folder (the Never Crisis player id, or a fresh one if that id is already used)
  overwrite  replace an existing account's game data; the account keeps its folder, id, inbox and guild
  merge      add only the rows an existing account doesn't have yet (nothing it has is changed)
"""
import json, os, random, time

from engine import vault, wire as P
from engine.vault import State, ROW_CLASS, row_key

TABLES = {
    518439670: 'user_ability_enemy_list', 7927355: 'user_advertisement_list',
    253541454: 'user_advertising_setting_list', 185321110: 'user_another_battle_list',
    366015050: 'user_another_dungeon_entry_list', 451490019: 'user_another_dungeon_list', 84430053: 'user_award_list',
    5165607: 'user_big_item_list', 11493779: 'user_boss_challenge_list', 536518072: 'user_box_gacha_list',
    376761274: 'user_box_gacha_reward_limited_list', 177996011: 'user_character_costume_list',
    470504869: 'user_character_list', 374566514: 'user_character_story_episode_battle_list',
    70311223: 'user_character_story_episode_list', 349314943: 'user_chat_stamp_group_list',
    152341325: 'user_chocobo_event_farm_list', 243702816: 'user_chocobo_expedition_deck_list',
    497630121: 'user_chocobo_expedition_group_list', 199517602: 'user_chocobo_list', 162584964: 'user_craft_list',
    26335114: 'user_craft_option_item_list', 397640286: 'user_daily_quest_list',
    231374457: 'user_daily_quest_setting_list', 234757122: 'user_damage_challenge_battle_list',
    523291587: 'user_dungeon_drama_selection_list', 496869013: 'user_dungeon_entry_list',
    91401000: 'user_dungeon_treasure_group_list', 349693898: 'user_dungeon_treasure_list',
    210684459: 'user_dungeon_trigger_lock_list', 145638114: 'user_episode_battle_list',
    352926579: 'user_episode_entry_list', 453866343: 'user_episode_list', 211137411: 'user_event_base_list',
    64960203: 'user_event_crisis_battle_list', 231216872: 'user_event_crisis_battle_solo_battle_list',
    67246496: 'user_event_damage_ranking_battle_solo_battle_list', 144793023: 'user_event_idling_collect_list',
    175031597: 'user_event_memoria_list', 276224501: 'user_event_multi_battle_list',
    303529414: 'user_event_scenario_episode_list', 111504963: 'user_event_score_dungeon_entry_list',
    75634232: 'user_event_solo_battle_list', 435029244: 'user_gacha_stamp_sheet_cell_choice_group_list',
    131279630: 'user_gacha_stamp_sheet_group_list', 396476679: 'user_gacha_step_group_list',
    217974652: 'user_gacha_wish_choice_list', 482350451: 'user_growth_board_group_list',
    11475233: 'user_highwind_battle_list', 367244463: 'user_highwind_key_item_effect_group_list',
    142506250: 'user_highwind_key_item_list', 415716746: 'user_highwind_parts_list',
    182461828: 'user_home_background_list', 242346576: 'user_home_background_setting_list',
    221515292: 'user_honor_list', 331261873: 'user_item_list', 489119532: 'user_limited_release_list',
    519551592: 'user_login_bonus_list', 184655097: 'user_maintenance_extension_list',
    419459274: 'user_materia_collection_list', 19548514: 'user_materia_list', 32650813: 'user_materia_recipe_list',
    25430143: 'user_memoria_list', 276062282: 'user_mission_group_list', 388350056: 'user_mission_list',
    249555284: 'user_mission_set_list', 328225571: 'user_multi_area_battle_list', 60548446: 'user_party_armoury_list',
    312005933: 'user_party_list', 17062056: 'user_party_member_list', 422068443: 'user_play_record_list',
    327798233: 'user_profile_list', 153868888: 'user_season_pass_list', 348759352: 'user_setting_list',
    326902235: 'user_shop_item_lineup_list', 342637010: 'user_shop_item_list', 292821734: 'user_shop_list',
    415505131: 'user_skill_overaccel_list', 164726483: 'user_skill_special_list',
    382101703: 'user_solo_area_battle_list', 78010291: 'user_solo_area_group_category_list',
    262249677: 'user_solo_area_list', 259686066: 'user_status_list', 173482689: 'user_steam_achievement_list',
    78231314: 'user_story_drama_selection_list', 417328171: 'user_summon_list', 355855709: 'user_time_list',
    24354837: 'user_tower_list', 274829521: 'user_tutorial_step_list', 231622239: 'user_weapon_list',
    # Matched later from one player's own export of the same account: one row each, same fields and values.
    77702874: 'user_chocobo_farm_list', 111083208: 'user_highwind_list',
    260221554: 'user_chocobo_expedition_shorten_list', 267483008: 'user_first_meeting_list',
    483522082: 'user_another_dungeon_save_list',
}
# Never Crisis field number -> this game's, for the tables written with older messages (see the top of this file).
# Matched field by field against the same account exported from the game.
FIELD_MOVES = {
    'user_damage_challenge_battle_list': {4: 5, 5: 6},                 # last_update_score_datetime, total_entry_count
    'user_event_crisis_battle_list': {8: 9, 9: 10, 10: 11, 11: 12, 12: 13},   # current_cost_limit .. last boost time
    'user_mission_group_list': {11: 12},                               # is_received_special_mission
    'user_first_meeting_list': {2: 3, 3: 4},                           # count, last_reset_datetime
}
RED, BLUE = 1, 2        # stone ids: Red Crystals (paid), Blue Crystals (free)
# A Battle Ranking total above anything Square's game produced is not a real result (#73: an import showed 1.7 trillion).
# Square's own exports top out in the billions (8.56 billion is the highest seen across 93 accounts), and Max Battle
# Damage's 2147483647 is a real capped score in them, so it is kept.
POINT_CEILING = 10 ** 11


def _varint(data, at):
    value = shift = 0
    while True:
        byte = data[at]
        at += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < 0x80:
            return value, at


def _put_varint(value):
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        out.append(byte | (0x80 if value else 0))
        if not value:
            return bytes(out)


def _renumber(raw, moves):
    """The message with its top-level fields renumbered by moves ({old: new}); everything else byte for byte."""
    out, at = bytearray(), 0
    while at < len(raw):
        start = at
        key, at = _varint(raw, at)
        number, kind = key >> 3, key & 7
        if kind == 0:
            _, at = _varint(raw, at)
        elif kind == 1:
            at += 8
        elif kind == 2:
            size, at = _varint(raw, at)
            at += size
        elif kind == 5:
            at += 4
        else:
            raise ValueError('A Never Crisis row has a field type this importer does not know.')
        if at > len(raw):
            raise ValueError('A Never Crisis row is cut short.')
        if number in moves:
            body = raw[start:at][len(_put_varint(key)):]
            out += _put_varint(moves[number] << 3 | kind) + body
        else:
            out += raw[start:at]
    return bytes(out)


def _clean_scores(tables):
    """Leave out Battle Ranking rows past the ceiling, with that event's stage rows. Returns the number of rows left out."""
    events = {r.event_crisis_battle_id for r in tables.get('user_event_crisis_battle_list', {}).values()
              if max(r.total_point, r.max_high_score) > POINT_CEILING}
    n = 0
    for name, key in (('user_event_crisis_battle_list', lambda r: r.event_crisis_battle_id),
                      ('user_event_crisis_battle_solo_battle_list', lambda r: r.event_solo_battle_id // 1000),
                      ('user_event_damage_ranking_battle_solo_battle_list', lambda r: r.event_solo_battle_id // 1000)):
        rows = tables.get(name, {})
        for k in [k for k, r in rows.items() if key(r) in events]:
            del rows[k]
            n += 1
    return n


def read(raw):
    """Parse an account.json (bytes or str). Returns the rows by our table name, still with Never Crisis's player id."""
    try:
        d = json.loads(raw.decode("utf-8-sig") if isinstance(raw, bytes) else raw)
    except ValueError as e:
        raise ValueError(f"That file isn't JSON ({e}).")
    if not isinstance(d, dict) or not isinstance(d.get("tables"), dict) or "user_id" not in d:
        raise ValueError("That isn't a Never Crisis account.json (no tables or user_id in it).")
    uid = int(d["user_id"])
    tables, skipped = {}, 0
    for num, rows in d["tables"].items():
        name = TABLES.get(int(num)) if str(num).isdigit() else None
        if name is None:
            skipped += len(rows)
            continue
        out = tables.setdefault(name, {})
        moves = FIELD_MOVES.get(name)
        for h in rows.values():
            r = ROW_CLASS[name]()
            raw = bytes.fromhex(h)
            r.ParseFromString(_renumber(raw, moves) if moves else raw)
            out[row_key(name, r)] = r
    if not tables:
        raise ValueError("No game data found in that account.json.")
    skipped += _clean_scores(tables)
    stones = {int(k): int(v) for k, v in (d.get("stones") or {}).items() if str(k).isdigit()}
    prof = next(iter(tables.get("user_profile_list", {}).values()), None)
    return {"uid": uid, "name": prof.name if prof else "", "tables": tables, "stones": stones, "skipped": skipped}


def summary(nc):
    t = nc["tables"]
    count = lambda name: len(t.get(name, {}))
    return {"player_id": str(nc["uid"]), "name": nc["name"], "tables": len(t), "rows": sum(len(r) for r in t.values()),
            "skipped_rows": nc["skipped"], "weapons": count("user_weapon_list"), "materia": count("user_materia_list"),
            "characters": count("user_character_list"), "costumes": count("user_character_costume_list"),
            "items": count("user_item_list"), "chocobos": count("user_chocobo_list"),
            "blue": nc["stones"].get(BLUE, 0), "red": nc["stones"].get(RED, 0)}


def _rows_for(nc, uid):
    """Copies of the rows with Never Crisis's player id swapped for uid, keyed again afterwards."""
    old = nc["uid"]
    out = {}
    for name, rows in nc["tables"].items():
        cls = ROW_CLASS[name]
        mine = out[name] = {}
        for r in rows.values():
            c = cls()
            c.CopyFrom(r)
            if old != uid:
                vault.rewrite_ids(c, old, uid)
            mine[row_key(name, c)] = c
    return out


def _set_stones(st, stones):
    if st.other_info is None:
        st.other_info = P.Command_Entity_UserOtherInfo()
    for sid, n in stones.items():
        for s in st.other_info.user_stone_list:
            if s.stone_id == sid:
                s.count = n
                break
        else:
            s = st.other_info.user_stone_list.add()
            s.user_id, s.stone_id, s.count = st.user_id, sid, n


def _save(st):
    st._full = True
    st.save()
    if st._conn is not None:
        st._conn.close()
        st._conn = None


def _name(folder, name):
    p = os.path.join(folder, "info.json")
    meta = json.load(open(p)) if os.path.isfile(p) else {}
    if name:
        meta["name"] = name
    meta["sources"] = list(meta.get("sources") or []) + ["nevercrisis:account.json"]
    json.dump(meta, open(p, "w"), indent=1)


def _fill(folder, uid, nc):
    """A fresh account (the server's template) in folder, with every table Never Crisis has replaced by its rows."""
    vault.remove_play_state(folder)
    vault.create_account(folder, uid, "archived")
    st = State.load(folder)
    for name, rows in _rows_for(nc, int(uid)).items():
        st.tables[name].clear()
        st.tables[name].update(rows)
    _set_stones(st, nc["stones"])
    _save(st)
    _name(folder, nc["name"])


def import_new(saves, nc):
    uid = str(nc["uid"])
    while os.path.exists(os.path.join(saves, uid)):
        uid = str(random.randint(10 ** 17, 9 * 10 ** 17))
    folder = os.path.join(saves, uid)
    _fill(folder, uid, nc)
    return {"id": uid, "kept_id": uid == str(nc["uid"])}


def _guild_rows(folder):
    """This server's guild tables in an account: Never Crisis has none of its own to put in their place."""
    try:
        st = State.load(folder)
    except Exception:
        return {}
    rows = {n: dict(t) for n, t in st.tables.items() if "guild" in n and n not in TABLES.values() and t}
    if st._conn is not None:
        st._conn.close()
        st._conn = None
    return rows


def import_overwrite(saves, uid, nc):
    folder = os.path.join(saves, uid)
    keep = {n: open(os.path.join(folder, n), "rb").read() for n in ("info.json",) if os.path.isfile(os.path.join(folder, n))}
    guild = _guild_rows(folder)
    _fill(folder, uid, nc)
    if guild:
        st = State.load(folder)
        for name, rows in guild.items():
            st.tables[name].clear()
            st.tables[name].update(rows)
        _save(st)
    meta = json.loads(keep["info.json"]) if "info.json" in keep else {}
    meta.update(name=nc["name"] or meta.get("name", ""), last_seen=time.time())
    meta["sources"] = list(meta.get("sources") or []) + ["nevercrisis:account.json"]
    json.dump(meta, open(os.path.join(folder, "info.json"), "w"), indent=1)
    return {"id": uid}


def import_merge(saves, uid, nc):
    folder = os.path.join(saves, uid)
    st = State.load(folder)
    added = {}
    for name, rows in _rows_for(nc, st.user_id).items():
        have = st.tables[name]
        for k, r in rows.items():
            if k not in have:
                have[k] = r
                added[name] = added.get(name, 0) + 1
    _save(st)
    return {"id": uid, "added": sum(added.values()), "tables": len(added)}
