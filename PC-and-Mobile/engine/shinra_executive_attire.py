"""Vincent's standalone Shinra Executive Attire and Global battle data."""

from engine.executives_shotgun import ELECTRO_ICON, LIGHTNING_EFFECT, STORMROUND_ACTION, STORMROUND_TIMELINE


PACK_ID = 'vincent-shinra-executive-attire'
TITLE = 'Shinra Executive Attire'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 8095, 8008
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001972, 1008095, 160301001972
REWARD_TEMPLATE = 1008008
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_LIGHTNING_ALLIES, AUTHORITY = 20408, 809501
R_ABILITIES = (BOOST_LIGHTNING_ALLIES, AUTHORITY, 15, 10)
SKILL = 1080951
SKILL_NAME = 'Ultra Executive Order'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
AUTHORITY_TEXT = 542000000000000 + AUTHORITY
STANCE_TEXT, LIGHTNING_TEXT, HP_TEXT = (545000080950101 + i for i in range(3))

SINGLE_ENEMY, SELF = 1, 5
DAMAGE, STATUS_CONDITION, STATUS_CHANGE = 1, 2, 5
PHYSICAL, LIGHTNING = 1, 4
SINGLE_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP, LIGHTNING_AMP = 35, 16
ONE_WINGED_ANGEL_ICON = 303

# Thunderclap's timeline is cloned so both packs can be used independently.
TIMELINE = 'character/008/battle/action/weaponskill/ssr/wp_8095_lght.d'
ACTION_TEMPLATE = STORMROUND_ACTION
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_area_thundara_surge_ultra.a'
REMAP_ACTION_DEPENDENCIES = True
SUPPLEMENTAL_DEPENDENCIES = {STORMROUND_TIMELINE: (LIGHTNING_EFFECT,), ACTION_TEMPLATE: (LIGHTNING_EFFECT,)}
_PLAN = {
    'character/008/model/008.d': 'character/008/model/095.d',
    'character/008/pfb_ch008_008.a': 'character/008/pfb_ch008_095.a',
    'data/character/3d/008/dat_asset_character_008008.a': 'data/character/3d/008/dat_asset_character_008095.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    STORMROUND_TIMELINE: TIMELINE,
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ELECTRO_ICON: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, amp = (SKILL * 10 + i for i in range(1, 4))
    passives = (
        (22, 0, 100, 200, 6, 2, STANCE_TEXT),       # Physical portion of Exotic Grace's stance effect.
        (2, LIGHTNING, 150, 300, 0, 1, LIGHTNING_TEXT),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = AUTHORITY * 10 + index + 1
        groups.append([AUTHORITY, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, LIGHTNING, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, effect in enumerate((damage, received, amp))],
        'm_skill_effect': [
            [damage, SINGLE_ENEMY, DAMAGE, damage, 1000, 1000, 1, 0, 0, False, 0, 0],
            [received, SINGLE_ENEMY, STATUS_CONDITION, received, 1000, 1000, 1, 0, 0, False, 0, 0],
            [amp, SELF, STATUS_CHANGE, amp, 1000, 1000, 4, amp, SELF, False, 0, 0],
        ],
        'm_skill_damage_effect': [[damage, PHYSICAL, LIGHTNING, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [received, SINGLE_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP, 60, 60, 60, 60, False, 500],
        ],
        'm_skill_status_change_effect': [[amp, LIGHTNING_AMP, 60, 60, 20, 20, 300, 1]],
        'm_skill_trigger_condition_hp': [[amp, 500, 1000]],
        'm_skill_passive': [[AUTHORITY, AUTHORITY, ONE_WINGED_ANGEL_ICON, 4, AUTHORITY_TEXT]],
        'm_skill_passive_level': [[AUTHORITY, 1, 1], [AUTHORITY, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {AUTHORITY_TEXT: "Executive's Authority"},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Phys. Ability Dmg. +{1}%',
            LIGHTNING_TEXT: 'Lightning Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
