"""Cait Sith's independent Loveless outfit for the Global Gear Exchange."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'cait-sith-fools-regalia'
TITLE = "The Fool's Regalia"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 7098, 7001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001959, 1007098, 160301001959
REWARD_TEMPLATE = 1007003
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

WATER_POT_ALL_ALLIES, JESTERS_LUCK = 20608, 709801
R_ABILITIES = (WATER_POT_ALL_ALLIES, JESTERS_LUCK, 15, 10)
SKILL, DONOR_SKILL = 1070981, 10703504
SKILL_NAME = "Ultra Fool's Prophecy"
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
LUCK_TEXT = 542000000000000 + JESTERS_LUCK
DURATION_TEXT, HP_TEXT, WATER_TEXT = (545000070980101 + index for index in range(3))
ONE_WINGED_ANGEL_ICON = 303

ALL_ENEMIES, ALL_ALLIES = 2, 4
MAGICAL, WATER = 2, 6
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, STATUS_CHANGE, ATB_CHANGE = 1, 2, 3, 5, 16
ALL_TARGET_WATER_DAMAGE_RECEIVED_UP, ENFEEBLE, HASTE, WATER_DAMAGE_UP = 40, 16, 5, 35
MID, HIGH = 2, 3
CERTAIN, HALF_CHANCE = 1000, 500

ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_10703501_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/007/model/001.d': 'character/007/model/098.d',
    'character/007/pfb_ch007_001.a': 'character/007/pfb_ch007_098.a',
    'data/character/3d/007/dat_asset_character_007001.a': 'data/character/3d/007/dat_asset_character_007098.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, water_received, atb, haste, enfeeble, water_up = (SKILL * 10 + index for index in range(1, 7))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE, CERTAIN),
        (water_received, ALL_ENEMIES, STATUS_CONDITION, CERTAIN),
        (atb, ALL_ALLIES, ATB_CHANGE, HALF_CHANCE),
        (haste, ALL_ALLIES, STATUS_CHANGE, HALF_CHANCE),
        (enfeeble, ALL_ENEMIES, STATUS_CONDITION, HALF_CHANCE),
        (water_up, ALL_ALLIES, BUFF_DEBUFF, HALF_CHANCE),
    )
    duration, duration_details, hp, water = (JESTERS_LUCK * 10 + index for index in range(1, 5))
    passive_groups = [
        (kind, detail, duration if (kind, detail) == (16, 1) else duration_details)
        for kind in (16, 17)
        for detail in DURATION_DETAILS
    ]
    passive_groups += [(1, 1, hp), (2, WATER, water)]
    passive_values = (
        (duration, 200, 400, DURATION_TEXT, 0),
        (duration_details, 200, 400, 0, 0),
        (hp, 70, 150, HP_TEXT, 1),
        (water, 50, 150, WATER_TEXT, 1),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, WATER, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0] for index, (effect, _, _, _) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, chance, chance, 1, 0, 0, False, 0, 0]
            for effect, target, kind, chance in effects
        ],
        'm_skill_damage_effect': [[damage, MAGICAL, WATER, 0, 1, 15000, 15000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [water_received, ALL_TARGET_WATER_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [enfeeble, ENFEEBLE, 40, 40, 10, 10, False, 0],
        ],
        'm_skill_atb_change_effect': [[atb, 1, 2]],
        'm_skill_status_change_effect': [[haste, HASTE, 20, 20, 5, 5, 0, 0]],
        'm_skill_buff_debuff': [[water_up, WATER_DAMAGE_UP, MID, HIGH, 40, 40, 10, 10, False]],
        'm_skill_passive': [[JESTERS_LUCK, JESTERS_LUCK, ONE_WINGED_ANGEL_ICON, 4, LUCK_TEXT]],
        'm_skill_passive_level': [[JESTERS_LUCK, 1, 1], [JESTERS_LUCK, 2, 10]],
        'm_skill_passive_effect_group': [
            [JESTERS_LUCK, index, kind, detail, effect, 0]
            for index, (kind, detail, effect) in enumerate(passive_groups)
        ],
        'm_skill_passive_effect_level': [
            [effect, rank, 0, potency, 0, 1, text, party, 0, 0, 0]
            for effect, low, high, text, party in passive_values
            for rank, potency in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: "Ultra\nFool's Prophecy"},
        'm_skill_passive': {LUCK_TEXT: "Jester's Luck"},
        'm_skill_passive_effect_level': {
            DURATION_TEXT: ('Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%\n'
                            'Buff/Debuff (Stats/Pot./Res.) Effect Duration Extension +{1}%'),
            HP_TEXT: "All allies' HP +{1}%",
            WATER_TEXT: "All allies' Water Ability Dmg. +{1}%",
        },
    }

