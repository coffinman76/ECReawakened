
"""Gameplay and asset identities for Cloud's Opulent Dress optional outfit."""

PACK_ID = 'wall-market-opulent-dress'
TITLE = 'Opulent Dress'
COLLECTION = 'Wall Market'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 1096, 1016
PANEL_RENDER_ENVIRONMENT = BASE
SHOP_ITEM, REWARD, REWARD_SET = 301001987, 1001096, 160301001987
TEXT = 102000000001096
REWARD_TEMPLATE = 1001016
CONSUMPTION = 200000210001
RARITY = 5

PARLOR_PERFECTION = 109601
R_ABILITIES = (20308, PARLOR_PERFECTION, 15, 10)
SKILL = 1010961
ICE = 3
ENFEEBLE = 16
SINGLE_TARGET_ICE_DAMAGE_RECEIVED_UP = 33
ALL_TARGET_ICE_DAMAGE_RECEIVED_UP = 34

# Classic Dress supplies the animation and C. Ability icon.
ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1010161.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1010961.a'
_PLAN = {
    'character/001/model/016.d': 'character/001/model/096.d',
    'character/001/pfb_ch001_016.a': 'character/001/pfb_ch001_096.a',
    'data/character/3d/001/dat_asset_character_001016.a': 'data/character/3d/001/dat_asset_character_001096.a',
    'data/costume/ui/dat_ui_asset_costume0001016.a': 'data/costume/ui/dat_ui_asset_costume0001096.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0001016.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0001096.a',
    'sprites/ability/img_thumb_ability_unique_1010161.a': 'sprites/ability/img_thumb_ability_unique_1010961.a',
    'data/ability/ui/dat_ui_asset_ab01010161.a': 'data/ability/ui/dat_ui_asset_ab01010961.a',
}
SKILL_TEXT, BATTLE_TEXT = 540000001010961, 541000001010961
PARLOR_TEXT = 542000000109601
ICE_TEXT, PHYS_TEXT, HP_TEXT = 545000010960101, 545000010960102, 545000010960103


def _ability_rows():
    damage, enfeeble, all_target, single_target = (SKILL * 10 + index for index in range(1, 5))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 1, ICE, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0]
                                 for index, effect in enumerate((damage, enfeeble, all_target, single_target))],
        'm_skill_effect': [[effect, 2, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, kind in ((damage, 1), (enfeeble, 2), (all_target, 2), (single_target, 2))],
        'm_skill_damage_effect': [[damage, 1, ICE, 0, 1, 20000, 20000, 0, 0, False]],
        # Both Ice status conditions are applied to every enemy. Each condition
        # controls which targeting mode of a subsequent Ice attack it amplifies.
        'm_skill_status_condition_effect': [
            [enfeeble, ENFEEBLE, 60, 60, 20, 20, False, 0],
            [all_target, ALL_TARGET_ICE_DAMAGE_RECEIVED_UP, 60, 60, 30, 30, False, 400],
            [single_target, SINGLE_TARGET_ICE_DAMAGE_RECEIVED_UP, 60, 60, 30, 30, False, 400],
        ],
        'm_skill_passive': [[PARLOR_PERFECTION, PARLOR_PERFECTION, 303, 4, PARLOR_TEXT]],
        'm_skill_passive_level': [[PARLOR_PERFECTION, 1, 1], [PARLOR_PERFECTION, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Frostspell Arcanum (HP+) scaling, with the same stance trigger applied to physical abilities.
    effects = ((2, ICE, 150, 300, 0, 1, ICE_TEXT),
               (22, 0, 100, 200, 6, 2, PHYS_TEXT),
               (1, 1, 70, 150, 0, 1, HP_TEXT))
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(effects):
        effect = PARLOR_PERFECTION * 10 + index + 1
        rows['m_skill_passive_effect_group'].append([PARLOR_PERFECTION, index, kind, detail, effect, 0])
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, 0, value, trigger, filter_group, text, 0, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Gilded Pirouette', BATTLE_TEXT: 'Ultra Gilded Pirouette'},
        'm_skill_passive': {PARLOR_TEXT: 'Parlor Perfection'},
        'm_skill_passive_effect_level': {
            ICE_TEXT: 'Ice Ability Dmg. +{1}%',
            PHYS_TEXT: 'Attack Stance Cmd. Gauge Max.: Phys. Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }

