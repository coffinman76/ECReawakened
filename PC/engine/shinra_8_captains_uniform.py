"""Shinra-8 Captain's Uniform for Matt in the Global Gear Exchange."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'matt-shinra-8-captains-uniform'
TITLE = "Shinra-8 Captain's Uniform"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 51098, 51008
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001949, 1051098, 160301001949
REWARD_TEMPLATE = 1051008
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_MATK_ALLIES, DEVOTION_TO_DUTY = 11301, 5109801
R_ABILITIES = (BOOST_MATK_ALLIES, DEVOTION_TO_DUTY, 15, 10)
SKILL, DONOR_SKILL = 1510981, 1510081
SKILL_NAME = 'Ultra All Hands on Deck'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + DEVOTION_TO_DUTY
MAGIC_TEXT, DURATION_TEXT, HP_TEXT = (545000510980101 + i for i in range(3))
ONE_WINGED_ANGEL_ICON = 303

ALL_ENEMIES, ALL_ALLIES = 2, 4
DAMAGE, STATUS_CONDITION, STATUS_CHANGE = 1, 2, 5
MAGICAL, NON_ELEMENTAL = 2, 1
SINGLE_TARGET_MAGIC_DAMAGE_RECEIVED_UP, ALL_TARGET_MAGIC_DAMAGE_RECEIVED_UP = 28, 30
MAGIC_WEAPON_BOOST, MAGIC_ATB_CONSERVATION = 35, 45

# Physician's Hakama supplies the action and icon. The equipment pose comes from Holiday Helper.
ACTION_TEMPLATE = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = f'sprites/ability/img_thumb_ability_unique_{DONOR_SKILL}.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/051/model/008.d': 'character/051/model/098.d',
    'character/051/pfb_ch051_008.a': 'character/051/pfb_ch051_098.a',
    'data/character/3d/051/dat_asset_character_051008.a': 'data/character/3d/051/dat_asset_character_051098.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, single, area, boost, conservation = (SKILL * 10 + i for i in range(1, 6))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE),
        (single, ALL_ENEMIES, STATUS_CONDITION),
        (area, ALL_ENEMIES, STATUS_CONDITION),
        (boost, ALL_ALLIES, STATUS_CHANGE),
        (conservation, ALL_ALLIES, STATUS_CHANGE),
    )
    passive = DEVOTION_TO_DUTY
    magic, duration, silent, hp = (passive * 10 + i for i in range(1, 5))
    # Lunar Tear Hairpin uses a single combined description for all 70 duration modifiers.
    groups = [(23, 0, magic)]
    groups.extend(
        (kind, detail, duration if (kind, detail) == (16, 1) else silent)
        for kind in (16, 17) for detail in DURATION_DETAILS
    )
    groups.append((1, 1, hp))
    levels = (
        (magic, 70, 150, MAGIC_TEXT, 1),
        (duration, 200, 400, DURATION_TEXT, 0),
        (silent, 200, 400, 0, 0),
        (hp, 70, 150, HP_TEXT, 0),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, NON_ELEMENTAL, 0, 1, 10000, 10000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [single, SINGLE_TARGET_MAGIC_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [area, ALL_TARGET_MAGIC_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_status_change_effect': [
            [boost, MAGIC_WEAPON_BOOST, 60, 60, 20, 20, 250, 0],
            [conservation, MAGIC_ATB_CONSERVATION, 12, 12, 3, 3, 1, 0],
        ],
        'm_skill_passive': [[passive, passive, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[passive, 1, 1], [passive, 2, 10]],
        'm_skill_passive_effect_group': [
            [passive, i, kind, detail, effect, 0]
            for i, (kind, detail, effect) in enumerate(groups)
        ],
        'm_skill_passive_effect_level': [
            [effect, rank, 0, amount, 0, 1, text, party, 0, 0, 0]
            for effect, low, high, text, party in levels
            for rank, amount in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra All Hands\non Deck'},
        'm_skill_passive': {MASTERY_TEXT: 'Devotion to Duty'},
        'm_skill_passive_effect_level': {
            MAGIC_TEXT: "All allies' Mag. Ability Dmg. +{1}%",
            DURATION_TEXT: ('Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%\n'
                            'Buff/Debuff (Stats/Pot./Res.) Effect Duration Extension +{1}%'),
            HP_TEXT: 'HP +{1}%',
        },
    }
