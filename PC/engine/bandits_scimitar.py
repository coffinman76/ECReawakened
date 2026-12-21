"""Angeal's Bandit's Scimitar and its Swing Away C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, ALL_ENEMIES, DAMAGE, SINGLE_ENEMY, STATUS, _add_support, _status
from engine.kh_buster_sword import WeaponPack

VOLCANIC_HEAT = 56015
GREATSWORD_SKILL = 15600204
SWING_AWAY = 15609201
ACTION_RESOURCE = 19800009
GREATSWORD_ACTION = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{GREATSWORD_SKILL}.a'
LIGHTNINGS_SWORD_ICON = 'data/ability/ui/dat_ui_asset_ab15602804.a'
SUPPORTS = (50203, 59012, 50901)  # ATK Boost I, HEAL Boost (All Elemental) I, Triangle Sigil Boost I.
PASSIVES = (10401, 10501)  # Boost PDEF, Boost MDEF.
QUINTESSENTIAL_INTERRUPTION = 21103
DIAMOND_SIGIL = 4101

PHYSICAL, NON_ELEMENTAL, BUFF_DEBUFF, SELF = 1, 1, 3, 5
PDEF_DOWN, MDEF_DOWN, DIAMOND_RESIST_DOWN = 6, 8, 51
PROVOKE, VEIL, PHYS_RESIST_UP, MAG_RESIST_UP = 2, 6, 8, 9
ENFEEBLE = 16
DAMAGE_SCALE = (5000, 6000, 7800, 9400)
DETAIL_TABLES = {
    DAMAGE: 'm_skill_damage_effect',
    AILMENT: 'm_skill_status_condition_effect',
    BUFF_DEBUFF: 'm_skill_buff_debuff',
    STATUS: 'm_skill_status_change_effect',
}


def _effects(tier, *, club=False):
    target = ALL_ENEMIES if club else SINGLE_ENEMY
    power = DAMAGE_SCALE[tier]
    duration, extension = (18, 22, 26, 30)[tier], (6, 7, 8, 10)[tier]
    potency, maximum = (1, 2) if tier < 2 else (2, 3)

    def debuff(kind):
        return [target, BUFF_DEBUFF, [kind, potency, maximum, duration, duration, extension, extension, False]]

    effects = [
        [target, DAMAGE, [PHYSICAL, NON_ELEMENTAL, 0, 1, power, power, 0, 0, False]],
        debuff(DIAMOND_RESIST_DOWN),
        [SELF, STATUS, _status(PROVOKE, (30, 40, 50, 60)[tier], (10, 13, 16, 20)[tier])],
    ]
    if club:
        effects.extend([
            debuff(PDEF_DOWN),
            debuff(MDEF_DOWN),
            [SELF, STATUS, _status(VEIL, duration, extension, (40, 50, 65, 80)[tier])],
        ])
    else:
        effects.append([target, AILMENT, [ENFEEBLE, duration, duration, extension, extension, False, 0]])
    return effects


class BanditsScimitar(WeaponPack):
    PROGRESSION = 56008  # Native Angeal +49/+56/+20 point progression.
    CATALOG_FORMAT = b'bandits-scimitar-v1'

    def __init__(self):
        super().__init__('bandits-scimitar', "Bandit's Scimitar", 56, 'Angeal', 56092, 56001, 1056001)
        self.OFFER += 1  # Excalipoor uses the first custom exchange slot.
        self.DRAW_REVEAL_REVISION = 1
        routes = {
            GREATSWORD_ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a',
            LIGHTNINGS_SWORD_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
        }
        self.ROUTES.update(routes)
        self._PLAN.update(routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        # Pair Volcanic Heat's physical stats and materials with the desired R Ability curves.
        donor = next(row for row in rows('m_weapon') if row[0] == VOLCANIC_HEAT)
        weapon = additions['m_weapon'][0]
        weapon[1:16] = donor[1:16]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[22] = NON_ELEMENTAL, self.WEAPON
        stats = {row[2]: row for row in rows('m_weapon_rarity') if row[1] == VOLCANIC_HEAT}
        for rarity in additions['m_weapon_rarity']:
            rarity[4:15] = stats[rarity[2]][4:15]
            rarity[15] = SWING_AWAY
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = SWING_AWAY + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, ready)
        _add_support(recipe, additions, rebalance_changes, 'lifeguard_wraps_slot', SUPPORTS[1])
        options = {'weapon': self.WEAPON, 'gil': 500000}
        spade = [[[SELF, STATUS, _status(effect, duration, 0, potency)]
                  for effect in (PHYS_RESIST_UP, MAG_RESIST_UP)]
                 for duration, potency in zip((8, 10, 12, 15), (125, 150, 200, 250))]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': spade},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': QUINTESSENTIAL_INTERRUPTION},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False,
             'tiers': [_effects(tier, club=True) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, ready):
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = SWING_AWAY + tier
            resource = ACTION_RESOURCE if ready else GREATSWORD_SKILL
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Swing Away' + suffix, 'Swing Away'
            skills['m_skill_weapon'].append([skill, skill, skill, 1, skill])
            skills['m_skill_notes_set'].append([skill, 0, DIAMOND_SIGIL])
            skills['m_skill_active'].append([skill, skill, resource, 3, 0])
            skills['m_skill_base'].append([skill, PHYSICAL, NON_ELEMENTAL, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_effects(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL_TABLES[kind]].append([effect, *detail])
        additions.update(skills)


PACK = BanditsScimitar()
