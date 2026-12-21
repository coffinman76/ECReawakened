"""Angeal's Kalm Innkeeper's Attire for the Global Gear Exchange."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'angeal-kalm-innkeepers-attire'
TITLE = "Kalm Innkeeper's Attire"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 56095, 56006
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001943, 1056095, 160301001943
REWARD_TEMPLATE = 1056006
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

ATB_BOOST_ALL_ALLIES, KALM_HOSPITALITY = 51811, 5609501
R_ABILITIES = (ATB_BOOST_ALL_ALLIES, KALM_HOSPITALITY, 15, 10)
SKILL = 1560951
SKILL_NAME = "Ultra Innkeeper's Sanctuary"
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + KALM_HOSPITALITY
ONE_WINGED_ANGEL_ICON = 303

ALL_ALLIES, SELF = 4, 5
HEAL, BUFF_DEBUFF, STATUS_CHANGE = 1, 3, 5
PROVOKE, REGEN, VEIL = 2, 4, 6
PDEF_UP, MDEF_UP, HIGH = 2, 4, 3

# Greatsword of the Worthy's Shield of the Mighty++ and its Ultra sprite.
DONOR_SKILL = 15601904
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_15601901_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'
_PLAN = {
    'character/056/model/006.d': 'character/056/model/095.d',
    'character/056/pfb_ch056_006.a': 'character/056/pfb_ch056_095.a',
    'data/character/3d/056/dat_asset_character_056006.a': 'data/character/3d/056/dat_asset_character_056095.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    provoke, heal, regen, veil, pdef, mdef = (SKILL * 10 + i for i in range(1, 7))
    effects = (
        (provoke, SELF, STATUS_CHANGE),
        (heal, ALL_ALLIES, HEAL),
        (regen, ALL_ALLIES, STATUS_CHANGE),
        (veil, ALL_ALLIES, STATUS_CHANGE),
        (pdef, ALL_ALLIES, BUFF_DEBUFF),
        (mdef, ALL_ALLIES, BUFF_DEBUFF),
    )

    passive = KALM_HOSPITALITY
    duration, silent, phys, mag, hp = (passive * 10 + i for i in range(1, 6))
    # Lunar Tear Hairpin shares one two-line description across all 70 modifiers.
    groups = [
        (kind, detail, duration if (kind, detail) == (16, 1) else silent)
        for kind in (16, 17) for detail in DURATION_DETAILS
    ]
    groups.extend(((1, 4, phys), (1, 5, mag), (1, 1, hp)))
    # Garish Stand groups both defenses under one label. Double only those two effects.
    levels = (
        (duration, 200, 400, 545000058801201, 0),
        (silent, 200, 400, 0, 0),
        (phys, 100, 200, 545000063401201, 1),
        (mag, 100, 200, 0, 1),
        (hp, 70, 150, 545000063401101, 1),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, 2, 1, 500, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
            for effect, target, kind in effects
        ],
        'm_skill_damage_effect': [[heal, 4, 1, 1, 2, 300, 300, 0, 0, False]],
        'm_skill_status_change_effect': [
            [provoke, PROVOKE, 60, 60, 60, 60, 0, 0],
            [regen, REGEN, 20, 20, 8, 8, 300, 0],
            [veil, VEIL, 40, 40, 10, 10, 100, 0],
        ],
        'm_skill_buff_debuff': [
            [pdef, PDEF_UP, HIGH, HIGH, 30, 30, 10, 10, False],
            [mdef, MDEF_UP, HIGH, HIGH, 30, 30, 10, 10, False],
        ],
        'm_skill_passive': [[passive, passive, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[passive, 1, 1], [passive, 2, 10]],
        'm_skill_passive_effect_group': [
            [passive, i, kind, detail, effect, 0]
            for i, (kind, detail, effect) in enumerate(groups)
        ],
        'm_skill_passive_effect_level': [
            [effect, rank, 0, amount, 0, 1, text, party, 0, 0, 0]
            for effect, low, high, text, party in levels
            for rank, amount in ((1, low), (2, high))
        ],
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: "Ultra Innkeeper's\nSanctuary"},
        'm_skill_passive': {MASTERY_TEXT: 'Kalm Hospitality'},
    }
