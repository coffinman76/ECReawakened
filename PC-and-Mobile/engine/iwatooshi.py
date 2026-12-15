"""MasterData for Cid's Iwatooshi and its Spatial Rend C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, ALL_ALLIES, ALL_ENEMIES, DAMAGE, SINGLE_ENEMY, STATUS, _add_support, _status
from engine.kh_buster_sword import WeaponPack


POLE_AXE = 9004
SLASH_LANCE = 9002
GRINDING_GEAR = 9030
POLE_AXE_SKILL = 10900401
SPATIAL_REND = 10909101
ACTION_RESOURCE = 19800003
POLE_AXE_ACTION = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10900404.a'
FLAYER_ICON = 'data/ability/ui/dat_ui_asset_ab10901204.a'
SUPPORTS = (50201, 59004, 50802)  # PATK Boost I, All (Buff/Debuff) I, Cross Sigil Boost II.
PASSIVES = (10201, 20501)  # Boost PATK, Boost Earth Pot.
EARTH_PHYSICAL_SUR_ARCANUM = 26501

PHYSICAL, EARTH = 1, 5
BUFF_DEBUFF = 3
PATK_UP, PATK_DOWN, EARTH_RESIST_DOWN = 1, 5, 18
EARTH_WEAPON_BOOST, STOP = 39, 17
DAMAGE_SCALE = (4900, 5900, 7600, 9200)
HEART_BONUS = (950, 1150, 1500, 1800)
DETAIL = {DAMAGE: 'm_skill_damage_effect', BUFF_DEBUFF: 'm_skill_buff_debuff',
          STATUS: 'm_skill_status_change_effect'}


def _damage(potency):
    return [PHYSICAL, EARTH, 0, 1, potency, potency, 0, 0, False]


def _buff_debuff(effect, tier):
    potency, maximum = (1, 2) if tier < 2 else (2, 3)
    duration, extension = (18, 22, 26, 30)[tier], (6, 7, 8, 10)[tier]
    return [effect, potency, maximum, duration, duration, extension, extension, False]


def _base(tier):
    return [
        [ALL_ENEMIES, DAMAGE, _damage(DAMAGE_SCALE[tier])],
        [ALL_ALLIES, STATUS, _status(EARTH_WEAPON_BOOST, (20, 25, 30, 40)[tier],
                                    (5, 7, 8, 10)[tier], (125, 150, 200, 250)[tier])],
        [ALL_ALLIES, BUFF_DEBUFF, _buff_debuff(PATK_UP, tier)],
    ]


def _club(tier):
    duration = (3, 3, 4, 5)[tier]
    extension = (1, 2, 2, 3)[tier]
    return [
        [SINGLE_ENEMY, DAMAGE, _damage(DAMAGE_SCALE[tier])],
        [SINGLE_ENEMY, BUFF_DEBUFF, _buff_debuff(EARTH_RESIST_DOWN, tier)],
        [SINGLE_ENEMY, AILMENT, [STOP, duration, duration, extension, extension, False, 0], {'first_use': True}],
    ]


class Iwatooshi(WeaponPack):
    CATALOG_FORMAT = b'iwatooshi-v1'
    PROGRESSION = SLASH_LANCE  # Cid's physical-lean stats and +33/+56 R. Ability curves at level 140/OB10.

    def __init__(self):
        super().__init__('iwatooshi', 'Iwatooshi', 9, 'Cid', 9091, POLE_AXE, 1009004)
        ability_routes = {
            POLE_AXE_ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a',
            FLAYER_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
        }
        self.ROUTES.update(ability_routes)
        self._PLAN.update(ability_routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        weapon = additions['m_weapon'][0]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[22] = EARTH, self.WEAPON
        diamond_rarity = {row[2]: row[18] for row in rows('m_weapon_rarity') if row[1] == GRINDING_GEAR}
        diamond_release = {(row[0] % 10, row[1]): row[4] for row in rows('m_weapon_rarity_release_skill')
                           if row[0] // 10 == GRINDING_GEAR}
        diamond_upgrade = {(row[1], row[2]): row[6] for row in rows('m_weapon_upgrade_skill')
                           if row[0] == GRINDING_GEAR}
        for rarity in additions['m_weapon_rarity']:
            rarity[15], rarity[18] = SPATIAL_REND, diamond_rarity[rarity[2]]
        for release in additions['m_weapon_rarity_release_skill']:
            release[4] = diamond_release[release[0] % 10, release[1]]
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = SPATIAL_REND + (3 if ob == 10 else 2 if ob >= 6 else 1)
            upgrade[6] = diamond_upgrade[upgrade[1], ob]

        _add_support(recipe, additions, rebalance_changes, 'materia_slots', SUPPORTS[1])
        # Keep the same passive as Ceremonial Sword (Z) and Highwind Legacy,
        # including when neither of those definitions is active.
        arcanum = next(change for change in rebalance_changes if change['id'] == 'ceremonial_sword_z')
        for table, values in arcanum['rows'].items():
            if table.startswith('m_skill_passive'):
                additions.setdefault(table, []).extend(values)
        recipe.setdefault('added_texts', {}).setdefault('m_skill_passive', {}).update(
            (int(key), value) for key, value in arcanum['texts']['m_skill_passive'].items()
        )

        self._add_skills(recipe, additions, rows, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        heart = [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]
        spade = [[[ALL_ENEMIES, BUFF_DEBUFF, _buff_debuff(PATK_DOWN, tier)]] for tier in range(4)]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'keep': True, 'tiers': [[], [], [], []], 'replace': heart},
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': spade},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': EARTH_PHYSICAL_SUR_ARCANUM},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False, 'tiers': [_club(tier) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_status_condition_effect', 'm_skill_trigger_condition_hp'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, rows, ready):
        active = {row[0]: row for row in rows('m_skill_active')}
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = SPATIAL_REND + tier
            resource = ACTION_RESOURCE if ready else active[POLE_AXE_SKILL + tier][2]
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = f'Spatial Rend{suffix}', 'Spatial Rend'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, PHYSICAL, EARTH, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_base(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL[kind]].append([effect, *detail])
        for table, values in skills.items():
            additions.setdefault(table, []).extend(values)


PACK = Iwatooshi()

