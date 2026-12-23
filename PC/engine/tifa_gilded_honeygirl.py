"""Tifa's Gilded Honeygirl for the Global Gear Exchange."""

PACK_ID = 'tifa-gilded-honeygirl'
TITLE = 'Gilded Honeygirl'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 100 * 1024 * 1024

COSTUME, BASE = 3092, 3020
PANEL_RENDER_ENVIRONMENT = 3006  # Feather Style pose and party card background.
SHOP_ITEM, REWARD, REWARD_SET = 301001941, 1003092, 160301001941
REWARD_TEMPLATE = 1003020
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_LIGHTNING_ALLIES, STINGING_GLIMMER = 20408, 309201
R_ABILITIES = (BOOST_LIGHTNING_ALLIES, STINGING_GLIMMER, 15, 10)
SKILL = 1030921
SKILL_NAME = 'Ultra Hornet Barrage'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + STINGING_GLIMMER
STANCE_TEXT, LIGHTNING_TEXT, HP_TEXT = (545000030920101 + i for i in range(3))

ALL_ENEMIES, SELF = 2, 5
PHYSICAL, LIGHTNING = 1, 4
DAMAGE, BUFF_DEBUFF, STATUS_CHANGE, ATB_GAIN = 1, 3, 5, 16
LIGHTNING_RESIST_DOWN, LIGHTNING_DAMAGE_BONUS = 16, 28
MID, HIGH = 2, 3
ALWAYS, FIRST_USE = 1, 16
ONE_WINGED_ANGEL_ICON = 303

# Black Cat's Paws uses the tier 04 action and UI with the shared area Thundara Surge Ultra sprite.
DONOR_SKILL = 10303604
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_area_thundara_surge_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'
_PLAN = {
    'character/003/model/020.d': 'character/003/model/092.d',
    'character/003/pfb_ch003_020.a': 'character/003/pfb_ch003_092.a',
    'data/character/3d/003/dat_asset_character_003020.a': 'data/character/3d/003/dat_asset_character_003092.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, resist, boost, atb = (SKILL * 10 + i for i in range(1, 5))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE, ALWAYS),
        (resist, ALL_ENEMIES, BUFF_DEBUFF, ALWAYS),
        (boost, SELF, STATUS_CHANGE, ALWAYS),
        (atb, SELF, ATB_GAIN, FIRST_USE),
    )
    # Savior's Creed groups its two full-gauge effects under a single description.
    passives = (
        (2, LIGHTNING, 150, 300, 0, 1, LIGHTNING_TEXT),
        (22, 0, 100, 200, 6, 2, STANCE_TEXT),
        (23, 0, 100, 200, 6, 2, 0),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = STINGING_GLIMMER * 10 + index + 1
        groups.append([STINGING_GLIMMER, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, LIGHTNING, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _, _) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, 1000, 1000, trigger, 0, 0, False, 0, 0]
            for effect, target, kind, trigger in effects
        ],
        'm_skill_damage_effect': [[damage, PHYSICAL, LIGHTNING, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_buff_debuff': [
            [resist, LIGHTNING_RESIST_DOWN, MID, HIGH, 30, 30, 10, 10, False],
        ],
        'm_skill_status_change_effect': [[boost, LIGHTNING_DAMAGE_BONUS, 60, 60, 20, 20, 300, 0]],
        'm_skill_atb_change_effect': [[atb, 1, 3]],
        'm_skill_passive': [[STINGING_GLIMMER, STINGING_GLIMMER, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[STINGING_GLIMMER, 1, 1], [STINGING_GLIMMER, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Hornet\nBarrage'},
        'm_skill_passive': {MASTERY_TEXT: 'Stinging Glimmer'},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Own Phys. & Mag. Ability Dmg. +{1}%',
            LIGHTNING_TEXT: 'Lightning Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
