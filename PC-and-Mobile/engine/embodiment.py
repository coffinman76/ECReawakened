"""Reviewed Embodiment of Darkness definitions; remote packs supply assets only."""
PACK_ID = 'embodiment-of-darkness'
TITLE = 'Embodiment of Darkness'
FOLDER = 'optional-embodiment-of-darkness'
BACKUP = '.optional-embodiment-of-darkness-backup'
STAGE_PREFIX = '.optional-embodiment-of-darkness-import-'
KNOWN = 'optional-content-known-embodiment-of-darkness.json'
HEALTH = 'optional-content-health-embodiment-of-darkness.json'
REVISIONS = 'optional-content-revisions-embodiment-of-darkness.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024
COSTUME, BASE = 60099, 60001
SHOP_ITEM, REWARD, REWARD_SET = 301001993, 1060099, 160301001993
TEXT = 102000000060099
REWARD_TEMPLATE = 1060002
CONSUMPTION = 200000210001
RARITY = 5
DARK_RESOLVE = 6009901
R_ABILITIES = (66201, DARK_RESOLVE, 10, 10)
SKILL = 1600991
ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1600041.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1600991.a'
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_unique_1600041.a': 'sprites/ability/img_thumb_ability_unique_1600991.a',
    'data/ability/ui/dat_ui_asset_ab01600041.a': 'data/ability/ui/dat_ui_asset_ab01600991.a',
}
_PLAN = {
    'character/060/model/001.d': 'character/060/model/099.d',
    'character/060/pfb_ch060_001.a': 'character/060/pfb_ch060_099.a',
    'data/character/3d/060/dat_asset_character_060001.a': 'data/character/3d/060/dat_asset_character_060099.a',
    'data/costume/ui/dat_ui_asset_costume0060001.a': 'data/costume/ui/dat_ui_asset_costume0060099.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0060001.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0060099.a',
}
_PLAN.update(ICON_PLAN)
SKILL_TEXT, BATTLE_TEXT = 540000001600991, 541000001600991
RESOLVE_TEXT = 542000006009901
ATTACK_RESIST_TEXT, DEFENSE_RESIST_TEXT, ELEMENT_TEXT = (54500600990101 + i for i in range(3))


def _ability_rows():
    damage, torpor, gauge = (SKILL * 10 + i for i in (1, 2, 3))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 2, 1, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, e, 0] for i, e in enumerate((damage, torpor, gauge))],
        'm_skill_effect': [[e, target, kind, e, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for e, target, kind in ((damage, 2, 1), (torpor, 2, 2), (gauge, 4, 26))],
        'm_skill_damage_effect': [[damage, 2, 1, 0, 1, 20000, 20000, 0, 0, False]],
        # Exact native Torpor 10302512: 8 seconds, no extension, +50% damage received.
        'm_skill_status_condition_effect': [[torpor, 43, 8, 8, 0, 0, False, 500]],
        # Native 10701012/14902113: Limit Gauge (1), percentage recovery (2), 100%.
        'm_skill_special_gauge_change_effect': [[gauge, 1, 2, 1000, 0]],
        # Match One-Winged Angel's unique-passive icon/category; keep our own group.
        'm_skill_passive': [[DARK_RESOLVE, DARK_RESOLVE, 303, 4, RESOLVE_TEXT]],
        'm_skill_passive_level': [[DARK_RESOLVE, 1, 1], [DARK_RESOLVE, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Resolute Blade: kind 18, PATK/MATK Down 5/7. Battle Cry: PDEF/MDEF Down 6/8.
    # All four are self-only fixed resistances, 100% at BOTH thresholds.
    effects = [(18, detail, 1000, 1000, ATTACK_RESIST_TEXT if detail == 5 else
                DEFENSE_RESIST_TEXT if detail == 6 else 0, True) for detail in (5, 7, 6, 8)]
    effects += [(2, element, 70, 150, ELEMENT_TEXT if element == 2 else 0, False)
                for element in range(2, 8)]
    for seq, (kind, detail, low, high, text, fixed) in enumerate(effects):
        effect = DARK_RESOLVE * 10 + seq + 1
        rows['m_skill_passive_effect_group'].append([DARK_RESOLVE, seq, kind, detail, effect, 0])
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, value if fixed else 0, 0 if fixed else value, 0, 1, text, 0, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Lingering Darkness', BATTLE_TEXT: 'Lingering Darkness'},
        'm_skill_passive': {RESOLVE_TEXT: 'Dark Resolve'},
        'm_skill_passive_effect_level': {
            ATTACK_RESIST_TEXT: 'Phys. & Mag. Attack Down Resist. +{0}%',
            DEFENSE_RESIST_TEXT: 'Phys. & Mag. Defense Down Resist. +{0}%',
            ELEMENT_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Ability Dmg. +{1}%',
        },
    }
