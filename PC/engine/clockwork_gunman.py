"""Clockwork Gunman's independent Global outfit and combat data."""

PACK_ID = 'vincent-clockwork-gunman'
TITLE = 'Clockwork Gunman'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 8096, 8009
PANEL_RENDER_ENVIRONMENT = 8004
SHOP_ITEM, REWARD, REWARD_SET = 301001984, 1008096, 160301001984
TEXT = 102000000008096
REWARD_TEMPLATE = 1008009
CONSUMPTION = 200000210001
RARITY = 5

BOOST_ELEM_POT_ARCANUM_ALL_ALLIES = 60801
CLOCKWORK_PURSUIT = 809601
R_ABILITIES = (BOOST_ELEM_POT_ARCANUM_ALL_ALLIES, CLOCKWORK_PURSUIT, 45, 10)
SKILL = 1080961
SKILL_TEXT, BATTLE_TEXT = 540000001080961, 541000001080961
PURSUIT_TEXT = 542000000809601
ATTACK_TEXT, DURATION_TEXT, ABILITY_TEXT, ELEMENT_TEXT = (545000080960101 + i for i in range(4))

SINGLE_ENEMY, DAMAGE, STATUS_CONDITION = 1, 1, 2
MAGICAL, NON_ELEMENTAL = 2, 1
TORPOR, SINGLE_TARGET_MAGIC_DAMAGE_RECEIVED_UP, ENFEEBLE = 43, 28, 16

# Native Galian Roar's Chaos Claw++ supplies the battle action and Ultra art.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10802704.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/008/model/009.d': 'character/008/model/096.d',
    'character/008/pfb_ch008_009.a': 'character/008/pfb_ch008_096.a',
    'data/character/3d/008/dat_asset_character_008009.a': 'data/character/3d/008/dat_asset_character_008096.a',
    'data/costume/ui/dat_ui_asset_costume0008009.a': 'data/costume/ui/dat_ui_asset_costume0008096.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0008009.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0008096.a',
    'sprites/ability/img_thumb_ability_unique_10802701_ultra.a': f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    'data/ability/ui/dat_ui_asset_ab10802704.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}

# Beach Agent's initial-duration targets, including the later native stat details.
DURATION_DETAILS = (1, 2, 3, 4, 5, 6, 7, 8, 12, 14, 16, 18, 20, 22,
                    27, 29, 31, 33, 35, 37, 11, 13, 15, 17, 19, 21,
                    28, 30, 32, 34, 36, 38, 48, 49, 50)


def build_ability_rows(costume_id, skill_id, passive_id):
    skill_text = 540000000000000 + skill_id
    battle_text = 541000000000000 + skill_id
    passive_text = 542000000000000 + passive_id
    attack_text, duration_text, ability_text, element_text = (
        545000000000001 + passive_id * 100 + index for index in range(4)
    )
    damage, torpor, magic_received, enfeeble = (skill_id * 10 + i for i in range(1, 5))
    effects = ((damage, DAMAGE), (torpor, STATUS_CONDITION),
               (magic_received, STATUS_CONDITION), (enfeeble, STATUS_CONDITION))
    rows = {
        'm_skill_character_costume': [[costume_id, skill_id, 0]],
        'm_skill_active': [[skill_id, skill_id, skill_id, 4, 2]],
        'm_skill_base': [[skill_id, MAGICAL, NON_ELEMENTAL, 1000, skill_id, skill_text, 0, 0, battle_text, False]],
        'm_skill_base_level': [[skill_id, 1, skill_id]],
        'm_skill_effect_group': [[skill_id, i, effect, 0] for i, (effect, _) in enumerate(effects)],
        'm_skill_effect': [[effect, SINGLE_ENEMY, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, kind in effects],
        'm_skill_damage_effect': [[damage, MAGICAL, NON_ELEMENTAL, 0, 1, 20000, 20000, 0, 0, False]],
        'm_skill_status_condition_effect': [
            [torpor, TORPOR, 8, 8, 0, 0, False, 500],
            [magic_received, SINGLE_TARGET_MAGIC_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
            [enfeeble, ENFEEBLE, 60, 60, 20, 20, False, 0],
        ],
        'm_skill_passive': [[passive_id, passive_id, 303, 4, passive_text]],
        'm_skill_passive_level': [[passive_id, 1, 1], [passive_id, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }

    # Ark of Life's party attack, Beach Agent's duration, Savior's Creed's
    # attack stance condition, and Maiden's Grace's six wearer-only elements.
    groups = [
        (1, (2, 3), 50, 100, 0, 1, attack_text, 1),
        (16, DURATION_DETAILS, 150, 300, 0, 1, duration_text, 0),
        (22, (0,), 100, 200, 6, 2, ability_text, 0),
        (23, (0,), 100, 200, 6, 2, 0, 0),
        (2, range(2, 8), 150, 300, 0, 1, element_text, 0),
    ]
    sequence = 0
    for kind, details, low, high, trigger, filter_group, text, party in groups:
        for detail in details:
            effect = passive_id * 100 + sequence + 1
            rows['m_skill_passive_effect_group'].append([passive_id, sequence, kind, detail, effect, 0])
            for level, value in ((1, low), (2, high)):
                rows['m_skill_passive_effect_level'].append(
                    [effect, level, 0, value, trigger, filter_group, text, party, 0, 0, 0])
            sequence += 1
            text = 0
    return rows


def build_ability_texts(skill_id, passive_id, name, passive_name):
    skill_text = 540000000000000 + skill_id
    battle_text = 541000000000000 + skill_id
    passive_text = 542000000000000 + passive_id
    attack_text, duration_text, ability_text, element_text = (
        545000000000001 + passive_id * 100 + index for index in range(4)
    )
    return {
        'm_skill_base': {skill_text: name, battle_text: name},
        'm_skill_passive': {passive_text: passive_name},
        'm_skill_passive_effect_level': {
            attack_text: "All Allies' Phys. & Mag. Attack +{1}%",
            duration_text: 'Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%',
            ability_text: 'Attack Stance Cmd. Gauge Max.: Own Phys. & Mag. Ability Dmg. +{1}%',
            element_text: 'Fire/Ice/Lightning/Earth/Water/Wind Ability Dmg. +{1}%',
        },
    }



def _ability_rows():
    return build_ability_rows(COSTUME, SKILL, CLOCKWORK_PURSUIT)


def _ability_texts():
    return build_ability_texts(SKILL, CLOCKWORK_PURSUIT, 'Ultra Clockwork Barrage', 'Clockwork Pursuit')
