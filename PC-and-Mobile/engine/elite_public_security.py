"""Zack's Elite Public Security outfit for the Global Gear Exchange."""

PACK_ID = 'zack-elite-public-security'
TITLE = 'Elite Public Security'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 20093, 20009
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001944, 1020093, 160301001944
REWARD_TEMPLATE = 1020009
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

ATB_BOOST_ALL_ALLIES, ELITE_PROMOTION = 51811, 2009301
R_ABILITIES = (ATB_BOOST_ALL_ALLIES, ELITE_PROMOTION, 15, 10)
SKILL, DONOR_SKILL = 1200931, 12002504
SKILL_NAME = 'Ultra Vanguard Blitz'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + ELITE_PROMOTION
MAIDENS_GRACE_ICON = 303

ALL_ENEMIES = 2
PHYSICAL, NON_ELEMENTAL = 1, 1
DAMAGE, STATUS_CONDITION = 1, 2
TORPOR = 43

# Alba Blade's highest tier uses a shared area attack sprite.
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_area_ruinra_impact_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/020/model/009.d': 'character/020/model/093.d',
    'character/020/pfb_ch020_009.a': 'character/020/pfb_ch020_093.a',
    'data/character/3d/020/dat_asset_character_020009.a': 'data/character/3d/020/dat_asset_character_020093.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, torpor = SKILL * 10 + 1, SKILL * 10 + 2
    effects = ((damage, DAMAGE), (torpor, STATUS_CONDITION))

    # Classic Dress's Maiden's Grace shares one description across six elements.
    modifiers = [(2, element, 150, 300, 545000064001101 if element == 2 else 0)
                 for element in range(2, 8)]
    modifiers.append((1, 1, 70, 150, 545000064001201))
    passive = ELITE_PROMOTION
    groups, levels = [], []
    for index, (kind, detail, low, high, text) in enumerate(modifiers):
        effect = passive * 10 + index + 1
        groups.append([passive, index, kind, detail, effect, 0])
        for rank, amount in ((1, low), (2, high)):
            levels.append([effect, rank, 0, amount, 0, 1, text, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _) in enumerate(effects)],
        'm_skill_effect': [[effect, ALL_ENEMIES, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL, NON_ELEMENTAL, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [[torpor, TORPOR, 7, 7, 0, 0, False, 500]],
        'm_skill_passive': [[passive, passive, MAIDENS_GRACE_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[passive, 1, 1], [passive, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Vanguard\nBlitz'},
        'm_skill_passive': {MASTERY_TEXT: 'Elite Promotion'},
    }
