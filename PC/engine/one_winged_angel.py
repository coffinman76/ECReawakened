"""Sephiroth (Original)'s standalone One-Winged Angel outfit and Global battle data."""

PACK_ID = 'sephiroth-one-winged-angel'
TITLE = 'One-Winged Angel'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 60098, 60001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001971, 1060098, 160301001971
REWARD_TEMPLATE = 1060002
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_WATER_ALLIES, WING_OF_THE_ABYSS = 20608, 6009801
R_ABILITIES = (BOOST_WATER_ALLIES, WING_OF_THE_ABYSS, 15, 10)
SKILL = 1600981
SKILL_NAME = 'Ultra Abyssal Deluge'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
WING_TEXT = 542000000000000 + WING_OF_THE_ABYSS
STANCE_TEXT, WATER_TEXT, HP_TEXT = (54500600980101 + i for i in range(3))

SINGLE_ENEMY, ALL_ALLIES = 1, 4
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF = 1, 2, 3
MAGICAL, WATER = 2, 6
SINGLE_TARGET_WATER_DAMAGE_RECEIVED_UP, WATER_DAMAGE_UP = 39, 35
MID, HIGH = 2, 3
ONE_WINGED_ANGEL_ICON = 303

# Osafune's fully upgraded action and Ultra icon. The cloned action keeps
# Osafune's stock animation dependencies.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act16000304.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_16000301_ultra.a'
ICON_UI_TEMPLATE = 'data/ability/ui/dat_ui_asset_ab16000304.a'
_PLAN = {
    'character/060/model/001.d': 'character/060/model/098.d',
    'character/060/pfb_ch060_001.a': 'character/060/pfb_ch060_098.a',
    'data/character/3d/060/dat_asset_character_060001.a': 'data/character/3d/060/dat_asset_character_060098.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, water_up = (SKILL * 10 + i for i in range(1, 4))
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE),
        (received, SINGLE_ENEMY, STATUS_CONDITION),
        (water_up, ALL_ALLIES, BUFF_DEBUFF),
    )
    # Elegant Glimmer supplies the magic stance effect, My Way the water and HP effects.
    passives = (
        (23, 0, 100, 200, 6, 2, STANCE_TEXT),
        (2, WATER, 150, 300, 0, 1, WATER_TEXT),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = WING_OF_THE_ABYSS * 10 + index + 1
        groups.append([WING_OF_THE_ABYSS, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, WATER, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, WATER, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [received, SINGLE_TARGET_WATER_DAMAGE_RECEIVED_UP, 60, 60, 60, 60, False, 500],
        ],
        'm_skill_buff_debuff': [[water_up, WATER_DAMAGE_UP, MID, HIGH, 30, 30, 10, 10, False]],
        'm_skill_passive': [[WING_OF_THE_ABYSS, WING_OF_THE_ABYSS, ONE_WINGED_ANGEL_ICON, 4, WING_TEXT]],
        'm_skill_passive_level': [[WING_OF_THE_ABYSS, 1, 1], [WING_OF_THE_ABYSS, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {WING_TEXT: 'Wing of the Abyss'},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Mag. Ability Dmg. +{1}%',
            WATER_TEXT: 'Water Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }

