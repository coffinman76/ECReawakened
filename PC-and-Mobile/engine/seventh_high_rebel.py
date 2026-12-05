"""Seventh High Rebel's Global optional outfit and combat data."""

PACK_ID = 'zack-seventh-high-rebel'
TITLE = 'Seventh High Rebel'
COLLECTION = 'Seventh High'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 20096, 20001
PANEL_RENDER_ENVIRONMENT = BASE
SHOP_ITEM, REWARD, REWARD_SET = 301001985, 1020096, 160301001985
TEXT = 102000000020096
REWARD_TEMPLATE = 1020002
CONSUMPTION = 200000210001
RARITY = 5

BOOST_ICE_POT_ALL_ALLIES = 20308
FROSTSPELL_ARCANUM_HP = 20307
R_ABILITIES = (BOOST_ICE_POT_ALL_ALLIES, FROSTSPELL_ARCANUM_HP, 15, 10)
SKILL = 1200961
SKILL_TEXT, BATTLE_TEXT = 540000001200961, 541000001200961

SINGLE_ENEMY, ALL_ALLIES = 1, 4
DAMAGE, STATUS_CONDITION, STATUS_CHANGE = 1, 2, 5
MAGICAL, ICE = 2, 3
TORPOR, SINGLE_TARGET_ICE_DAMAGE_RECEIVED_UP, ICE_WEAPON_BOOST = 43, 33, 37

# Gelid Sword's Riven Glacier++ supplies the action and the Ultra icon.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act12003904.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/020/model/001.d': 'character/020/model/096.d',
    'character/020/pfb_ch020_001.a': 'character/020/pfb_ch020_096.a',
    'data/character/3d/020/dat_asset_character_020001.a': 'data/character/3d/020/dat_asset_character_020096.a',
    'data/costume/ui/dat_ui_asset_costume0020001.a': 'data/costume/ui/dat_ui_asset_costume0020096.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0020001.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0020096.a',
    'sprites/ability/img_thumb_ability_unique_12003901_ultra.a': f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    'data/ability/ui/dat_ui_asset_ab12003904.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, torpor, ice_received_up, ice_boost = (SKILL * 10 + index for index in range(1, 5))
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE),
        (torpor, SINGLE_ENEMY, STATUS_CONDITION),
        (ice_received_up, SINGLE_ENEMY, STATUS_CONDITION),
        (ice_boost, ALL_ALLIES, STATUS_CHANGE),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, ICE, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0] for index, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, ICE, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [torpor, TORPOR, 8, 8, 0, 0, False, 500],
            [ice_received_up, SINGLE_TARGET_ICE_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_status_change_effect': [[ice_boost, ICE_WEAPON_BOOST, 60, 60, 20, 20, 300, 0]],
    }


def _ability_texts():
    name = 'Ultra After-School Brawl'
    return {'m_skill_base': {SKILL_TEXT: name, BATTLE_TEXT: name}}
