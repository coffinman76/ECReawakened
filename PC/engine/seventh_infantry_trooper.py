"""Seventh Infantry Trooper's independent Global outfit and combat data."""

PACK_ID = 'tifa-seventh-infantry-trooper'
TITLE = 'Seventh Infantry Trooper'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 3095, 3019
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001981, 1003095, 160301001981
TEXT = 102000000003095
REWARD_TEMPLATE = 1003019
CONSUMPTION = 200000210001
RARITY = 5

BOOST_ELEM_POT_ARCANUM_ALL_ALLIES, ARMORED_AGILITY = 60801, 309501
R_ABILITIES = (BOOST_ELEM_POT_ARCANUM_ALL_ALLIES, ARMORED_AGILITY, 45, 10)
SKILL = 1030951
SKILL_TEXT, BATTLE_TEXT = 540000001030951, 541000001030951
AGILITY_TEXT = 542000000309501
STANCE_TEXT, ELEMENTAL_TEXT, HP_TEXT = 545000030950101, 545000030950102, 545000030950103

MAGICAL, NON_ELEMENTAL = 2, 1
ALL_ENEMIES, ALL_ALLIES = 2, 4
DAMAGE, BUFF_DEBUFF = 1, 3
WIND_DAMAGE_UP, WATER_DAMAGE_UP, LIGHTNING_DAMAGE_UP = 37, 35, 31
MID, HIGH = 2, 3

# Powersoul's Savage Blast++ action and Ultra icon.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10301504.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/003/model/019.d': 'character/003/model/095.d',
    'character/003/pfb_ch003_019.a': 'character/003/pfb_ch003_095.a',
    'data/character/3d/003/dat_asset_character_003019.a': 'data/character/3d/003/dat_asset_character_003095.a',
    'data/costume/3d/dat_asset_costume_panel_render_environment_0003019.a':
        'data/costume/3d/dat_asset_costume_panel_render_environment_0003095.a',
    'data/costume/ui/dat_ui_asset_costume0003019.a': 'data/costume/ui/dat_ui_asset_costume0003095.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0003019.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0003095.a',
    'sprites/ability/img_thumb_ability_unique_10301501_ultra.a': f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    'data/ability/ui/dat_ui_asset_ab10301504.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, wind, water, lightning = (SKILL * 10 + i for i in range(1, 5))
    buffs = ((wind, WIND_DAMAGE_UP), (water, WATER_DAMAGE_UP), (lightning, LIGHTNING_DAMAGE_UP))
    effects = [(damage, ALL_ENEMIES, DAMAGE)] + [(effect, ALL_ALLIES, BUFF_DEBUFF) for effect, _ in buffs]
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 3]],
        'm_skill_base': [[SKILL, MAGICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, NON_ELEMENTAL, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_buff_debuff': [[effect, element, MID, HIGH, 30, 30, 10, 10, False] for effect, element in buffs],
        'm_skill_passive': [[ARMORED_AGILITY, ARMORED_AGILITY, 303, 4, AGILITY_TEXT]],
        'm_skill_passive_level': [[ARMORED_AGILITY, 1, 1], [ARMORED_AGILITY, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Savior's Creed's attack-stance pair and Maiden's Grace's wearer-only elements.
    # HP follows Exotic Grace's 7% and 15% tiers.
    groups = (
        (22, (0,), 100, 200, 6, 2, STANCE_TEXT),
        (23, (0,), 100, 200, 6, 2, 0),
        (2, range(2, 8), 150, 300, 0, 1, ELEMENTAL_TEXT),
        (1, (1,), 70, 150, 0, 1, HP_TEXT),
    )
    index = 0
    for kind, details, low, high, trigger, filter_group, text in groups:
        for detail in details:
            effect = ARMORED_AGILITY * 100 + index + 1
            rows['m_skill_passive_effect_group'].append([ARMORED_AGILITY, index, kind, detail, effect, 0])
            for level, value in ((1, low), (2, high)):
                rows['m_skill_passive_effect_level'].append(
                    [effect, level, 0, value, trigger, filter_group, text, 0, 0, 0, 0])
            index += 1
            text = 0
    return rows


def _ability_texts():
    name = 'Ultra Synchronized Barrage'
    return {
        'm_skill_base': {SKILL_TEXT: name, BATTLE_TEXT: name},
        'm_skill_passive': {AGILITY_TEXT: 'Armored Agility'},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Own Phys. & Mag. Ability Dmg. +{1}%',
            ELEMENTAL_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }

