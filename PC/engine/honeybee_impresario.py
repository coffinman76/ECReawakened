"""Zack's Honeybee Impresario for the Global Gear Exchange."""

PACK_ID = 'zack-honeybee-impresario'
TITLE = "Honeybee Impresario"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 20094, 20009
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001958, 1020094, 160301001958
REWARD_TEMPLATE = 1020009
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

WIND_POT_ALL_ALLIES, GILDED_ZEPHYR = 20708, 2009401
R_ABILITIES = (WIND_POT_ALL_ALLIES, GILDED_ZEPHYR, 15, 10)
SKILL, DONOR_SKILL = 1200941, 12002701
SKILL_NAME = 'Ultra Cabaret Cyclone'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
ZEPHYR_TEXT = 542000000000000 + GILDED_ZEPHYR
ONE_WINGED_ANGEL_ICON = 303

SINGLE_ENEMY, ALL_ENEMIES, ALL_ALLIES = 1, 2, 4
PHYSICAL, WIND = 1, 7
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, ATB_CHANGE = 1, 2, 3, 16
SINGLE_TARGET_WIND_DAMAGE_RECEIVED_UP, WIND_DAMAGE_UP = 41, 37
ALWAYS, FIRST_USE = 1, 16

# Twin Stinger (Z) uses the same stock action and ability UI at every tier.
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_12002701.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/020/model/009.d': 'character/020/model/094.d',
    'character/020/pfb_ch020_009.a': 'character/020/pfb_ch020_094.a',
    'data/character/3d/020/dat_asset_character_020009.a': 'data/character/3d/020/dat_asset_character_020094.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, wind_up, atb = (SKILL * 10 + i for i in range(1, 5))
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE, ALWAYS),
        (received, ALL_ENEMIES, STATUS_CONDITION, ALWAYS),
        (wind_up, ALL_ALLIES, BUFF_DEBUFF, ALWAYS),
        (atb, ALL_ALLIES, ATB_CHANGE, FIRST_USE),
    )
    # Auditing Uniform's Audit (61401) with independent IDs and the stock effect descriptions.
    wind, cap, hp = (GILDED_ZEPHYR * 10 + i for i in range(1, 4))
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, WIND, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _, _) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, 1000, 1000, trigger, 0, 0, False, 0, 0]
            for effect, target, kind, trigger in effects
        ],
        'm_skill_damage_effect': [[damage, PHYSICAL, WIND, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [received, SINGLE_TARGET_WIND_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_buff_debuff': [[wind_up, WIND_DAMAGE_UP, 2, 3, 60, 60, 20, 20, False]],
        'm_skill_atb_change_effect': [[atb, 1, 1]],
        'm_skill_passive': [[GILDED_ZEPHYR, GILDED_ZEPHYR, ONE_WINGED_ANGEL_ICON, 4, ZEPHYR_TEXT]],
        'm_skill_passive_level': [[GILDED_ZEPHYR, 1, 1], [GILDED_ZEPHYR, 2, 10]],
        'm_skill_passive_effect_group': [
            [GILDED_ZEPHYR, 0, 2, WIND, wind, 0],
            [GILDED_ZEPHYR, 1, 22, 0, cap, 0],
            [GILDED_ZEPHYR, 2, 1, 1, hp, 0],
        ],
        'm_skill_passive_effect_level': [
            [wind, 1, 0, 150, 0, 1, 545000061401101, 0, 0, 0, 0],
            [wind, 2, 0, 300, 0, 1, 545000061401101, 0, 0, 0, 0],
            [cap, 1, 0, 100, 6, 2, 545000061401201, 0, 0, 0, 0],
            [cap, 2, 0, 200, 6, 2, 545000061401201, 0, 0, 0, 0],
            [hp, 1, 0, 70, 0, 1, 545000061401301, 0, 0, 0, 0],
            [hp, 2, 0, 150, 0, 1, 545000061401301, 0, 0, 0, 0],
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra\nCabaret Cyclone'},
        'm_skill_passive': {ZEPHYR_TEXT: 'Gilded Zephyr'},
    }
