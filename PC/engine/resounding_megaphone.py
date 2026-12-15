"""Cait Sith's Resounding Megaphone and Rallying Echo."""

from collections import defaultdict

from engine.bandaged_blade import ALL_ALLIES, ALL_ENEMIES, ATB, DAMAGE, HASTE, SINGLE_ENEMY, STATUS, _status
from engine.kh_buster_sword import WeaponPack

YELLOW_MEGAPHONE = 7001
TRUMPET_SHELL = 7011
MARCHING_HORN_SKILL = 10701401
RALLYING_ECHO = 10709101
SUPPORTS = (50201, 50501, 50701)  # PATK Boost I, Buff/Debuff Extension I, Circle Sigil Boost I.
PASSIVES = (12001, 20401)  # Boost ATK (All Allies), Boost Lightning Pot.
LIGHTNING_PHYSICAL_SUR_ARCANUM = 26401

PHYSICAL, LIGHTNING = 1, 4
BUFF_DEBUFF = 3
PDEF_DOWN, LIGHTNING_RESIST_DOWN, LIGHTNING_DAMAGE_UP = 6, 16, 31
LIGHTNING_WEAPON_BOOST = 38
ALWAYS, FIRST_USE = 1, 16
DETAIL = {
    DAMAGE: 'm_skill_damage_effect',
    BUFF_DEBUFF: 'm_skill_buff_debuff',
    STATUS: 'm_skill_status_change_effect',
    ATB: 'm_skill_atb_change_effect',
}


def _damage(potency):
    return [PHYSICAL, LIGHTNING, 0, 1, potency, potency, 0, 0, False]


def _buff_debuff(effect, tier):
    potency, maximum = (1, 2) if tier < 2 else (2, 3)
    duration = (18, 22, 26, 30)[tier]
    extension = (6, 7, 8, 10)[tier]
    return [effect, potency, maximum, duration, duration, extension, extension, False]


def _base(tier):
    effects = [(SINGLE_ENEMY, DAMAGE, _damage((5000, 6000, 8500, 11000)[tier]), ALWAYS)]
    if tier >= 2:
        effects.append((ALL_ALLIES, ATB, [1, 1], ALWAYS))
    effects.extend([
        (ALL_ALLIES, BUFF_DEBUFF, _buff_debuff(LIGHTNING_DAMAGE_UP, tier), ALWAYS),
        (ALL_ALLIES, STATUS, _status(HASTE, (6, 7, 8, 10)[tier], (1, 2, 2, 3)[tier]), FIRST_USE),
    ])
    return effects


def _spade(tier):
    return [[ALL_ALLIES, STATUS, _status(LIGHTNING_WEAPON_BOOST, (20, 25, 30, 40)[tier],
                                       (5, 7, 8, 10)[tier], (125, 150, 200, 250)[tier])]]


def _club(tier):
    return [
        [ALL_ENEMIES, DAMAGE, _damage((4200, 5000, 7100, 9200)[tier])],
        [ALL_ALLIES, ATB, [1, 1 if tier < 2 else 2]],
        [ALL_ENEMIES, BUFF_DEBUFF, _buff_debuff(LIGHTNING_RESIST_DOWN, tier)],
        [ALL_ENEMIES, BUFF_DEBUFF, _buff_debuff(PDEF_DOWN, tier)],
    ]


class ResoundingMegaphone(WeaponPack):
    CATALOG_FORMAT = b'resounding-megaphone-v1'

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        weapon = additions['m_weapon'][0]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[22] = LIGHTNING, self.WEAPON

        # Keep Yellow Megaphone's stats. Trumpet Shell supplies native point curves
        # for both regular R Abilities (33/42 at 140/OB10) and Diamond.
        trumpet_rarities = {row[2]: row[18] for row in rows('m_weapon_rarity') if row[1] == TRUMPET_SHELL}
        for rarity in additions['m_weapon_rarity']:
            rarity[15], rarity[18] = RALLYING_ECHO, trumpet_rarities[rarity[2]]
        trumpet_release = {(row[0] % 10, row[1]): row[2:] for row in rows('m_weapon_rarity_release_skill')
                           if row[0] // 10 == TRUMPET_SHELL}
        for release in additions['m_weapon_rarity_release_skill']:
            release[2:] = trumpet_release[release[0] % 10, release[1]]
        trumpet_upgrade = {(row[1], row[2]): row[4:] for row in rows('m_weapon_upgrade_skill')
                           if row[0] == TRUMPET_SHELL}
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = RALLYING_ECHO + (3 if ob == 10 else 2 if ob >= 6 else 1)
            upgrade[4:] = trumpet_upgrade[upgrade[1], ob]

        self._add_skills(recipe, additions, rows)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True,
             'tiers': [_spade(tier) for tier in range(4)]},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': LIGHTNING_PHYSICAL_SUR_ARCANUM},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False,
             'tiers': [_club(tier) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, rows):
        active = {row[0]: row for row in rows('m_skill_active')}
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier in range(4):
            skill = RALLYING_ECHO + tier
            resource = active[MARCHING_HORN_SKILL + tier][2]
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title] = 'Rallying Echo' + ('', '', '+', '++')[tier]
            names[battle_title] = 'Rallying Echo'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, PHYSICAL, LIGHTNING, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail, condition) in enumerate(_base(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, condition, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL[kind]].append([effect, *detail])
        additions.update(skills)


PACK = ResoundingMegaphone('resounding-megaphone', 'Resounding Megaphone', 7, 'Cait Sith',
                          7091, YELLOW_MEGAPHONE, 1007001)
