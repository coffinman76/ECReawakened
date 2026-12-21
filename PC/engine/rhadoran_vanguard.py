"""Rhadoran Vanguard for Angeal in the Global Gear Exchange."""

PACK_ID = 'angeal-rhadoran-vanguard'
TITLE = "Rhadoran Vanguard"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 56096, 56005
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001951, 1056096, 160301001951
REWARD_TEMPLATE = 1056005
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_WATER_ALLIES, ISLAND_GARRISON = 20608, 5609601
R_ABILITIES = (BOOST_WATER_ALLIES, ISLAND_GARRISON, 15, 10)
SKILL = 1560961
SKILL_NAME = 'Ultra Archipelago Torrent'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + ISLAND_GARRISON
PDEF_TEXT, MDEF_TEXT, WATER_TEXT, HP_TEXT = (545000560960101 + i for i in range(4))

ALL_ENEMIES, ALL_ALLIES, SELF = 2, 4, 5
DAMAGE, STATUS_CONDITION, STATUS_CHANGE = 1, 2, 5
MAGICAL, WATER = 2, 6
ALL_TARGET_WATER_DAMAGE_RECEIVED_UP = 40
WATER_WEAPON_BOOST, VEIL, HASTE = 40, 6, 5
ALWAYS, FIRST_USE = 1, 16
ONE_WINGED_ANGEL_ICON = 303

# Mythril Slasher supplies the action and Rhad Blade supplies the icon.
DONOR_SKILL, ICON_SKILL = 15601404, 15602304
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_area_watera_surge_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{ICON_SKILL}.a'

_PLAN = {
    'character/056/model/005.d': 'character/056/model/096.d',
    'character/056/pfb_ch056_005.a': 'character/056/pfb_ch056_096.a',
    'data/character/3d/056/dat_asset_character_056005.a': 'data/character/3d/056/dat_asset_character_056096.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, boost, veil, haste = (SKILL * 10 + i for i in range(1, 6))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE, ALWAYS),
        (received, ALL_ENEMIES, STATUS_CONDITION, ALWAYS),
        (boost, ALL_ALLIES, STATUS_CHANGE, ALWAYS),
        (veil, SELF, STATUS_CHANGE, ALWAYS),
        (haste, ALL_ALLIES, STATUS_CHANGE, FIRST_USE),
    )
    passive = ISLAND_GARRISON
    # Kind, stat or element, rank values in permille, description, party flag.
    bonuses = (
        (1, 4, 50, 100, PDEF_TEXT, 1),
        (1, 5, 50, 100, MDEF_TEXT, 1),
        (2, WATER, 70, 150, WATER_TEXT, 0),
        (1, 1, 70, 150, HP_TEXT, 0),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, WATER, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, *_) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, 1000, 1000, trigger, 0, 0, False, 0, 0]
            for effect, target, kind, trigger in effects
        ],
        'm_skill_damage_effect': [[damage, MAGICAL, WATER, 0, 1, 12000, 12000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [received, ALL_TARGET_WATER_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_status_change_effect': [
            [boost, WATER_WEAPON_BOOST, 60, 60, 20, 20, 250, 0],
            [veil, VEIL, 60, 60, 20, 20, 100, 0],
            [haste, HASTE, 15, 15, 5, 5, 0, 0],
        ],
        'm_skill_passive': [[passive, passive, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[passive, 1, 1], [passive, 2, 10]],
        'm_skill_passive_effect_group': [
            [passive, i, kind, detail, passive * 10 + i + 1, 0]
            for i, (kind, detail, *_) in enumerate(bonuses)
        ],
        'm_skill_passive_effect_level': [
            [passive * 10 + i + 1, rank, 0, amount, 0, 1, text, party, 0, 0, 0]
            for i, (_, _, low, high, text, party) in enumerate(bonuses)
            for rank, amount in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Archipelago\nTorrent'},
        'm_skill_passive': {MASTERY_TEXT: 'Island Garrison'},
        'm_skill_passive_effect_level': {
            PDEF_TEXT: "All allies' Phys. Defense +{1}%",
            MDEF_TEXT: "All allies' Mag. Defense +{1}%",
            WATER_TEXT: 'Water Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
