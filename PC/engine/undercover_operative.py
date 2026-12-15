"""Yuffie's standalone Undercover Operative outfit and Global battle data."""

PACK_ID = 'yuffie-undercover-operative'
TITLE = 'Undercover Operative'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 6096, 6001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001966, 1006096, 160301001966
REWARD_TEMPLATE = 1006002
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_ICE_ALLIES, DEEP_COVER = 20308, 609601
R_ABILITIES = (BOOST_ICE_ALLIES, DEEP_COVER, 15, 10)
SKILL = 1060961
SKILL_NAME = 'Ultra Inside Job'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + DEEP_COVER
STANCE_TEXT, ICE_TEXT, HP_TEXT = (545000060960101 + i for i in range(3))

ALL_ENEMIES, SELF = 2, 5
DAMAGE, STATUS_CONDITION, STATUS_CHANGE = 1, 2, 5
MAGICAL, ICE = 2, 3
SINGLE_TARGET_ICE_DAMAGE_RECEIVED_UP, ALL_TARGET_ICE_DAMAGE_RECEIVED_UP = 33, 34
ONE_WINGED_ANGEL_ICON = 303

ICE_ATB_CONSERVATION = 47

# Rocker's Guitar supplies Yuffie's native Freezing Riff timeline.
TIMELINE_TEMPLATE = 'character/006/battle/action/weaponskill/ssr/wp_0027_ice.d'
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10603604.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_10600901_ultra.a'
ICON_UI_TEMPLATE = 'data/ability/ui/dat_ui_asset_ab10600204.a'

_PLAN = {
    'character/006/model/001.d': 'character/006/model/096.d',
    'character/006/pfb_ch006_001.a': 'character/006/pfb_ch006_096.a',
    'data/character/3d/006/dat_asset_character_006001.a': 'data/character/3d/006/dat_asset_character_006096.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, single_received, all_received, conservation = (SKILL * 10 + i for i in range(1, 5))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE),
        (single_received, ALL_ENEMIES, STATUS_CONDITION),
        (all_received, ALL_ENEMIES, STATUS_CONDITION),
        (conservation, SELF, STATUS_CHANGE),
    )
    # Savior's Creed groups the physical and magical stance bonuses on one text line.
    passives = (
        (22, 0, 100, 200, 6, 2, STANCE_TEXT),
        (23, 0, 100, 200, 6, 2, 0),
        (2, ICE, 150, 300, 0, 1, ICE_TEXT),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = DEEP_COVER * 10 + index + 1
        groups.append([DEEP_COVER, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, ICE, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, ICE, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [single_received, SINGLE_TARGET_ICE_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [all_received, ALL_TARGET_ICE_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_status_change_effect': [[conservation, ICE_ATB_CONSERVATION, 16, 16, 4, 4, 1, 0]],
        'm_skill_passive': [[DEEP_COVER, DEEP_COVER, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[DEEP_COVER, 1, 1], [DEEP_COVER, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {MASTERY_TEXT: 'Deep Cover'},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Own Phys. & Mag. Ability Dmg. +{1}%',
            ICE_TEXT: 'Ice Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
