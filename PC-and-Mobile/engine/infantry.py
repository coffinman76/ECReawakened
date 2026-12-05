"""Reviewed 7th Infantry Disguise definitions; no remote executable definitions."""
PACK_ID = 'seventh-infantry-disguise'
TITLE = '7th Infantry Disguise'
FOLDER = 'optional-seventh-infantry-disguise'
BACKUP = '.optional-seventh-infantry-disguise-backup'
STAGE_PREFIX = '.optional-seventh-infantry-disguise-import-'
KNOWN = 'optional-content-known-seventh-infantry-disguise.json'
HEALTH = 'optional-content-health-seventh-infantry-disguise.json'
REVISIONS = 'optional-content-revisions-seventh-infantry-disguise.json'
MANIFEST = 'gameassets/' + FOLDER + '/manifest.json'
MAX_PACK = 80 * 1024 * 1024
COSTUME, BASE = 5099, 5001
SHOP_ITEM, REWARD, REWARD_SET = 301001997, 1005099, 160301001997
TEXT = 102000000005099
REWARD_TEMPLATE = 1005002
CONSUMPTION = 200000210001  # One standard 5-star Gear Voucher (item 21).
RARITY = 5
DISGUISE = 509901
R_ABILITIES = (11901, DISGUISE, 15, 10)
SKILL = 1050991
# Patissier Outfit's native quadruped action and its existing ability artwork.
ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1050091.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1050991.a'
ICON_PLAN = {
    'sprites/ability/img_thumb_ability_unique_1050091.a': 'sprites/ability/img_thumb_ability_unique_1050991.a',
    'data/ability/ui/dat_ui_asset_ab01050091.a': 'data/ability/ui/dat_ui_asset_ab01050991.a',
}
_PLAN = {
    'character/005/model/001.d': 'character/005/model/099.d',
    'character/005/pfb_ch005_001.a': 'character/005/pfb_ch005_099.a',
    'data/character/3d/005/dat_asset_character_005001.a': 'data/character/3d/005/dat_asset_character_005099.a',
    'data/costume/ui/dat_ui_asset_costume0005001.a': 'data/costume/ui/dat_ui_asset_costume0005099.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0005001.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0005099.a',
}
_PLAN.update(ICON_PLAN)
SKILL_TEXT, BATTLE_TEXT = 540000001050991, 541000001050991
DISGUISE_TEXT = 542000000509901
HP_TEXT, HEAL_TEXT, ATTACK_TEXT = (545000050990101 + i for i in range(3))


def _ability_rows():
    damage, weakness, healing, physical, magical = (SKILL * 10 + i for i in range(1, 6))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 3]],
        'm_skill_base': [[SKILL, 1, 1, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, effect in enumerate((damage, weakness, healing, physical, magical))],
        # Native targets: opponent single 1, own all 4, self 5, friends excluding self 6.
        # Friend matches Bahamut Rod's party ATB targeting (104029013).
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in ((damage, 1, 1), (weakness, 4, 5), (healing, 5, 5),
                                                        (physical, 6, 5), (magical, 6, 5))],
        'm_skill_damage_effect': [[damage, 1, 1, 0, 1, 10000, 10000, 0, 0, False]],
        'm_skill_status_change_effect': [[weakness, 11, 60, 60, 60, 60, 400, 0],
                                        [healing, 23, 60, 60, 60, 60, 500, 1],
                                        [physical, 12, 40, 40, 40, 40, 300, 1],
                                        [magical, 13, 40, 40, 40, 40, 300, 1]],
        'm_skill_passive': [[DISGUISE, DISGUISE, 205, 4, DISGUISE_TEXT]],
        'm_skill_passive_level': [[DISGUISE, 1, 1], [DISGUISE, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Ancient Festival Garb (66401): HP targets the party, Healing Pot. self.
    # Omega Style (64501): both attack parameters use party flag 1, one text.
    effects = [(1, 70, 150, HP_TEXT, 1), (6, 150, 350, HEAL_TEXT, 0),
               (2, 50, 100, ATTACK_TEXT, 1), (3, 50, 100, 0, 1)]
    for seq, (parameter, low, high, text, party) in enumerate(effects):
        effect = DISGUISE * 10 + seq + 1
        rows['m_skill_passive_effect_group'].append([DISGUISE, seq, 1, parameter, effect, 0])
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append([effect, level, 0, value, 0, 1, text, party, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Bipedal Blitz', BATTLE_TEXT: 'Ultra Bipedal Blitz'},
        'm_skill_passive': {DISGUISE_TEXT: 'Master of Disguise'},
        'm_skill_passive_effect_level': {
            HP_TEXT: "All allies' HP +{1}%",
            HEAL_TEXT: 'Own Healing Pot. +{1}%',
            ATTACK_TEXT: "All allies' Phys. & Mag. Attack +{1}%",
        },
    }
