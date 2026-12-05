"""Galactic Savior Armor's independent Global outfit and combat data."""

PACK_ID = 'glenn-galactic-savior-armor'
TITLE = 'Galactic Savior Armor'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 50099, 50004
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001978, 1050099, 160301001978
TEXT = 102000000000000 + COSTUME
REWARD_TEMPLATE = 1050004
CONSUMPTION = 200000210001
RARITY = 5

ATB_BOOST_ALL_ALLIES, MEDAL_OF_HONOR = 51811, 5009901
R_ABILITIES = (ATB_BOOST_ALL_ALLIES, MEDAL_OF_HONOR, 15, 10)
SKILL = 1500991
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MEDAL_TEXT = 542000000000000 + MEDAL_OF_HONOR
RESIST_TEXT, HP_TEXT, DEFENSE_TEXT = (545000500990101 + i for i in range(3))

ALL_ENEMIES, ALL_ALLIES, SELF = 2, 4, 5
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, STATUS_CHANGE = 1, 2, 3, 5
PHYSICAL, NON_ELEMENTAL = 1, 1
ENFEEBLE, VEIL, PROVOKE = 16, 6, 2
PATK_DOWN, MATK_DOWN, PDEF_UP, MDEF_UP = 5, 7, 2, 4
EXTRA_HIGH = 4

# Pirate's Glaive's Hurricane Strike++ supplies the action and its Ultra icon.
DONOR_SKILL = 15001204
DONOR_ICON = 'sprites/ability/img_thumb_ability_unique_15001201_ultra.a'
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/050/model/004.d': 'character/050/model/099.d',
    'character/050/pfb_ch050_004.a': 'character/050/pfb_ch050_099.a',
    'data/character/3d/050/dat_asset_character_050004.a': 'data/character/3d/050/dat_asset_character_050099.a',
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
    damage, enfeeble, patk, matk, pdef, mdef, veil, provoke = (SKILL * 10 + i for i in range(1, 9))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE),
        (enfeeble, ALL_ENEMIES, STATUS_CONDITION),
        (patk, ALL_ENEMIES, BUFF_DEBUFF),
        (matk, ALL_ENEMIES, BUFF_DEBUFF),
        (pdef, ALL_ALLIES, BUFF_DEBUFF),
        (mdef, ALL_ALLIES, BUFF_DEBUFF),
        (veil, ALL_ALLIES, STATUS_CHANGE),
        (provoke, SELF, STATUS_CHANGE),
    )
    buffs = (
        (patk, PATK_DOWN, 20, True),
        (matk, MATK_DOWN, 20, True),
        (pdef, PDEF_UP, 28, False),
        (mdef, MDEF_UP, 28, False),
    )
    # Dragon King's Mask uses the flat value field for wearer-only elemental resistance.
    passive = [(8, detail, 100, 200, 0, 0, RESIST_TEXT if detail == 2 else 0) for detail in range(2, 8)]
    # Garish Stand uses the percentage field for party HP and both defense stats.
    passive.extend((
        (1, 1, 70, 150, 1, 1, HP_TEXT),
        (1, 4, 50, 100, 1, 1, DEFENSE_TEXT),
        (1, 5, 50, 100, 1, 1, 0),
    ))
    passive_groups, passive_levels = [], []
    for index, (kind, detail, low, high, percent_field, party, text) in enumerate(passive):
        effect = MEDAL_OF_HONOR * 10 + index + 1
        passive_groups.append([MEDAL_OF_HONOR, index, kind, detail, effect, 0])
        for level, value in ((1, low), (2, high)):
            amounts = [0, value] if percent_field else [value, 0]
            passive_levels.append([effect, level, *amounts, 0, 1, text, party, 0, 0, 0])
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 5, 1]],
        'm_skill_base': [[SKILL, PHYSICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0] for index, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL, NON_ELEMENTAL, 0, 1, 10000, 10000, 0, 0, False]],
        'm_skill_status_condition_effect': [[enfeeble, ENFEEBLE, 20, 20, 0, 0, False, 0]],
        'm_skill_buff_debuff': [[effect, kind, EXTRA_HIGH, EXTRA_HIGH, duration, duration, 0, 0, ignore_resist]
                               for effect, kind, duration, ignore_resist in buffs],
        'm_skill_status_change_effect': [
            [veil, VEIL, 34, 34, 10, 10, 150, 0],
            [provoke, PROVOKE, 60, 60, 60, 60, 0, 0],
        ],
        'm_skill_passive': [[MEDAL_OF_HONOR, MEDAL_OF_HONOR, 303, 4, MEDAL_TEXT]],
        'm_skill_passive_level': [[MEDAL_OF_HONOR, 1, 1], [MEDAL_OF_HONOR, 2, 10]],
        'm_skill_passive_effect_group': passive_groups,
        'm_skill_passive_effect_level': passive_levels,
    }


def _ability_texts():
    name = 'Ultra Suppression Pulse'
    return {
        'm_skill_base': {SKILL_TEXT: name, BATTLE_TEXT: name},
        'm_skill_passive': {MEDAL_TEXT: 'Medal of Honor'},
        'm_skill_passive_effect_level': {
            RESIST_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Resist. +{0}%',
            HP_TEXT: "All allies' HP +{1}%",
            DEFENSE_TEXT: "All allies' Phys. & Mag. Defense +{1}%",
        },
    }
