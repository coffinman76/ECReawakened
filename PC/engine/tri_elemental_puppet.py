
"""Tri-Elemental Puppet, a local Global PC outfit with an experimental three-element command."""

PACK_ID = 'cait-sith-tri-elemental-puppet'
TITLE = 'Tri-Elemental Puppet'
FOLDER = 'optional-' + PACK_ID
BACKUP = '.' + FOLDER + '-backup'
STAGE_PREFIX = '.' + FOLDER + '-import-'
KNOWN = f'optional-content-known-{PACK_ID}.json'
HEALTH = f'optional-content-health-{PACK_ID}.json'
REVISIONS = f'optional-content-revisions-{PACK_ID}.json'
MANIFEST = f'gameassets/{FOLDER}/manifest.json'
MAX_PACK = 80 * 1024 * 1024

COSTUME, BASE = 7099, 7001
PANEL_RENDER_ENVIRONMENT = COSTUME
SHOP_ITEM, REWARD, REWARD_SET = 301001977, 1007099, 160301001977
TEXT = 102000000000000 + COSTUME
REWARD_TEMPLATE = 1007003
CONSUMPTION = 200000210001
RARITY = 5

ULTIMATE_AWAKENING, BLACK_MAGES_FOCUS = 66601, 709901
R_ABILITIES = (ULTIMATE_AWAKENING, BLACK_MAGES_FOCUS, 20, 10)
SKILL = 1070991
SKILL_TEXT, BATTLE_TEXT = 540000000000000 + SKILL, 541000000000000 + SKILL
FOCUS_TEXT = 542000000000000 + BLACK_MAGES_FOCUS
FIRE_TEXT, ICE_TEXT, LIGHTNING_TEXT, DURATION_TEXT = (545000070990101 + i for i in range(4))
SKILL_NAME = 'Ultra Tri-Disaster'

ALL_ENEMIES, DAMAGE, BUFF_DEBUFF = 2, 1, 3
MAGICAL, NON_ELEMENTAL = 2, 1
FIRE, ICE, LIGHTNING = 2, 3, 4
MID, HIGH = 2, 3
FIRE_RESIST_DOWN, ICE_RESIST_DOWN, LIGHTNING_RESIST_DOWN = 12, 14, 16

# Lunar Tear Hairpin applies duration and extension to both directions of these
# stat, potency and resistance effects, using a shared silent level entry.
DURATION_DETAILS = (
    1, 2, 3, 4, 5, 6, 7, 8, 12, 14, 16, 18, 20, 22, 27, 29, 31, 33, 35, 37,
    11, 13, 15, 17, 19, 21, 28, 30, 32, 34, 36, 38, 48, 49, 50,
)

# Icebolt Megaphone's Deblizzara & Dethundara Surge++ action and Ultra icon.
DONOR_SKILL = 10702704
DONOR_ICON = 'sprites/ability/img_thumb_ability_unique_deblithundara_surge_ultra.a'
ACTION_TEMPLATE = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{DONOR_SKILL}.a'
ACTION_NAME = f'data/ability/action/character/active/costume/dat_action_asset_ab_act{SKILL}.a'
_PLAN = {
    'character/007/model/001.d': 'character/007/model/099.d',
    'character/007/pfb_ch007_001.a': 'character/007/pfb_ch007_099.a',
    'data/character/3d/007/dat_asset_character_007001.a': 'data/character/3d/007/dat_asset_character_007099.a',
    f'data/costume/3d/dat_asset_costume_panel_render_environment_{BASE:07d}.a':
        f'data/costume/3d/dat_asset_costume_panel_render_environment_{COSTUME:07d}.a',
    f'data/costume/ui/dat_ui_asset_costume{BASE:07d}.a':
        f'data/costume/ui/dat_ui_asset_costume{COSTUME:07d}.a',
    f'data/costume/ui/detail/dat_ui_asset_costume_detail{BASE:07d}.a':
        f'data/costume/ui/detail/dat_ui_asset_costume_detail{COSTUME:07d}.a',
    DONOR_ICON: f'sprites/ability/img_thumb_ability_unique_{SKILL}.a',
    f'data/ability/ui/dat_ui_asset_ab{DONOR_SKILL:08d}.a': f'data/ability/ui/dat_ui_asset_ab{SKILL:08d}.a',
}


