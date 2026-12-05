
"""PC test definition for Matt's Tactical Operator Armor."""

PACK_ID = 'matt-tactical-operator-armor'
TITLE = 'Tactical Operator Armor'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 51099, 51005
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001979, 1051099, 160301001979
TEXT = 102000000000000 + COSTUME
REWARD_TEMPLATE = 1051005
CONSUMPTION = 200000210001
RARITY = 5

ULTIMATE_AWAKENING, FIELD_STRATEGIST = 66601, 5109901
R_ABILITIES = (ULTIMATE_AWAKENING, FIELD_STRATEGIST, 20, 10)
SKILL = 1510991
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
STRATEGIST_TEXT = 542000000000000 + FIELD_STRATEGIST
HP_TEXT, DEFENSE_TEXT = 545000510990101, 545000510990102

MAGICAL, NON_ELEMENTAL, HEALING = 2, 1, 4
ALL_ALLIES = 4
DAMAGE_OR_HEAL, BUFF_DEBUFF, STATUS_CHANGE = 1, 3, 5
HP_GAIN, ENLIVEN = 10, 52
ICE_RESIST_UP, WIND_RESIST_UP, LIGHTNING_RESIST_UP = 13, 21, 15
MID, HIGH = 2, 3
# The client's 450-permil healing multiplier gives 750 permil after truncation.
HEAL_COEFFICIENT = 1667

DONOR_SKILL = 15101104
DONOR_ICON = 'sprites/ability/img_thumb_ability_unique_15101101_ultra.a'
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/051/model/005.d': 'character/051/model/099.d',
    'character/051/pfb_ch051_005.a': 'character/051/pfb_ch051_099.a',
    'data/character/3d/051/dat_asset_character_051005.a': 'data/character/3d/051/dat_asset_character_051099.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a':
        f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    DONOR_ICON: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    heal, hp_gain, enliven, ice, wind, lightning = (SKILL * 10 + i for i in range(1, 7))
    buffs = ((ice, ICE_RESIST_UP), (wind, WIND_RESIST_UP), (lightning, LIGHTNING_RESIST_UP))
    effects = ((heal, DAMAGE_OR_HEAL), (hp_gain, STATUS_CHANGE), (enliven, STATUS_CHANGE),
               *((effect, BUFF_DEBUFF) for effect, _ in buffs))
    hp, phys_def, mag_def = (FIELD_STRATEGIST * 10 + i for i in range(1, 4))
    # Garish Stand's party-wide stat entries and 1-point values.
    passive = ((1, hp, 70, 150, HP_TEXT), (4, phys_def, 50, 100, DEFENSE_TEXT),
               (5, mag_def, 50, 100, 0))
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
        'm_skill_passive': [[FIELD_STRATEGIST, FIELD_STRATEGIST, 303, 4, STRATEGIST_TEXT]],
        'm_skill_passive_level': [[FIELD_STRATEGIST, 1, 1], [FIELD_STRATEGIST, 2, 10]],
        'm_skill_passive_effect_group': [[FIELD_STRATEGIST, i, 1, stat, effect, 0]
                                         for i, (stat, effect, _, _, _) in enumerate(passive)],
        'm_skill_passive_effect_level': [
            [effect, level, 0, value, 0, 1, text, 1, 0, 0, 0] for _, effect, low, high, text in passive
            for level, value in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    name = 'Ultra Tactical Formation'
    return {
        'm_skill_base': {SKILL_TEXT: name, BATTLE_TEXT: name},
        'm_skill_passive': {STRATEGIST_TEXT: 'Field Strategist'},
        'm_skill_passive_effect_level': {
            HP_TEXT: "All allies' HP +{1}%",
            DEFENSE_TEXT: "All allies' Phys. & Mag. Defense +{1}%",
        },
    }

