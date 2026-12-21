"""Reno's EM Rod and Pyramid Sweep for Matt."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, ALL_ALLIES, ALL_ENEMIES, DAMAGE, EXPLOIT_WEAKNESS, STATUS, _status
from engine.kh_buster_sword import WeaponPack

KILLER_HORNET = 51009
HORNET_SKILL = 15100904
PYRAMID_SWEEP = 15109201
ACTION_RESOURCE = 19800011
HORNET_ACTION = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{HORNET_SKILL}.a'
HORNET_ICON = f'data/ability/ui/dat_ui_asset_ab{HORNET_SKILL}.a'
SUPPORTS = (50201, 50401, 50701)  # PATK Boost I, HEAL Boost I, Circle Sigil Boost I.
PASSIVES = (10201, 20401)  # Boost PATK, Boost Lightning Pot.
ULTIMATE_PHYSICAL_INTERRUPTION = 21101
DIAMOND_SIGIL = 4101

PHYSICAL, LIGHTNING, BUFF_DEBUFF = 1, 4, 3
PATK_DOWN, MATK_DOWN = 5, 7
ALL_LIGHTNING_RECEIVED_UP = 36
DAMAGE_SCALE = (4000, 4800, 6200, 7500)
HEART_BONUS = (900, 1100, 1400, 1700)
POTENCY = (150, 200, 250, 300)
DETAIL_TABLES = {
    DAMAGE: 'm_skill_damage_effect',
    AILMENT: 'm_skill_status_condition_effect',
    STATUS: 'm_skill_status_change_effect',
    BUFF_DEBUFF: 'm_skill_buff_debuff',
}


def _damage(potency):
    return [PHYSICAL, LIGHTNING, 0, 1, potency, potency, 0, 0, False]


def _effects(tier, *, club=False):
    duration, extension = (18, 22, 26, 30)[tier], (6, 7, 8, 10)[tier]
    potency, maximum = (1, 2) if tier < 2 else (2, 3)
    effects = [[ALL_ENEMIES, DAMAGE, _damage(DAMAGE_SCALE[tier])]]
    for kind in (PATK_DOWN, MATK_DOWN):
        detail = [kind, potency, maximum, duration, duration, extension, extension, False]
        effects.append([ALL_ENEMIES, BUFF_DEBUFF, detail])
    if club:
        d, e = (30, 40, 50, 60)[tier], (10, 13, 16, 20)[tier]
        effects.append([ALL_ENEMIES, AILMENT, [ALL_LIGHTNING_RECEIVED_UP, d, d, e, e, False, POTENCY[tier]]])
    return effects


class RenosEmRod(WeaponPack):
    PROGRESSION = 52007  # Mad Minute's native +33/+56/+20 point progression.
    CATALOG_FORMAT = b'renos-em-rod-v1'

    def __init__(self):
        super().__init__('renos-em-rod', "Reno's EM Rod", 51, 'Matt', 51092, 51007, 1051007)
        self.OFFER += 1  # Riot Suppressor uses the first custom Matt exchange slot.
        self.DRAW_REVEAL_REVISION = 1
        routes = {
            HORNET_ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a',
            HORNET_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
        }
        self.ROUTES.update(routes)
        self._PLAN.update(routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        # Use Killer Hornet's physical stats and enhancement materials with the +33/+56/+20 curve.
        donor = next(row for row in rows('m_weapon') if row[0] == KILLER_HORNET)
        weapon = additions['m_weapon'][0]
        weapon[1:16] = donor[1:16]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[22] = LIGHTNING, self.WEAPON
        stats = {row[2]: row for row in rows('m_weapon_rarity') if row[1] == KILLER_HORNET}
        for rarity in additions['m_weapon_rarity']:
            rarity[4:15] = stats[rarity[2]][4:15]
            rarity[15] = PYRAMID_SWEEP
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = PYRAMID_SWEEP + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        heart = [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]
        spade = [[[ALL_ALLIES, STATUS, _status(EXPLOIT_WEAKNESS, d, e, potency)]]
                 for d, e, potency in zip((20, 25, 30, 40), (5, 7, 8, 10), POTENCY)]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'keep': True,
             'tiers': [[], [], [], []], 'replace': heart},
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': spade},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': ULTIMATE_PHYSICAL_INTERRUPTION},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False,
             'tiers': [_effects(tier, club=True) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_status_change_effect', 'm_skill_status_condition_effect'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, ready):
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = PYRAMID_SWEEP + tier
            resource = ACTION_RESOURCE if ready else HORNET_SKILL
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Pyramid Sweep' + suffix, 'Pyramid Sweep'
            skills['m_skill_weapon'].append([skill, skill, skill, 1, skill])
            skills['m_skill_notes_set'].append([skill, 0, DIAMOND_SIGIL])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, PHYSICAL, LIGHTNING, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_effects(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL_TABLES[kind]].append([effect, *detail])
        additions.update(skills)


PACK = RenosEmRod()
