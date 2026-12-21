"""Corel Gym Wear for Lucia in the Global Gear Exchange."""

from engine.modest import DURATION_DETAILS

PACK_ID = 'lucia-corel-gym-wear'
TITLE = "Corel Gym Wear"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 52095, 52009
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001945, 1052095, 160301001945
REWARD_TEMPLATE = 1052009
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

ATB_BOOST_ALL_ALLIES, PEAK_ENDURANCE = 51811, 5209501
R_ABILITIES = (ATB_BOOST_ALL_ALLIES, PEAK_ENDURANCE, 15, 10)
SKILL = 1520951
SKILL_NAME = 'Ultra Cardio Blitz'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + PEAK_ENDURANCE
ONE_WINGED_ANGEL_ICON = 303

SINGLE_ENEMY, ALL_ALLIES, SELF = 1, 4, 5
DAMAGE, STATUS_CHANGE, ATB_GAIN, COMMAND_GAUGE = 1, 5, 16, 30
PHYSICAL, NON_ELEMENTAL = 1, 1
ENLIVEN, AMP_PHYSICAL = 52, 12
ALWAYS = 1

# Barn Swallow's tier 04 action and UI use its tier 01 Ultra sprite.
DONOR_SKILL = 15201604
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_unique_15201601_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'

_PLAN = {
    'character/052/model/009.d': 'character/052/model/095.d',
    'character/052/pfb_ch052_009.a': 'character/052/pfb_ch052_095.a',
    'data/character/3d/052/dat_asset_character_052009.a': 'data/character/3d/052/dat_asset_character_052095.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, enliven, amp, atb, gauge = (SKILL * 10 + i for i in range(1, 6))
    effects = (
        (damage, SINGLE_ENEMY, DAMAGE),
        (enliven, ALL_ALLIES, STATUS_CHANGE),
        (amp, ALL_ALLIES, STATUS_CHANGE),
        (atb, ALL_ALLIES, ATB_GAIN),
        # Stock Command Gauge effects address the shared gauge once via the caster.
        (gauge, SELF, COMMAND_GAUGE),
    )

    passive = PEAK_ENDURANCE
    duration, silent, patk, hp = (passive * 10 + i for i in range(1, 5))
    # Lunar Tear Hairpin displays duration and extension together across all 70 modifiers.
    groups = [
        (kind, detail, duration if (kind, detail) == (16, 1) else silent)
        for kind in (16, 17) for detail in DURATION_DETAILS
    ]
    groups.extend(((1, 2, patk), (1, 1, hp)))
    levels = (
        (duration, 200, 400, 545000058801201, 0),
        (silent, 200, 400, 0, 0),
        (patk, 70, 150, 545000065101101, 1),
        (hp, 70, 150, 545000063401101, 1),
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, PHYSICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _, _) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, 1000, 1000, ALWAYS, 0, 0, False, 0, 0]
            for effect, target, kind in effects
        ],
        'm_skill_damage_effect': [[damage, PHYSICAL, NON_ELEMENTAL, 0, 1, 10000, 10000, 0, 0, False]],
        'm_skill_status_change_effect': [
            [enliven, ENLIVEN, 60, 60, 20, 20, 0, 0],
            [amp, AMP_PHYSICAL, 60, 60, 20, 20, 300, 1],
        ],
        'm_skill_atb_change_effect': [[atb, 1, 1]],
        'm_skill_tactics_gauge_change_effect': [[gauge, 1, 300]],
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
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra Cardio\nBlitz'},
        'm_skill_passive': {MASTERY_TEXT: "Peak Endurance"},
    }
