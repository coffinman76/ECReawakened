"""Tifa's Avalanche Sapper Gear for the Global Gear Exchange."""

PACK_ID = 'tifa-avalanche-sapper-gear'
TITLE = 'Avalanche Sapper Gear'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 100 * 1024 * 1024

COSTUME, BASE = 3093, 3020
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001942, 1003093, 160301001942
REWARD_TEMPLATE = 1003020
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_FIRE_ALLIES, SPARK_OF_AVALANCHE = 20208, 309301
R_ABILITIES = (BOOST_FIRE_ALLIES, SPARK_OF_AVALANCHE, 15, 10)
SKILL = 1030931
SKILL_NAME = 'Ultra Blasting Charge'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + SPARK_OF_AVALANCHE
STANCE_TEXT, FIRE_TEXT, HP_TEXT = (545000030930101 + i for i in range(3))

SINGLE_ENEMY, SELF = 1, 5
PHYSICAL, FIRE = 1, 2
DAMAGE, STATUS_CONDITION, STATUS_CHANGE, ATB_GAIN = 1, 2, 5, 16
SINGLE_TARGET_FIRE_DAMAGE_RECEIVED_UP, FIRE_WEAPON_BOOST = 31, 36
ALWAYS, ON_DEFEAT = 1, 15
ONE_WINGED_ANGEL_ICON = 303

# Festive Gloves uses the tier 04 action and UI with the tier 01 Ultra sprite.
DONOR_SKILL = 10305304
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_10305301_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'
_PLAN = {
    'character/003/model/020.d': 'character/003/model/093.d',
    'character/003/pfb_ch003_020.a': 'character/003/pfb_ch003_093.a',
    'data/character/3d/003/dat_asset_character_003020.a': 'data/character/3d/003/dat_asset_character_003093.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, boost, atb = (SKILL * 10 + i for i in range(1, 5))
    # Use Erdrick's Sword Club defeat trigger, with a two-bar refund for Tifa alone.
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE, ALWAYS),
        (received, SINGLE_ENEMY, STATUS_CONDITION, ALWAYS),
        (boost, SELF, STATUS_CHANGE, ALWAYS),
        (atb, SELF, ATB_GAIN, ON_DEFEAT),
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
        effect = SPARK_OF_AVALANCHE * 10 + index + 1
        groups.append([SPARK_OF_AVALANCHE, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, FIRE, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _, _) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, 1000, 1000, trigger, 0, 0, False, 0, 0]
            for effect, target, kind, trigger in effects
        ],
        'm_skill_damage_effect': [[damage, PHYSICAL, FIRE, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [received, SINGLE_TARGET_FIRE_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_status_change_effect': [[boost, FIRE_WEAPON_BOOST, 60, 60, 20, 20, 300, 0]],
        'm_skill_atb_change_effect': [[atb, 1, 2]],
        'm_skill_passive': [[SPARK_OF_AVALANCHE, SPARK_OF_AVALANCHE, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[SPARK_OF_AVALANCHE, 1, 1], [SPARK_OF_AVALANCHE, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Blasting\nCharge'},
        'm_skill_passive': {MASTERY_TEXT: 'Spark of Avalanche'},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Own Phys. & Mag. Ability Dmg. +{1}%',
            FIRE_TEXT: 'Fire Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
