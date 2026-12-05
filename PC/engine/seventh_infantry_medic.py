"""Seventh Infantry Medic's independent Global outfit and combat data."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'aerith-seventh-infantry-medic'
TITLE = 'Seventh Infantry Medic'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 4097, 4021
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001980, 1004097, 160301001980
TEXT = 102000000004097
REWARD_TEMPLATE = 1004021
CONSUMPTION = 200000210001
RARITY = 5

BOOST_DEF_ALL_ALLIES, SQUAD_MORALE = 11901, 409701
R_ABILITIES = (BOOST_DEF_ALL_ALLIES, SQUAD_MORALE, 15, 10)
SKILL = 1040971
SKILL_TEXT, BATTLE_TEXT = 540000001040971, 541000001040971
MORALE_TEXT = 542000000409701
DEFENSE_TEXT, HEAL_TEXT, DURATION_TEXT = 545000040970101, 545000040970102, 545000040970103

MAGICAL, NON_ELEMENTAL, HEALING = 2, 1, 4
ALL_ALLIES = 4
DAMAGE_OR_HEAL, BUFF_DEBUFF, STATUS_CHANGE = 1, 3, 5
HP_GAIN, ENLIVEN = 10, 52
FIRE_RESIST_UP, EARTH_RESIST_UP, WATER_RESIST_UP = 11, 17, 19
MID, HIGH = 2, 3
# The client's 450-permil healing multiplier gives 750 permil after truncation.
HEAL_COEFFICIENT = 1667

# Garb of the Possessed's Ultra Ripping Twister action and C. Ability icon.
DONOR_SKILL = 1040221
ACTION_TEMPLATE = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/004/model/021.d': 'character/004/model/097.d',
    'character/004/pfb_ch004_021.a': 'character/004/pfb_ch004_097.a',
    'data/character/3d/004/dat_asset_character_004021.a': 'data/character/3d/004/dat_asset_character_004097.a',
    'data/costume/3d/dat_asset_costume_panel_render_environment_0004021.a':
        'data/costume/3d/dat_asset_costume_panel_render_environment_0004097.a',
    'data/costume/ui/dat_ui_asset_costume0004021.a': 'data/costume/ui/dat_ui_asset_costume0004097.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0004021.a':
        'data/costume/ui/detail/dat_ui_asset_costume_detail0004097.a',
    f'sprites/ability/img_thumb_ability_unique_{DONOR_SKILL}.a': f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    heal, hp_gain, enliven, fire, earth, water = (SKILL * 10 + i for i in range(1, 7))
    buffs = ((fire, FIRE_RESIST_UP), (earth, EARTH_RESIST_UP), (water, WATER_RESIST_UP))
    effects = ((heal, DAMAGE_OR_HEAL), (hp_gain, STATUS_CHANGE), (enliven, STATUS_CHANGE),
               *((effect, BUFF_DEBUFF) for effect, _ in buffs))

    phys_def, mag_def, healing, duration, duration_details = (SQUAD_MORALE * 10 + i for i in range(1, 6))
    passive_groups = [
        (1, 4, phys_def),
        (1, 5, mag_def),
        (1, 6, healing),
    ]
    # Match Lunar Tear Hairpin: 16 increases duration, 17 increases extension.
    # Two duration-related lines share one text entry, as in the native passive.
    passive_groups.extend((kind, detail, duration if (kind, detail) == (16, 1) else duration_details)
                          for kind in (16, 17) for detail in DURATION_DETAILS)
    passive_levels = ((phys_def, 100, 200, DEFENSE_TEXT), (mag_def, 100, 200, 0),
                      (healing, 100, 200, HEAL_TEXT), (duration, 200, 400, DURATION_TEXT),
                      (duration_details, 200, 400, 0))

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 3]],
        'm_skill_base': [[SKILL, MAGICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _) in enumerate(effects)],
        'm_skill_effect': [[effect, ALL_ALLIES, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, kind in effects],
        'm_skill_damage_effect': [
            [heal, HEALING, NON_ELEMENTAL, 1, 1, HEAL_COEFFICIENT, HEAL_COEFFICIENT, 0, 0, False],
        ],
        'm_skill_status_change_effect': [[hp_gain, HP_GAIN, 60, 60, 20, 20, 80, 0],
                                         [enliven, ENLIVEN, 60, 60, 20, 20, 0, 0]],
        'm_skill_buff_debuff': [[effect, kind, MID, HIGH, 30, 30, 10, 10, False] for effect, kind in buffs],
        # Use One-Winged Angel's icon and category.
        'm_skill_passive': [[SQUAD_MORALE, SQUAD_MORALE, 303, 4, MORALE_TEXT]],
        'm_skill_passive_level': [[SQUAD_MORALE, 1, 1], [SQUAD_MORALE, 2, 10]],
        'm_skill_passive_effect_group': [
            [SQUAD_MORALE, i, kind, detail, effect, 0]
            for i, (kind, detail, effect) in enumerate(passive_groups)
        ],
        'm_skill_passive_effect_level': [
            [effect, level, 0, value, 0, 1, text, 0, 0, 0, 0] for effect, low, high, text in passive_levels
            for level, value in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    name = 'Ultra Field Triage'
    return {
        'm_skill_base': {SKILL_TEXT: name, BATTLE_TEXT: name},
        'm_skill_passive': {MORALE_TEXT: 'Squad Morale'},
        'm_skill_passive_effect_level': {
            DEFENSE_TEXT: 'Phys. & Mag. Defense +{1}%',
            HEAL_TEXT: 'Healing Pot. +{1}%',
            DURATION_TEXT: ('Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%\n'
                            'Buff/Debuff (Stats/Pot./Res.) Effect Duration Extension +{1}%'),
        },
    }

