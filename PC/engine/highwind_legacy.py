"""Highwind Legacy's independent Global outfit and combat data."""

PACK_ID = 'cid-highwind-legacy'
TITLE = 'Highwind Legacy'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 100 * 1024 * 1024

COSTUME, BASE = 9099, 9001
PANEL_RENDER_ENVIRONMENT = 9004  # Dark Flyer
SHOP_ITEM, REWARD, REWARD_SET = 301001983, 1009099, 160301001983
TEXT = 102000000009099
REWARD_TEMPLATE = 1009002
CONSUMPTION = 200000210001
RARITY = 5

EARTH_PHYSICAL_SUR_ARCANUM = 26501
HIGHWINDS_LEAP = 909901
R_ABILITIES = (EARTH_PHYSICAL_SUR_ARCANUM, HIGHWINDS_LEAP, 20, 10)
SKILL = 1090991
ARCANUM_TEXT = 542000000026501
ONE_WINGED_ANGEL_ICON = 303
ELEMENTAL_CAP_TEXT = 545000064801201

ALL_ENEMIES, ALL_ALLIES = 2, 4
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, ATB_CHANGE = 1, 2, 3, 16
PHYSICAL, EARTH = 1, 5
SINGLE_TARGET_EARTH_DAMAGE_RECEIVED_UP = 37
ALL_TARGET_EARTH_DAMAGE_RECEIVED_UP = 38
EARTH_DAMAGE_UP = 33

# Grinding Gear's highest-overboost action and Ultra icon.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10903004.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/009/model/001.d': 'character/009/model/099.d',
    'character/009/pfb_ch009_001.a': 'character/009/pfb_ch009_099.a',
    'data/character/3d/009/dat_asset_character_009001.a': 'data/character/3d/009/dat_asset_character_009099.a',
    'data/costume/ui/dat_ui_asset_costume0009001.a': 'data/costume/ui/dat_ui_asset_costume0009099.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0009001.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0009099.a',
    'sprites/ability/img_thumb_ability_unique_10903001_ultra.a': f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    'data/ability/ui/dat_ui_asset_ab10903004.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}

# Beach Agent's initial-duration targets.
DURATION_DETAILS = (1, 2, 3, 4, 5, 6, 7, 8, 12, 14, 16, 18, 20, 22,
                    27, 29, 31, 33, 35, 37, 11, 13, 15, 17, 19, 21,
                    28, 30, 32, 34, 36, 38, 48, 49, 50)
ELEMENTAL_DAMAGE_UP_DETAILS = (27, 29, 31, 33, 35, 37)


def _earth_text_ids(skill, leap):
    defense = 545000000000000 + leap * 100 + 1
    return (540000000000000 + skill, 541000000000000 + skill,
            542000000000000 + leap, defense, defense + 1)


SKILL_TEXT, BATTLE_TEXT, LEAP_TEXT, DEFENSE_TEXT, DURATION_TEXT = _earth_text_ids(SKILL, HIGHWINDS_LEAP)


def _ability_rows():
    return earth_ability_rows(COSTUME, SKILL, HIGHWINDS_LEAP)


def earth_ability_rows(costume, skill, leap):
    """Both Cid suits use the same effects, with separate skill and passive IDs."""
    skill_text, battle_text, leap_text, defense_text, duration_text = _earth_text_ids(skill, leap)
    damage, single_received, all_received, earth_up, atb = (skill * 10 + i for i in range(1, 6))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE),
        (single_received, ALL_ENEMIES, STATUS_CONDITION),
        (all_received, ALL_ENEMIES, STATUS_CONDITION),
        (earth_up, ALL_ALLIES, BUFF_DEBUFF),
        (atb, ALL_ALLIES, ATB_CHANGE),
    )
    arcanum = EARTH_PHYSICAL_SUR_ARCANUM
    # Register the exact Ceremonial Sword (Z) rows even when rebalancing is off.
    arcanum_groups = [[arcanum, 0, 2, EARTH, 265011, 0], [arcanum, 1, 22, 0, 265012, 0]]
    arcanum_levels = [
        [effect, level, 0, potency, 0, 1, text, 1, 0, 0, 0]
        for effect, text, values in (
            (265011, 545000026502101, (40, 70, 100)),
            (265012, 545000026401201, (100, 150, 250)),
        )
        for level, potency in enumerate(values, 1)
    ]
    rows = {
        'm_skill_character_costume': [[costume, skill, 0]],
        'm_skill_active': [[skill, skill, skill, 4, 2]],
        'm_skill_base': [[skill, PHYSICAL, EARTH, 1000, skill, skill_text, 0, 0, battle_text, False]],
        'm_skill_base_level': [[skill, 1, skill]],
        'm_skill_effect_group': [[skill, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL, EARTH, 0, 1, 15000, 15000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [single_received, SINGLE_TARGET_EARTH_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [all_received, ALL_TARGET_EARTH_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_buff_debuff': [[earth_up, EARTH_DAMAGE_UP, 2, 3, 60, 60, 20, 20, False]],
        'm_skill_atb_change_effect': [[atb, 1, 1]],
        'm_skill_passive': [[arcanum, arcanum, 115, 4, ARCANUM_TEXT], [leap, leap, ONE_WINGED_ANGEL_ICON, 4, leap_text]],
        'm_skill_passive_level': [[arcanum, 1, 1], [arcanum, 2, 10], [arcanum, 3, 20],
                                  [leap, 1, 1], [leap, 2, 10]],
        'm_skill_passive_effect_group': arcanum_groups,
        'm_skill_passive_effect_level': arcanum_levels,
    }

    # Cosmic Protection defense, Beach Agent duration, and the damage-up cap
    # portion of Brisingamen's Elemental Mastery.
    leap_groups = (
        (1, (4, 5), 0, (100, 200), defense_text),
        (16, DURATION_DETAILS, 0, (150, 300), duration_text),
        (25, ELEMENTAL_DAMAGE_UP_DETAILS, 1, (0, 0), ELEMENTAL_CAP_TEXT),
    )
    sequence = 0
    for kind, details, tiers, values, text in leap_groups:
        for detail in details:
            effect = leap * 100 + sequence + 1
            rows['m_skill_passive_effect_group'].append([leap, sequence, kind, detail, effect, 0])
            for level, potency in enumerate(values, 1):
                rows['m_skill_passive_effect_level'].append(
                    [effect, level, tiers, potency, 0, 1, text, 0, 0, 0, 0])
            sequence += 1
            text = 0
    return rows


def _ability_texts():
    return earth_ability_texts(SKILL, HIGHWINDS_LEAP, "Ultra Dragoon's Pride", "Highwind's Leap")


def earth_ability_texts(skill, leap, name, passive_name):
    skill_text, battle_text, leap_text, defense_text, duration_text = _earth_text_ids(skill, leap)
    return {
        'm_skill_base': {skill_text: name, battle_text: name},
        'm_skill_passive': {
            ARCANUM_TEXT: 'Earth/Physical Sur Arcanum (All Allies)',
            leap_text: passive_name,
        },
        'm_skill_passive_effect_level': {
            defense_text: 'Phys. & Mag. Defense +{1}%',
            duration_text: 'Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%',
        },
    }

