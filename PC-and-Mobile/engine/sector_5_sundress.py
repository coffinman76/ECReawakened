"""Sector 5 Sundress for Aerith in the Global Gear Exchange."""

PACK_ID = 'aerith-sector-5-sundress'
TITLE = 'Sector 5 Sundress'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 4094, 4001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001953, 1004094, 160301001953
# The Slums' Flower Girl has no exchange reward. Use Floral Gown's 5-star reward shape.
REWARD_TEMPLATE = 1004005
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_HP_ALL_ALLIES, RIBBON_OF_PROMISE = 11101, 409401
R_ABILITIES = (BOOST_HP_ALL_ALLIES, RIBBON_OF_PROMISE, 5, 10)
SKILL, DONOR_SKILL = 1040941, 1040051
SKILL_NAME = 'Ultra Sector 5 Sanctuary'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
RIBBON_TEXT = 542000000000000 + RIBBON_OF_PROMISE
HEAL_TEXT, MDEF_TEXT, PDEF_TEXT = (545000040940101 + i for i in range(3))
ONE_WINGED_ANGEL_ICON = 303

ALL_ALLIES = 4
DAMAGE_OR_HEAL, STATUS_CHANGE, CANCEL, ATB_GAIN = 1, 5, 6, 16
HP_GAIN, STAT_DOWNS = 10, 200

ACTION_TEMPLATE = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = f'sprites/ability/img_thumb_ability_unique_{DONOR_SKILL}.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/004/model/001.d': 'character/004/model/094.d',
    'character/004/pfb_ch004_001.a': 'character/004/pfb_ch004_094.a',
    'data/character/3d/004/dat_asset_character_004001.a': 'data/character/3d/004/dat_asset_character_004094.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    heal, gain, cleanse, atb = (SKILL * 10 + i for i in range(1, 5))
    effects = ((heal, DAMAGE_OR_HEAL), (gain, STATUS_CHANGE), (cleanse, CANCEL), (atb, ATB_GAIN))
    ribbon = RIBBON_OF_PROMISE
    # Parameter, potency at 1 and 10 points (per mille), description, party flag.
    passives = (
        (6, 100, 200, HEAL_TEXT, 0),
        (5, 70, 150, MDEF_TEXT, 1),
        (4, 70, 150, PDEF_TEXT, 1),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 2, 1, 500, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _) in enumerate(effects)],
        'm_skill_effect': [
            [effect, ALL_ALLIES, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
            for effect, kind in effects
        ],
        # Princess Guard's percentage-of-maximum-HP heal.
        'm_skill_damage_effect': [[heal, 4, 1, 1, 2, 500, 500, 0, 0, False]],
        'm_skill_status_change_effect': [[gain, HP_GAIN, 60, 60, 0, 0, 80, 0]],
        # Native group 200 contains PATK, MATK, PDEF and MDEF Down.
        'm_skill_cancel_effect': [[cleanse, 1, STAT_DOWNS, 0, 0]],
        'm_skill_atb_change_effect': [[atb, 1, 2]],
        'm_skill_passive': [[ribbon, ribbon, ONE_WINGED_ANGEL_ICON, 4, RIBBON_TEXT]],
        'm_skill_passive_level': [[ribbon, 1, 1], [ribbon, 2, 10]],
        'm_skill_passive_effect_group': [
            [ribbon, i, 1, param, ribbon * 10 + i + 1, 0]
            for i, (param, *_) in enumerate(passives)
        ],
        'm_skill_passive_effect_level': [
            [ribbon * 10 + i + 1, rank, 0, amount, 0, 1, text, party, 0, 0, 0]
            for i, (_, low, high, text, party) in enumerate(passives)
            for rank, amount in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Sector 5\nSanctuary'},
        'm_skill_passive': {RIBBON_TEXT: 'Ribbon of Promise'},
        'm_skill_passive_effect_level': {
            HEAL_TEXT: 'Healing Pot. +{1}%',
            MDEF_TEXT: "All allies' Mag. Defense +{1}%",
            PDEF_TEXT: "All allies' Phys. Defense +{1}%",
        },
    }
