"""Yuffie's standalone WRO Scout Attire outfit and Global battle data."""

PACK_ID = 'yuffie-wro-scout-attire'
TITLE = 'WRO Scout Attire'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 6098, 6001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001968, 1006098, 160301001968
REWARD_TEMPLATE = 1006002
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

FIRST_CURRENT_ASSET_REVISION = 5
BOOST_WATER_ALLIES, BOOST_ABILITY_POT_ALLIES, WRO_RECON_MASTERY = 20608, 62201, 609801
R_ABILITIES = (BOOST_ABILITY_POT_ALLIES, WRO_RECON_MASTERY, 15, 10)
SKILL = 1060981
SKILL_NAME = 'Ultra Cerberus Blitz'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + WRO_RECON_MASTERY
STANCE_TEXT, ELEMENT_TEXT, HP_TEXT = (545000060980101 + i for i in range(3))

SINGLE_ENEMY, ALL_ENEMIES = 1, 2
DAMAGE, STATUS_CONDITION = 1, 2
MAGICAL, NON_ELEMENTAL, WATER = 2, 1, 6
TORPOR = 43
SINGLE_TARGET_WATER_DAMAGE_RECEIVED_UP, ALL_TARGET_WATER_DAMAGE_RECEIVED_UP = 39, 40
ONE_WINGED_ANGEL_ICON = 303

# Bahamut Cutter supplies the native animation and Ultra icon.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10602804.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_10602801_ultra.a'
ICON_UI_TEMPLATE = 'data/ability/ui/dat_ui_asset_ab10602804.a'
ICON = f'sprites/ability/img_thumb_ability_unique_{SKILL}.a'
ICON_UI = f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a'

# The Water revisions carry their own Crescent Sickle timeline.
TIMELINE_TEMPLATE = 'character/006/battle/action/weaponskill/ssr/wp_0007_none.d'
TIMELINE = 'character/006/battle/action/weaponskill/ssr/wp_6098_watr.d'
LEGACY_ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10600704.a'
WATER_EFFECT = 'effect/battle/common/weaponskill.d'
REMAP_ACTION_DEPENDENCIES = True
REMAP_ACTION_TEMPLATE = LEGACY_ACTION_TEMPLATE
SUPPLEMENTAL_DEPENDENCIES = {TIMELINE_TEMPLATE: (WATER_EFFECT,), LEGACY_ACTION_TEMPLATE: (WATER_EFFECT,)}

_APPEARANCE = {
    'character/006/model/001.d': 'character/006/model/098.d',
    'character/006/pfb_ch006_001.a': 'character/006/pfb_ch006_098.a',
    'data/character/3d/006/dat_asset_character_006001.a': 'data/character/3d/006/dat_asset_character_006098.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
}
_PLAN = {**_APPEARANCE, ICON_TEMPLATE: ICON, ICON_UI_TEMPLATE: ICON_UI}
LEGACY_ASSET_PLAN = {
    **_APPEARANCE,
    TIMELINE_TEMPLATE: TIMELINE,
    'sprites/ability/img_thumb_ability_unique_10600801_ultra.a': ICON,
    'data/ability/ui/dat_ui_asset_ab10600804.a': ICON_UI,
    LEGACY_ACTION_TEMPLATE: ACTION_NAME,
}


def _ability_rows(legacy=False):
    element, uses = (WATER, 2) if legacy else (NON_ELEMENTAL, 1)
    damage, condition, area_condition = (SKILL * 10 + i for i in range(1, 4))
    if legacy:
        effects = (
            (damage, SINGLE_ENEMY, DAMAGE),
            (condition, SINGLE_ENEMY, STATUS_CONDITION),
            (area_condition, ALL_ENEMIES, STATUS_CONDITION),
        )
        conditions = [
            [condition, SINGLE_TARGET_WATER_DAMAGE_RECEIVED_UP, 60, 60, 60, 60, False, 500],
            [area_condition, ALL_TARGET_WATER_DAMAGE_RECEIVED_UP, 60, 60, 60, 60, False, 500],
        ]
        passives = (
            (23, 0, 100, 200, 6, 2, STANCE_TEXT),
            (2, WATER, 150, 300, 0, 1, ELEMENT_TEXT),
        )
    else:
        effects = ((damage, SINGLE_ENEMY, DAMAGE), (condition, ALL_ENEMIES, STATUS_CONDITION))
        conditions = [[condition, TORPOR, 8, 8, 0, 0, False, 500]]
        # Classic Dress's Maiden's Grace (64001) uses the six original elements and wearer HP.
        passives = tuple((2, detail, 150, 300, 0, 1, ELEMENT_TEXT if detail == 2 else 0)
                         for detail in range(2, 8))
    passives += ((1, 1, 70, 150, 0, 1, HP_TEXT),)

    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = WRO_RECON_MASTERY * 10 + index + 1
        groups.append([WRO_RECON_MASTERY, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, uses]],
        'm_skill_base': [[SKILL, MAGICAL, element, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, element, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': conditions,
        'm_skill_passive': [[WRO_RECON_MASTERY, WRO_RECON_MASTERY, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[WRO_RECON_MASTERY, 1, 1], [WRO_RECON_MASTERY, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts(legacy=False):
    elements = 'Water' if legacy else 'Fire/Ice/Lightning/Earth/Water/Wind'
    details = {ELEMENT_TEXT: f'{elements} Ability Dmg. +{{1}}%', HP_TEXT: 'HP +{1}%'}
    if legacy:
        details[STANCE_TEXT] = 'Attack Stance Cmd. Gauge Max.: Mag. Ability Dmg. +{1}%'
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {MASTERY_TEXT: 'WRO Recon Mastery'},
        'm_skill_passive_effect_level': details,
    }


def gameplay_for_revision(revision):
    legacy = revision < FIRST_CURRENT_ASSET_REVISION
    abilities = (BOOST_WATER_ALLIES, *R_ABILITIES[1:]) if legacy else R_ABILITIES
    return abilities, _ability_rows(legacy), _ability_texts(legacy)
