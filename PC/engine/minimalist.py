"""Reviewed gameplay and asset identities for Cloud's Global Wall Market outfit."""

PACK_ID = 'wall-market-minimalist-dress'
TITLE = 'Minimalist Dress'
COLLECTION = 'Wall Market'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 1097, 1016
PANEL_RENDER_ENVIRONMENT = BASE
SHOP_ITEM, REWARD, REWARD_SET = 301001988, 1001097, 160301001988
TEXT = 102000000001097
REWARD_TEMPLATE = 1001016
CONSUMPTION = 200000210001
RARITY = 5

STOIC_POISE = 109701
R_ABILITIES = (26601, STOIC_POISE, 20, 10)
SKILL = 1010971
WATER = 6
WATER_WEAPON_BOOST = 40
WATER_RESISTANCE_DOWN = 20

ACTION_TEMPLATE = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1010161.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act1010971.a'
_PLAN = {
    'character/001/model/016.d': 'character/001/model/097.d',
    'character/001/pfb_ch001_016.a': 'character/001/pfb_ch001_097.a',
    'data/character/3d/001/dat_asset_character_001016.a': 'data/character/3d/001/dat_asset_character_001097.a',
    'data/costume/ui/dat_ui_asset_costume0001016.a': 'data/costume/ui/dat_ui_asset_costume0001097.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0001016.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0001097.a',
    'sprites/ability/img_thumb_ability_unique_1010161.a': 'sprites/ability/img_thumb_ability_unique_1010971.a',
    'data/ability/ui/dat_ui_asset_ab01010161.a': 'data/ability/ui/dat_ui_asset_ab01010971.a',
}

SKILL_TEXT, BATTLE_TEXT = 540000001010971, 541000001010971
POISE_TEXT = 542000000109701
ELEMENT_TEXT, HP_TEXT = 545000010970101, 545000010970102


def _ability_rows():
    damage, boost, resist = (SKILL * 10 + i for i in (1, 2, 3))
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 1, WATER, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, order, effect, 0]
                                 for order, effect in enumerate((damage, boost, resist))],
        # Target 2 is all enemies, and target 4 is all allies.
        'm_skill_effect': [[effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, target, kind in ((damage, 2, 1), (boost, 4, 5), (resist, 2, 3))],
        'm_skill_damage_effect': [[damage, 1, WATER, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_change_effect': [[boost, WATER_WEAPON_BOOST, 60, 60, 20, 20, 300, 0]],
        'm_skill_buff_debuff': [[resist, WATER_RESISTANCE_DOWN, 2, 3, 30, 30, 10, 10, False]],
        'm_skill_passive': [[STOIC_POISE, STOIC_POISE, 303, 4, POISE_TEXT]],
        'm_skill_passive_level': [[STOIC_POISE, 1, 1], [STOIC_POISE, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Maiden's Grace has six elemental bonuses and HP, all wearer-only.
    effects = [(2, element, 150, 300, ELEMENT_TEXT if element == 2 else 0)
               for element in range(2, 8)]
    effects.append((1, 1, 70, 150, HP_TEXT))
    for order, (kind, detail, low, high, text) in enumerate(effects):
        effect = STOIC_POISE * 10 + order + 1
        rows['m_skill_passive_effect_group'].append([STOIC_POISE, order, kind, detail, effect, 0])
        for level, coefficient in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, 0, coefficient, 0, 1, text, 0, 0, 0, 0])
    return rows


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: 'Ultra Reluctant Waltz', BATTLE_TEXT: 'Ultra Reluctant Waltz'},
        'm_skill_passive': {POISE_TEXT: 'Stoic Poise'},
        'm_skill_passive_effect_level': {
            ELEMENT_TEXT: 'Fire/Ice/Lightning/Earth/Water/Wind Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
