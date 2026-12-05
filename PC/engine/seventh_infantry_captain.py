"""Seventh Infantry Captain's optional Global outfit and combat data."""

PACK_ID = 'cloud-seventh-infantry-captain'
TITLE = 'Seventh Infantry Captain'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 100 * 1024 * 1024

COSTUME, BASE = 1095, 1013
PANEL_RENDER_ENVIRONMENT = BASE
SHOP_ITEM, REWARD, REWARD_SET = 301001982, 1001095, 160301001982
TEXT = 102000000001095
REWARD_TEMPLATE = 1001013
CONSUMPTION = 200000210001
RARITY = 5

BOOST_WIND_ALLIES, INFANTRY_GRIT = 20708, 109501
R_ABILITIES = (BOOST_WIND_ALLIES, INFANTRY_GRIT, 15, 10)
SKILL = 1010951
SKILL_TEXT, BATTLE_TEXT = 540000001010951, 541000001010951
GRIT_TEXT = 542000000109501
WIND_TEXT, PHYSICAL_TEXT, HP_TEXT = (545000010950101 + i for i in range(3))

PHYSICAL, WIND = 1, 7
ALL_ENEMIES, SELF = 2, 5
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, ATB_CHANGE = 1, 2, 3, 16
ALL_TARGET_WIND_DAMAGE_RECEIVED_UP = 42
WIND_RESISTANCE_DOWN = 22

# Chevron Blade's highest-overboost action, UI, and Ultra icon.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10105204.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/001/model/013.d': 'character/001/model/095.d',
    'character/001/pfb_ch001_013.a': 'character/001/pfb_ch001_095.a',
    'data/character/3d/001/dat_asset_character_001013.a': 'data/character/3d/001/dat_asset_character_001095.a',
    'data/costume/ui/dat_ui_asset_costume0001013.a': 'data/costume/ui/dat_ui_asset_costume0001095.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0001013.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0001095.a',
    'sprites/ability/img_thumb_ability_unique_10105201_ultra.a': f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    'data/ability/ui/dat_ui_asset_ab10105204.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, resistance, atb = (SKILL * 10 + i for i in range(1, 5))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE),
        (received, ALL_ENEMIES, STATUS_CONDITION),
        (resistance, ALL_ENEMIES, BUFF_DEBUFF),
        (atb, SELF, ATB_CHANGE),
    )
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 3]],
        'm_skill_base': [[SKILL, PHYSICAL, WIND, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL, WIND, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [[received, ALL_TARGET_WIND_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400]],
        'm_skill_buff_debuff': [[resistance, WIND_RESISTANCE_DOWN, 2, 3, 60, 60, 20, 20, False]],
        'm_skill_atb_change_effect': [[atb, 1, 1]],
        'm_skill_passive': [[INFANTRY_GRIT, INFANTRY_GRIT, 303, 4, GRIT_TEXT]],
        'm_skill_passive_level': [[INFANTRY_GRIT, 1, 1], [INFANTRY_GRIT, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Exotic Grace's owner-only scaling with the physical attack-stance effect.
    effects = (
        (2, WIND, 150, 300, 0, 1, WIND_TEXT),
        (22, 0, 100, 200, 6, 2, PHYSICAL_TEXT),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(effects):
        effect = INFANTRY_GRIT * 10 + index + 1
        rows['m_skill_passive_effect_group'].append([INFANTRY_GRIT, index, kind, detail, effect, 0])
        for level, value in enumerate((low, high), 1):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, 0, value, trigger, filter_group, text, 0, 0, 0, 0])
    return rows


def _ability_texts():
    name = 'Ultra Parade Formation'
    return {
        'm_skill_base': {SKILL_TEXT: name, BATTLE_TEXT: name},
        'm_skill_passive': {GRIT_TEXT: 'Infantry Grit'},
        'm_skill_passive_effect_level': {
            WIND_TEXT: 'Wind Ability Dmg. +{1}%',
            PHYSICAL_TEXT: 'Attack Stance Cmd. Gauge Max.: Phys. Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }

