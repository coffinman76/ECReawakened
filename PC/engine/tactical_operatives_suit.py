"""Tactical Operative's Suit for Matt in the Global Gear Exchange."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'matt-tactical-operatives-suit'
TITLE = "Tactical Operative's Suit"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 51097, 51003
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001948, 1051097, 160301001948
REWARD_TEMPLATE = 1051003
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_ABILITY_POT_ALL_ALLIES, SILENT_PROTOCOL = 62201, 5109701
R_ABILITIES = (BOOST_ABILITY_POT_ALL_ALLIES, SILENT_PROTOCOL, 15, 10)
SKILL, DONOR_SKILL = 1510971, 15102104
SKILL_NAME = 'Ultra Kinetic Spirit Spark'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + SILENT_PROTOCOL
ONE_WINGED_ANGEL_ICON = 303

SINGLE_ENEMY, ALL_ALLIES, SELF = 1, 4, 5
PHYSICAL, NON_ELEMENTAL = 1, 1
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF = 1, 2, 3
SINGLE_TARGET_ICE_DAMAGE_RECEIVED_UP, SINGLE_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP = 33, 35
FIRE_RESIST_UP, DIAMOND_SIGIL_RESIST_DOWN = 11, 51
HP_CONDITION = 4

# Nautilus Spiral uses the tier 04 action and UI with the tier 01 Ultra sprite.
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_15102101_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'
_PLAN = {
    'character/051/model/003.d': 'character/051/model/097.d',
    'character/051/pfb_ch051_003.a': 'character/051/pfb_ch051_097.a',
    'data/character/3d/051/dat_asset_character_051003.a': 'data/character/3d/051/dat_asset_character_051097.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, ice, lightning, fire, diamond = (SKILL * 10 + i for i in range(1, 6))
    attacks = ((damage, DAMAGE), (ice, STATUS_CONDITION), (lightning, STATUS_CONDITION))
    # Matt's HP gates both effects independently, even when the target is an enemy.
    thresholds = ((fire, ALL_ALLIES, 500), (diamond, SINGLE_ENEMY, 900))
    effects = [[effect, SINGLE_ENEMY, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
               for effect, kind in attacks]
    effects.extend([effect, target, BUFF_DEBUFF, effect, 1000, 1000, HP_CONDITION, effect, SELF, False, 0, 0]
                   for effect, target, _ in thresholds)

    passive = SILENT_PROTOCOL
    ice_party, lightning_party, duration, silent = (passive * 10 + i for i in range(1, 5))
    groups = [(2, 3, ice_party), (2, 4, lightning_party)]
    # Lunar Tear Hairpin uses one combined description for all duration modifiers.
    groups.extend(
        (kind, detail, duration if (kind, detail) == (16, 1) else silent)
        for kind in (16, 17) for detail in DURATION_DETAILS
    )
    levels = (
        (ice_party, 50, 150, 545000020308101, 1),
        (lightning_party, 50, 150, 545000020408101, 1),
        (duration, 200, 400, 545000058801201, 0),
        (silent, 200, 400, 0, 0),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, row[0], 0] for i, row in enumerate(effects)],
        'm_skill_effect': effects,
        'm_skill_damage_effect': [[damage, PHYSICAL, NON_ELEMENTAL, 0, 1, 10000, 10000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [ice, SINGLE_TARGET_ICE_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 300],
            [lightning, SINGLE_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 300],
        ],
        'm_skill_buff_debuff': [
            [fire, FIRE_RESIST_UP, 2, 3, 30, 30, 10, 10, False],
            [diamond, DIAMOND_SIGIL_RESIST_DOWN, 1, 2, 30, 30, 10, 10, False],
        ],
        'm_skill_trigger_condition_hp': [[effect, lower, 1000] for effect, _, lower in thresholds],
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
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Kinetic\nSpirit Spark'},
        'm_skill_passive': {MASTERY_TEXT: 'Silent Protocol'},
    }
