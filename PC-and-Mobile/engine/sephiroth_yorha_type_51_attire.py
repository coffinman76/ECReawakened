"""Young Sephiroth's standalone YoRHa Type-51 Attire and Global battle data."""

PACK_ID = 'sephiroth-yorha-type-51-attire'
TITLE = 'YoRHa Type-51 Attire'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 49098, 49008
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001973, 1049098, 160301001973
REWARD_TEMPLATE = 1049002
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_ELEM_POT_ARCANUM_ALL_ALLIES, COMBAT_LOGIC = 60801, 4909801
R_ABILITIES = (BOOST_ELEM_POT_ARCANUM_ALL_ALLIES, COMBAT_LOGIC, 45, 10)
SKILL = 1490981
SKILL_NAME = 'Ultra Type-51 Protocol'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
COMBAT_LOGIC_TEXT = 542000000000000 + COMBAT_LOGIC
STANCE_TEXT, ELEMENT_TEXT, HP_TEXT = (54500490980101 + i for i in range(3))

ALL_ENEMIES, ALL_ALLIES = 2, 4
DAMAGE, BUFF_DEBUFF, STATUS_CHANGE = 1, 3, 5
PHYSICAL_AND_MAGICAL, NON_ELEMENTAL = 3, 1
MID, HIGH = 2, 3
EARTH_DAMAGE_UP, WIND_DAMAGE_UP, FIRE_DAMAGE_UP = 33, 37, 27
AMP_EARTH, AMP_WIND, AMP_FIRE, EXPLOIT_WEAKNESS = 17, 19, 14, 11
ONE_WINGED_ANGEL_ICON = 303

# Blade of the Worthy's highest-overboost action and Ultra icon.
DONOR_SKILL = 14903004
DONOR_ICON = 'sprites/ability/img_thumb_ability_unique_14903001_ultra.a'
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/049/model/008.d': 'character/049/model/098.d',
    'character/049/pfb_ch049_008.a': 'character/049/pfb_ch049_098.a',
    'data/character/3d/049/dat_asset_character_049008.a': 'data/character/3d/049/dat_asset_character_049098.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    DONOR_ICON: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, earth, wind, fire, amp_earth, amp_wind, amp_fire, weakness = (
        SKILL * 10 + i for i in range(1, 9)
    )
    buffs = ((earth, EARTH_DAMAGE_UP), (wind, WIND_DAMAGE_UP), (fire, FIRE_DAMAGE_UP))
    amps = ((amp_earth, AMP_EARTH), (amp_wind, AMP_WIND), (amp_fire, AMP_FIRE))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE),
        *((effect, ALL_ALLIES, BUFF_DEBUFF) for effect, _ in buffs),
        *((effect, ALL_ALLIES, STATUS_CHANGE) for effect, _ in amps),
        (weakness, ALL_ALLIES, STATUS_CHANGE),
    )
    # Native 1- and 10-point tiers for Savior's Creed, Maiden's Grace and Windspell Arcanum (HP+).
    passives = (
        (22, 0, 100, 200, 6, 2, STANCE_TEXT),
        (23, 0, 100, 200, 6, 2, 0),
        *((2, element, 150, 300, 0, 1, ELEMENT_TEXT if element == 2 else 0) for element in range(2, 8)),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = COMBAT_LOGIC * 10 + index + 1
        groups.append([COMBAT_LOGIC, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL_AND_MAGICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT,
                          0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0] for index, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [
            [damage, PHYSICAL_AND_MAGICAL, NON_ELEMENTAL, 0, 1, 20000, 20000, 0, 0, False],
        ],
        'm_skill_buff_debuff': [[effect, kind, MID, HIGH, 40, 40, 10, 10, False] for effect, kind in buffs],
        'm_skill_status_change_effect': [
            *([effect, kind, 60, 60, 20, 20, 250, 1] for effect, kind in amps),
            [weakness, EXPLOIT_WEAKNESS, 60, 60, 60, 60, 300, 0],
        ],
        'm_skill_passive': [[COMBAT_LOGIC, COMBAT_LOGIC, ONE_WINGED_ANGEL_ICON, 4, COMBAT_LOGIC_TEXT]],
        'm_skill_passive_level': [[COMBAT_LOGIC, 1, 1], [COMBAT_LOGIC, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {COMBAT_LOGIC_TEXT: 'Type-51 Combat Logic'},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Own Phys. & Mag. Ability Dmg. +{1}%',
            ELEMENT_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
