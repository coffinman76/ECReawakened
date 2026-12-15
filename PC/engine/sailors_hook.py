"""Barret's Sailor's Hook and its Anchor Hook C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, ALL_ALLIES, ALL_ENEMIES, DAMAGE, SINGLE_ENEMY, STATUS, _status
from engine.kh_buster_sword import WeaponPack

HOOK_LAUNCHER = 2039
COMPANION_ARM = 2042
ROCKET_PUNCH_SKILL = 10202001
ANCHOR_HOOK = 10209101
ACTION_RESOURCE = 19800002
ROCKET_PUNCH_ACTION = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10202004.a'
LEVIATHAN_BUSTER_ICON = 'data/ability/ui/dat_ui_asset_ab10202704.a'
SUPPORTS = (50203, 50501, 50701)  # ATK Boost I, Buff/Debuff Extension I, Circle Sigil Boost I.
PASSIVES = (10401, 51401)  # Boost PDEF, Boost Phys. Ability Pot.
ULTIMATE_WATER_INTERRUPTION = 21601

PHYSICAL, WATER = 1, 6
BUFF_DEBUFF = 3
SELF = 5
PROVOKE, VEIL, PHYSICAL_RESISTANCE = 2, 6, 8
PDEF_UP, PATK_DOWN, WATER_RESIST_DOWN, WATER_DAMAGE_UP = 2, 5, 20, 35
SINGLE_WATER_DAMAGE_RECEIVED_UP = 39
DAMAGE_SCALE = (4900, 5900, 7600, 9200)
HEART_BONUS = (1300, 1550, 2000, 2400)
DURATION = (18, 22, 26, 30)
EXTENSION = (6, 7, 8, 10)
DETAIL = {
    DAMAGE: 'm_skill_damage_effect',
    AILMENT: 'm_skill_status_condition_effect',
    BUFF_DEBUFF: 'm_skill_buff_debuff',
    STATUS: 'm_skill_status_change_effect',
}


def _damage(potency):
    return [PHYSICAL, WATER, 0, 1, potency, potency, 0, 0, False]


def _buff_debuff(effect, tier):
    potency, maximum = (1, 2) if tier < 2 else (2, 3)
    duration, extension = DURATION[tier], EXTENSION[tier]
    return [effect, potency, maximum, duration, duration, extension, extension, False]


def _base(tier):
    return [
        [SINGLE_ENEMY, DAMAGE, _damage(DAMAGE_SCALE[tier])],
        [SELF, STATUS, _status(PROVOKE, DURATION[tier], EXTENSION[tier])],
        [SINGLE_ENEMY, BUFF_DEBUFF, _buff_debuff(PATK_DOWN, tier)],
        [ALL_ALLIES, BUFF_DEBUFF, _buff_debuff(PDEF_UP, tier)],
    ]


def _spade(tier):
    return [
        [ALL_ALLIES, STATUS, _status(PHYSICAL_RESISTANCE, (6, 8, 10, 12)[tier], 0,
                                    (100, 120, 160, 200)[tier])],
        [SELF, STATUS, _status(VEIL, (20, 25, 30, 40)[tier], (5, 7, 8, 10)[tier],
                              (40, 50, 65, 80)[tier])],
    ]


def _club(tier):
    duration = (30, 40, 50, 60)[tier]
    extension = (10, 13, 16, 20)[tier]
    return [
        [ALL_ENEMIES, DAMAGE, _damage(DAMAGE_SCALE[tier])],
        [ALL_ENEMIES, AILMENT, [SINGLE_WATER_DAMAGE_RECEIVED_UP, duration, duration,
                               extension, extension, False, (150, 200, 250, 300)[tier]]],
        [ALL_ALLIES, BUFF_DEBUFF, _buff_debuff(WATER_DAMAGE_UP, tier)],
        [ALL_ENEMIES, BUFF_DEBUFF, _buff_debuff(WATER_RESIST_DOWN, tier)],
    ]


class SailorsHook(WeaponPack):
    CATALOG_FORMAT = b'sailors-hook-v1'
    PROGRESSION = COMPANION_ARM  # Physical-lean stats and 49/56/20 point curves at level 140/OB10.

    def __init__(self):
        super().__init__('sailors-hook', "Sailor's Hook", 2, 'Barret', 2091, HOOK_LAUNCHER, 1002039)
        action = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a'
        ability_routes = {
            ROCKET_PUNCH_ACTION: action,
            LEVIATHAN_BUSTER_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
        }
        self.ROUTES.update(ability_routes)
        self._PLAN.update(ability_routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        weapon = additions['m_weapon'][0]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[22] = WATER, self.WEAPON
        for rarity in additions['m_weapon_rarity']:
            rarity[15] = ANCHOR_HOOK
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = ANCHOR_HOOK + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, rows, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        heart = [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'keep': True, 'tiers': [[], [], [], []], 'replace': heart},
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': [_spade(tier) for tier in range(4)]},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': ULTIMATE_WATER_INTERRUPTION},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False, 'tiers': [_club(tier) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_status_condition_effect'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, rows, ready):
        active = {row[0]: row for row in rows('m_skill_active')}
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier in range(4):
            skill = ANCHOR_HOOK + tier
            resource = ACTION_RESOURCE if ready else active[ROCKET_PUNCH_SKILL + tier][2]
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title] = 'Anchor Hook' + ('', '', '+', '++')[tier]
            names[battle_title] = 'Anchor Hook'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, PHYSICAL, WATER, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_base(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL[kind]].append([effect, *detail])
        additions.update(skills)


PACK = SailorsHook()
