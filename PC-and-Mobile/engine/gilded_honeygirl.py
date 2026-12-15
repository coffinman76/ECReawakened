"""Aerith's independent Gilded Honeygirl outfit and Global Gear Exchange data."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'aerith-gilded-honeygirl'
TITLE = 'Gilded Honeygirl'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 4095, 4018
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001961, 1004095, 160301001961
REWARD_TEMPLATE = 1004018
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_ABILITY_POT_ALL_ALLIES, QUEEN_BEES_CHARM = 62201, 409501
R_ABILITIES = (BOOST_ABILITY_POT_ALL_ALLIES, QUEEN_BEES_CHARM, 15, 10)
SKILL, DONOR_SKILL = 1040951, 1040181
SKILL_NAME = 'Ultra Golden Sting'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
CHARM_TEXT = 542000000000000 + QUEEN_BEES_CHARM
HEAL_TEXT, DURATION_TEXT, MDEF_TEXT, HP_TEXT = (545000040950101 + i for i in range(4))
ONE_WINGED_ANGEL_ICON = 303

MAGICAL, NON_ELEMENTAL, HEALING = 2, 1, 4
ALL_ALLIES, SELF, OTHER_ALLIES = 4, 5, 6
DAMAGE_OR_HEAL, STATUS_CHANGE, ATB_GAIN, GEAR_USES = 1, 5, 16, 37
EXPLOIT_WEAKNESS, AMP_HEALING, PHYS_WEAPON_BOOST, MAG_WEAPON_BOOST = 11, 23, 34, 35
# The native 450-permil healing multiplier makes this 400 permil after truncation.
HEAL_COEFFICIENT = 889

ACTION_TEMPLATE = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = f'sprites/ability/img_thumb_ability_unique_{DONOR_SKILL}.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a'
_PLAN = {
    'character/004/model/018.d': 'character/004/model/095.d',
    'character/004/pfb_ch004_018.a': 'character/004/pfb_ch004_095.a',
    'data/character/3d/004/dat_asset_character_004018.a': 'data/character/3d/004/dat_asset_character_004095.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    heal, weakness, amp, phys, mag, atb, uses = (SKILL * 10 + index for index in range(1, 8))
    effects = (
        (heal, ALL_ALLIES, DAMAGE_OR_HEAL),
        (weakness, ALL_ALLIES, STATUS_CHANGE),
        (amp, SELF, STATUS_CHANGE),
        (phys, OTHER_ALLIES, STATUS_CHANGE),
        (mag, OTHER_ALLIES, STATUS_CHANGE),
        (atb, OTHER_ALLIES, ATB_GAIN),
        (uses, OTHER_ALLIES, GEAR_USES),
    )

    heal_pot, duration, duration_details, mdef, hp = (QUEEN_BEES_CHARM * 10 + index for index in range(1, 6))
    passive_groups = [(1, 6, heal_pot)]
    # Lunar Tear Hairpin applies duration and extension to the same list of effects.
    # Its two duration bonuses share one text entry.
    passive_groups.extend(
        (kind, detail, duration if (kind, detail) == (16, 1) else duration_details)
        for kind in (16, 17)
        for detail in DURATION_DETAILS
    )
    passive_groups.extend([(1, 5, mdef), (1, 1, hp)])
    passives = (
        (heal_pot, 100, 200, HEAL_TEXT, 0),
        (duration, 200, 400, DURATION_TEXT, 0),
        (duration_details, 200, 400, 0, 0),
        (mdef, 100, 200, MDEF_TEXT, 1),
        (hp, 70, 150, HP_TEXT, 1),
    )

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, NON_ELEMENTAL, 500, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, index, effect, 0] for index, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
            for effect, target, kind in effects
        ],
        'm_skill_damage_effect': [
            [heal, HEALING, NON_ELEMENTAL, 1, 1, HEAL_COEFFICIENT, HEAL_COEFFICIENT, 0, 0, False],
        ],
        'm_skill_status_change_effect': [
            [weakness, EXPLOIT_WEAKNESS, 60, 60, 60, 60, 300, 0],
            [amp, AMP_HEALING, 60, 60, 60, 60, 500, 1],
            [phys, PHYS_WEAPON_BOOST, 60, 60, 20, 20, 300, 0],
            [mag, MAG_WEAPON_BOOST, 60, 60, 20, 20, 300, 0],
        ],
        'm_skill_atb_change_effect': [[atb, 1, 1]],
        'm_skill_costume_count_change_effect': [[uses, 1]],
        'm_skill_passive': [[QUEEN_BEES_CHARM, QUEEN_BEES_CHARM, ONE_WINGED_ANGEL_ICON, 4, CHARM_TEXT]],
        'm_skill_passive_level': [[QUEEN_BEES_CHARM, 1, 1], [QUEEN_BEES_CHARM, 2, 10]],
        'm_skill_passive_effect_group': [
            [QUEEN_BEES_CHARM, index, kind, detail, effect, 0]
            for index, (kind, detail, effect) in enumerate(passive_groups)
        ],
        'm_skill_passive_effect_level': [
            [effect, rank, 0, value, 0, 1, text, party, 0, 0, 0]
            for effect, low, high, text, party in passives
            for rank, value in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra\nGolden Sting'},
        'm_skill_passive': {CHARM_TEXT: "Queen Bee's Charm"},
        'm_skill_passive_effect_level': {
            HEAL_TEXT: 'Healing Pot. +{1}%',
            DURATION_TEXT: ('Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%\n'
                            'Buff/Debuff (Stats/Pot./Res.) Effect Duration Extension +{1}%'),
            MDEF_TEXT: "All allies' Mag. Defense +{1}%",
            HP_TEXT: "All allies' HP +{1}%",
        },
    }

