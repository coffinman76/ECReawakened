"""Corel Outlaw's independent Global outfit and combat data."""

from engine import clockwork_gunman

PACK_ID = 'vincent-corel-outlaw'
TITLE = 'Corel Outlaw'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 8094, 8005
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001963, 1008094, 160301001963
TEXT = 102000000008094
REWARD_TEMPLATE = 1008005
CONSUMPTION = 200000210001
RARITY = 5

BOOST_ELEM_POT_ARCANUM_ALL_ALLIES = 60801
VENGEFUL_REMORSE = 809401
R_ABILITIES = (BOOST_ELEM_POT_ARCANUM_ALL_ALLIES, VENGEFUL_REMORSE, 45, 10)
SKILL = 1080941
SKILL_TEXT = 540000000000000 + SKILL

# Native Galian Roar's Chaos Claw++ supplies the battle action and Ultra art.
ACTION_TEMPLATE = clockwork_gunman.ACTION_TEMPLATE
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_10802701_ultra.a'
ICON_UI_TEMPLATE = 'data/ability/ui/dat_ui_asset_ab10802704.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/008/model/005.d': 'character/008/model/094.d',
    'character/008/pfb_ch008_005.a': 'character/008/pfb_ch008_094.a',
    'data/character/3d/008/dat_asset_character_008005.a': 'data/character/3d/008/dat_asset_character_008094.a',
    'data/costume/3d/dat_asset_costume_panel_render_environment_0008005.a':
        'data/costume/3d/dat_asset_costume_panel_render_environment_0008094.a',
    'data/costume/ui/dat_ui_asset_costume0008005.a': 'data/costume/ui/dat_ui_asset_costume0008094.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0008005.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0008094.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    return clockwork_gunman.build_ability_rows(COSTUME, SKILL, VENGEFUL_REMORSE)


def _ability_texts():
    return clockwork_gunman.build_ability_texts(SKILL, VENGEFUL_REMORSE, 'Ultra Sorrowful Trigger', 'Vengeful Remorse')
