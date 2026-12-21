"""Turks' Bulwark Suit for Angeal in the Global Gear Exchange."""

PACK_ID = 'angeal-turks-bulwark-suit'
TITLE = "Turks' Bulwark Suit"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 56097, 56009
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001952, 1056097, 160301001952
REWARD_TEMPLATE = 1056009
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_FIRE_ALLIES, STRICTLY_BUSINESS = 20208, 5609701
R_ABILITIES = (BOOST_FIRE_ALLIES, STRICTLY_BUSINESS, 15, 10)
SKILL = 1560971
SKILL_NAME = 'Ultra Magma Slam'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + STRICTLY_BUSINESS
DEFENSE_TEXT, FIRE_TEXT, HP_TEXT = (545000560970101 + i for i in range(3))

SINGLE_ENEMY, SELF = 1, 5
DAMAGE, STATUS_CONDITION, STATUS_CHANGE = 1, 2, 5
PHYSICAL, FIRE = 1, 2
PROVOKE, PHYSICAL_RESISTANCE_UP = 2, 8
SINGLE_TARGET_FIRE_DAMAGE_RECEIVED_UP, ENFEEBLE = 31, 16
ONE_WINGED_ANGEL_ICON = 303

# Volcanic Heat's Volcanic Swing++ action and icon.
DONOR_SKILL = 15601504
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_15601501_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'

_PLAN = {
    'character/056/model/009.d': 'character/056/model/097.d',
    'character/056/pfb_ch056_009.a': 'character/056/pfb_ch056_097.a',
    'data/character/3d/056/dat_asset_character_056009.a': 'data/character/3d/056/dat_asset_character_056097.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, provoke, fire_received, enfeeble, resistance = (SKILL * 10 + i for i in range(1, 6))
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE),
        (provoke, SELF, STATUS_CHANGE),
        (fire_received, SINGLE_ENEMY, STATUS_CONDITION),
        (enfeeble, SINGLE_ENEMY, STATUS_CONDITION),
        (resistance, SELF, STATUS_CHANGE),
    )
    # PDEF and MDEF use separate modifiers with a single shared description.
    passive = STRICTLY_BUSINESS
    bonuses = (
        (1, 4, 100, 200, DEFENSE_TEXT),
        (1, 5, 100, 200, 0),
        (2, FIRE, 70, 150, FIRE_TEXT),
        (1, 1, 70, 150, HP_TEXT),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, FIRE, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL, FIRE, 0, 1, 15000, 15000, 0, 0, False]],
        'm_skill_status_change_effect': [
            [provoke, PROVOKE, 60, 60, 20, 20, 0, 0],
            [resistance, PHYSICAL_RESISTANCE_UP, 15, 15, 0, 0, 250, 0],
        ],
        'm_skill_status_condition_effect': [
            [fire_received, SINGLE_TARGET_FIRE_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [enfeeble, ENFEEBLE, 30, 30, 10, 10, False, 0],
        ],
        'm_skill_passive': [[passive, passive, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[passive, 1, 1], [passive, 2, 10]],
        'm_skill_passive_effect_group': [
            [passive, i, kind, detail, passive * 10 + i + 1, 0]
            for i, (kind, detail, *_) in enumerate(bonuses)
        ],
        'm_skill_passive_effect_level': [
            [passive * 10 + i + 1, rank, 0, amount, 0, 1, text, 0, 0, 0, 0]
            for i, (_, _, low, high, text) in enumerate(bonuses)
            for rank, amount in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Magma\nSlam'},
        'm_skill_passive': {MASTERY_TEXT: 'Strictly Business'},
        'm_skill_passive_effect_level': {
            DEFENSE_TEXT: 'Phys. & Mag. Defense +{1}%',
            FIRE_TEXT: 'Fire Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
