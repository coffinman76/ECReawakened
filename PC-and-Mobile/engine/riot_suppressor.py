"""Matt's Riot Suppressor and its Truncheon Shockwave C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, ALL_ALLIES, DAMAGE, SINGLE_ENEMY, STATUS, _status
from engine.kh_buster_sword import WeaponPack
from engine.twin_stinger import AMP

KILLER_HORNET = 51009
AXIS_SKILL = 15100104
TRUNCHEON_SHOCKWAVE = 15109101
ACTION_RESOURCE = 19800010
AXIS_ACTION = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{AXIS_SKILL}.a'
AXIS_ICON = f'data/ability/ui/dat_ui_asset_ab{AXIS_SKILL}.a'
SUPPORTS = (50201, 50501, 51001)  # PATK Boost I, Buff/Debuff Extension I, All (Cure Spells) I.
PASSIVES = (20401, 51901)  # Boost Lightning Pot., Buff/Debuff Extension (Stats/Pot./Res.)
ULTIMATE_LIGHTNING_INTERRUPTION = 21401

PHYSICAL, LIGHTNING, BUFF_DEBUFF = 1, 4, 3
PATK_UP, LIGHTNING_DAMAGE_UP = 1, 31
ENFEEBLE, LIGHTNING_WEAKNESS = 16, 20
LIGHTNING_WEAPON_BOOST, LIGHTNING_AMP = 38, 16
DAMAGE_SCALE = (4900, 5900, 7600, 9200)
HEART_BONUS = (960, 1150, 1490, 1800)
DURATION = (30, 40, 50, 60)
EXTENSION = (10, 13, 16, 20)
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
    damage = [SINGLE_ENEMY, DAMAGE, _damage(DAMAGE_SCALE[tier])]
    duration, extension = (20, 25, 30, 40)[tier], (5, 7, 8, 10)[tier]
    if club:
        d, e = DURATION[tier], EXTENSION[tier]
        return [
            damage,
            [SINGLE_ENEMY, AILMENT, [LIGHTNING_WEAKNESS, d, d, e, e, False, POTENCY[tier]]],
            [SINGLE_ENEMY, AILMENT, [ENFEEBLE, duration, duration, extension, extension, False, 0]],
            [ALL_ALLIES, STATUS, _status(LIGHTNING_AMP, d, e, AMP[tier], 1)],
        ]
    potency, maximum = (1, 2) if tier < 2 else (2, 3)
    buffs = [[ALL_ALLIES, BUFF_DEBUFF, [kind, potency, maximum, duration, duration, extension, extension, False]]
             for kind in (LIGHTNING_DAMAGE_UP, PATK_UP)]
    return [damage, *buffs]


class RiotSuppressor(WeaponPack):
    PROGRESSION = 52007  # Mad Minute's native +33/+56/+20 point progression.
    CATALOG_FORMAT = b'riot-suppressor-v1'

    def __init__(self):
        super().__init__('riot-suppressor', 'Riot Suppressor', 51, 'Matt', 51091, 51007, 1051007)
        self.DRAW_REVEAL_REVISION = 1
        routes = {
            AXIS_ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a',
            AXIS_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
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
            rarity[15] = TRUNCHEON_SHOCKWAVE
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = TRUNCHEON_SHOCKWAVE + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        heart = [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]
        spade = [[[ALL_ALLIES, STATUS, _status(LIGHTNING_WEAPON_BOOST, d, e, potency)]]
                 for d, e, potency in zip(DURATION, EXTENSION, POTENCY)]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'keep': True,
             'tiers': [[], [], [], []], 'replace': heart},
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': spade},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': ULTIMATE_LIGHTNING_INTERRUPTION},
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
            skill = TRUNCHEON_SHOCKWAVE + tier
            resource = ACTION_RESOURCE if ready else AXIS_SKILL
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Truncheon Shockwave' + suffix, 'Truncheon Shockwave'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, PHYSICAL, LIGHTNING, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_effects(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL_TABLES[kind]].append([effect, *detail])
        additions.update(skills)


PACK = RiotSuppressor()
