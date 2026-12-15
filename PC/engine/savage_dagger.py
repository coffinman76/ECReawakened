"""Yuffie's Savage Dagger and its Cold Case C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, ALL_ENEMIES, DAMAGE, STATUS, ULTIMATE_AWAKENING, _status
from engine.kh_buster_sword import WeaponPack
from engine.twin_stinger import AMP, SALVATION


COLD_CASE = 10609201
ACTION_RESOURCE = 19800005
ROCKERS_GUITAR_SKILL = 10603601
ROCKERS_GUITAR_ACTION = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10603604.a'
LITTLE_RED_WREATH_ICON = 'data/ability/ui/dat_ui_asset_ab10601904.a'
DIAMOND_SIGIL = 4101

SELF, MAGICAL, ICE, BUFF_DEBUFF = 5, 2, 3, 3
ICE_WEAPON_BOOST, ICE_DAMAGE_BONUS, ICE_AMP = 37, 27, 15
ICE_DAMAGE_UP, ICE_WEAKNESS = 29, 19
SUPPORTS = (50202, 50202, 50701)  # MATK Boost I, MATK Boost I, Circle Sigil Boost I.
PASSIVES = (11301, 20301)  # Boost MATK (All Allies), Boost Ice Pot.
DAMAGE_SCALE = (5000, 6000, 7500, 9000)
HEART_BONUS = (2400, 2900, 3700, 4400)
DURATION = (30, 40, 50, 60)
EXTENSION = (10, 13, 16, 20)
DETAIL_TABLES = {DAMAGE: 'm_skill_damage_effect', STATUS: 'm_skill_status_change_effect'}


def _damage(potency):
    return [MAGICAL, ICE, 0, 1, potency, potency, 0, 0, False]


def _base(tier):
    duration, extension = DURATION[tier], EXTENSION[tier]
    return [
        (ALL_ENEMIES, DAMAGE, _damage(DAMAGE_SCALE[tier])),
        (SELF, STATUS, _status(ICE_WEAPON_BOOST, duration, extension, (150, 200, 250, 300)[tier])),
        (SELF, STATUS, _status(ICE_DAMAGE_BONUS, duration, extension, (100, 120, 160, 200)[tier])),
        (SELF, STATUS, _status(ICE_AMP, duration, extension, AMP[tier], 1)),
    ]


def _spade(tier):
    potency, maximum = ((1, 2), (1, 2), (2, 3), (3, 3))[tier]
    duration, extension = (18, 22, 26, 30)[tier], (3, 4, 5, 6)[tier]
    return [[SELF, BUFF_DEBUFF, [ICE_DAMAGE_UP, potency, maximum,
                               duration, duration, extension, extension, False], {'hp': [500, 1000]}]]


def _club(tier):
    duration, extension = (25, 30, 40, 50)[tier], (5, 6, 8, 10)[tier]
    return [[ALL_ENEMIES, AILMENT, [ICE_WEAKNESS, duration, duration, extension, extension,
                                   False, (200, 200, 300, 300)[tier]]]]


class SavageDagger(WeaponPack):
    CATALOG_FORMAT = b'savage-dagger-v1'
    PROGRESSION = 2042  # Companion Arm's +49/+56/+20 progression.

    def __init__(self):
        super().__init__('savage-dagger', 'Savage Dagger', 6, 'Yuffie', 6092, 6001, 1006024)
        self.OFFER += 1  # Crescent Sickle occupies the first custom Yuffie Weapon Exchange slot.
        ability_routes = {
            ROCKERS_GUITAR_ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a',
            LITTLE_RED_WREATH_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
        }
        self.ROUTES.update(ability_routes)
        self._PLAN.update(ability_routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        weapon = additions['m_weapon'][0]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[2], weapon[19], weapon[22] = self.CHARACTER, ICE, self.WEAPON

        # Copy Cloud's Twin Stinger stat curve and use magical enhancement materials.
        weapon[12] = next(row[12] for row in rows('m_weapon') if row[0] == SALVATION)
        stats = {row[2]: row for row in rows('m_weapon_rarity') if row[1] == SALVATION}
        for rarity in additions['m_weapon_rarity']:
            donor = stats[rarity[2]]
            rarity[4:9] = donor[4:9]
            rarity[10:15] = donor[10:15]
            rarity[15] = COLD_CASE
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = COLD_CASE + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, rows, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000, 'keep': True}
        heart = [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'tiers': [[], [], [], []], 'replace': heart},
            {**options, 'type': 2, 'ingredients': 103201, 'tiers': [_spade(tier) for tier in range(4)]},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': ULTIMATE_AWAKENING},
            {**options, 'type': 4, 'ingredients': 103401, 'tiers': [_club(tier) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_buff_debuff', 'm_skill_status_condition_effect', 'm_skill_trigger_condition_hp'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, rows, ready):
        action_ids = {row[0]: row[2] for row in rows('m_skill_active')}
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = COLD_CASE + tier
            resource = ACTION_RESOURCE if ready else action_ids[ROCKERS_GUITAR_SKILL + tier]
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Cold Case' + suffix, 'Cold Case'
            skills['m_skill_weapon'].append([skill, skill, skill, 1, skill])
            skills['m_skill_notes_set'].append([skill, 0, DIAMOND_SIGIL])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, MAGICAL, ICE, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_base(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL_TABLES[kind]].append([effect, *detail])
        additions.update(skills)


PACK = SavageDagger()

