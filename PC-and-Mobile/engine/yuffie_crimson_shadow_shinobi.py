"""Yuffie's standalone Crimson Shadow Shinobi outfit and abilities."""

PACK_ID = 'yuffie-crimson-shadow-shinobi'
TITLE = 'Crimson Shadow Shinobi'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 6099, 6001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001975, 1006099, 160301001975
TEXT = 102000000000000 + COSTUME
REWARD_TEMPLATE = 1006002
CONSUMPTION = 200000210001
RARITY = 5

BOOST_ELEM_POT_ARCANUM_ALL_ALLIES, WUTAI_NIGHTSTALKER = 60801, 609901
R_ABILITIES = (BOOST_ELEM_POT_ARCANUM_ALL_ALLIES, WUTAI_NIGHTSTALKER, 45, 10)
SKILL = 1060991
SKILL_NAME = 'Ultra Crimson Whirlwind'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
NIGHTSTALKER_TEXT = 542000000000000 + WUTAI_NIGHTSTALKER
ABILITY_TEXT, ELEMENT_TEXT, HP_TEXT = (545000060990101 + i for i in range(3))

SINGLE_ENEMY, DAMAGE, STATUS_CONDITION = 1, 1, 2
MAGICAL, NON_ELEMENTAL = 2, 1
TORPOR, SINGLE_TARGET_MAGIC_DAMAGE_RECEIVED_UP, SINGLE_TARGET_PHYS_DAMAGE_RECEIVED_UP, ENFEEBLE = 43, 28, 27, 16

# Bahamut Cutter's Ultra action and icon.
DONOR_SKILL = 10602804
DONOR_ICON = 'sprites/ability/img_thumb_ability_unique_10602801_ultra.a'
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/006/model/001.d': 'character/006/model/099.d',
    'character/006/pfb_ch006_001.a': 'character/006/pfb_ch006_099.a',
    'data/character/3d/006/dat_asset_character_006001.a': 'data/character/3d/006/dat_asset_character_006099.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    DONOR_ICON: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, torpor, magic_received, physical_received, enfeeble = (SKILL * 10 + i for i in range(1, 6))
    effects = ((damage, DAMAGE), (torpor, STATUS_CONDITION), (magic_received, STATUS_CONDITION),
               (physical_received, STATUS_CONDITION), (enfeeble, STATUS_CONDITION))
    # Use the same stance filter, element details and wearer HP scaling as the native passives.
    passive = (
        (22, 0, 100, 200, 6, 2, ABILITY_TEXT),
        (23, 0, 100, 200, 6, 2, 0),
        *((2, element, 150, 300, 0, 1, ELEMENT_TEXT if element == 2 else 0) for element in range(2, 8)),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passive):
        effect = WUTAI_NIGHTSTALKER * 10 + index + 1
        groups.append([WUTAI_NIGHTSTALKER, index, kind, detail, effect, 0])
        for level, percent in ((1, low), (2, high)):
            levels.append([effect, level, 0, percent, trigger, filter_group, text, 0, 0, 0, 0])
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0] for index, (effect, _) in enumerate(effects)],
        'm_skill_effect': [[effect, SINGLE_ENEMY, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, NON_ELEMENTAL, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [torpor, TORPOR, 8, 8, 0, 0, False, 500],
            [magic_received, SINGLE_TARGET_MAGIC_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [physical_received, SINGLE_TARGET_PHYS_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [enfeeble, ENFEEBLE, 60, 60, 20, 20, False, 0],
        ],
        'm_skill_passive': [[WUTAI_NIGHTSTALKER, WUTAI_NIGHTSTALKER, 303, 4, NIGHTSTALKER_TEXT]],
        'm_skill_passive_level': [[WUTAI_NIGHTSTALKER, 1, 1], [WUTAI_NIGHTSTALKER, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {NIGHTSTALKER_TEXT: 'Wutai Nightstalker'},
        'm_skill_passive_effect_level': {
            ABILITY_TEXT: 'Attack Stance Cmd. Gauge Max.: Own Phys. & Mag. Ability Dmg. +{1}%',
            ELEMENT_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
