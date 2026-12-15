"""Angeal's standalone Phantom Guardian outfit and Global ability data."""

PACK_ID = 'angeal-phantom-guardian'
TITLE = 'Phantom Guardian'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 56098, 56001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001970, 1056098, 160301001970
REWARD_TEMPLATE = 1056001
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

HP_ARCANUM_ALL_ALLIES, PHANTOM_RESOLVE = 11103, 5609801
R_ABILITIES = (HP_ARCANUM_ALL_ALLIES, PHANTOM_RESOLVE, 45, 10)
SKILL = 1560981
SKILL_NAME = "Ultra Guardian's Will"
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
RESOLVE_TEXT = 542000000000000 + PHANTOM_RESOLVE
DEFENSE_TEXT, RESIST_TEXT, HP_TEXT = (545000560980101 + i for i in range(3))

SINGLE_ENEMY, SELF, OTHER_ALLIES = 1, 5, 6
DAMAGE, BUFF_DEBUFF, STATUS_CHANGE = 1, 3, 5
PHYSICAL, NON_ELEMENTAL = 1, 1
PDEF_UP, MDEF_UP = 2, 4
PROVOKE, VEIL = 2, 6
HIGH = 3
ONE_WINGED_ANGEL_ICON = 303

# Orchard Shovel's fully upgraded action and Ultra icon.
DONOR_SKILL = 15601104
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_15601101_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/056/model/001.d': 'character/056/model/098.d',
    'character/056/pfb_ch056_001.a': 'character/056/pfb_ch056_098.a',
    'data/character/3d/056/dat_asset_character_056001.a': 'data/character/3d/056/dat_asset_character_056098.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, provoke, pdef, mdef, self_veil, ally_veil = (SKILL * 10 + i for i in range(1, 7))
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE),
        (provoke, SELF, STATUS_CHANGE),
        (pdef, SELF, BUFF_DEBUFF),
        (mdef, SELF, BUFF_DEBUFF),
        (self_veil, SELF, STATUS_CHANGE),
        (ally_veil, OTHER_ALLIES, STATUS_CHANGE),
    )
    # Match the wearer-only defense, resistance, and HP curves of Bahamut's
    # Protection, Dragon King's Mask, and My Way, respectively.
    passives = (
        (1, 4, 100, 200, True, DEFENSE_TEXT),
        (1, 5, 100, 200, True, 0),
        *((8, detail, 100, 200, False, RESIST_TEXT if detail == 2 else 0) for detail in range(2, 8)),
        (1, 1, 70, 150, True, HP_TEXT),
    )
    groups, levels = [], []
    for index, (kind, detail, low, high, percentage, text) in enumerate(passives):
        effect = PHANTOM_RESOLVE * 10 + index + 1
        groups.append([PHANTOM_RESOLVE, index, kind, detail, effect, 0])
        for rank, value in ((1, low), (2, high)):
            flat, percent = (0, value) if percentage else (value, 0)
            levels.append([effect, rank, flat, percent, 0, 1, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 3, 3]],
        'm_skill_base': [[SKILL, PHYSICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0] for index, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL, NON_ELEMENTAL, 0, 1, 10000, 10000, 0, 0, False]],
        'm_skill_buff_debuff': [
            [pdef, PDEF_UP, HIGH, HIGH, 30, 30, 10, 10, False],
            [mdef, MDEF_UP, HIGH, HIGH, 30, 30, 10, 10, False],
        ],
        'm_skill_status_change_effect': [
            [provoke, PROVOKE, 60, 60, 20, 20, 0, 0],
            [self_veil, VEIL, 40, 40, 10, 10, 120, 0],
            [ally_veil, VEIL, 40, 40, 10, 10, 50, 0],
        ],
        'm_skill_passive': [[PHANTOM_RESOLVE, PHANTOM_RESOLVE, ONE_WINGED_ANGEL_ICON, 4, RESOLVE_TEXT]],
        'm_skill_passive_level': [[PHANTOM_RESOLVE, 1, 1], [PHANTOM_RESOLVE, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {RESOLVE_TEXT: 'Phantom Resolve'},
        'm_skill_passive_effect_level': {
            DEFENSE_TEXT: 'Phys. & Mag. Defense +{1}%',
            RESIST_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Resist. +{0}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
