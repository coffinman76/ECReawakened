"""Chocobo Wrangler for Glenn in the Global Gear Exchange."""

PACK_ID = 'glenn-chocobo-wrangler'
TITLE = "Chocobo Wrangler"
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 50098, 50002
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001950, 1050098, 160301001950
REWARD_TEMPLATE = 1050002
CONSUMPTION = 200000210001
RARITY = 5
TEXT = 102000000000000 + COSTUME

BOOST_LIGHTNING_ALLIES, HIGH_STAKES_GAMBLER = 20408, 5009801
R_ABILITIES = (BOOST_LIGHTNING_ALLIES, HIGH_STAKES_GAMBLER, 15, 10)
SKILL = 1500981
SKILL_NAME = 'Ultra Heads or Tails'
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
MASTERY_TEXT = 542000000000000 + HIGH_STAKES_GAMBLER
PDEF_TEXT, MDEF_TEXT, HP_TEXT, TIER_TEXT = (545000500980101 + i for i in range(4))

ALL_ENEMIES, ALL_ALLIES, SELF = 2, 4, 5
DAMAGE, STATUS_CONDITION, BUFF_DEBUFF, STATUS_CHANGE, ATB_CHANGE = 1, 2, 3, 5, 16
MAGICAL, LIGHTNING = 2, 4
WATER_RESIST_UP, HIGH = 19, 3
PROVOKE, VEIL = 2, 6
ALL_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP = 36
CERTAIN, HALF_CHANCE = 1000, 500
ONE_WINGED_ANGEL_ICON = 303
RESIST_DOWN = (12, 14, 16, 18, 20, 22)  # Fire, Ice, Lightning, Earth, Water, Wind.

# Shockbuster supplies both the action and the Ultra icon.
DONOR_SKILL = 15001004
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
ICON_TEMPLATE = 'sprites/ability/img_thumb_ability_common_area_thundaga_ultra.a'
ICON_UI_TEMPLATE = f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL}.a'

_PLAN = {
    'character/050/model/002.d': 'character/050/model/098.d',
    'character/050/pfb_ch050_002.a': 'character/050/pfb_ch050_098.a',
    'data/character/3d/050/dat_asset_character_050002.a': 'data/character/3d/050/dat_asset_character_050098.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    # Glenn 004 embeds both portraits. Cake Breaker links its stock thumbnail externally.
    'data/costume/ui/dat_ui_asset_costume0050004.a': f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    ICON_TEMPLATE: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    ICON_UI_TEMPLATE: f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    damage, resist, provoke, received, veil, atb = (SKILL * 10 + i for i in range(1, 7))
    effects = (
        (damage, ALL_ENEMIES, DAMAGE, CERTAIN),
        (resist, ALL_ALLIES, BUFF_DEBUFF, CERTAIN),
        (provoke, SELF, STATUS_CHANGE, CERTAIN),
        (received, ALL_ENEMIES, STATUS_CONDITION, CERTAIN),
        (veil, SELF, STATUS_CHANGE, CERTAIN),
        (atb, ALL_ALLIES, ATB_CHANGE, HALF_CHANCE),
    )
    passive = HIGH_STAKES_GAMBLER
    groups, levels = [], []
    for i, (stat, text) in enumerate(((4, PDEF_TEXT), (5, MDEF_TEXT), (1, HP_TEXT))):
        effect = passive * 10 + i + 1
        groups.append([passive, i, 1, stat, effect, 0])
        for rank, amount in ((1, 70), (2, 150)):
            levels.append([effect, rank, 0, amount, 0, 1, text, 1, 0, 0, 0])

    # Like 1 Gil Bread, raise only the ceiling at both ranks and show one shared label.
    for i, debuff in enumerate(RESIST_DOWN, start=3):
        effect = passive * 10 + i + 1
        groups.append([passive, i, 25, debuff, effect, 0])
        for rank in (1, 2):
            levels.append([effect, rank, 1, 0, 0, 1, TIER_TEXT if i == 3 else 0, 0, 0, 0, 0])

    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 2]],
        'm_skill_base': [[SKILL, MAGICAL, LIGHTNING, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, *_) in enumerate(effects)],
        'm_skill_effect': [
            [effect, target, kind, effect, chance, chance, 1, 0, 0, False, 0, 0]
            for effect, target, kind, chance in effects
        ],
        'm_skill_damage_effect': [[damage, MAGICAL, LIGHTNING, 0, 1, 12000, 12000, 0, 0, False]],
        'm_skill_buff_debuff': [[resist, WATER_RESIST_UP, HIGH, HIGH, 30, 30, 10, 10, False]],
        'm_skill_status_change_effect': [
            [provoke, PROVOKE, 60, 60, 20, 20, 0, 0],
            [veil, VEIL, 60, 60, 20, 20, 100, 0],
        ],
        'm_skill_status_condition_effect': [
            [received, ALL_TARGET_LIGHTNING_DAMAGE_RECEIVED_UP, 60, 60, 20, 20, False, 400],
        ],
        'm_skill_atb_change_effect': [[atb, 1, 2]],
        'm_skill_passive': [[passive, passive, ONE_WINGED_ANGEL_ICON, 4, MASTERY_TEXT]],
        'm_skill_passive_level': [[passive, 1, 1], [passive, 2, 10]],
        'm_skill_passive_effect_group': groups,
        'm_skill_passive_effect_level': levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: 'Ultra\nHeads or Tails'},
        'm_skill_passive': {MASTERY_TEXT: 'High-Stakes Gambler'},
        'm_skill_passive_effect_level': {
            PDEF_TEXT: "All allies' Phys. Defense +{1}%",
            MDEF_TEXT: "All allies' Mag. Defense +{1}%",
            HP_TEXT: "All allies' HP +{1}%",
            TIER_TEXT: ('When granting Fire/Ice/Lightning/Earth/Water/Wind Resist. Down: Max. Pot. Tier +1\n'
                        '(Only affects max. tier)'),
        },
    }
