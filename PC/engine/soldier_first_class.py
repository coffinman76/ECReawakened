"""Cloud's SOLDIER 1st Class for the Global Gear Exchange."""

PACK_ID = 'cloud-soldier-first-class'
TITLE = 'SOLDIER 1st Class'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 110 * 1024 * 1024

COSTUME, BASE = 1093, 1001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001956, 1001093, 160301001956
REWARD_TEMPLATE = 1001002  # Cloud's default outfit has no exchange reward.
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_PATK_ALL_ALLIES, SOLDIERS_HONOR = 11201, 109301
R_ABILITIES = (BOOST_PATK_ALL_ALLIES, SOLDIERS_HONOR, 15, 10)
SKILL, DONOR_SKILL = 1010931, 10100104
SKILL_NAME = "Hero's Last Stand"
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
HONOR_TEXT = 542000000000000 + SOLDIERS_HONOR
ONE_WINGED_ANGEL_ICON = 303

SINGLE_ENEMY, ALL_ALLIES = 1, 4
PHYSICAL, NON_ELEMENTAL = 1, 1
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, STATUS_CHANGE = 1, 2, 3, 5
SINGLE_TARGET_PHYS_DAMAGE_RECEIVED_UP = 27
PDEF_DOWN, HIGH = 6, 3
PHYS_DAMAGE_BONUS, ENLIVEN, HASTE = 24, 52, 5
HP_CONDITION, SELF = 4, 5

# Buster Sword uses the tier 04 action and UI with the tier 01 Ultra sprite.
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_10100101_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'
_PLAN = {
    'character/001/model/001.d': 'character/001/model/093.d',
    'character/001/pfb_ch001_001.a': 'character/001/pfb_ch001_093.a',
    'data/character/3d/001/dat_asset_character_001001.a': 'data/character/3d/001/dat_asset_character_001093.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, defense, bonus, enliven, haste = (SKILL * 10 + i for i in range(1, 7))
    attacks = ((damage, DAMAGE), (received, STATUS_CONDITION), (defense, BUFF_DEBUFF))
    # The three independent ranges overlap. Cloud's HP gates each party effect.
    thresholds = ((bonus, 750), (enliven, 500), (haste, 250))
    effects = [[effect, SINGLE_ENEMY, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
               for effect, kind in attacks]
    effects.extend([effect, ALL_ALLIES, STATUS_CHANGE, effect, 1000, 1000, HP_CONDITION, effect, SELF, False, 0, 0]
                   for effect, _ in thresholds)

    # Maiden's Grace uses one description across six separate element effects.
    passives = [
        (22, 0, 100, 200, 6, 2, 545000061401201),
        *((2, element, 150, 300, 0, 1, 545000064001101 if element == 2 else 0) for element in range(2, 8)),
        (1, 1, 70, 150, 0, 1, 545000020707301),
    ]
    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = SOLDIERS_HONOR * 10 + index + 1
        groups.append([SOLDIERS_HONOR, index, kind, detail, effect, 0])
        for level, potency in enumerate((low, high), 1):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect[0], 0] for i, effect in enumerate(effects)],
        'm_skill_effect': effects,
        'm_skill_damage_effect': [[damage, PHYSICAL, NON_ELEMENTAL, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [received, SINGLE_TARGET_PHYS_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_buff_debuff': [[defense, PDEF_DOWN, HIGH, HIGH, 30, 30, 10, 10, False]],
        'm_skill_trigger_condition_hp': [[effect, 0, upper] for effect, upper in thresholds],
        'm_skill_status_change_effect': [
            [bonus, PHYS_DAMAGE_BONUS, 40, 40, 10, 10, 300, 0],
            [enliven, ENLIVEN, 40, 40, 10, 10, 0, 0],
            [haste, HASTE, 12, 12, 4, 4, 0, 0],
        ],
        'm_skill_passive': [[SOLDIERS_HONOR, SOLDIERS_HONOR, ONE_WINGED_ANGEL_ICON, 4, HONOR_TEXT]],
        'm_skill_passive_level': [[SOLDIERS_HONOR, 1, 1], [SOLDIERS_HONOR, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: "Hero's\nLast Stand"},
        'm_skill_passive': {HONOR_TEXT: "SOLDIER's Honor"},
    }
