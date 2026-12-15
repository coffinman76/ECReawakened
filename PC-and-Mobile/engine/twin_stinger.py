from collections import defaultdict

from engine.kh_buster_sword import WeaponPack

SALVATION = 1055
WIND = 7
AMP = (150, 150, 225, 300)
SOURCE_SKILLS = (10105501, 10105502, 10105503, 10105504)
DETAIL_TABLES = {1: 'm_skill_damage_effect', 5: 'm_skill_status_change_effect',
                 26: 'm_skill_special_gauge_change_effect'}
WIND_STATUSES = {38: 41, 28: 31, 53: 19}


class SalvationWeapon(WeaponPack):
    """A standalone weapon that uses Salvation Sword's progression and effect ladder."""

    element = WIND
    statuses = WIND_STATUSES
    amp_status = 19
    skill_name = 'Twin Gale'
    potency_passive = 20701
    supports = None
    spade_effect = (5, 3, [37, 3, 3, 30, 30, 6, 6, False], {'hp': [500, 1000]})
    club_effect = (1, 2, [23, 50, 50, 10, 10, False, 300])

    CATALOG_FORMAT = b'twin-stinger-v1'
    PROGRESSION = SALVATION

    def __init__(self, slug, name, character, character_name, weapon, donor, parts, animation, attack, gauge):
        super().__init__(slug, name, character, character_name, weapon, donor, parts)
        self.animation, self.attack, self.gauge = animation, attack, gauge
        self.first_skill = 10000000 + character * 100000 + weapon % 1000 * 100 + 1

    def apply(self, recipe, additions, rows, *, ready, rebalance_changes=()):
        weapon = additions['m_weapon'][0]
        physical = self.attack == 1
        weapon[2], weapon[19], weapon[22] = self.CHARACTER, self.element, self.WEAPON
        weapon[9:11] = [11201 if physical else 11301, self.potency_passive]
        if physical:
            beatrix = next(row for row in rows('m_weapon') if row[0] == 20027)
            weapon[6:9] = beatrix[6:9]
        if self.supports is not None:
            weapon[6:9] = self.supports
        skills = dict(zip(SOURCE_SKILLS, range(self.first_skill, self.first_skill + 4)))
        for rarity in additions['m_weapon_rarity']:
            if physical:
                rarity[4], rarity[5] = rarity[5], rarity[4]
                rarity[10], rarity[11] = rarity[11], rarity[10]
            rarity[15] = skills.get(rarity[15], rarity[15] + (self.CHARACTER - 1) * 100000)
        for upgrade in additions['m_weapon_upgrade_skill']:
            upgrade[3] = skills[upgrade[3]]
        self._skills(recipe, additions, rows, skills, ready=ready)

    def _skills(self, recipe, additions, rows, skills, *, ready):
        names = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
        added = defaultdict(list)
        indexed = {table: {row[0]: row for row in rows(table)}
                   for table in ('m_skill_weapon', 'm_skill_active', 'm_skill_base', 'm_skill_effect',
                                 *DETAIL_TABLES.values())}
        source_groups = rows('m_skill_effect_group')
        source_notes = rows('m_skill_notes_set')
        heart = []
        animation = self.animation if ready else getattr(self, "fallback_animation", self.animation)
        for tier, (old, new) in enumerate(skills.items()):
            sw = list(indexed['m_skill_weapon'][old])
            active = list(indexed['m_skill_active'][old])
            base = list(indexed['m_skill_base'][active[1]])
            group = base[4]
            sw[0] = sw[1] = sw[2] = sw[4] = new
            active[0], active[1], active[2] = new, new, animation
            base[0], base[1], base[2], base[4] = new, self.attack, self.element, new
            base[5], base[8] = 540000000000000 + new, 541000000000000 + new
            names[base[5]] = self.skill_name + ('', '', '+', '++')[tier]
            names[base[8]] = self.skill_name
            added['m_skill_weapon'].append(sw)
            added['m_skill_active'].append(active)
            added['m_skill_base'].append(base)
            added['m_skill_base_level'].append([new, 1, new])
            added['m_skill_notes_set'].extend([new, *note[1:]] for note in source_notes if note[0] == old)
            members = sorted((r for r in source_groups if r[0] == group), key=lambda r: r[1])
            for position, member in enumerate(members):
                effect = list(indexed['m_skill_effect'][member[2]])
                kind = effect[2]
                table = DETAIL_TABLES[kind]
                detail = list(indexed[table][effect[3]])
                effect_id = new * 10 + position + 1
                detail[0] = effect[0] = effect[3] = effect_id
                if kind == 1:
                    detail[1], detail[2] = self.attack, self.element
                    boosted = detail[1:].copy()
                    boosted[4:6] = [value * 13 // 10 for value in boosted[4:6]]
                    heart.append([[position, boosted]])
                elif kind == 5:
                    detail[1] = self.statuses[detail[1]]
                    if detail[1] == self.amp_status:
                        detail[6], detail[7] = AMP[tier], 1
                else:
                    detail[2] = self.gauge
                added[table].append(detail)
                added['m_skill_effect'].append(effect)
                added['m_skill_effect_group'].append([new, position, effect_id, member[3]])

        # The shared builder creates these tables' additional customization rows.
        for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                      'm_skill_trigger_condition_hp', 'm_skill_buff_debuff', 'm_skill_status_condition_effect'):
            added.setdefault(table, [])
        additions.update(added)
        base = {'weapon': self.WEAPON, 'gil': 500000, 'keep': True}
        recipe.setdefault('customizations', []).extend([
            {**base, 'type': 1, 'ingredients': 101101, 'tiers': [[] for _ in AMP], 'replace': heart},
            {**base, 'type': 2, 'ingredients': 101201, 'tiers': [[self.spade_effect] for _ in AMP]},
            {**base, 'type': 3, 'ingredients': 101301, 'passive': 66601},
            {**base, 'type': 4, 'ingredients': 103401, 'tiers': [[self.club_effect] for _ in AMP]},
        ])


PACKS = {
    'twin-stinger-cloud': SalvationWeapon('twin-stinger-cloud', 'Twin Stinger', 1, 'Cloud', 1090, 1012, 1001055, 10103901, 2, 2),
    'twin-stinger-zack': SalvationWeapon('twin-stinger-zack', 'Twin Stinger (Z)', 20, 'Zack', 20090, 20004, 1020023, 12002701, 1, 3),
}
