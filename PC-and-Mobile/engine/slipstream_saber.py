"""Cloud's Slipstream Saber and its Backdraft C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, ALL_ALLIES, ALL_ENEMIES, ATB, DAMAGE, HASTE, STATUS, ULTIMATE_AWAKENING, _status
from engine.kh_buster_sword import WeaponPack
from engine.twin_stinger import AMP, SALVATION

BACKDRAFT = 10109101
IGNEOUS_SKILL = 10103204
IGNEOUS_ACTION = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{IGNEOUS_SKILL}.a'
IGNEOUS_ICON = f'data/ability/ui/dat_ui_asset_ab{IGNEOUS_SKILL}.a'
ACTION_RESOURCE = 19800007
SUPPORTS = (50202, 50202, 50701)  # MATK Boost I twice, Circle Sigil Boost I.
PASSIVES = (11301, 20201)  # Boost MATK (All Allies), Boost Fire Pot.
MAGICAL, FIRE, SELF = 2, 2, 5
BUFF_DEBUFF, ADDITIONAL = 3, 7
ALWAYS, SINGLE_TARGET, FIRST_USE = 1, 14, 16
FIRE_WEAPON_BOOST, FIRE_DAMAGE_BONUS, FIRE_AMP = 36, 26, 14
FIRE_DAMAGE_UP, FIRE_WEAKNESS = 27, 18
DAMAGE_SCALE = (5000, 6000, 7500, 9000)
HEART_BONUS = (2400, 2900, 3700, 4400)
DURATION = (30, 40, 50, 60)
EXTENSION = (10, 13, 16, 20)
DETAIL_TABLES = {DAMAGE: 'm_skill_damage_effect', ADDITIONAL: 'm_skill_additional_effect',
                 STATUS: 'm_skill_status_change_effect'}


def _damage(value):
    return [MAGICAL, FIRE, 0, 1, value, value, 0, 0, False]


def _attack(tier):
    # Chevron Blade's single-target trigger and multiplier, independent of the damage row.
    return [
        [ALL_ENEMIES, DAMAGE, _damage(DAMAGE_SCALE[tier])],
        [ALL_ENEMIES, ADDITIONAL, [15, False, 1200, 1200], {'single': True}],
    ]


def _base(tier):
    duration, extension = DURATION[tier], EXTENSION[tier]
    potency = (125, 150, 200, 250)[tier]
    return [
        *_attack(tier),
        [SELF, STATUS, _status(FIRE_WEAPON_BOOST, duration, extension, potency)],
        [SELF, STATUS, _status(FIRE_DAMAGE_BONUS, duration, extension, potency)],
        [ALL_ALLIES, STATUS, _status(HASTE, (8, 10, 12, 15)[tier], (2, 3, 4, 5)[tier]), {'first_use': True}],
    ]


def _spade(tier):
    potency, maximum = (1, 2) if tier < 2 else (2, 3)
    duration, extension = (18, 22, 26, 30)[tier], (6, 7, 8, 10)[tier]
    return [[ALL_ALLIES, BUFF_DEBUFF,
             [FIRE_DAMAGE_UP, potency, maximum, duration, duration, extension, extension, False]]]


def _club(tier):
    duration, extension = DURATION[tier], EXTENSION[tier]
    weak, extra = (25, 30, 40, 50)[tier], (5, 6, 8, 10)[tier]
    return [
        *_attack(tier),
        [SELF, STATUS, _status(FIRE_WEAPON_BOOST, duration, extension, (150, 200, 250, 300)[tier])],
        [ALL_ENEMIES, AILMENT, [FIRE_WEAKNESS, weak, weak, extra, extra, False, (200, 200, 300, 300)[tier]]],
        [ALL_ALLIES, STATUS, _status(FIRE_AMP, duration, extension, AMP[tier], 1)],
        [SELF, ATB, [1, 2], {'first_use': True}],
    ]


class SlipstreamSaber(WeaponPack):
    CATALOG_FORMAT = b'slipstream-saber-v1'
    PROGRESSION = 2042  # Companion Arm's +49/+56/+20 point progression.

    def __init__(self):
        super().__init__('slipstream-saber', 'Slipstream Saber', 1, 'Cloud', 1091, 1001, 1001001)
        self.OFFER += 1  # Twin Stinger occupies the first custom Cloud exchange slot.
        self.DRAW_REVEAL_REVISION = 1
        routes = {src: src.replace(str(IGNEOUS_SKILL), str(ACTION_RESOURCE))
                  for src in (IGNEOUS_ACTION, IGNEOUS_ICON)}
        self.ROUTES.update(routes)
        self._PLAN.update(routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes=()):
        # Match Cloud's Twin Stinger for stats and enhancement materials at every rarity.
        donor = next(row for row in rows('m_weapon') if row[0] == SALVATION)
        weapon = additions['m_weapon'][0]
        weapon[1:16] = donor[1:16]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[22] = FIRE, self.WEAPON
        stats = {row[2]: row for row in rows('m_weapon_rarity') if row[1] == SALVATION}
        for rarity in additions['m_weapon_rarity']:
            rarity[4:15] = stats[rarity[2]][4:15]
            rarity[15] = BACKDRAFT
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = BACKDRAFT + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        heart = [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'keep': True,
             'tiers': [[], [], [], []], 'replace': heart},
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': [_spade(t) for t in range(4)]},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': ULTIMATE_AWAKENING},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False, 'tiers': [_club(t) for t in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_buff_debuff', 'm_skill_status_condition_effect', 'm_skill_atb_change_effect',
                      'm_skill_trigger_condition_hp'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, ready):
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = BACKDRAFT + tier
            resource = ACTION_RESOURCE if ready else IGNEOUS_SKILL
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Backdraft' + suffix, 'Backdraft'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, MAGICAL, FIRE, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail, *extras) in enumerate(_base(tier)):
                effect = skill * 10 + position + 1
                options = extras[0] if extras else {}
                trigger = FIRST_USE if options.get('first_use') else SINGLE_TARGET if options.get('single') else ALWAYS
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, trigger, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL_TABLES[kind]].append([effect, *detail])
        additions.update(skills)


PACK = SlipstreamSaber()
