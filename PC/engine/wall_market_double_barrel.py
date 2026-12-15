"""Vincent's Wall Market Double-Barrel and its Cheap Shot C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, DAMAGE, GAUGE, SINGLE_ENEMY, SINGLE_PHYS_VULNERABILITY, STATUS, _status
from engine.kh_buster_sword import WeaponPack


SAWED_OFF_GS = 8008
QUICK_DRAW = 10800701  # T03 Model N's C. Ability animation and icon.
CHEAP_SHOT = 10809201
SUPPORTS = (50201, 50203, 50901)  # PATK Boost I, ATK Boost I, Triangle Sigil Boost I.
PASSIVES = (10201, 51401)  # Boost PATK, Boost Phys. Ability Pot.
QUINTESSENTIAL_INTERRUPTION = 21103

PHYSICAL, NON_ELEMENTAL = 1, 1
BUFF_DEBUFF, GEAR_USES, SELF = 3, 37, 5
PATK_UP = 1
EXPLOIT_WEAKNESS, PHYS_WEAPON_BOOST = 11, 34
ICE_WEAPON_BOOST, LIGHTNING_WEAPON_BOOST, WATER_WEAPON_BOOST = 37, 38, 40
DAMAGE_SCALE = (7400, 8900, 11100, 13400)
LIMIT_GAUGE = (20, 20, 30, 30)  # 2%, 2%, 3%, 3%, like Sawed-Off GS.
SHORT_DURATION, SHORT_EXTENSION = (20, 25, 33, 40), (6, 8, 11, 13)
LONG_DURATION, LONG_EXTENSION = (30, 40, 50, 60), (10, 13, 16, 20)
DETAIL = {
    DAMAGE: 'm_skill_damage_effect',
    BUFF_DEBUFF: 'm_skill_buff_debuff',
    STATUS: 'm_skill_status_change_effect',
    GAUGE: 'm_skill_special_gauge_change_effect',
}


def _damage(tier):
    potency = DAMAGE_SCALE[tier]
    return [SINGLE_ENEMY, DAMAGE, [PHYSICAL, NON_ELEMENTAL, 0, 1, potency, potency, 0, 0, False]]


def _limit(tier):
    return [SELF, GAUGE, [1, 1, LIMIT_GAUGE[tier], 0]]


def _boost(effect, tier, potency):
    return [SELF, STATUS, _status(effect, LONG_DURATION[tier], LONG_EXTENSION[tier], potency)]


def _base(tier):
    potency, maximum = ((1, 2), (1, 2), (2, 3), (3, 3))[tier]
    duration, extension = SHORT_DURATION[tier], SHORT_EXTENSION[tier]
    return [
        _damage(tier),
        _boost(PHYS_WEAPON_BOOST, tier, (200, 250, 330, 400)[tier]),
        [SELF, BUFF_DEBUFF, [PATK_UP, potency, maximum, duration, duration, extension, extension, False]],
        _limit(tier),
        [*_boost(EXPLOIT_WEAKNESS, tier, (200, 250, 330, 400)[tier]), {'hp': (500, 1000)}],
    ]


def _spade(tier):
    duration, extension = SHORT_DURATION[tier], SHORT_EXTENSION[tier]
    return [[SINGLE_ENEMY, AILMENT, [SINGLE_PHYS_VULNERABILITY, duration, duration, extension, extension,
                                    False, (150, 200, 250, 300)[tier]]]]


def _club(tier):
    potency = (175, 230, 290, 350)[tier]
    return [
        _damage(tier),
        *(_boost(effect, tier, potency) for effect in (ICE_WEAPON_BOOST, LIGHTNING_WEAPON_BOOST, WATER_WEAPON_BOOST)),
        _limit(tier),
        [SELF, GEAR_USES, [1], {'first_use': True}],
    ]


class WallMarketDoubleBarrel(WeaponPack):
    CATALOG_FORMAT = b'wall-market-double-barrel-v1'
    PROGRESSION = 1052  # Chevron Blade's physical-lean stats and +66/+42/+20 R. Ability curves.

    def __init__(self):
        super().__init__('wall-market-double-barrel', 'Wall Market Double-Barrel',
                         8, 'Vincent', 8092, SAWED_OFF_GS, 1008008)
        self.OFFER += 1  # The preceding slot is Executive's Shotgun.

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        weapon = additions['m_weapon'][0]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[2], weapon[19], weapon[22] = self.CHARACTER, NON_ELEMENTAL, self.WEAPON

        for rarity in additions['m_weapon_rarity']:
            rarity[15] = CHEAP_SHOT
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            tier = 3 if ob == 10 else 2 if ob >= 6 else 1
            upgrade[3] = CHEAP_SHOT + tier

        self._add_skills(recipe, additions, rows)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': [_spade(tier) for tier in range(4)]},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': QUINTESSENTIAL_INTERRUPTION},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False, 'tiers': [_club(tier) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_status_condition_effect', 'm_skill_costume_count_change_effect'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, rows):
        resources = {row[0]: row[2] for row in rows('m_skill_active') if QUICK_DRAW <= row[0] < QUICK_DRAW + 4}
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = CHEAP_SHOT + tier
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Cheap Shot' + suffix, 'Cheap Shot'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resources[QUICK_DRAW + tier], 4, 0])
            skills['m_skill_base'].append([skill, PHYSICAL, NON_ELEMENTAL, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail, *conditions) in enumerate(_base(tier)):
                effect = skill * 10 + position + 1
                trigger, trigger_id, trigger_target = 1, 0, 0
                if conditions:
                    trigger, trigger_id, trigger_target = 4, effect, SELF
                    skills['m_skill_trigger_condition_hp'].append([effect, *conditions[0]['hp']])
                skills['m_skill_effect'].append(
                    [effect, target, kind, effect, 1000, 1000, trigger, trigger_id, trigger_target, False, 0, 0]
                )
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL[kind]].append([effect, *detail])
        additions.update(skills)


PACK = WallMarketDoubleBarrel()

