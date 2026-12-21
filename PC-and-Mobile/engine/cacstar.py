"""Yuffie's Cacstar and its 10,000 Needles C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import ALL_ENEMIES, DAMAGE
from engine.kh_buster_sword import WeaponPack

HAWKEYE = 6005
SHURIKEN_SKILL = 10600104
NEEDLES = 10609301
ACTION_RESOURCE = 19800012
SHURIKEN_ACTION = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{SHURIKEN_SKILL}.a'
SHURIKEN_ICON = f'data/ability/ui/dat_ui_asset_ab{SHURIKEN_SKILL}.a'
SUPPORTS = (50203, 50501, 50701)  # ATK Boost I, Buff/Debuff Extension I, Circle Sigil Boost I.
PASSIVES = (10201, 51401)  # Boost PATK, Boost Phys. Ability Pot.
ULTIMATE_PHYSICAL_INTERRUPTION = 21101

PHYSICAL, NON_ELEMENTAL, SELF = 1, 1, 5
BUFF_DEBUFF, ADDITIONAL, FIXED_DAMAGE = 3, 7, 16
PATK_UP, PDEF_DOWN = 1, 6
DAMAGE_SCALE = (2100, 2600, 3300, 4000)
FIXED_SCALE = (5000, 6000, 8000, 10000)  # Umbral Blade's values, unconditional here.


def _stat_change(tier, target, stat):
    duration, extension = (18, 22, 26, 30)[tier], (6, 7, 8, 10)[tier]
    maximum = 1 if tier < 2 else 2
    return [[target, BUFF_DEBUFF, [stat, 1, maximum, duration, duration, extension, extension, False]]]


class Cacstar(WeaponPack):
    PROGRESSION = 6016  # Bamboo Ring's +33/+42/+20 progression.
    CATALOG_FORMAT = b'cacstar-v1'

    def __init__(self):
        super().__init__('cacstar', 'Cacstar', 6, 'Yuffie', 6093, 6027, 1006027)
        self.OFFER += 2  # Crescent Sickle and Savage Dagger occupy the preceding slots.
        self.DRAW_REVEAL_REVISION = 1
        routes = {
            SHURIKEN_ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a',
            SHURIKEN_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
        }
        self.ROUTES.update(routes)
        self._PLAN.update(routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        # Use Hawkeye's physical stat curve and enhancement materials.
        donor = next(row for row in rows('m_weapon') if row[0] == HAWKEYE)
        weapon = additions['m_weapon'][0]
        weapon[1:16] = donor[1:16]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[20], weapon[22] = NON_ELEMENTAL, donor[20], self.WEAPON
        stats = {row[2]: row for row in rows('m_weapon_rarity') if row[1] == HAWKEYE}
        for rarity in additions['m_weapon_rarity']:
            rarity[4:15] = stats[rarity[2]][4:15]
            rarity[15] = NEEDLES
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = NEEDLES + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True,
             'tiers': [_stat_change(tier, SELF, PATK_UP) for tier in range(4)]},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': ULTIMATE_PHYSICAL_INTERRUPTION},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': True,
             'tiers': [_stat_change(tier, ALL_ENEMIES, PDEF_DOWN) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_buff_debuff'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, ready):
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        resource = ACTION_RESOURCE if ready else SHURIKEN_SKILL
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = NEEDLES + tier
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = '10,000 Needles' + suffix, '10,000 Needles'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resource, 3, 0])
            skills['m_skill_base'].append([skill, PHYSICAL, NON_ELEMENTAL, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            power, fixed = DAMAGE_SCALE[tier], FIXED_SCALE[tier]
            hit = skill * 10 + 1
            skills['m_skill_damage_effect'].append([hit, PHYSICAL, NON_ELEMENTAL, 0, 1, power, power, 0, 0, False])
            skills['m_skill_additional_effect'].append([hit + 1, FIXED_DAMAGE, False, fixed, fixed])
            for position, kind in enumerate((DAMAGE, ADDITIONAL)):
                effect = hit + position
                skills['m_skill_effect'].append([effect, ALL_ENEMIES, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
        additions.update(skills)


PACK = Cacstar()
