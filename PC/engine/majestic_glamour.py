"""Tifa's Majestic Glamour for the Global Gear Exchange."""

PACK_ID = 'tifa-majestic-glamour'
TITLE = 'Majestic Glamour'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 100 * 1024 * 1024  # A host with all three catalogs installs about 83 MiB.

COSTUME, BASE = 3094, 3020
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001957, 1003094, 160301001957
REWARD_TEMPLATE = 1003020
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

ATB_BOOST_ALL_ALLIES, RESORT_RHYTHM = 51811, 309401
R_ABILITIES = (ATB_BOOST_ALL_ALLIES, RESORT_RHYTHM, 15, 10)
SKILL, DONOR_SKILL = 1030941, 10303804
SKILL_NAME = 'Ultra Coastal Cadence'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
RHYTHM_TEXT = 542000000000000 + RESORT_RHYTHM
ONE_WINGED_ANGEL_ICON = 303

ALL_ENEMIES = 2
PHYSICAL, NON_ELEMENTAL = 1, 1
DAMAGE, STATUS_CONDITION = 1, 2
SINGLE_TARGET_PHYS_DAMAGE_RECEIVED_UP, TORPOR = 27, 43

# Sabin's Claws uses the tier 04 action and UI with the tier 01 Ultra sprite.
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_10303801_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'
_PLAN = {
    'character/003/model/020.d': 'character/003/model/094.d',
    'character/003/pfb_ch003_020.a': 'character/003/pfb_ch003_094.a',
    'data/character/3d/003/dat_asset_character_003020.a': 'data/character/3d/003/dat_asset_character_003094.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, received, torpor = (SKILL * 10 + i for i in range(1, 4))
    effects = ((damage, DAMAGE), (received, STATUS_CONDITION), (torpor, STATUS_CONDITION))
    # Garish Stand HP and Syndicate Orders PATK are party-wide. Only Tifa gets
    # the max-gauge bonus, using Audit's physical counterpart to Exotic Grace.
    hp, patk, stance = (RESORT_RHYTHM * 10 + i for i in range(1, 4))
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _) in enumerate(effects)],
        'm_skill_effect': [[effect, ALL_ENEMIES, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL, NON_ELEMENTAL, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [received, SINGLE_TARGET_PHYS_DAMAGE_RECEIVED_UP, 60, 60, 60, 60, False, 500],
            [torpor, TORPOR, 8, 8, 0, 0, False, 500],
        ],
        'm_skill_passive': [[RESORT_RHYTHM, RESORT_RHYTHM, ONE_WINGED_ANGEL_ICON, 4, RHYTHM_TEXT]],
        'm_skill_passive_level': [[RESORT_RHYTHM, 1, 1], [RESORT_RHYTHM, 2, 10]],
        'm_skill_passive_effect_group': [
            [RESORT_RHYTHM, 0, 1, 1, hp, 0],
            [RESORT_RHYTHM, 1, 1, 2, patk, 0],
            [RESORT_RHYTHM, 2, 22, 0, stance, 0],
        ],
        'm_skill_passive_effect_level': [
            [hp, 1, 0, 70, 0, 1, 545000063401101, 1, 0, 0, 0],
            [hp, 2, 0, 150, 0, 1, 545000063401101, 1, 0, 0, 0],
            [patk, 1, 0, 70, 0, 1, 545000065101101, 1, 0, 0, 0],
            [patk, 2, 0, 150, 0, 1, 545000065101101, 1, 0, 0, 0],
            [stance, 1, 0, 100, 6, 2, 545000061401201, 0, 0, 0, 0],
            [stance, 2, 0, 200, 6, 2, 545000061401201, 0, 0, 0, 0],
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra\nCoastal Cadence'},
        'm_skill_passive': {RHYTHM_TEXT: 'Resort Rhythm'},
    }
