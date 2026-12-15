"""Aerith's Floral Delight outfit and Global Gear Exchange data."""

PACK_ID = 'aerith-floral-delight'
TITLE = 'Floral Delight'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 4096, 4018
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001962, 1004096, 160301001962
REWARD_TEMPLATE = 1004018
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

HIBISCUS_HAIR_ORNAMENT = 409601
R_ABILITIES = (20508, HIBISCUS_HAIR_ORNAMENT, 15, 10)
SKILL, DONOR_SKILL = 1040961, 1040181
SKILL_NAME = 'Ultra Floral Aura'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + HIBISCUS_HAIR_ORNAMENT
HEAL_TEXT, HP_TEXT, EARTH_TEXT = (545000040960101 + index for index in range(3))

MAGICAL, NON_ELEMENTAL, HEALING = 2, 1, 4
ALL_ALLIES = 4
DAMAGE_OR_HEAL, BUFF_DEBUFF, STATUS_CHANGE = 1, 3, 5
EARTH_DAMAGE_UP, EARTH_DAMAGE_BONUS, REGEN = 33, 29, 4
MID, HIGH = 2, 3
# The native healing scale truncates 667 * 450 / 1000 to 300 permil.
HEAL_COEFFICIENT = 667

ACTION_TEMPLATE = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = f'sprites/ability/img_thumb_ability_unique_{DONOR_SKILL}.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/004/model/018.d': 'character/004/model/096.d',
    'character/004/pfb_ch004_018.a': 'character/004/pfb_ch004_096.a',
    'data/character/3d/004/dat_asset_character_004018.a': 'data/character/3d/004/dat_asset_character_004096.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    heal, earth_up, earth_bonus, regen = (SKILL * 10 + index for index in range(1, 5))
    effects = ((heal, DAMAGE_OR_HEAL), (earth_up, BUFF_DEBUFF),
               (earth_bonus, STATUS_CHANGE), (regen, STATUS_CHANGE))
    # Lunar Tear Hairpin healing, Garish Stand party HP, and Elegant Glimmer Earth damage.
    passives = ((1, 6, 100, 200, HEAL_TEXT, 0), (1, 1, 70, 150, HP_TEXT, 1),
                (2, 5, 150, 300, EARTH_TEXT, 0))
    groups, levels = [], []
    for index, (kind, detail, low, high, text, party) in enumerate(passives):
        effect = HIBISCUS_HAIR_ORNAMENT * 10 + index + 1
        groups.append([HIBISCUS_HAIR_ORNAMENT, index, kind, detail, effect, 0])
        for level, potency in ((1, low), (2, high)):
            levels.append([effect, level, 0, potency, 0, 1, text, party, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, NON_ELEMENTAL, 500, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0] for index, (effect, _) in enumerate(effects)],
        'm_skill_effect': [[effect, ALL_ALLIES, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, kind in effects],
        'm_skill_damage_effect': [
            [heal, HEALING, NON_ELEMENTAL, 1, 1, HEAL_COEFFICIENT, HEAL_COEFFICIENT, 0, 0, False],
        ],
        'm_skill_buff_debuff': [[earth_up, EARTH_DAMAGE_UP, MID, HIGH, 40, 40, 10, 10, False]],
        'm_skill_status_change_effect': [
            [earth_bonus, EARTH_DAMAGE_BONUS, 60, 60, 60, 60, 300, 0],
            [regen, REGEN, 20, 20, 8, 8, 300, 0],
        ],
        'm_skill_passive': [[HIBISCUS_HAIR_ORNAMENT, HIBISCUS_HAIR_ORNAMENT, 303, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[HIBISCUS_HAIR_ORNAMENT, 1, 1], [HIBISCUS_HAIR_ORNAMENT, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra\nFloral Aura'},
        'm_skill_passive': {MASTERY_TEXT: 'Hibiscus Hair Ornament'},
        'm_skill_passive_effect_level': {
            HEAL_TEXT: 'Healing Pot. +{1}%',
            HP_TEXT: "All allies' HP +{1}%",
            EARTH_TEXT: 'Earth Ability Dmg. +{1}%',
        },
    }

