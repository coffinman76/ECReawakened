"""Reviewed Crimson Winged SOLDIER definitions; remote catalogs supply assets only."""
PACK_ID = 'crimson-winged-soldier'
TITLE = 'Crimson Winged SOLDIER'
FOLDER = 'optional-crimson-winged-soldier'
BACKUP = '.optional-crimson-winged-soldier-backup'
STAGE_PREFIX = '.optional-crimson-winged-soldier-import-'
KNOWN = 'optional-content-known-crimson-winged-soldier.json'
HEALTH = 'optional-content-health-crimson-winged-soldier.json'
REVISIONS = 'optional-content-revisions-crimson-winged-soldier.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024
COSTUME, BASE = 1098, 1001
SHOP_ITEM, REWARD, REWARD_SET = 301001995, 1001098, 160301001995
TEXT = 102000000001098
REWARD_TEMPLATE = 1001002
CONSUMPTION = 200000210001  # One existing standard 5-star Gear Voucher (item 21).
RARITY = 5
SHROUDED = 109801
R_ABILITIES = (60801, SHROUDED, 45, 10)
SKILL = 1010981
# Scanner Ensemble's single-enemy Ultra Gyral Slash action and artwork.
ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1010211.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1010981.a'
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_unique_1010211.a': 'sprites/ability/img_thumb_ability_unique_1010981.a',
    'data/ability/ui/dat_ui_asset_ab01010211.a': 'data/ability/ui/dat_ui_asset_ab01010981.a',
}
_PLAN = {
    'character/001/model/001.d': 'character/001/model/098.d',
    'character/001/pfb_ch001_001.a': 'character/001/pfb_ch001_098.a',
    'data/character/3d/001/dat_asset_character_001001.a': 'data/character/3d/001/dat_asset_character_001098.a',
    'data/costume/ui/dat_ui_asset_costume0001001.a': 'data/costume/ui/dat_ui_asset_costume0001098.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0001001.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0001098.a',
}
_PLAN.update(ICON_PLAN)
SKILL_TEXT, BATTLE_TEXT = 540000001010981, 541000001010981
SHROUDED_TEXT = 542000000109801
ATTACK_TEXT, HP_TEXT, ABILITY_TEXT, ELEMENT_TEXT = (545000010980101 + i for i in range(4))


def _ability_rows():
    damage, physical_weapon, magical_weapon, patk, matk, physical_bonus, magical_bonus = (
        SKILL * 10 + i for i in range(1, 8))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 5, 2]],
        'm_skill_base': [[SKILL, 1, 1, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, effect in enumerate(
            (damage, physical_weapon, magical_weapon, patk, matk, physical_bonus, magical_bonus))],
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in ((damage, 1, 1), (physical_weapon, 4, 5),
                           (magical_weapon, 4, 5), (patk, 4, 3), (matk, 4, 3))],
        'm_skill_damage_effect': [[damage, 1, 1, 0, 1, 20000, 20000, 0, 0, False]],
        # Weapon Boost (34/35) is distinct from Damage Bonus (24/25) and from
        # the one-use Amplification effects (12/13). All four are lasting statuses.
        'm_skill_status_change_effect': [[physical_weapon, 34, 60, 60, 20, 20, 300, 0],
                                        [magical_weapon, 35, 60, 60, 20, 20, 300, 0],
                                        [physical_bonus, 24, 60, 60, 20, 20, 300, 0],
                                        [magical_bonus, 25, 60, 60, 20, 20, 300, 0]],
        'm_skill_buff_debuff': [[patk, 1, 2, 3, 60, 60, 20, 20, False],
                               [matk, 3, 2, 3, 60, 60, 20, 20, False]],
        # Native HpRangeHit (4), ConditionTarget Self (5): check the caster,
        # not each recipient. The normal native 50%-to-full range is 500..1000.
        'm_skill_trigger_condition_hp': [[physical_bonus, 500, 1000], [magical_bonus, 500, 1000]],
        'm_skill_passive': [[SHROUDED, SHROUDED, 303, 4, SHROUDED_TEXT]],
        'm_skill_passive_level': [[SHROUDED, 1, 1], [SHROUDED, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    rows['m_skill_effect'] += [[effect, 4, 5, effect, 1000, 1000, 4, effect, 5, False, 0, 0]
                               for effect in (physical_bonus, magical_bonus)]
    # Ark of Life party PATK/MATK, Zangan's Principles party HP, Savior's
    # Creed conditional self Physical/Magical Ability damage, Maiden's Grace
    # six original elements. Holy/Dark are deliberately outside this set.
    effects = [(1, 2, 50, 100, ATTACK_TEXT, 1, 0, 1),
               (1, 3, 50, 100, 0, 1, 0, 1),
               (1, 1, 70, 150, HP_TEXT, 1, 0, 1),
               (22, 0, 100, 200, ABILITY_TEXT, 0, 6, 2),
               (23, 0, 100, 200, 0, 0, 6, 2)]
    effects += [(2, element, 150, 300, ELEMENT_TEXT if element == 2 else 0, 0, 0, 1)
                for element in range(2, 8)]
    for seq, (kind, detail, low, high, text, party, trigger, filter_group) in enumerate(effects):
        effect = SHROUDED * 10 + seq + 1
        rows['m_skill_passive_effect_group'].append([SHROUDED, seq, kind, detail, effect, 0])
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, 0, value, trigger, filter_group, text, party, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Winged Ruin', BATTLE_TEXT: 'Ultra Winged Ruin'},
        'm_skill_passive': {SHROUDED_TEXT: 'Shrouded in Darkness'},
        'm_skill_passive_effect_level': {
            ATTACK_TEXT: "All allies' Phys. & Mag. Attack +{1}%",
            HP_TEXT: "All allies' HP +{1}%",
            ABILITY_TEXT: 'Attack Stance Cmd. Gauge Max.: Phys. & Mag. Ability Dmg. +{1}%',
            ELEMENT_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Ability Dmg. +{1}%',
        },
    }
