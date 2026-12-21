"""Crimson Regimental Coat for Lucia in the Global Gear Exchange."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'lucia-crimson-regimental-coat'
TITLE = "Crimson Regimental Coat"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 52096, 52011
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001946, 1052096, 160301001946
REWARD_TEMPLATE = 1052011
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_WATER_ALLIES, COMMANDERS_AUTHORITY = 20608, 5209601
R_ABILITIES = (BOOST_WATER_ALLIES, COMMANDERS_AUTHORITY, 15, 10)
SKILL = 1520961
SKILL_NAME = 'Ultra Regimental Volley'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + COMMANDERS_AUTHORITY
ONE_WINGED_ANGEL_ICON = 303

SINGLE_ENEMY, ALL_ALLIES, OTHER_ALLIES = 1, 4, 6
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, ATB_GAIN, GEAR_USES = 1, 2, 3, 16, 37
PHYSICAL, WATER = 1, 6
SINGLE_TARGET_WATER_DAMAGE_RECEIVED_UP = 39
WATER_RESIST_DOWN, PATK_UP = 20, 1
MID, HIGH = 2, 3
ALWAYS, FIRST_USE = 1, 16

# Serpent Eater uses the tier 04 action and UI with the tier 01 Ultra sprite.
DONOR_SKILL = 15200204
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_15200201_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'

_PLAN = {
    'character/052/model/011.d': 'character/052/model/096.d',
    'character/052/pfb_ch052_011.a': 'character/052/pfb_ch052_096.a',
    'data/character/3d/052/dat_asset_character_052011.a': 'data/character/3d/052/dat_asset_character_052096.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, resist, patk, atb, uses = (SKILL * 10 + i for i in range(1, 7))
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE, ALWAYS),
        (received, SINGLE_ENEMY, STATUS_CONDITION, ALWAYS),
        (resist, SINGLE_ENEMY, BUFF_DEBUFF, ALWAYS),
        (patk, ALL_ALLIES, BUFF_DEBUFF, ALWAYS),
        (atb, OTHER_ALLIES, ATB_GAIN, ALWAYS),
        (uses, OTHER_ALLIES, GEAR_USES, FIRST_USE),
    )

    passive = COMMANDERS_AUTHORITY
    duration, duration_rest, phys, mag, hp = (passive * 10 + i for i in range(1, 6))
    # Beach Agent's duration family, Ark of Life's paired attacks and Garish Stand's HP.
    # Each family displays once. Only the stat bonuses apply to the whole party.
    groups = [(16, detail, duration if detail == 1 else duration_rest) for detail in DURATION_DETAILS]
    groups.extend(((1, 2, phys), (1, 3, mag), (1, 1, hp)))
    levels = (
        (duration, 150, 300, 545000051901101, 0),
        (duration_rest, 150, 300, 0, 0),
        (phys, 50, 100, 545000064501101, 1),
        (mag, 50, 100, 0, 1),
        (hp, 70, 150, 545000063401101, 1),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, WATER, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _, _) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, 1000, 1000, trigger, 0, 0, False, 0, 0]
            for effect, target, kind, trigger in effects
        ],
        'm_skill_damage_effect': [[damage, PHYSICAL, WATER, 0, 1, 15000, 15000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [received, SINGLE_TARGET_WATER_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_buff_debuff': [
            [resist, WATER_RESIST_DOWN, MID, HIGH, 30, 30, 10, 10, False],
            [patk, PATK_UP, MID, HIGH, 30, 30, 10, 10, False],
        ],
        'm_skill_atb_change_effect': [[atb, 1, 1]],
        'm_skill_costume_count_change_effect': [[uses, 1]],
        'm_skill_passive': [[passive, passive, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[passive, 1, 1], [passive, 2, 10]],
        'm_skill_passive_effect_group': [
            [passive, i, kind, detail, effect, 0]
            for i, (kind, detail, effect) in enumerate(groups)
        ],
        'm_skill_passive_effect_level': [
            [effect, rank, 0, amount, 0, 1, text, party, 0, 0, 0]
            for effect, low, high, text, party in levels
            for rank, amount in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Regimental\nVolley'},
        'm_skill_passive': {MASTERY_TEXT: "Commander's Authority"},
    }
