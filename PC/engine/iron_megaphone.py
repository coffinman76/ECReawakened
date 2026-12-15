"""Cait Sith's Iron Megaphone and its Tidal Broadcast C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import ALL_ALLIES, ALL_ENEMIES, DAMAGE, STATUS, _add_support, _status
from engine.kh_buster_sword import WeaponPack

EX_PAW_DITION = 7035
EX_PAW_DITION_SKILL = 10703501
TIDAL_BROADCAST = 10709201
ACTION_RESOURCE = 19800006
EX_PAW_DITION_ACTION = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10703504.a'
GREEN_MEGAPHONE_ICON = 'data/ability/ui/dat_ui_asset_ab10702204.a'
SUPPORTS = (50202, 59004, 50701)  # MATK Boost I, All (Buff/Debuff) I, Circle Sigil Boost I.
PASSIVES = (10301, 20601)  # Boost MATK, Boost Water Pot.
WATER_MAGIC_SUR_ARCANUM = 26602

MAGICAL, WATER, BUFF_DEBUFF = 2, 6, 3
MATK_UP, MDEF_DOWN, WATER_RESIST_DOWN = 3, 8, 20
WATER_DAMAGE_BONUS, MAGICAL_WEAPON_BOOST, WATER_WEAPON_BOOST = 30, 35, 40
DAMAGE_SCALE = (4900, 5900, 7600, 9200)
HEART_BONUS = (960, 1150, 1490, 1800)
DETAIL_TABLES = {
    DAMAGE: 'm_skill_damage_effect',
    BUFF_DEBUFF: 'm_skill_buff_debuff',
    STATUS: 'm_skill_status_change_effect',
}


def _damage(potency):
    return [MAGICAL, WATER, 0, 1, potency, potency, 0, 0, False]


def _buff_debuff(effect, tier):
    potency, maximum = (1, 2) if tier < 2 else (2, 3)
    duration, extension = (18, 22, 26, 30)[tier], (6, 7, 8, 10)[tier]
    return [effect, potency, maximum, duration, duration, extension, extension, False]


def _party_boost(effect, tier):
    return [ALL_ALLIES, STATUS, _status(effect, (20, 25, 30, 40)[tier],
                                       (5, 7, 8, 10)[tier], (125, 150, 200, 250)[tier])]


def _base(tier):
    return [
        [ALL_ENEMIES, DAMAGE, _damage(DAMAGE_SCALE[tier])],
        _party_boost(WATER_WEAPON_BOOST, tier),
        [ALL_ENEMIES, BUFF_DEBUFF, _buff_debuff(WATER_RESIST_DOWN, tier)],
    ]


def _club(tier):
    return [
        [ALL_ENEMIES, DAMAGE, _damage(DAMAGE_SCALE[tier])],
        _party_boost(WATER_DAMAGE_BONUS, tier),
        _party_boost(MAGICAL_WEAPON_BOOST, tier),
        [ALL_ENEMIES, BUFF_DEBUFF, _buff_debuff(MDEF_DOWN, tier)],
    ]


class IronMegaphone(WeaponPack):
    PROGRESSION = EX_PAW_DITION  # Magical stats and native +49/+56/+20 progression.
    CATALOG_FORMAT = b'iron-megaphone-v1'

    def __init__(self):
        super().__init__('iron-megaphone', 'Iron Megaphone', 7, 'Cait Sith', 7092, 7001, 1007001)
        self.OFFER += 1  # Resounding Megaphone uses the first custom exchange slot.
        self.DRAW_REVEAL_REVISION = 1
        ability_routes = {
            EX_PAW_DITION_ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a',
            GREEN_MEGAPHONE_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
        }
        self.ROUTES.update(ability_routes)
        self._PLAN.update(ability_routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        weapon = additions['m_weapon'][0]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[22] = WATER, self.WEAPON

        for rarity in additions['m_weapon_rarity']:
            rarity[15] = TIDAL_BROADCAST
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = TIDAL_BROADCAST + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, rows, ready)
        _add_support(recipe, additions, rebalance_changes, 'materia_slots', SUPPORTS[1])
        options = {'weapon': self.WEAPON, 'gil': 500000}
        tiers = range(4)
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'keep': True,
             'tiers': [[], [], [], []],
             'replace': [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]},
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True,
             'tiers': [[[ALL_ALLIES, BUFF_DEBUFF, _buff_debuff(MATK_UP, tier)]] for tier in tiers]},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': WATER_MAGIC_SUR_ARCANUM},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False,
             'tiers': [_club(tier) for tier in tiers]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, rows, ready):
        active = {row[0]: row for row in rows('m_skill_active')}
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = TIDAL_BROADCAST + tier
            resource = ACTION_RESOURCE if ready else active[EX_PAW_DITION_SKILL + tier][2]
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Tidal Broadcast' + suffix, 'Tidal Broadcast'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, MAGICAL, WATER, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_base(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL_TABLES[kind]].append([effect, *detail])
        additions.update(skills)


PACK = IronMegaphone()
