"""Yuffie's standalone Summer Orange outfit and Global battle data."""

PACK_ID = 'yuffie-summer-orange'
TITLE = 'Summer Orange'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 6097, 6008
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001967, 1006097, 160301001967
REWARD_TEMPLATE = 1006008
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

FIRST_CURRENT_ASSET_REVISION = 2
BOOST_FIRE_ALLIES, BOOST_WATER_ALLIES, TROPICAL_SUNSHINE = 20208, 20608, 609701
R_ABILITIES = (BOOST_WATER_ALLIES, TROPICAL_SUNSHINE, 15, 10)
SKILL = 1060971
SKILL_NAME = 'Ultra Sun-Soaked Blitz'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + TROPICAL_SUNSHINE
STANCE_TEXT, ELEMENT_TEXT, HP_TEXT = (545000060970101 + i for i in range(3))

SINGLE_ENEMY, ALL_ENEMIES, SELF = 1, 2, 5
DAMAGE, STATUS_CONDITION, BUFF, STATUS_CHANGE = 1, 2, 3, 5
PHYSICAL, MAGICAL, FIRE, WATER = 1, 2, 2, 6
SINGLE_TARGET_FIRE_DAMAGE_RECEIVED_UP, ALL_TARGET_FIRE_DAMAGE_RECEIVED_UP = 31, 32
SINGLE_TARGET_WATER_DAMAGE_RECEIVED_UP, ALL_TARGET_WATER_DAMAGE_RECEIVED_UP = 39, 40
ONE_WINGED_ANGEL_ICON = 303

FIRE_DAMAGE_UP, FIRE_ATB_CONSERVATION = 27, 46
MID, HIGH = 2, 3

# A copy of Crescent Sickle's Water Veil timeline makes revision 2 self-contained.
TIMELINE_TEMPLATE = 'character/006/battle/action/weaponskill/ssr/wp_0007_none.d'
TIMELINE = 'character/006/battle/action/weaponskill/ssr/wp_6097_watr.d'
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10600704.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_10600801_ultra.a'
ICON_UI_TEMPLATE = 'data/ability/ui/dat_ui_asset_ab10600804.a'
ICON = f'sprites/ability/img_thumb_ability_unique_{SKILL}.a'
ICON_UI = f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a'
WATER_EFFECT = 'effect/battle/common/weaponskill.d'
REMAP_ACTION_DEPENDENCIES = True
SUPPLEMENTAL_DEPENDENCIES = {TIMELINE_TEMPLATE: (WATER_EFFECT,), ACTION_TEMPLATE: (WATER_EFFECT,)}

_APPEARANCE = {
    'character/006/model/008.d': 'character/006/model/097.d',
    'character/006/pfb_ch006_008.a': 'character/006/pfb_ch006_097.a',
    'data/character/3d/006/dat_asset_character_006008.a': 'data/character/3d/006/dat_asset_character_006097.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
}
_PLAN = {**_APPEARANCE, TIMELINE_TEMPLATE: TIMELINE, ICON_TEMPLATE: ICON, ICON_UI_TEMPLATE: ICON_UI}
LEGACY_ASSET_PLAN = {
    **_APPEARANCE,
    'sprites/ability/img_thumb_ability_unique_10602601_ultra.a': ICON,
    'data/ability/ui/dat_ui_asset_ab10602604.a': ICON_UI,
    'data/ability/action/character/active/weapon/dat_action_asset_ab_act10604604.a': ACTION_NAME,
}


def _ability_rows(legacy=False):
    attack, element, stance = (PHYSICAL, FIRE, 22) if legacy else (MAGICAL, WATER, 23)
    received = ((SINGLE_TARGET_FIRE_DAMAGE_RECEIVED_UP, ALL_TARGET_FIRE_DAMAGE_RECEIVED_UP) if legacy
                else (SINGLE_TARGET_WATER_DAMAGE_RECEIVED_UP, ALL_TARGET_WATER_DAMAGE_RECEIVED_UP))
    damage, single_received, all_received, conservation, fire_up = (SKILL * 10 + i for i in range(1, 6))
    effects = [
        (damage, SINGLE_ENEMY, DAMAGE),
        (single_received, SINGLE_ENEMY, STATUS_CONDITION),
        (all_received, ALL_ENEMIES, STATUS_CONDITION),
    ]
    if legacy:
        effects.extend(((conservation, SELF, STATUS_CHANGE), (fire_up, SELF, BUFF)))
    # Elegant Glimmer supplies the magical stance scaling and My Way the Water and HP scaling.
    passives = (
        (stance, 0, 100, 200, 6, 2, STANCE_TEXT),
        (2, element, 150, 300, 0, 1, ELEMENT_TEXT),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    groups, levels = [], []
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = TROPICAL_SUNSHINE * 10 + index + 1
        groups.append([TROPICAL_SUNSHINE, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, trigger, filter_group, text, 0, 0, 0, 0])

    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, attack, element, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, attack, element, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [single_received, received[0], 60, 60, 60, 60, False, 500],
            [all_received, received[1], 60, 60, 60, 60, False, 500],
        ],
        'm_skill_passive': [[TROPICAL_SUNSHINE, TROPICAL_SUNSHINE, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[TROPICAL_SUNSHINE, 1, 1], [TROPICAL_SUNSHINE, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }
    if legacy:
        rows['m_skill_status_change_effect'] = [[conservation, FIRE_ATB_CONSERVATION, 30, 30, 10, 10, 1, 0]]
        rows['m_skill_buff_debuff'] = [[fire_up, FIRE_DAMAGE_UP, MID, HIGH, 40, 40, 10, 10, False]]
    return rows


def _ability_texts(legacy=False):
    damage, element = ('Phys.', 'Fire') if legacy else ('Mag.', 'Water')
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {MASTERY_TEXT: 'Tropical Sunshine'},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: f'Attack Stance Cmd. Gauge Max.: {damage} Ability Dmg. +{{1}}%',
            ELEMENT_TEXT: f'{element} Ability Dmg. +{{1}}%',
            HP_TEXT: 'HP +{1}%',
        },
    }


def gameplay_for_revision(revision):
    legacy = revision < FIRST_CURRENT_ASSET_REVISION
    abilities = (BOOST_FIRE_ALLIES, *R_ABILITIES[1:]) if legacy else R_ABILITIES
    return abilities, _ability_rows(legacy), _ability_texts(legacy)
