"""Turk's Marksman Attire for Lucia in the Global Gear Exchange."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'lucia-turks-marksman-attire'
TITLE = "Turk's Marksman Attire"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 52097, 52011
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001954, 1052097, 160301001954
REWARD_TEMPLATE = 1052011
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

LIGHTNING_MAGIC_SUR_ARCANUM, HIGH_VOLTAGE = 26402, 5209701
R_ABILITIES = (LIGHTNING_MAGIC_SUR_ARCANUM, HIGH_VOLTAGE, 20, 10)
SKILL = 1520971
SKILL_NAME = 'Ultra Flashbang Volley'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + HIGH_VOLTAGE
DURATION_TEXT, LIGHTNING_TEXT, HP_TEXT = (545000520970101 + i for i in range(3))

ALL_ENEMIES, ALL_ALLIES = 2, 4
DAMAGE, BUFF_DEBUFF, STATUS_CHANGE = 1, 3, 5
MAGICAL, LIGHTNING = 2, 4
LIGHTNING_WEAPON_BOOST = 38
LIGHTNING_DAMAGE_UP, LIGHTNING_RESIST_DOWN, TRIANGLE_SIGIL_RESIST_DOWN = 31, 16, 49
MID, HIGH = 2, 3
ONE_WINGED_ANGEL_ICON = 303

# Thunderbird's Laser Spark++ action and Ultra sprite.
DONOR_SKILL = 15200404
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_15200401_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'

_PLAN = {
    'character/052/model/011.d': 'character/052/model/097.d',
    'character/052/pfb_ch052_011.a': 'character/052/pfb_ch052_097.a',
    'data/character/3d/052/dat_asset_character_052011.a': 'data/character/3d/052/dat_asset_character_052097.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, boost, lightning_up, resist, triangle = (SKILL * 10 + i for i in range(1, 6))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE),
        (boost, ALL_ALLIES, STATUS_CHANGE),
        (lightning_up, ALL_ALLIES, BUFF_DEBUFF),
        (resist, ALL_ENEMIES, BUFF_DEBUFF),
        (triangle, ALL_ENEMIES, BUFF_DEBUFF),
    )
    # Lunar Tear Hairpin uses a single combined description for both sets of modifiers.
    duration, silent, lightning, hp = (HIGH_VOLTAGE * 10 + i for i in range(1, 5))
    groups = [
        (kind, detail, duration if (kind, detail) == (16, 1) else silent)
        for kind in (16, 17) for detail in DURATION_DETAILS
    ]
    groups.extend(((2, LIGHTNING, lightning), (1, 1, hp)))
    levels = (
        (duration, 200, 400, DURATION_TEXT),
        (silent, 200, 400, 0),
        (lightning, 150, 300, LIGHTNING_TEXT),
        (hp, 70, 150, HP_TEXT),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, LIGHTNING, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, LIGHTNING, 0, 1, 15000, 15000, 0, 0, False]],
        'm_skill_status_change_effect': [[boost, LIGHTNING_WEAPON_BOOST, 60, 60, 20, 20, 300, 0]],
        'm_skill_buff_debuff': [
            [lightning_up, LIGHTNING_DAMAGE_UP, MID, HIGH, 40, 40, 10, 10, False],
            [resist, LIGHTNING_RESIST_DOWN, MID, HIGH, 30, 30, 10, 10, False],
            [triangle, TRIANGLE_SIGIL_RESIST_DOWN, MID, HIGH, 30, 30, 10, 10, False],
        ],
        'm_skill_passive': [[HIGH_VOLTAGE, HIGH_VOLTAGE, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[HIGH_VOLTAGE, 1, 1], [HIGH_VOLTAGE, 2, 10]],
        'm_skill_passive_effect_group': [
            [HIGH_VOLTAGE, i, kind, detail, effect, 0]
            for i, (kind, detail, effect) in enumerate(groups)
        ],
        'm_skill_passive_effect_level': [
            [effect, rank, 0, amount, 0, 1, text, 0, 0, 0, 0]
            for effect, low, high, text in levels
            for rank, amount in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Flashbang\nVolley'},
        'm_skill_passive': {MASTERY_TEXT: 'High Voltage'},
        'm_skill_passive_effect_level': {
            DURATION_TEXT: ('Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%\n'
                            'Buff/Debuff (Stats/Pot./Res.) Effect Duration Extension +{1}%'),
            LIGHTNING_TEXT: 'Lightning Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
