"""Reviewed Alphreid's Regalia definitions; no remote executable definitions."""
PACK_ID = 'alphreids-regalia'
TITLE = "Alphreid's Regalia"
FOLDER = 'optional-alphreids-regalia'
BACKUP = '.optional-alphreids-regalia-backup'
STAGE_PREFIX = '.optional-alphreids-regalia-import-'
KNOWN = 'optional-content-known-alphreids-regalia.json'
HEALTH = 'optional-content-health-alphreids-regalia.json'
REVISIONS = 'optional-content-revisions-alphreids-regalia.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024
COSTUME, BASE = 1099, 1001
SHOP_ITEM, REWARD, REWARD_SET = 301001998, 1001099, 160301001998
TEXT = 102000000001099
REWARD_TEMPLATE = 1001002
CONSUMPTION = 200000210001  # One existing standard 5-star Gear Voucher (item 21).
RARITY = 5
KNIGHT = 109901
R_ABILITIES = (62201, KNIGHT, 15, 10)
SKILL = 1010991
# Resource 1010991 also needs its own UI lookup. Reuse Equilibrium's artwork
# without switching the already-tested Ultra Soaring Rose battle action.
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_unique_1010201.a': 'sprites/ability/img_thumb_ability_unique_1010991.a',
    'data/ability/ui/dat_ui_asset_ab01010201.a': 'data/ability/ui/dat_ui_asset_ab01010991.a',
}
ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1010161.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1010991.a'
_PLAN = {
    'character/001/model/001.d': 'character/001/model/099.d',
    'character/001/pfb_ch001_001.a': 'character/001/pfb_ch001_099.a',
    'data/character/3d/001/dat_asset_character_001001.a': 'data/character/3d/001/dat_asset_character_001099.a',
    'data/costume/ui/dat_ui_asset_costume0001001.a': 'data/costume/ui/dat_ui_asset_costume0001099.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0001001.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0001099.a',
}
_PLAN.update(ICON_PLAN)
SKILL_TEXT, BATTLE_TEXT = 540000001010991, 541000001010991
KNIGHT_TEXT = 542000000109901
PHYSICAL_TEXT, HP_TEXT, ELEMENT_TEXT, DEFENSE_TEXT = (545000010990101 + i for i in range(4))


def _ability_rows():
    # Ultra Soaring Rose's native all-enemy physical action. Resource lookup is
    # cloned into our own costume asset; the original action/dependencies stay intact.
    damage, weakness, amplify, patk, mdef = (SKILL * 10 + i for i in range(1, 6))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 1, 1, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, effect in enumerate((damage, weakness, amplify, patk, mdef))],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in ((damage, 2, 1), (weakness, 4, 5), (amplify, 4, 5),
                                                        (patk, 4, 3), (mdef, 4, 3))],
        'm_skill_damage_effect': [[damage, 1, 1, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_change_effect': [[weakness, 11, 60, 60, 60, 60, 400, 0],
                                        [amplify, 12, 50, 50, 0, 0, 300, 1]],
        'm_skill_buff_debuff': [[patk, 1, 3, 3, 60, 60, 60, 60, False],
                               [mdef, 4, 3, 3, 60, 60, 60, 60, False]],
        'm_skill_passive': [[KNIGHT, KNIGHT, 114, 4, KNIGHT_TEXT]],
        'm_skill_passive_level': [[KNIGHT, 1, 1], [KNIGHT, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Hero's Aura 569012: PhysicalDamage (22), trigger 6, filter 2 =
    # Attack Stance at full command gauge. The other bonuses are unconditional.
    effects = [(22, 0, 200, 6, 2, PHYSICAL_TEXT), (1, 1, 150, 0, 1, HP_TEXT)]
    # Match Maiden's Grace: the six original elements only, not Holy/Dark.
    effects += [(2, element, 300, 0, 1, ELEMENT_TEXT if element == 2 else 0) for element in range(2, 8)]
    effects += [(1, 4, 200, 0, 1, DEFENSE_TEXT), (1, 5, 200, 0, 1, 0)]
    for seq, (kind, detail, value, trigger, filter_group, text) in enumerate(effects):
        effect = KNIGHT * 10 + seq + 1
        rows['m_skill_passive_effect_group'].append([KNIGHT, seq, kind, detail, effect, 0])
        for level, coefficient in ((1, value // 2), (2, value)):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, 0, coefficient, trigger, filter_group, text, 0, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Gift of the Goddess', BATTLE_TEXT: 'Ultra Gift of the Goddess'},
        'm_skill_passive': {KNIGHT_TEXT: 'Knight of the Stage'},
        'm_skill_passive_effect_level': {
            PHYSICAL_TEXT: 'Attack Stance Cmd. Gauge Max.: Phys. Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
            ELEMENT_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Ability Dmg. +{1}%',
            DEFENSE_TEXT: 'Phys. & Mag. Defense +{1}%',
        },
    }

