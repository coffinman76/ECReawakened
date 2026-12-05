"""Young Sephiroth's Covert Operative Attire and Global battle data."""

PACK_ID = 'sephiroth-covert-operative-attire'
TITLE = 'Covert Operative Attire'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 49099, 49001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001974, 1049099, 160301001974
REWARD_TEMPLATE = 1049002
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_LIGHTNING_ALLIES, TURKS_PROTOCOL = 20408, 4909901
R_ABILITIES = (BOOST_LIGHTNING_ALLIES, TURKS_PROTOCOL, 15, 10)
SKILL = 1490991
SKILL_NAME = 'Ultra Covert Execution'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
PROTOCOL_TEXT = 542000000000000 + TURKS_PROTOCOL
STANCE_TEXT, LIGHTNING_TEXT, HP_TEXT = (54500490990101 + i for i in range(3))

ALL_ENEMIES, DAMAGE, STATUS_CONDITION = 2, 1, 2
PHYSICAL_AND_MAGICAL, LIGHTNING = 3, 4
TORPOR = 43
SINGLE_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP = 35
ALL_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP = 36

# Banesword Style has no gear command of its own. Its paired Pandemonic Sword
# supplies the Lightning Storm++ action and Ultra artwork.
DONOR_SKILL = 14903304
DONOR_ICON = 'sprites/ability/img_thumb_ability_unique_14903301_ultra.a'
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/049/model/001.d': 'character/049/model/099.d',
    'character/049/pfb_ch049_001.a': 'character/049/pfb_ch049_099.a',
    'data/character/3d/049/dat_asset_character_049001.a': 'data/character/3d/049/dat_asset_character_049099.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    DONOR_ICON: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, torpor, single_received, all_received = (SKILL * 10 + i for i in range(1, 5))
    effects = ((damage, DAMAGE), (torpor, STATUS_CONDITION),
               (single_received, STATUS_CONDITION), (all_received, STATUS_CONDITION))
    # Match the 1- and 10-point native tiers for Savior's Creed, Elegant Glimmer
    # with the element changed to Lightning, and Windspell Arcanum (HP+).
    passives = (
        (22, 0, 100, 200, 6, 2, STANCE_TEXT),
        (23, 0, 100, 200, 6, 2, 0),
        (2, LIGHTNING, 150, 300, 0, 1, LIGHTNING_TEXT),
        (1, 1, 70, 150, 0, 1, HP_TEXT),
    )
    groups, levels = [], []
    for seq, (kind, detail, low, high, trigger, filter_group, text) in enumerate(passives):
        effect = TURKS_PROTOCOL * 10 + seq + 1
        groups.append([TURKS_PROTOCOL, seq, kind, detail, effect, 0])
        for level, amount in ((1, low), (2, high)):
            levels.append([effect, level, 0, amount, trigger, filter_group, text, 0, 0, 0, 0])
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL_AND_MAGICAL, LIGHTNING, 1000, SKILL, SKILL_TEXT,
                          0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, seq, effect, 0] for seq, (effect, _) in enumerate(effects)],
        'm_skill_effect': [[effect, ALL_ENEMIES, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, kind in effects],
        'm_skill_damage_effect': [[damage, PHYSICAL_AND_MAGICAL, LIGHTNING, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [torpor, TORPOR, 8, 8, 0, 0, False, 500],
            [single_received, SINGLE_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [all_received, ALL_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_passive': [[TURKS_PROTOCOL, TURKS_PROTOCOL, 303, 4, PROTOCOL_TEXT]],
        'm_skill_passive_level': [[TURKS_PROTOCOL, 1, 1], [TURKS_PROTOCOL, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {PROTOCOL_TEXT: "Turk's Protocol"},
        'm_skill_passive_effect_level': {
            STANCE_TEXT: 'Attack Stance Cmd. Gauge Max.: Own Phys. & Mag. Ability Dmg. +{1}%',
            LIGHTNING_TEXT: 'Lightning Ability Dmg. +{1}%',
            HP_TEXT: 'HP +{1}%',
        },
    }
