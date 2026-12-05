"""Reviewed Aerith Modest Dress gameplay; remote packs supply fixed assets only."""
PACK_ID = 'wall-market-modest-dress'
TITLE = 'Modest Dress'
COLLECTION = 'Wall Market'
FOLDER = 'optional-wall-market-modest-dress'
BACKUP = '.optional-wall-market-modest-dress-backup'
STAGE_PREFIX = '.optional-wall-market-modest-dress-import-'
KNOWN = 'optional-content-known-wall-market-modest-dress.json'
HEALTH = 'optional-content-health-wall-market-modest-dress.json'
REVISIONS = 'optional-content-revisions-wall-market-modest-dress.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024
COSTUME, BASE = 4099, 4017
PANEL_RENDER_ENVIRONMENT = BASE
SHOP_ITEM, REWARD, REWARD_SET = 301001992, 1004099, 160301001992
TEXT = 102000000004099
REWARD_TEMPLATE = 1004017
CONSUMPTION = 200000210001
RARITY = 5
HUMBLE_RESOLVE = 409901
R_ABILITIES = (11501, HUMBLE_RESOLVE, 15, 10)
SKILL = 1040991
# 243 * native 450-permil healing scale truncates to 109 permil (10.9%).
HEAL_COEFFICIENT = 243
ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1040071.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1040991.a'
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_unique_1040221.a': 'sprites/ability/img_thumb_ability_unique_1040991.a',
    'data/ability/ui/dat_ui_asset_ab01040221.a': 'data/ability/ui/dat_ui_asset_ab01040991.a',
}
_PLAN = {
    'character/004/model/017.d': 'character/004/model/099.d',
    'character/004/pfb_ch004_017.a': 'character/004/pfb_ch004_099.a',
    'data/character/3d/004/dat_asset_character_004017.a': 'data/character/3d/004/dat_asset_character_004099.a',
    'data/costume/ui/dat_ui_asset_costume0004017.a': 'data/costume/ui/dat_ui_asset_costume0004099.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0004017.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0004099.a',
}
_PLAN.update(ICON_PLAN)
SKILL_TEXT, BATTLE_TEXT = 540000001040991, 541000001040991
RESOLVE_TEXT = 542000000409901
HEAL_TEXT, DURATION_TEXT = 545000040990101, 545000040990102
# Exact native Soothing Song buff/debuff detail set, without its separate HEAL effect.
DURATION_DETAILS = (1, 2, 3, 4, 5, 6, 7, 8, 12, 14, 16, 18, 20, 22,
                    27, 29, 31, 33, 35, 37, 11, 13, 15, 17, 19, 21,
                    28, 30, 32, 34, 36, 38, 48, 49, 50)


def _ability_rows():
    heal, hp, mdef, haste = (SKILL * 10 + i for i in (1, 2, 3, 4))
    healing, duration_stats, duration_rest = (HUMBLE_RESOLVE * 10 + i for i in (1, 2, 3))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 2, 1, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, e, 0] for i, e in enumerate((heal, hp, mdef, haste))],
        'm_skill_effect': [[e, 4, kind, e, 1000, 1000, 16 if e == haste else 1, 0, 0, False, 0, 0]
                           for e, kind in ((heal, 1), (hp, 1), (mdef, 3), (haste, 5))],
        'm_skill_damage_effect': [
            [heal, 4, 1, 1, 1, HEAL_COEFFICIENT, HEAL_COEFFICIENT, 0, 0, False],
            # Princess Guard 104036011: Heal/HpRecover/Percent, 30% maximum HP.
            [hp, 4, 1, 1, 2, 300, 300, 0, 0, False],
        ],
        'm_skill_buff_debuff': [[mdef, 4, 2, 3, 60, 60, 20, 20, False]],
        'm_skill_status_change_effect': [[haste, 5, 10, 10, 0, 0, 0, 0]],
        # Same unique-passive icon/category as native One-Winged Angel (66201).
        'm_skill_passive': [[HUMBLE_RESOLVE, HUMBLE_RESOLVE, 303, 4, RESOLVE_TEXT]],
        'm_skill_passive_level': [[HUMBLE_RESOLVE, 1, 1], [HUMBLE_RESOLVE, 2, 10]],
        'm_skill_passive_effect_group': [[HUMBLE_RESOLVE, 0, 1, 6, healing, 0]],
        'm_skill_passive_effect_level': [],
    }
    for seq, detail in enumerate(DURATION_DETAILS, 1):
        rows['m_skill_passive_effect_group'].append(
            [HUMBLE_RESOLVE, seq, 16, detail, duration_stats if detail == 1 else duration_rest, 0])
    for effect, low, high, text in ((healing, 170, 350, HEAL_TEXT),
                                    (duration_stats, 200, 400, DURATION_TEXT),
                                    (duration_rest, 200, 400, 0)):
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append([effect, level, 0, value, 0, 1, text, 0, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Petal Shower', BATTLE_TEXT: 'Ultra Petal Shower'},
        'm_skill_passive': {RESOLVE_TEXT: 'Humble Resolve'},
        'm_skill_passive_effect_level': {
            HEAL_TEXT: 'Healing Pot. +{1}%',
            DURATION_TEXT: 'Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%',
        },
    }
