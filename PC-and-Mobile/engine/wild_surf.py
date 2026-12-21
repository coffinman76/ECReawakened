"""Cloud's standalone Wild Surf outfit and Global battle data."""

PACK_ID = 'cloud-wild-surf'
TITLE = 'Wild Surf'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 1092, 1004
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001955, 1001092, 160301001955
REWARD_TEMPLATE = 1001004
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_FIRE_ALLIES, COSTA_DEL_SOL_HEAT = 20208, 109201
R_ABILITIES = (BOOST_FIRE_ALLIES, COSTA_DEL_SOL_HEAT, 15, 10)
SKILL = 1010921
SKILL_NAME = 'Ultra Blazing Surf'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + COSTA_DEL_SOL_HEAT
STANCE_TEXT, FIRE_TEXT, HP_TEXT = (545000010920101 + i for i in range(3))

ALL_ENEMIES, SELF = 2, 5
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, STATUS_CHANGE = 1, 2, 3, 5
MAGICAL, FIRE = 2, 2
SINGLE_TARGET_FIRE_DAMAGE_RECEIVED_UP, ALL_TARGET_FIRE_DAMAGE_RECEIVED_UP = 31, 32
FIRE_ATB_CONSERVATION = 46
FIRE_RESIST_DOWN, HIGH = 12, 3
ONE_WINGED_ANGEL_ICON = 303

# Igneous Saber uses the shared Fira Surge A++ sprite.
DONOR_SKILL = 10103204
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_common_area_fira_surge_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'

_PLAN = {
    'character/001/model/004.d': 'character/001/model/092.d',
    'character/001/pfb_ch001_004.a': 'character/001/pfb_ch001_092.a',
    'data/character/3d/001/dat_asset_character_001004.a': 'data/character/3d/001/dat_asset_character_001092.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, single_received, all_received, resist_down, conservation = (SKILL * 10 + i for i in range(1, 6))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE),
        (single_received, ALL_ENEMIES, STATUS_CONDITION),
        (all_received, ALL_ENEMIES, STATUS_CONDITION),
        (resist_down, ALL_ENEMIES, BUFF_DEBUFF),
        (conservation, SELF, STATUS_CHANGE),
    )
    # Summer Frost shows both stance bonuses together. Red Oni Mask supplies the Fire and HP tiers.
    passives = (
        (2, FIRE, 150, 300, 0, 1, FIRE_TEXT),
        (22, 0, 100, 200, 6, 2, STANCE_TEXT),
        (23, 0, 100, 200, 6, 2, 0),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = COSTA_DEL_SOL_HEAT * 10 + index + 1
        groups.append([COSTA_DEL_SOL_HEAT, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, FIRE, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, FIRE, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [single_received, SINGLE_TARGET_FIRE_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [all_received, ALL_TARGET_FIRE_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_buff_debuff': [[resist_down, FIRE_RESIST_DOWN, HIGH, HIGH, 30, 30, 10, 10, False]],
        'm_skill_status_change_effect': [[conservation, FIRE_ATB_CONSERVATION, 20, 20, 8, 8, 1, 0]],
        'm_skill_passive': [[COSTA_DEL_SOL_HEAT, COSTA_DEL_SOL_HEAT, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[COSTA_DEL_SOL_HEAT, 1, 1], [COSTA_DEL_SOL_HEAT, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Blazing\nSurf'},
        'm_skill_passive': {MASTERY_TEXT: 'Costa del Sol Heat'},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Own Phys. & Mag. Ability Dmg. +{1}%',
            FIRE_TEXT: 'Fire Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
