"""Vincent's Executive's Shotgun and its Thunderclap C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, ALL_ALLIES, DAMAGE, GAUGE, SINGLE_ENEMY, STATUS, ULTIMATE_AWAKENING, _status
from engine.kh_buster_sword import WeaponPack
from engine.twin_stinger import AMP, SALVATION


SHORTBARREL = 8005
SHORTBARREL_SKILL = 10800501
THUNDERCLAP = 10809101
ACTION_RESOURCE = 19800004
STORMROUND_TIMELINE = 'character/008/battle/action/weaponskill/ssr/wp_0005_wind.d'
STORMROUND_ACTION = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10800504.a'
ELECTRO_ICON = 'data/ability/ui/dat_ui_asset_ab10802604.a'
LIGHTNING_EFFECT = 'effect/battle/common/weaponskill.d'
SUPPORTS = (50201, 50201, 50901)  # PATK Boost I, PATK Boost I, Triangle Sigil Boost I.
PASSIVES = (11201, 20401)  # Boost PATK (All Allies), Boost Lightning Pot.
DIAMOND_SIGIL = 4101

PHYSICAL, LIGHTNING = 1, 4
BUFF_DEBUFF, SELF = 3, 5
LIGHTNING_WEAPON_BOOST, LIGHTNING_DAMAGE_BONUS, LIGHTNING_AMP = 38, 28, 16
LIGHTNING_DAMAGE_UP, LIGHTNING_WEAKNESS = 31, 20
DAMAGE_SCALE = (7400, 8900, 11100, 13400)
HEART_BONUS = (1800, 2200, 2800, 3400)
DURATION = (30, 40, 50, 60)
EXTENSION = (10, 13, 16, 20)
DETAIL = {DAMAGE: 'm_skill_damage_effect', STATUS: 'm_skill_status_change_effect',
          GAUGE: 'm_skill_special_gauge_change_effect'}


def _damage(potency):
    return [PHYSICAL, LIGHTNING, 0, 1, potency, potency, 0, 0, False]


def _base(tier):
    duration, extension = DURATION[tier], EXTENSION[tier]
    return [
        (SINGLE_ENEMY, DAMAGE, _damage(DAMAGE_SCALE[tier]), 1),
        (SELF, STATUS, _status(LIGHTNING_WEAPON_BOOST, duration, extension, (150, 200, 250, 300)[tier]), 1),
        (SELF, STATUS, _status(LIGHTNING_DAMAGE_BONUS, duration, extension, (100, 120, 160, 200)[tier]), 1),
        (ALL_ALLIES, STATUS, _status(LIGHTNING_AMP, duration, extension, AMP[tier], 1), 1),
        (SELF, GAUGE, [1, 1, (250, 300, 400, 500)[tier], 0], 16),
    ]


def _spade(tier):
    potency, maximum = ((1, 2), (1, 2), (2, 3), (3, 3))[tier]
    duration, extension = (18, 22, 26, 30)[tier], (3, 4, 5, 6)[tier]
    return [[SELF, BUFF_DEBUFF, [LIGHTNING_DAMAGE_UP, potency, maximum,
                               duration, duration, extension, extension, False], {'hp': [500, 1000]}]]


def _club(tier):
    duration, extension = (25, 30, 40, 50)[tier], (5, 6, 8, 10)[tier]
    return [[SINGLE_ENEMY, AILMENT, [LIGHTNING_WEAKNESS, duration, duration, extension, extension,
                                    False, (200, 200, 300, 300)[tier]]]]


class ExecutivesShotgun(WeaponPack):
    CATALOG_FORMAT = b'executives-shotgun-v1'
    PROGRESSION = 2042  # Companion Arm's +49/+56/+20 progression.
    SUPPLEMENTAL_DEPENDENCIES = {STORMROUND_TIMELINE: (LIGHTNING_EFFECT,), STORMROUND_ACTION: (LIGHTNING_EFFECT,)}

    def __init__(self):
        super().__init__('executives-shotgun', "Executive's Shotgun", 8, 'Vincent', 8091, SHORTBARREL, 1008005)
        ability_routes = {
            STORMROUND_TIMELINE: 'character/008/battle/action/weaponskill/ssr/wp_8091_lght.d',
            STORMROUND_ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a',
            ELECTRO_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
        }
        self.ROUTES.update(ability_routes)
        self._PLAN.update(ability_routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        weapon = additions['m_weapon'][0]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[2], weapon[19], weapon[22] = self.CHARACTER, LIGHTNING, self.WEAPON

        # Zack's Twin Stinger uses Salvation Sword's stats with PATK and MATK swapped.
        stats = {row[2]: row for row in rows('m_weapon_rarity') if row[1] == SALVATION}
        for rarity in additions['m_weapon_rarity']:
            donor = stats[rarity[2]]
            rarity[4:9] = [donor[5], donor[4], *donor[6:9]]
            rarity[10:15] = [donor[11], donor[10], *donor[12:15]]
            rarity[15] = THUNDERCLAP
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = THUNDERCLAP + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, rows, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000, 'keep': True}
        heart = [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'tiers': [[], [], [], []], 'replace': heart},
            {**options, 'type': 2, 'ingredients': 103201, 'tiers': [_spade(tier) for tier in range(4)]},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': ULTIMATE_AWAKENING},
            {**options, 'type': 4, 'ingredients': 103401, 'tiers': [_club(tier) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_buff_debuff', 'm_skill_status_condition_effect', 'm_skill_trigger_condition_hp'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, rows, ready):
        active = {row[0]: row for row in rows('m_skill_active')}
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = THUNDERCLAP + tier
            resource = ACTION_RESOURCE if ready else active[SHORTBARREL_SKILL + tier][2]
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Thunderclap' + suffix, 'Thunderclap'
            skills['m_skill_weapon'].append([skill, skill, skill, 1, skill])
            skills['m_skill_notes_set'].append([skill, 0, DIAMOND_SIGIL])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, PHYSICAL, LIGHTNING, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail, condition) in enumerate(_base(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, condition, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL[kind]].append([effect, *detail])
        additions.update(skills)


PACK = ExecutivesShotgun()
