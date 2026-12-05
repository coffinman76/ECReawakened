"""Alluring Dress gameplay and asset identities for the Global optional outfit."""

PACK_ID = 'wall-market-alluring-dress'
TITLE = 'Alluring Dress'
COLLECTION = 'Wall Market'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = 'optional-content-known-' + PACK_ID + '.json'
HEALTH = 'optional-content-health-' + PACK_ID + '.json'
REVISIONS = 'optional-content-revisions-' + PACK_ID + '.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 3097, 3019
PANEL_RENDER_ENVIRONMENT = BASE
SHOP_ITEM, REWARD, REWARD_SET = 301001989, 1003097, 160301001989
TEXT = 102000000003097
REWARD_TEMPLATE = 1003019
CONSUMPTION = 200000210001
RARITY = 5
EXOTIC_GRACE = 309701
R_ABILITIES = (20708, EXOTIC_GRACE, 15, 10)
SKILL = 1030971
WIND_ELEMENT = 7
WIND_ATB_SAVE = 51
SKILL_TEXT, BATTLE_TEXT = 540000001030971, 541000001030971
GRACE_TEXT = 542000000309701
WIND_TEXT, MAG_TEXT, HP_TEXT = 545000030970101, 545000030970102, 545000030970103

ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1030031.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1030971.a'
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_unique_aerora_surge_ultra.a': 'sprites/ability/img_thumb_ability_unique_1030971.a',
    'data/ability/ui/dat_ui_asset_ab10304104.a': 'data/ability/ui/dat_ui_asset_ab01030971.a',
}
_PLAN = {
    'character/003/model/019.d': 'character/003/model/097.d',
    'character/003/pfb_ch003_019.a': 'character/003/pfb_ch003_097.a',
    'data/character/3d/003/dat_asset_character_003019.a': 'data/character/3d/003/dat_asset_character_003097.a',
    'data/costume/ui/dat_ui_asset_costume0003019.a': 'data/costume/ui/dat_ui_asset_costume0003097.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0003019.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0003097.a',
    **ICON_PLAN,
}


def _ability_rows():
    damage, conservation, atb = (SKILL * 10 + i for i in (1, 2, 3))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 3]],
        'm_skill_base': [[SKILL, 2, WIND_ELEMENT, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, effect in enumerate((damage, conservation, atb))],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in ((damage, 1, 1), (conservation, 5, 5), (atb, 5, 16))],
        'm_skill_damage_effect': [[damage, 2, WIND_ELEMENT, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_change_effect': [[conservation, WIND_ATB_SAVE, 20, 20, 6, 6, 1, 0]],
        'm_skill_atb_change_effect': [[atb, 1, 2]],
        'm_skill_passive': [[EXOTIC_GRACE, EXOTIC_GRACE, 303, 4, GRACE_TEXT]],
        'm_skill_passive_level': [[EXOTIC_GRACE, 1, 1], [EXOTIC_GRACE, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Elegant Glimmer's owner-only scaling, with Wind in place of Earth.
    effects = ((2, WIND_ELEMENT, 150, 300, 0, 1, WIND_TEXT),
               (23, 0, 100, 200, 6, 2, MAG_TEXT),
               (1, 1, 70, 150, 0, 1, HP_TEXT))
    for seq, (kind, detail, low, high, trigger, filter_group, text) in enumerate(effects):
        effect = EXOTIC_GRACE * 10 + seq + 1
        rows['m_skill_passive_effect_group'].append([EXOTIC_GRACE, seq, kind, detail, effect, 0])
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, 0, value, trigger, filter_group, text, 0, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Silken Gale', BATTLE_TEXT: 'Ultra Silken Gale'},
        'm_skill_passive': {GRACE_TEXT: 'Exotic Grace'},
        'm_skill_passive_effect_level': {
            WIND_TEXT: 'Wind Ability Dmg. +{1}%',
            MAG_TEXT: 'Attack Stance Cmd. Gauge Max.: Mag. Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }

