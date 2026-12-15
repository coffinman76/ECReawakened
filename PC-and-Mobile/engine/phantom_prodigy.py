"""Young Sephiroth's standalone Phantom Prodigy outfit and Global ability data."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'sephiroth-phantom-prodigy'
TITLE = 'Phantom Prodigy'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 49097, 49001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001969, 1049097, 160301001969
REWARD_TEMPLATE = 1049002
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_ABILITY_POT_ALL_ALLIES, PHANTOM_MASTERY = 62201, 4909701
R_ABILITIES = (BOOST_ABILITY_POT_ALL_ALLIES, PHANTOM_MASTERY, 15, 10)
SKILL = 1490971
SKILL_NAME = 'Ultra Sword Mastery'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + PHANTOM_MASTERY
STANCE_TEXT, DURATION_TEXT, ELEMENT_TEXT = (54500490970101 + i for i in range(3))

SINGLE_ENEMY, SELF = 1, 5
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, STATUS_CHANGE = 1, 2, 3, 5
PHYSICAL, NON_ELEMENTAL = 1, 1
SINGLE_TARGET_PHYS_DAMAGE_RECEIVED_UP, PDEF_DOWN, HASTE = 27, 6, 5
MID, HIGH = 2, 3
ONE_WINGED_ANGEL_ICON = 303

# Glaireid's fully upgraded action and Ultra icon.
DONOR_SKILL = 14900304
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_14900301_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/049/model/001.d': 'character/049/model/097.d',
    'character/049/pfb_ch049_001.a': 'character/049/pfb_ch049_097.a',
    'data/character/3d/049/dat_asset_character_049001.a': 'data/character/3d/049/dat_asset_character_049097.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, pdef, haste = (SKILL * 10 + i for i in range(1, 5))
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE),
        (received, SINGLE_ENEMY, STATUS_CONDITION),
        (pdef, SINGLE_ENEMY, BUFF_DEBUFF),
        (haste, SELF, STATUS_CHANGE),
    )
    stance, duration, silent_duration, element, silent_element = (PHANTOM_MASTERY * 10 + i for i in range(1, 6))
    # Use the physical stance trigger, Lunar Tear Hairpin's complete status set,
    # and Maiden's Grace's six elemental bonuses with wearer-only scope.
    passive_effects = [
        (22, 0, stance),
        *((kind, detail, duration if (kind, detail) == (16, 1) else silent_duration)
          for kind in (16, 17) for detail in DURATION_DETAILS),
        *((2, detail, element if detail == 2 else silent_element) for detail in range(2, 8)),
    ]
    passive_levels = (
        (stance, 100, 200, 6, 2, STANCE_TEXT),
        (duration, 200, 400, 0, 1, DURATION_TEXT),
        (silent_duration, 200, 400, 0, 1, 0),
        (element, 150, 300, 0, 1, ELEMENT_TEXT),
        (silent_element, 150, 300, 0, 1, 0),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL, NON_ELEMENTAL, 0, 1, 10000, 10000, 0, 0, False]],
        'm_skill_status_condition_effect': [[received, SINGLE_TARGET_PHYS_DAMAGE_RECEIVED_UP, 60, 60, 60, 60, False, 500]],
        'm_skill_buff_debuff': [[pdef, PDEF_DOWN, MID, HIGH, 30, 30, 10, 10, False]],
        'm_skill_status_change_effect': [[haste, HASTE, 10, 10, 3, 3, 0, 0]],
        'm_skill_passive': [[PHANTOM_MASTERY, PHANTOM_MASTERY, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[PHANTOM_MASTERY, 1, 1], [PHANTOM_MASTERY, 2, 10]],
        'm_skill_passive_effect_group': [[PHANTOM_MASTERY, i, kind, detail, effect, 0]
                                        for i, (kind, detail, effect) in enumerate(passive_effects)],
        'm_skill_passive_effect_level': [[effect, level, 0, value, trigger, filter_group, text, 0, 0, 0, 0]
                                       for effect, low, high, trigger, filter_group, text in passive_levels
                                       for level, value in ((1, low), (2, high))],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {MASTERY_TEXT: 'Phantom Mastery'},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Phys. Ability Dmg. +{1}%',
            DURATION_TEXT: ('Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%\n'
                            'Buff/Debuff (Stats/Pot./Res.) Effect Duration Extension +{1}%'),
            ELEMENT_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Ability Dmg. +{1}%',
        },
    }
