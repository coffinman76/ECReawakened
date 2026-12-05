"""Gilded Rosa Gown's independent Global optional outfit and combat data."""

PACK_ID = 'tifa-gilded-rosa-gown'
TITLE = 'Gilded Rosa Gown'
COLLECTION = 'Loveless'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 3096, 3019
PANEL_RENDER_ENVIRONMENT = BASE
SHOP_ITEM, REWARD, REWARD_SET = 301001986, 1003096, 160301001986
TEXT = 102000000003096
REWARD_TEMPLATE = 1003019
CONSUMPTION = 200000210001
RARITY = 5

MAIDENS_VOW = 309601
R_ABILITIES = (62201, MAIDENS_VOW, 15, 10)
SKILL = 1030961
LIFEGUARD_WRAPS_ACTION = 10301904

ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{LIFEGUARD_WRAPS_ACTION}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/003/model/019.d': 'character/003/model/096.d',
    'character/003/pfb_ch003_019.a': 'character/003/pfb_ch003_096.a',
    'data/character/3d/003/dat_asset_character_003019.a': 'data/character/3d/003/dat_asset_character_003096.a',
    'data/costume/ui/dat_ui_asset_costume0003019.a': 'data/costume/ui/dat_ui_asset_costume0003096.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0003019.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0003096.a',
    'sprites/ability/img_thumb_ability_unique_10301901_ultra.a': f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    'data/ability/ui/dat_ui_asset_ab10301904.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}
SKILL_TEXT, BATTLE_TEXT = 540000001030961, 541000001030961
VOW_TEXT = 542000000309601
MAG_TEXT, HP_TEXT, DURATION_TEXT = 545000030960101, 545000030960102, 545000030960103

SINGLE_ALLY, SELF = 3, 5
DAMAGE_OR_HEAL, STAT_CHANGE, STATUS_CHANGE = 1, 3, 5
PATK, MATK = 1, 3
HASTE, PHYS_AMP, MAG_AMP, PHYS_WEAPON, MAG_WEAPON = 5, 12, 13, 34, 35
MAGICAL, NON_ELEMENTAL, HEALING = 2, 1, 4
# The native heal calculation applies a 450-permil multiplier.
# 1445 * 450 // 1000 is 650 permil, or 65% of Healing Potency.
HEAL_COEFFICIENT = 1445


def _ability_rows():
    # Sequence zero is both the primary target selector and the first description line.
    # Healing Waves uses the HEAL stat and recovery coefficient. This version targets one ally.
    effects = (
        (SINGLE_ALLY, DAMAGE_OR_HEAL, (HEALING, NON_ELEMENTAL, 1, 1, HEAL_COEFFICIENT, HEAL_COEFFICIENT, 0, 0, False)),
        (SINGLE_ALLY, STAT_CHANGE, (PATK, 3, 4, 60, 60, 20, 20, False)),
        (SINGLE_ALLY, STAT_CHANGE, (MATK, 3, 4, 60, 60, 20, 20, False)),
        (SELF, STAT_CHANGE, (PATK, 3, 4, 60, 60, 20, 20, False)),
        (SELF, STAT_CHANGE, (MATK, 3, 4, 60, 60, 20, 20, False)),
        (SINGLE_ALLY, STATUS_CHANGE, (PHYS_WEAPON, 60, 60, 20, 20, 400, 0)),
        (SINGLE_ALLY, STATUS_CHANGE, (MAG_WEAPON, 60, 60, 20, 20, 400, 0)),
        (SELF, STATUS_CHANGE, (PHYS_WEAPON, 60, 60, 20, 20, 400, 0)),
        (SELF, STATUS_CHANGE, (MAG_WEAPON, 60, 60, 20, 20, 400, 0)),
        (SINGLE_ALLY, STATUS_CHANGE, (PHYS_AMP, 60, 60, 20, 20, 500, 1)),
        (SINGLE_ALLY, STATUS_CHANGE, (MAG_AMP, 60, 60, 20, 20, 500, 1)),
        (SINGLE_ALLY, STATUS_CHANGE, (HASTE, 20, 20, 6, 6, 0, 0)),
    )
    detail_tables = {DAMAGE_OR_HEAL: 'm_skill_damage_effect', STAT_CHANGE: 'm_skill_buff_debuff',
                     STATUS_CHANGE: 'm_skill_status_change_effect'}
    rows = {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 3, 2]],
        'm_skill_base': [[SKILL, MAGICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [],
        'm_skill_effect': [],
        'm_skill_passive': [[MAIDENS_VOW, MAIDENS_VOW, 303, 4, VOW_TEXT]],
        'm_skill_passive_level': [[MAIDENS_VOW, 1, 1], [MAIDENS_VOW, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    rows.update({table: [] for table in detail_tables.values()})
    for index, (target, kind, detail) in enumerate(effects):
        effect = SKILL * 100 + index + 1
        rows['m_skill_effect_group'].append([SKILL, index, effect, 0])
        rows['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
        rows[detail_tables[kind]].append([effect, *detail])

    # Elegant Glimmer's magic/HP thresholds and Beach Agent's duration-only
    # effect group. Beach Agent's ratio of 30/60 scales here to 15/30.
    passives = ((23, 0, 100, 200, 6, 2, MAG_TEXT),
                (1, 1, 70, 150, 0, 1, HP_TEXT),
                (16, 1, 150, 300, 0, 1, DURATION_TEXT))
    for index, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = MAIDENS_VOW * 10 + index + 1
        rows['m_skill_passive_effect_group'].append([MAIDENS_VOW, index, kind, detail, effect, 0])
        for level, value in ((1, low), (2, high)):
            rows['m_skill_passive_effect_level'].append(
                [effect, level, 0, value, trigger, filter_group, text, 0, 0, 0, 0])
    return rows


def _ability_texts():
    name = "Ultra Rosa's Devotion"
    return {
        'm_skill_base': {SKILL_TEXT: name, BATTLE_TEXT: name},
        'm_skill_passive': {VOW_TEXT: "Maiden's Vow"},
        'm_skill_passive_effect_level': {
            MAG_TEXT: 'Attack Stance Cmd. Gauge Max.: Mag. Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
            DURATION_TEXT: 'Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%',
        },
    }
