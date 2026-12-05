"""Reviewed Aerith Charming Dress gameplay; remote packs supply fixed assets only."""
PACK_ID = 'wall-market-charming-dress'
TITLE = 'Charming Dress'
COLLECTION = 'Wall Market'
FOLDER = 'optional-wall-market-charming-dress'
BACKUP = '.optional-wall-market-charming-dress-backup'
STAGE_PREFIX = '.optional-wall-market-charming-dress-import-'
KNOWN = 'optional-content-known-wall-market-charming-dress.json'
HEALTH = 'optional-content-health-wall-market-charming-dress.json'
REVISIONS = 'optional-content-revisions-wall-market-charming-dress.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024
COSTUME, BASE = 4098, 4017
PANEL_RENDER_ENVIRONMENT = BASE
SHOP_ITEM, REWARD, REWARD_SET = 301001991, 1004098, 160301001991
TEXT = 102000000004098
REWARD_TEMPLATE = 1004017
CONSUMPTION = 200000210001
RARITY = 5
CHARMING_RADIANCE = 409801
R_ABILITIES = (20708, CHARMING_RADIANCE, 15, 10)
SKILL = 1040981
ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1040171.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1040981.a'
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_unique_1040171.a': 'sprites/ability/img_thumb_ability_unique_1040981.a',
    'data/ability/ui/dat_ui_asset_ab01040171.a': 'data/ability/ui/dat_ui_asset_ab01040981.a',
}
_PLAN = {
    'character/004/model/017.d': 'character/004/model/098.d',
    'character/004/pfb_ch004_017.a': 'character/004/pfb_ch004_098.a',
    'data/character/3d/004/dat_asset_character_004017.a': 'data/character/3d/004/dat_asset_character_004098.a',
    'data/costume/ui/dat_ui_asset_costume0004017.a': 'data/costume/ui/dat_ui_asset_costume0004098.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0004017.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0004098.a',
}
_PLAN.update(ICON_PLAN)
SKILL_TEXT, BATTLE_TEXT = 540000001040981, 541000001040981
RADIANCE_TEXT = 542000000409801
HP_TEXT, DEFENSE_TEXT, HEAL_TEXT = 545000040980101, 545000040980102, 545000040980103


def _ability_rows():
    damage, wind, patk, haste = (SKILL * 10 + i for i in (1, 2, 3, 4))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 2, 1, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, e, 0] for i, e in enumerate((damage, wind, patk, haste))],
        'm_skill_effect': [[e, target, kind, e, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for e, target, kind in ((damage, 2, 1), (wind, 2, 2), (patk, 2, 3), (haste, 4, 5))],
        'm_skill_damage_effect': [[damage, 2, 1, 0, 1, 10000, 10000, 0, 0, False]],
        # Native 14901912/16000712 condition 41: single-target Wind damage received.
        'm_skill_status_condition_effect': [[wind, 41, 60, 60, 60, 60, False, 400]],
        # Native PATK Down is type 5 (type 1 grants PATK Up).
        'm_skill_buff_debuff': [[patk, 5, 2, 3, 30, 30, 10, 10, False]],
        # Native Haste 10400612; applies on both uses, including its 10-second extension.
        'm_skill_status_change_effect': [[haste, 5, 10, 10, 10, 10, 0, 0]],
        'm_skill_passive': [[CHARMING_RADIANCE, CHARMING_RADIANCE, 303, 4, RADIANCE_TEXT]],
        'm_skill_passive_level': [[CHARMING_RADIANCE, 1, 1], [CHARMING_RADIANCE, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Gorgeous Glimmer's party HP shape, with requested 5/10%; Sage's Wisdom's
    # exact 7/15% self-only PDEF/MDEF/Healing scaling at 1/10 points.
    for seq, (detail, low, high, text, party) in enumerate(((1, 50, 100, HP_TEXT, 1),
             (4, 70, 150, DEFENSE_TEXT, 0), (5, 70, 150, 0, 0), (6, 70, 150, HEAL_TEXT, 0))):
        effect = CHARMING_RADIANCE * 10 + seq + 1
        rows['m_skill_passive_effect_group'].append([CHARMING_RADIANCE, seq, 1, detail, effect, 0])
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append([effect, level, 0, value, 0, 1, text, party, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Wall Market Scramble', BATTLE_TEXT: 'Ultra Wall Market Scramble'},
        'm_skill_passive': {RADIANCE_TEXT: 'Charming Radiance'},
        'm_skill_passive_effect_level': {
            HP_TEXT: "All allies' HP +{1}%", DEFENSE_TEXT: 'Phys. & Mag. Defense +{1}%',
            HEAL_TEXT: 'Healing Pot. +{1}%',
        },
    }
