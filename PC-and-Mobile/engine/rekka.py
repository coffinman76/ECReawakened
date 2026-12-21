"""Yuffie's Rekka and its Raging Fire C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, DAMAGE, SINGLE_ENEMY, STATUS, _status
from engine.kh_buster_sword import WeaponPack
from engine.twin_stinger import AMP

WATCH_OF_THE_HUNT = 6035
RAGING_FIRE = 10609401
ABZU_SKILL = 10604404
ACTION_RESOURCE = 19800013
ABZU_ACTION = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ABZU_SKILL}.a'
ABZU_ICON = f'data/ability/ui/dat_ui_asset_ab{ABZU_SKILL}.a'
SUPPORTS = (50202, 50202, 50701)  # MATK Boost I twice, Circle Sigil Boost I.
PASSIVES = (10301, 20201)  # Boost MATK, Boost Fire Pot.
ULTIMATE_FIRE_INTERRUPTION = 21201

MAGICAL, FIRE, SELF = 2, 2, 5
BUFF_DEBUFF, FIRE_RESIST_DOWN = 3, 12
FIRE_WEAPON_BOOST, FIRE_DAMAGE_BONUS, FIRE_AMP, FIRE_WEAKNESS = 36, 26, 14, 18
DAMAGE_SCALE = (4900, 5900, 7600, 9200)
HEART_BONUS = (2200, 2700, 3500, 4200)
DETAIL_TABLES = {DAMAGE: 'm_skill_damage_effect', STATUS: 'm_skill_status_change_effect'}


def _damage(power):
    return [MAGICAL, FIRE, 0, 1, power, power, 0, 0, False]


def _effects(tier, *, club=False):
    duration, extension = (30, 40, 50, 60)[tier], (10, 13, 16, 20)[tier]
    potency = (150, 200, 250, 300)[tier]
    effects = [
        [SINGLE_ENEMY, DAMAGE, _damage(DAMAGE_SCALE[tier])],
        [SELF, STATUS, _status(FIRE_WEAPON_BOOST, duration, extension, potency)],
    ]
    if club:
        weak, extra = (25, 30, 40, 50)[tier], (5, 6, 8, 10)[tier]
        effects.extend([
            [SINGLE_ENEMY, AILMENT, [FIRE_WEAKNESS, weak, weak, extra, extra, False, (200, 200, 300, 300)[tier]]],
            [SELF, STATUS, _status(FIRE_AMP, duration, extension, AMP[tier], 1)],
        ])
    else:
        effects.append([SELF, STATUS, _status(FIRE_DAMAGE_BONUS, duration, extension, potency)])
    return effects


def _spade(tier):
    potency, maximum = (1, 2) if tier < 2 else (2, 3)
    duration, extension = (18, 22, 26, 30)[tier], (6, 7, 8, 10)[tier]
    return [[SINGLE_ENEMY, BUFF_DEBUFF,
             [FIRE_RESIST_DOWN, potency, maximum, duration, duration, extension, extension, False]]]


class Rekka(WeaponPack):
    PROGRESSION = 6046  # Candy Apple's +49/+56/+20 progression.
    CATALOG_FORMAT = b'rekka-v1'

    def __init__(self):
        super().__init__('rekka', 'Rekka', 6, 'Yuffie', 6094, 6006, 1006006)
        self.OFFER += 3  # After Crescent Sickle, Savage Dagger and Cacstar.
        self.DRAW_REVEAL_REVISION = 1
        routes = {src: src.replace(str(ABZU_SKILL), str(ACTION_RESOURCE)) for src in (ABZU_ACTION, ABZU_ICON)}
        self.ROUTES.update(routes)
        self._PLAN.update(routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        # Use Watch of the Hunt's magical stats and enhancement materials at every rarity.
        donor = next(row for row in rows('m_weapon') if row[0] == WATCH_OF_THE_HUNT)
        weapon = additions['m_weapon'][0]
        weapon[1:16] = donor[1:16]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[22] = FIRE, self.WEAPON
        stats = {row[2]: row for row in rows('m_weapon_rarity') if row[1] == WATCH_OF_THE_HUNT}
        for rarity in additions['m_weapon_rarity']:
            rarity[4:15] = stats[rarity[2]][4:15]
            rarity[15] = RAGING_FIRE
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = RAGING_FIRE + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        heart = [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'keep': True,
             'tiers': [[], [], [], []], 'replace': heart},
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': [_spade(t) for t in range(4)]},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': ULTIMATE_FIRE_INTERRUPTION},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False,
             'tiers': [_effects(t, club=True) for t in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_buff_debuff', 'm_skill_status_condition_effect'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, ready):
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        resource = ACTION_RESOURCE if ready else ABZU_SKILL
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = RAGING_FIRE + tier
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Raging Fire' + suffix, 'Raging Fire'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, MAGICAL, FIRE, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_effects(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL_TABLES[kind]].append([effect, *detail])
        additions.update(skills)


PACK = Rekka()
