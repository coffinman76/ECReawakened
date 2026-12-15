"""Cid's Enforcer's Tailored Suit for the Global Gear Exchange."""

from engine import highwind_legacy as highwind

PACK_ID = 'cid-enforcers-tailored-suit'
TITLE = "Enforcer's Tailored Suit"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 100 * 1024 * 1024

COSTUME, BASE = 9098, 9001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001960, 1009098, 160301001960
REWARD_TEMPLATE = 1009002
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

TURKS_HEAVYWEIGHT = 909801
R_ABILITIES = (highwind.EARTH_PHYSICAL_SUR_ARCANUM, TURKS_HEAVYWEIGHT, 20, 10)
SKILL, DONOR_SKILL = 1090981, 10903004
SKILL_NAME = 'Ultra Seismic Dive'

# Grinding Gear uses the highest-overboost action and the Ultra sprite.
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_10903001_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/009/model/001.d': 'character/009/model/098.d',
    'character/009/pfb_ch009_001.a': 'character/009/pfb_ch009_098.a',
    'data/character/3d/009/dat_asset_character_009001.a': 'data/character/3d/009/dat_asset_character_009098.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    return highwind.earth_ability_rows(COSTUME, SKILL, TURKS_HEAVYWEIGHT)


def _ability_texts():
    return highwind.earth_ability_texts(SKILL, TURKS_HEAVYWEIGHT, SKILL_NAME, "Turks' Heavyweight")
