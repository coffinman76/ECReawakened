"""Reviewed Strict Instructor's Attire definitions; assets never supply code."""
PACK_ID = 'lucia-academy'
TITLE = "Strict Instructor's Attire"
FOLDER = 'optional-lucia-academy'
BACKUP = '.optional-lucia-academy-backup'
STAGE_PREFIX = '.optional-lucia-academy-import-'
KNOWN = 'optional-content-known-lucia-academy.json'
HEALTH = 'optional-content-health-lucia-academy.json'
REVISIONS = 'optional-content-revisions-lucia-academy.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024
COSTUME, BASE = 52098, 52001
PANEL_RENDER_ENVIRONMENT = 52006  # Holiday Coat; preview animation is also set in the asset bundle.
SHOP_ITEM, REWARD, REWARD_SET = 301001994, 1052098, 160301001994
TEXT = 102000000052098
REWARD_TEMPLATE = 1052002
CONSUMPTION = 200000210001
RARITY = 5
CURRICULUM = 5209801
R_ABILITIES = (26702, CURRICULUM, 20, 10)
SKILL = 1520981
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act15200304.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1520981.a'
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_common_area_aeroga_ultra.a': 'sprites/ability/img_thumb_ability_unique_1520981.a',
    'data/ability/ui/dat_ui_asset_ab15200304.a': 'data/ability/ui/dat_ui_asset_ab01520981.a',
}
_PLAN = {
    'character/052/model/001.d': 'character/052/model/098.d',
    'character/052/pfb_ch052_001.a': 'character/052/pfb_ch052_098.a',
    'data/character/3d/052/dat_asset_character_052001.a': 'data/character/3d/052/dat_asset_character_052098.a',
    'data/costume/ui/dat_ui_asset_costume0052001.a': 'data/costume/ui/dat_ui_asset_costume0052098.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0052001.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0052098.a',
}
_PLAN.update(ICON_PLAN)
SKILL_TEXT, BATTLE_TEXT = 540000001520981, 541000001520981
CURRICULUM_TEXT = 542000005209801
TIER_TEXT, HP_TEXT, DEFENSE_TEXT = (545000520980101 + i for i in range(3))


def _ability_rows():
    damage, single_wind, area_wind, pdef, mdef = (SKILL * 10 + i for i in range(1, 6))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 2, 7, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, e, 0] for i, e in enumerate((damage, single_wind, area_wind, pdef, mdef))],
        'm_skill_effect': [[e, target, kind, e, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for e, target, kind in ((damage, 2, 1), (single_wind, 2, 2), (area_wind, 2, 2), (pdef, 4, 3), (mdef, 4, 3))],
        'm_skill_damage_effect': [[damage, 2, 7, 0, 1, 10000, 10000, 0, 0, False]],
        # Native 14901912/3: Single-/All-Tgt Wind damage received +50%.
        # These are conditions (41/42), not Wind resistance down or weapon boost.
        'm_skill_status_condition_effect': [[single_wind, 41, 30, 30, 30, 30, False, 500],
                                          [area_wind, 42, 30, 30, 30, 30, False, 500]],
        'm_skill_buff_debuff': [[pdef, 2, 2, 3, 60, 60, 20, 20, False],
                               [mdef, 4, 2, 3, 60, 60, 20, 20, False]],
        'm_skill_passive': [[CURRICULUM, CURRICULUM, 303, 4, CURRICULUM_TEXT]],
        'm_skill_passive_level': [[CURRICULUM, 1, 1], [CURRICULUM, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Noble Guidance's native max-tier-only shape: tier increment 1 in the
    # fixed-value field, at both thresholds; no extra initial tier is granted.
    effects = [(25, detail, 1, 1, TIER_TEXT if i == 0 else 0, 0, True)
               for i, detail in enumerate((27, 29, 31, 33, 35, 37))]
    effects += [(1, 1, 70, 150, HP_TEXT, 1, False),
                (1, 4, 100, 200, DEFENSE_TEXT, 0, False),
                (1, 5, 100, 200, 0, 0, False)]
    for seq, (kind, detail, low, high, text, party, fixed) in enumerate(effects):
        effect = CURRICULUM * 10 + seq + 1
        rows['m_skill_passive_effect_group'].append([CURRICULUM, seq, kind, detail, effect, 0])
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, value if fixed else 0, 0 if fixed else value, 0, 1, text, party, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Detention Sentence', BATTLE_TEXT: 'Ultra Detention Sentence'},
        'm_skill_passive': {CURRICULUM_TEXT: 'Strict Curriculum'},
        'm_skill_passive_effect_level': {
            TIER_TEXT: 'When granting Fire/Ice/Lightning/Earth/Water/Wind Dmg. Up: Max. Pot. Tier +{0}\n(Only affects max. tier)',
            HP_TEXT: "All allies' HP +{1}%",
            DEFENSE_TEXT: 'Phys. & Mag. Defense +{1}%',
        },
    }
