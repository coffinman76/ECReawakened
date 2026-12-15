"""MasterData for Angeal's Excalipoor and its False Edge C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import _add_support, _status
from engine.kh_buster_sword import WeaponPack


TYPE_90_LONGSWORD = 56001
INFLATABLE_BUSTER_SWORD = 56022
SHARKSLAYER = 2021
LIGHTNINGS_SWORD = 15602801
FALSE_EDGE = 15609101
SUPPORTS = (50203, 59004, 50901)  # ATK Boost I, All (Buff/Debuff) I, Triangle Sigil Boost I.
VEIL_BOOST = 63701

DAMAGE, STAT_BUFF, STATUS = 1, 3, 5
SINGLE_ENEMY, ALL_ALLIES, SELF, OTHER_ALLIES = 1, 4, 5, 6
PROVOKE, VEIL = 2, 6
STAT_UP = (1, 3, 2, 4)  # PATK, MATK, PDEF, MDEF.
LOW, MID, HIGH = 1, 2, 3
DETAIL = {DAMAGE: 'm_skill_damage_effect', STAT_BUFF: 'm_skill_buff_debuff'}


def _damage(potency):
    return [SINGLE_ENEMY, DAMAGE, [1, 1, 0, 1, potency, potency, 0, 0, False]]


def _stat_buffs(potency, duration, extension):
    return [[ALL_ALLIES, STAT_BUFF, [stat, potency, HIGH, duration, duration, extension, extension, False]]
            for stat in STAT_UP]


def _base_effects(tier):
    return [
        _damage((50, 60, 80, 100)[tier]),
        *_stat_buffs(LOW, (18, 22, 26, 30)[tier], (6, 7, 8, 10)[tier]),
    ]


def _club_effects(tier):
    duration = (20, 25, 30, 40)[tier]
    extension = (5, 7, 8, 10)[tier]
    first_use = {'first_use': True}
    first_buffs = _stat_buffs((MID, MID, HIGH, HIGH)[tier], (30, 40, 50, 60)[tier], (10, 13, 16, 20)[tier])
    return [
        _damage((5000, 6000, 8500, 11000)[tier]),
        [SELF, STATUS, _status(VEIL, duration, extension, (40, 50, 65, 80)[tier])],
        *([*buff, first_use] for buff in first_buffs),
        [OTHER_ALLIES, STATUS, _status(VEIL, duration, extension, (50, 60, 80, 100)[tier]), first_use],
    ]


class Excalipoor(WeaponPack):
    CATALOG_FORMAT = b'excalipoor-v1'
    PROGRESSION = INFLATABLE_BUSTER_SWORD

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        weapon = additions['m_weapon'][0]
        weapon[6:9] = SUPPORTS
        weapon[22] = self.WEAPON

        stock_rarity = {row[2]: row for row in rows('m_weapon_rarity') if row[1] == TYPE_90_LONGSWORD}
        for rarity in additions['m_weapon_rarity']:
            stock = stock_rarity[rarity[2]]
            rarity[4:8], rarity[10:14] = stock[4:8], stock[10:14]
            rarity[15] = FALSE_EDGE

        # Inflatable Buster Sword supplies the Boost HP and Diamond curves.
        # Sharkslayer supplies the second slot's 56-point extension curve.
        extension_release = {(row[0] % 10, row[1]): row[3] for row in rows('m_weapon_rarity_release_skill')
                             if row[0] // 10 == SHARKSLAYER}
        for release in additions['m_weapon_rarity_release_skill']:
            release[3] = extension_release[release[0] % 10, release[1]]
        extension_upgrade = {(row[1], row[2]): row[5] for row in rows('m_weapon_upgrade_skill')
                             if row[0] == SHARKSLAYER}
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = FALSE_EDGE + (3 if ob == 10 else 2 if ob >= 6 else 1)
            upgrade[5] = extension_upgrade[upgrade[1], ob]

        _add_support(recipe, additions, rebalance_changes, 'materia_slots', SUPPORTS[1])
        self._add_false_edge(recipe, additions, rows)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        spade = [[[SELF, STATUS, _status(PROVOKE, duration, extension)]]
                 for duration, extension in zip((30, 40, 50, 60), (10, 13, 16, 20))]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': spade},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': VEIL_BOOST},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False, 'tiers': [_club_effects(tier) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_trigger_condition_hp', 'm_skill_status_change_effect'):
            additions.setdefault(table, [])

    def _add_false_edge(self, recipe, additions, rows):
        active = {row[0]: row for row in rows('m_skill_active')}
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier in range(4):
            skill = FALSE_EDGE + tier
            resource = active[LIGHTNINGS_SWORD + tier][2]
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title] = 'False Edge' + ('', '', '+', '++')[tier]
            names[battle_title] = 'False Edge'
            skills['m_skill_weapon'].append([skill, skill, 0, 1, skill])
            skills['m_skill_active'].append([skill, skill, resource, 3, 0])
            skills['m_skill_base'].append([skill, 1, 1, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_base_effects(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL[kind]].append([effect, *detail])
        additions.update(skills)


PACK = Excalipoor('excalipoor', 'Excalipoor', 56, 'Angeal', 56091, TYPE_90_LONGSWORD, 1056001)
