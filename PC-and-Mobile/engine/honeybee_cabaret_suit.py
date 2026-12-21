"""Honeybee Cabaret Suit for Matt in the Global Gear Exchange."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'matt-honeybee-cabaret-suit'
TITLE = "Honeybee Cabaret Suit"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 51096, 51008
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001947, 1051096, 160301001947
REWARD_TEMPLATE = 1051008
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_ABILITY_POT_ALL_ALLIES, CABARET_CHOREOGRAPHY = 62201, 5109601
R_ABILITIES = (BOOST_ABILITY_POT_ALL_ALLIES, CABARET_CHOREOGRAPHY, 15, 10)
SKILL, DONOR_SKILL = 1510961, 15100704
SKILL_NAME = 'Ultra Golden Spotlight'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + CABARET_CHOREOGRAPHY
ONE_WINGED_ANGEL_ICON = 303

ALL_ALLIES, SELF, OTHER_ALLIES = 4, 5, 6
HEAL, BUFF_DEBUFF, STATUS_CHANGE = 1, 3, 5
HP_GAIN, AMP_HEALING, HASTE = 10, 23, 5
FIRE_DAMAGE_UP = 27
ALWAYS, FIRST_USE = 1, 16
ELEMENTAL_DAMAGE_UP = (27, 29, 31, 33, 35, 37)

# Centipede uses the tier 04 action and UI with the tier 01 Ultra sprite.
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_15100701_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'
_PLAN = {
    'character/051/model/008.d': 'character/051/model/096.d',
    'character/051/pfb_ch051_008.a': 'character/051/pfb_ch051_096.a',
    'data/character/3d/051/dat_asset_character_051008.a': 'data/character/3d/051/dat_asset_character_051096.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    heal, gain, amp, fire, haste = (SKILL * 10 + i for i in range(1, 6))
    effects = (
        (heal, ALL_ALLIES, HEAL, ALWAYS),
        (gain, ALL_ALLIES, STATUS_CHANGE, ALWAYS),
        (amp, SELF, STATUS_CHANGE, ALWAYS),
        (fire, OTHER_ALLIES, BUFF_DEBUFF, ALWAYS),
        (haste, ALL_ALLIES, STATUS_CHANGE, FIRST_USE),
    )

    passive = CABARET_CHOREOGRAPHY
    duration, duration_rest, tier, tier_rest, healing = (passive * 10 + i for i in range(1, 6))
    # Use only Beach Agent's duration component and Elemental Mastery's Damage Up cap.
    # Each set of related effects shares one visible description.
    groups = [(16, detail, duration if detail == 1 else duration_rest) for detail in DURATION_DETAILS]
    groups.extend((25, detail, tier if detail == FIRE_DAMAGE_UP else tier_rest) for detail in ELEMENTAL_DAMAGE_UP)
    groups.append((1, 6, healing))
    levels = (
        (duration, 0, 150, 300, 545000051901101),
        (duration_rest, 0, 150, 300, 0),
        (tier, 1, 0, 0, 545000064801201),
        (tier_rest, 1, 0, 0, 0),
        (healing, 0, 100, 200, 545000023201101),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 2, 1, 500, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, row[0], 0] for i, row in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, 1000, 1000, trigger, 0, 0, False, 0, 0]
            for effect, target, kind, trigger in effects
        ],
        'm_skill_damage_effect': [[heal, 4, 1, 1, 2, 500, 500, 0, 0, False]],
        'm_skill_status_change_effect': [
            [gain, HP_GAIN, 60, 60, 0, 0, 80, 0],
            [amp, AMP_HEALING, 60, 60, 60, 60, 500, 1],
            [haste, HASTE, 15, 15, 5, 5, 0, 0],
        ],
        'm_skill_buff_debuff': [[fire, FIRE_DAMAGE_UP, 2, 3, 60, 60, 30, 30, False]],
        'm_skill_passive': [[passive, passive, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[passive, 1, 1], [passive, 2, 10]],
        'm_skill_passive_effect_group': [
            [passive, i, kind, detail, effect, 0]
            for i, (kind, detail, effect) in enumerate(groups)
        ],
        'm_skill_passive_effect_level': [
            [effect, rank, flat, amount, 0, 1, text, 0, 0, 0, 0]
            for effect, flat, low, high, text in levels
            for rank, amount in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Golden\nSpotlight'},
        'm_skill_passive': {MASTERY_TEXT: 'Cabaret Choreography'},
    }
