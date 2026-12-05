"""Reviewed Wall Market Matriarch definitions; remote catalogs supply assets only."""
PACK_ID = 'wall-market-matriarch'
TITLE = 'Wall Market Matriarch'
FOLDER = 'optional-wall-market-matriarch'
BACKUP = '.optional-wall-market-matriarch-backup'
STAGE_PREFIX = '.optional-wall-market-matriarch-import-'
KNOWN = 'optional-content-known-wall-market-matriarch.json'
HEALTH = 'optional-content-health-wall-market-matriarch.json'
REVISIONS = 'optional-content-revisions-wall-market-matriarch.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024
COSTUME, BASE = 52099, 52001
PANEL_RENDER_ENVIRONMENT = 52004  # Entrapment Gown's menu pose; keep Matriarch's model/action.
SHOP_ITEM, REWARD, REWARD_SET = 301001996, 1052099, 160301001996
TEXT = 102000000052099
REWARD_TEMPLATE = 1052002
CONSUMPTION = 200000210001  # One standard 5-star Gear Voucher (item 21).
RARITY = 5
PROPRIETY = 5209901
R_ABILITIES = (62201, PROPRIETY, 15, 10)
SKILL = 1520991
# Holiday Coat's native Lucia action and artwork, in an independent namespace.
ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1520061.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1520991.a'
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_unique_1520061.a': 'sprites/ability/img_thumb_ability_unique_1520991.a',
    'data/ability/ui/dat_ui_asset_ab01520061.a': 'data/ability/ui/dat_ui_asset_ab01520991.a',
}
_PLAN = {
    'character/052/model/001.d': 'character/052/model/099.d',
    'character/052/pfb_ch052_001.a': 'character/052/pfb_ch052_099.a',
    'data/character/3d/052/dat_asset_character_052001.a': 'data/character/3d/052/dat_asset_character_052099.a',
    'data/costume/ui/dat_ui_asset_costume0052001.a': 'data/costume/ui/dat_ui_asset_costume0052099.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0052001.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0052099.a',
}
_PLAN.update(ICON_PLAN)
SKILL_TEXT, BATTLE_TEXT = 540000001520991, 541000001520991
PROPRIETY_TEXT = 542000005209901
ATB_TEXT, ATTACK_TEXT, DURATION_TEXT, DEFENSE_TEXT = (545000520990101 + i for i in range(4))
# Beach Agent 51903: the native Stats/Pot./Res. duration and extension targets.
DURATION_TYPES = (*range(1, 9), *range(11, 23), *range(27, 39), 48, 49, 50)


def _ability_rows():
    damage, buffs, debuffs, weakness, enfeeble = (SKILL * 10 + i for i in range(1, 6))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 1, 1, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, e, 0] for i, e in enumerate((damage, buffs, debuffs, weakness, enfeeble))],
        'm_skill_effect': [[e, target, kind, e, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for e, target, kind in ((damage, 2, 1), (buffs, 4, 31), (debuffs, 2, 31),
                                                   (weakness, 4, 5), (enfeeble, 2, 2))],
        'm_skill_damage_effect': [[damage, 1, 1, 0, 1, 20000, 20000, 0, 0, False]],
        # Native enhance shape: Buff/Debuff, +1 tier, cap Extra High (4), +10s.
        # There is one native enhancement-duration field, not a second timer.
        'm_skill_buff_debuff_enhance': [[buffs, 1, 1, 4, 10], [debuffs, 2, 1, 4, 10]],
        'm_skill_status_change_effect': [[weakness, 11, 60, 60, 60, 60, 400, 0]],
        # Debility (16) is the native Enfeeble condition. Resists still apply.
        'm_skill_status_condition_effect': [[enfeeble, 16, 30, 30, 10, 10, False, 0]],
        'm_skill_passive': [[PROPRIETY, PROPRIETY, 303, 4, PROPRIETY_TEXT]],
        'm_skill_passive_level': [[PROPRIETY, 1, 1], [PROPRIETY, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    groups = rows['m_skill_passive_effect_group']
    levels = rows['m_skill_passive_effect_level']
    def add(kind, detail, effect):
        groups.append([PROPRIETY, len(groups), kind, detail, effect, 0])
    def level(effect, low, high, text, party=0, trigger=0, fixed=False):
        for index, value in ((1, low), (2, high)):
            levels.append([effect, index, value if fixed else 0, 0 if fixed else value,
                           trigger, 1, text, party, 0, 0, 0])
    atb, patk, matk, duration, silent_duration, pdef, mdef = (PROPRIETY * 10 + i for i in range(1, 8))
    # Guardian Corps Uniform (Aerith) 594012: ATB change (21), battle start (7), party.
    add(21, 0, atb);level(atb, 1000, 2000, ATB_TEXT, party=1, trigger=7, fixed=True)
    # Omega Style 645011/2: unconditional PATK/MATK, party flag 1.
    add(1, 2, patk);level(patk, 50, 100, ATTACK_TEXT, party=1)
    add(1, 3, matk);level(matk, 50, 100, 0, party=1)
    # The two shared level records and full target set mirror Beach Agent.
    for kind in (16, 17):
        for detail in DURATION_TYPES:
            add(kind, detail, duration if (kind, detail) == (16, 1) else silent_duration)
    level(duration, 300, 600, DURATION_TEXT);level(silent_duration, 300, 600, 0)
    # Entrapment Gown 534013/4: unconditional self PDEF/MDEF.
    add(1, 4, pdef);level(pdef, 100, 200, DEFENSE_TEXT)
    add(1, 5, mdef);level(mdef, 100, 200, 0)
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Velvet Execution', BATTLE_TEXT: 'Ultra Velvet Execution'},
        'm_skill_passive': {PROPRIETY_TEXT: 'Parlor Propriety'},
        'm_skill_passive_effect_level': {
            ATB_TEXT: "All Allies' ATB +{0} when battle begins",
            ATTACK_TEXT: "All allies' Phys. & Mag. Attack +{1}%",
            DURATION_TEXT: 'Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%\nBuff/Debuff (Stats/Pot./Res.) Effect Duration Extension +{1}%',
            DEFENSE_TEXT: 'Phys. & Mag. Defense +{1}%',
        },
    }