def _ability_rows():
    fire, ice, lightning, fire_down, ice_down, lightning_down = (SKILL * 10 + i for i in range(1, 7))
    hits = ((fire, FIRE), (ice, ICE), (lightning, LIGHTNING))
    resistances = ((fire_down, FIRE_RESIST_DOWN), (ice_down, ICE_RESIST_DOWN), (lightning_down, LIGHTNING_RESIST_DOWN))
    ordered = (
        *((effect, DAMAGE) for effect, _ in hits),
        *((effect, BUFF_DEBUFF) for effect, _ in resistances),
    )
    party_fire, party_ice, party_lightning, duration_text, duration_silent = (
        BLACK_MAGES_FOCUS * 10 + i for i in range(1, 6)
    )
    party_elements = (
        (FIRE, party_fire, FIRE_TEXT),
        (ICE, party_ice, ICE_TEXT),
        (LIGHTNING, party_lightning, LIGHTNING_TEXT),
    )
    passive_effects = [(2, element, effect) for element, effect, _ in party_elements]
    passive_effects.extend(
        (kind, detail, duration_text if kind == 16 and detail == 1 else duration_silent)
        for kind in (16, 17) for detail in DURATION_DETAILS
    )
    passive_levels = [
        [effect, rank, 0, amount, 0, 1, text, 1, 0, 0, 0]
        for _, effect, text in party_elements for rank, amount in ((1, 100), (2, 200))
    ]
    passive_levels.extend(
        [effect, rank, 0, amount, 0, 1, text, 0, 0, 0, 0]
        for effect, text in ((duration_text, DURATION_TEXT), (duration_silent, 0))
        for rank, amount in ((1, 200), (2, 400))
    )
    return {
        'm_skill_character_costume': [[COSTUME, SKILL, 0]],
        'm_skill_active': [[SKILL, SKILL, SKILL, 4, 3]],
        # There is one command-level element field. The three damage rows carry
        # the actual elements, with a neutral command-level tag.
        'm_skill_base': [[SKILL, MAGICAL, NON_ELEMENTAL, 1000, SKILL, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[SKILL, 1, SKILL]],
        'm_skill_effect_group': [[SKILL, i, effect, 0] for i, (effect, _) in enumerate(ordered)],
        'm_skill_effect': [[effect, ALL_ENEMIES, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for effect, kind in ordered],
        'm_skill_damage_effect': [
            [effect, MAGICAL, element, 0, 1, 5000, 5000, 0, 0, False] for effect, element in hits
        ],
        'm_skill_buff_debuff': [
            [effect, resistance, MID, HIGH, 40, 40, 10, 10, False] for effect, resistance in resistances
        ],
        'm_skill_passive': [[BLACK_MAGES_FOCUS, BLACK_MAGES_FOCUS, 303, 4, FOCUS_TEXT]],
        'm_skill_passive_level': [[BLACK_MAGES_FOCUS, 1, 1], [BLACK_MAGES_FOCUS, 2, 10]],
        'm_skill_passive_effect_group': [
            [BLACK_MAGES_FOCUS, i, kind, detail, effect, 0]
            for i, (kind, detail, effect) in enumerate(passive_effects)
        ],
        'm_skill_passive_effect_level': passive_levels,
    }


def _ability_texts():
    return {
        'm_skill_base': {SKILL_TEXT: SKILL_NAME, BATTLE_TEXT: SKILL_NAME},
        'm_skill_passive': {FOCUS_TEXT: "Black Mage's Focus"},
        'm_skill_passive_effect_level': {
            FIRE_TEXT: "All Allies' Fire Ability Dmg. +{1}%",
            ICE_TEXT: "All Allies' Ice Ability Dmg. +{1}%",
            LIGHTNING_TEXT: "All Allies' Lightning Ability Dmg. +{1}%",
            DURATION_TEXT: ('Buff/Debuff (Stats/Pot./Res.) Effect Duration +{1}%\n'
                            'Buff/Debuff (Stats/Pot./Res.) Effect Duration Extension +{1}%'),
        },
    }

