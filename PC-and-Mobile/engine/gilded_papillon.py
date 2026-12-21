"""Lucia's Gilded Papillon and its Butterfly Barrage C. Ability."""

from collections import defaultdict

from engine.bandaged_blade import AILMENT, ALL_ALLIES, ALL_ENEMIES, DAMAGE, EXPLOIT_WEAKNESS, STATUS, _status
from engine.kh_buster_sword import WeaponPack
from engine.twin_stinger import AMP

SSR1976 = 52006
THUNDERBIRD_SKILL = 15200404
BUTTERFLY_BARRAGE = 15209101
ACTION_RESOURCE = 19800008
THUNDERBIRD_ACTION = f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{THUNDERBIRD_SKILL}.a'
RIFLE_OF_LEVIN_ICON = 'data/ability/ui/dat_ui_asset_ab15201904.a'
SUPPORTS = (50202, 50501, 50901)  # MATK Boost I, Buff/Debuff Extension I, Triangle Sigil Boost I.
PASSIVES = (10301, 20401)  # Boost MATK, Boost Lightning Pot.
ULTIMATE_LIGHTNING_INTERRUPTION = 21401
DIAMOND_SIGIL = 4101

MAGICAL, LIGHTNING = 2, 4
SINGLE_LIGHTNING_RECEIVED_UP, ALL_LIGHTNING_RECEIVED_UP = 35, 36
LIGHTNING_DAMAGE_BONUS, LIGHTNING_AMP = 28, 16
DAMAGE_SCALE = (4900, 5900, 7600, 9200)
HEART_BONUS = (960, 1150, 1490, 1800)
POTENCY = (150, 200, 250, 300)
DETAIL_TABLES = {
    DAMAGE: 'm_skill_damage_effect',
    AILMENT: 'm_skill_status_condition_effect',
    STATUS: 'm_skill_status_change_effect',
}


def _damage(potency):
    return [MAGICAL, LIGHTNING, 0, 1, potency, potency, 0, 0, False]


def _party_buff(effect, tier, potency):
    return [ALL_ALLIES, STATUS, _status(effect, (20, 25, 30, 40)[tier], (5, 7, 8, 10)[tier], potency)]


def _effects(tier, *, club=False):
    duration, extension = (30, 40, 50, 60)[tier], (10, 13, 16, 20)[tier]
    vulnerability = ALL_LIGHTNING_RECEIVED_UP if club else SINGLE_LIGHTNING_RECEIVED_UP
    return [
        [ALL_ENEMIES, DAMAGE, _damage(DAMAGE_SCALE[tier])],
        [ALL_ENEMIES, AILMENT, [vulnerability, duration, duration, extension, extension, False, POTENCY[tier]]],
        [ALL_ALLIES, STATUS, _status(LIGHTNING_AMP, duration, extension, AMP[tier], 1)] if club else
        _party_buff(LIGHTNING_DAMAGE_BONUS, tier, (125, 150, 200, 250)[tier]),
    ]


class GildedPapillon(WeaponPack):
    PROGRESSION = 52007  # Mad Minute's native +33/+56/+20 point progression.
    CATALOG_FORMAT = b'gilded-papillon-v1'

    def __init__(self):
        super().__init__('gilded-papillon', 'Gilded Papillon', 52, 'Lucia', 52091, 52005, 1052005)
        self.DRAW_REVEAL_REVISION = 1
        routes = {
            THUNDERBIRD_ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ACTION_RESOURCE}.a',
            RIFLE_OF_LEVIN_ICON: f'data/ability/ui/dat_ui_asset_ab{ACTION_RESOURCE}.a',
        }
        self.ROUTES.update(routes)
        self._PLAN.update(routes)

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes):
        # Use SSR1976's magic-leaning stats and corresponding enhancement materials.
        donor = next(row for row in rows('m_weapon') if row[0] == SSR1976)
        weapon = additions['m_weapon'][0]
        weapon[1:16] = donor[1:16]
        weapon[6:11] = [*SUPPORTS, *PASSIVES]
        weapon[19], weapon[22] = LIGHTNING, self.WEAPON
        stats = {row[2]: row for row in rows('m_weapon_rarity') if row[1] == SSR1976}
        for rarity in additions['m_weapon_rarity']:
            rarity[4:15] = stats[rarity[2]][4:15]
            rarity[15] = BUTTERFLY_BARRAGE
        for upgrade in additions['m_weapon_upgrade_skill']:
            ob = upgrade[2]
            upgrade[3] = BUTTERFLY_BARRAGE + (3 if ob == 10 else 2 if ob >= 6 else 1)

        self._add_skills(recipe, additions, ready)
        options = {'weapon': self.WEAPON, 'gil': 500000}
        heart = [[[0, _damage(base + bonus)]] for base, bonus in zip(DAMAGE_SCALE, HEART_BONUS)]
        spade = [[_party_buff(EXPLOIT_WEAKNESS, tier, POTENCY[tier])] for tier in range(4)]
        recipe.setdefault('customizations', []).extend([
            {**options, 'type': 1, 'ingredients': 103101, 'keep': True,
             'tiers': [[], [], [], []], 'replace': heart},
            {**options, 'type': 2, 'ingredients': 103201, 'keep': True, 'tiers': spade},
            {**options, 'type': 3, 'ingredients': 103301, 'passive': ULTIMATE_LIGHTNING_INTERRUPTION},
            {**options, 'type': 4, 'ingredients': 103401, 'keep': False,
             'tiers': [_effects(tier, club=True) for tier in range(4)]},
        ])
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill'):
            additions.setdefault(table, [])

    def _add_skills(self, recipe, additions, ready):
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        skills = defaultdict(list)
        for tier, suffix in enumerate(('', '', '+', '++')):
            skill = BUTTERFLY_BARRAGE + tier
            resource = ACTION_RESOURCE if ready else THUNDERBIRD_SKILL
            title, battle_title = 540000000000000 + skill, 541000000000000 + skill
            names[title], names[battle_title] = 'Butterfly Barrage' + suffix, 'Butterfly Barrage'
            skills['m_skill_weapon'].append([skill, skill, skill, 1, skill])
            skills['m_skill_notes_set'].append([skill, 0, DIAMOND_SIGIL])
            skills['m_skill_active'].append([skill, skill, resource, 4, 0])
            skills['m_skill_base'].append([skill, MAGICAL, LIGHTNING, 1000, skill, title, 0, 0, battle_title, False])
            skills['m_skill_base_level'].append([skill, 1, skill])
            for position, (target, kind, detail) in enumerate(_effects(tier)):
                effect = skill * 10 + position + 1
                skills['m_skill_effect'].append([effect, target, kind, effect, 1000, 1000, 1, 0, 0, False, 0, 0])
                skills['m_skill_effect_group'].append([skill, position, effect, 0])
                skills[DETAIL_TABLES[kind]].append([effect, *detail])
        additions.update(skills)


PACK = GildedPapillon()
