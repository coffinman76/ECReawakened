"""Angeal's standalone SOLDIER 1st Class (White Wing) outfit and abilities."""

PACK_ID = 'angeal-soldier-first-class-white-wing'
TITLE = 'SOLDIER 1st Class (White Wing)'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 56099, 56001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001976, 1056099, 160301001976
TEXT = 102000000000000 + COSTUME
REWARD_TEMPLATE = 1056001
CONSUMPTION = 200000210001
RARITY = 5

HP_ARCANUM_ALL_ALLIES, WHITE_WINGED_HONOR = 11103, 5609901
R_ABILITIES = (HP_ARCANUM_ALL_ALLIES, WHITE_WINGED_HONOR, 45, 10)
SKILL = 1560991
SKILL_NAME = 'Ultra Wings of Pride'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
HONOR_TEXT = 542000000000000 + WHITE_WINGED_HONOR
DEFENSE_TEXT, RESIST_TEXT, HP_TEXT = (545000560990101 + i for i in range(3))

SINGLE_ENEMY, ALL_ALLIES, SELF = 1, 4, 5
DAMAGE, BUFF_DEBUFF, STATUS_CHANGE = 1, 3, 5
PHYSICAL, NON_ELEMENTAL = 1, 1
PROVOKE = 2
PDEF_UP, MDEF_UP = 2, 4
FIRE_RESIST_UP, ICE_RESIST_UP, LIGHTNING_RESIST_UP, WATER_RESIST_UP = 11, 13, 15, 19
MID, HIGH = 2, 3

# Greatsword of the Worthy's Shield of the Mighty++ action and Ultra icon.
DONOR_SKILL = 15601904
DONOR_ICON = 'sprites/ability/img_thumb_ability_unique_15601901_ultra.a'
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/056/model/001.d': 'character/056/model/099.d',
    'character/056/pfb_ch056_001.a': 'character/056/pfb_ch056_099.a',
    'data/character/3d/056/dat_asset_character_056001.a': 'data/character/3d/056/dat_asset_character_056099.a',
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
    damage, provoke, pdef, mdef, ice, fire, lightning, water = (SKILL * 10 + i for i in range(1, 9))
    buffs = (
        (pdef, PDEF_UP), (mdef, MDEF_UP), (ice, ICE_RESIST_UP), (fire, FIRE_RESIST_UP),
        (lightning, LIGHTNING_RESIST_UP), (water, WATER_RESIST_UP),
    )
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE),
        (provoke, SELF, STATUS_CHANGE),
        *((effect, ALL_ALLIES, BUFF_DEBUFF) for effect, _ in buffs),
    )
    # These rows use the native 1-point scales of Bahamut's Protection,
    # Dragon King's Mask, and Garish Stand with the same value fields and scopes.
    passive = [
        (1, 4, 100, 200, True, 0, DEFENSE_TEXT),
        (1, 5, 100, 200, True, 0, 0),
        *((8, detail, 100, 200, False, 0, RESIST_TEXT if detail == 2 else 0) for detail in range(2, 8)),
        (1, 1, 70, 150, True, 1, HP_TEXT),
    ]
    groups, levels = [], []
    for index, (kind, detail, low, high, percentage, party, text) in enumerate(passive):
        effect = WHITE_WINGED_HONOR * 10 + index + 1
        groups.append([WHITE_WINGED_HONOR, index, kind, detail, effect, 0])
        for rank, value in ((1, low), (2, high)):
            flat, percent = (0, value) if percentage else (value, 0)
            levels.append([effect, rank, flat, percent, 0, 1, text, party, 0, 0, 0])
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0] for index, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL, NON_ELEMENTAL, 0, 1, 10000, 10000, 0, 0, False]],
        'm_skill_status_change_effect': [[provoke, PROVOKE, 60, 60, 20, 20, 0, 0]],
        'm_skill_buff_debuff': [[effect, kind, MID, HIGH, 30, 30, 10, 10, False] for effect, kind in buffs],
        'm_skill_passive': [[WHITE_WINGED_HONOR, WHITE_WINGED_HONOR, 303, 4, HONOR_TEXT]],
        'm_skill_passive_level': [[WHITE_WINGED_HONOR, 1, 1], [WHITE_WINGED_HONOR, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {HONOR_TEXT: 'White-Winged Honor'},
        'm_skill_passive_effect_level': {
            DEFENSE_TEXT: 'Phys. & Mag. Defense +{1}%',
            RESIST_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Resist. +{0}%',
            HP_TEXT: "All allies' HP +{1}%",
        },
    }
