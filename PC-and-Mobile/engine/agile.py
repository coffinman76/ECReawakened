"""Agile Dress gameplay and asset identities for the Global optional outfit."""

PACK_ID = 'wall-market-agile-dress'
TITLE = 'Agile Dress'
COLLECTION = 'Wall Market'
FOLDER = 'optional-wall-market-agile-dress'
BACKUP = '.optional-wall-market-agile-dress-backup'
STAGE_PREFIX = '.optional-wall-market-agile-dress-import-'
KNOWN = 'optional-content-known-wall-market-agile-dress.json'
HEALTH = 'optional-content-health-wall-market-agile-dress.json'
REVISIONS = 'optional-content-revisions-wall-market-agile-dress.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 3098, 3019
PANEL_RENDER_ENVIRONMENT = BASE
SHOP_ITEM, REWARD, REWARD_SET = 301001990, 1003098, 160301001990
TEXT = 102000000003098
REWARD_TEMPLATE = 1003019
CONSUMPTION = 200000210001
RARITY = 5
SPRY_FOOTWORK = 309801
R_ABILITIES = (20408, SPRY_FOOTWORK, 15, 10)
SKILL = 1030981
SKILL_TEXT, BATTLE_TEXT = 540000001030981, 541000001030981
SPRY_TEXT = 542000000309801
LIGHTNING_TEXT, PHYS_TEXT, HP_TEXT = 545000030980101, 545000030980102, 545000030980103

# AC Style's paired Leather Combat Gloves provide the Detonating Blow action.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10304904.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1030981.a'
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_unique_10303201_ultra.a': 'sprites/ability/img_thumb_ability_unique_1030981.a',
    'data/ability/ui/dat_ui_asset_ab10303204.a': 'data/ability/ui/dat_ui_asset_ab01030981.a',
}
_PLAN = {
    'character/003/model/019.d': 'character/003/model/098.d',
    'character/003/pfb_ch003_019.a': 'character/003/pfb_ch003_098.a',
    'data/character/3d/003/dat_asset_character_003019.a': 'data/character/3d/003/dat_asset_character_003098.a',
    'data/costume/ui/dat_ui_asset_costume0003019.a': 'data/costume/ui/dat_ui_asset_costume0003098.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0003019.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0003098.a',
    **ICON_PLAN,
}


def _ability_rows():
    damage, conservation, atb = (SKILL * 10 + i for i in (1, 2, 3))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 3]],
        'm_skill_base': [[SKILL, 1, 4, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, effect in enumerate((damage, conservation, atb))],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in ((damage, 1, 1), (conservation, 5, 5), (atb, 5, 16))],
        'm_skill_damage_effect': [[damage, 1, 4, 0, 1, 20000, 20000, 0, 0, False]],
        # ThunderAtbSave is 48. The positive parameter is the reduction in ATB cost.
        'm_skill_status_change_effect': [[conservation, 48, 20, 20, 6, 6, 1, 0]],
        'm_skill_atb_change_effect': [[atb, 1, 2]],
        'm_skill_passive': [[SPRY_FOOTWORK, SPRY_FOOTWORK, 303, 4, SPRY_TEXT]],
        'm_skill_passive_level': [[SPRY_FOOTWORK, 1, 1], [SPRY_FOOTWORK, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Elegant Glimmer's owner-only scaling, with Lightning and physical damage.
    effects = ((2, 4, 150, 300, 0, 1, LIGHTNING_TEXT),
               (22, 0, 100, 200, 6, 2, PHYS_TEXT),
               (1, 1, 70, 150, 0, 1, HP_TEXT))
    for seq, (kind, detail, low, high, trigger, filter_group, text) in enumerate(effects):
        effect = SPRY_FOOTWORK * 10 + seq + 1
        rows['m_skill_passive_effect_group'].append([SPRY_FOOTWORK, seq, kind, detail, effect, 0])
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, 0, value, trigger, filter_group, text, 0, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Fierce Waltz', BATTLE_TEXT: 'Ultra Fierce Waltz'},
        'm_skill_passive': {SPRY_TEXT: 'Spry Footwork'},
        'm_skill_passive_effect_level': {
            LIGHTNING_TEXT: 'Lightning Ability Dmg. +{1}%',
            PHYS_TEXT: 'Attack Stance Cmd. Gauge Max.: Phys. Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
