"""Investigation Division Rogue outfit and Global battle data."""

PACK_ID = 'zack-investigation-division-rogue'
TITLE = 'Investigation Division Rogue'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 20095, 20015
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001964, 1020095, 160301001964
TEXT = 102000000020095
REWARD_TEMPLATE = 1020002
CONSUMPTION = 200000210001
RARITY = 5

BOOST_ICE_POT_ALL_ALLIES = 20308
FROSTSPELL_ARCANUM_HP = 20307
R_ABILITIES = (BOOST_ICE_POT_ALL_ALLIES, FROSTSPELL_ARCANUM_HP, 15, 10)
SKILL = 1200951
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL

SINGLE_ENEMY, ALL_ALLIES = 1, 4
DAMAGE, STATUS_CONDITION, STATUS_CHANGE = 1, 2, 5
MAGICAL, ICE = 2, 3
TORPOR, SINGLE_TARGET_ICE_DAMAGE_RECEIVED_UP, ICE_WEAPON_BOOST = 43, 33, 37

# Gelid Sword's Riven Glacier++ supplies the action and the Ultra icon.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act12003904.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_12003901_ultra.a'
ICON_UI_TEMPLATE = 'data/ability/ui/dat_ui_asset_ab12003904.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/020/model/015.d': 'character/020/model/095.d',
    'character/020/pfb_ch020_015.a': 'character/020/pfb_ch020_095.a',
    'data/character/3d/020/dat_asset_character_020015.a': 'data/character/3d/020/dat_asset_character_020095.a',
    'data/costume/3d/dat_asset_costume_panel_render_environment_0020015.a':
        'data/costume/3d/dat_asset_costume_panel_render_environment_0020095.a',
    'data/costume/ui/dat_ui_asset_costume0020015.a': 'data/costume/ui/dat_ui_asset_costume0020095.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0020015.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0020095.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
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
    name = 'Ultra Flash-Step Blizzard'
    return {'m_skill_base': {SKILL_TEXT: name, BATTLE_TEXT: name}}
