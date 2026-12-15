"""MasterData for Cloud's Bandaged Blade, equipped by the KH sword pack."""

from collections import defaultdict


FUSION_SWORD = 1048
NOBLE_PARASOL = 1043
TWILIGHT_BRAVER = 10109901
ABILITY_NAME = 'Twilight Braver'
SUPPORT_SLOTS = (59010, 59012, 50701)  # Haste I, HEAL Boost (All Elemental) I, Circle Sigil Boost I
R_ABILITIES = (12001, 51301)  # Boost ATK (All Allies), Boost Ability Pot.
ULTIMATE_AWAKENING = 66601

DAMAGE, AILMENT, STATUS, ATB, GAUGE = 1, 2, 5, 16, 26
SINGLE_ENEMY, ALL_ENEMIES, ALL_ALLIES = 1, 2, 4
REGEN, HASTE, EXPLOIT_WEAKNESS, ENLIVEN, LB_AMP = 4, 5, 11, 52, 54
SINGLE_PHYS_VULNERABILITY, ALL_PHYS_VULNERABILITY = 27, 29
DAMAGE_SCALE = (6000, 7200, 10800, 13400)
SUPPORT_TABLES = {
    STATUS: 'm_skill_status_change_effect',
    3: 'm_skill_buff_debuff',
}
DETAIL_TABLES = {
    DAMAGE: 'm_skill_damage_effect', AILMENT: 'm_skill_status_condition_effect',
    STATUS: 'm_skill_status_change_effect', ATB: 'm_skill_atb_change_effect',
    GAUGE: 'm_skill_special_gauge_change_effect',
}


def _status(status, duration, extension, potency=0, count=0):
    return [status, duration, duration, extension, extension, potency, count]


def _base_effects(tier):
    return [
        (SINGLE_ENEMY, DAMAGE, [1, 1, 0, 1, DAMAGE_SCALE[tier], DAMAGE_SCALE[tier], 0, 0, False], None),
        (ALL_ALLIES, STATUS, _status(LB_AMP, (15, 20, 25, 30)[tier], 0, (1000, 1200, 1600, 2000)[tier], 1), None),
        (ALL_ALLIES, GAUGE, [1, 1, (250, 300, 400, 500)[tier], 0], 900),
        (ALL_ALLIES, STATUS, _status(ENLIVEN, (20, 25, 30, 40)[tier], (5, 7, 8, 10)[tier]), 500),
        (ALL_ALLIES, ATB, [1, 1], 250),
    ]


def _club_effects(tier):
    duration = (30, 40, 50, 60)[tier]
    extension = (10, 13, 16, 20)[tier]
    potency = (250, 300, 400, 500)[tier]
    vulnerability = [duration, duration, extension, extension, False, potency]
    return [
        list(_base_effects(tier)[0][:3]),
        [ALL_ENEMIES, AILMENT, [SINGLE_PHYS_VULNERABILITY, *vulnerability]],
        [ALL_ALLIES, STATUS, _status(ENLIVEN, (20, 25, 30, 40)[tier], (5, 7, 8, 10)[tier]), {'first_use': True}],
        [ALL_ENEMIES, AILMENT, [ALL_PHYS_VULNERABILITY, *vulnerability], {'hp': [0, 900]}],
        [ALL_ALLIES, STATUS, _status(REGEN, (9, 10, 12, 15)[tier], (1, 2, 3, 3)[tier],
                                    (150, 200, 250, 300)[tier]), {'hp': [0, 500]}],
        [ALL_ALLIES, STATUS, _status(HASTE, (10, 13, 16, 20)[tier], (3, 4, 5, 7)[tier]), {'hp': [0, 250]}],
    ]


def _add_support(recipe, additions, changes, change_id, support_id):
    # Use the existing support exactly as defined, even with ECR Rebalancing off.
    change = next(change for change in changes if change['id'] == change_id)
    rows = change['rows']
    support = next(row for row in rows['m_materia_support'] if row[0] == support_id)
    effects = [row for row in rows['m_materia_support_effect'] if row[1] == support_id]
    effect_ids = {row[0] for row in effects}
    effects_to_apply = {row[6] for row in effects if row[6]}
    localized = recipe.setdefault('added_texts', {})
    for table, ids in (('m_materia_support', {support[5]}),
                       ('m_materia_support_effect', {row[3] for row in effects})):
        for text_id, value in change['texts'].get(table, {}).items():
            if int(text_id) in ids:
                localized.setdefault(table, {})[int(text_id)] = value
    additions.setdefault('m_materia_support', []).append(support)
    additions.setdefault('m_materia_support_effect', []).extend(effects)
    additions.setdefault('m_materia_support_effect_detail', []).extend(
        row for row in rows.get('m_materia_support_effect_detail', ()) if row[0] in effect_ids)
    for effect in rows['m_skill_effect']:
        if effect[0] in effects_to_apply:
            additions.setdefault('m_skill_effect', []).append(effect)
            table = SUPPORT_TABLES[effect[2]]
            additions.setdefault(table, []).append(next(row for row in rows[table] if row[0] == effect[3]))


def apply(recipe, additions, rows, rebalance_changes):
    weapon = additions['m_weapon'][0]
    weapon_id = weapon[0]
    weapon[6:11] = [*SUPPORT_SLOTS, *R_ABILITIES]
    weapon[22] = weapon_id

    rarity = {(row[1], row[2]): row for row in rows('m_weapon_rarity')}
    for bandaged_rank in additions['m_weapon_rarity']:
        rank = bandaged_rank[2]
        fusion = rarity[FUSION_SWORD, rank]
        noble = rarity[NOBLE_PARASOL, rank]
        bandaged_rank[4:8], bandaged_rank[10:14] = fusion[4:8], fusion[10:14]
        bandaged_rank[8:10], bandaged_rank[14] = noble[8:10], noble[14]
        bandaged_rank[15] = fusion[15]  # Fusion Sword's lower-rarity fallback has no sigil.
        bandaged_rank[18] = 2  # Ultimate Awakening points on a Diamond weapon.
    max(additions['m_weapon_rarity'], key=lambda row: row[2])[15] = TWILIGHT_BRAVER

    noble_release = {(row[0], row[1]): row for row in rows('m_weapon_rarity_release_skill')
                     if row[0] // 10 == NOBLE_PARASOL}
    for release in additions['m_weapon_rarity_release_skill']:
        noble = noble_release[NOBLE_PARASOL * 10 + release[0] % 10, release[1]]
        release[2:] = noble[2:]

    noble_upgrades = {(row[1], row[2]): row for row in rows('m_weapon_upgrade_skill') if row[0] == NOBLE_PARASOL}
    for upgrade in additions['m_weapon_upgrade_skill']:
        noble = noble_upgrades[upgrade[1], upgrade[2]]
        upgrade[3] = TWILIGHT_BRAVER + (3 if upgrade[2] == 10 else 2 if upgrade[2] >= 6 else 1)
        upgrade[4:7] = noble[4:7]  # Both regular R. Abilities and the Diamond point curve.

    skills = defaultdict(list)
    active = {row[0]: row for row in rows('m_skill_active')}
    localized = recipe.setdefault('added_texts', {}).setdefault('m_skill_base', {})
    for tier, skill_id in enumerate(range(TWILIGHT_BRAVER, TWILIGHT_BRAVER + 4)):
        braver = active[10100101 + tier]
        resource = braver[2]  # The active resource provides both Braver's animation and icon.
        text_id = 540000000000000 + skill_id
        battle_text = 541000000000000 + skill_id
        localized[text_id] = ABILITY_NAME + ('', '', '+', '++')[tier]
        localized[battle_text] = ABILITY_NAME
        skills['m_skill_weapon'].append([skill_id, skill_id, 0, 1, skill_id])
        skills['m_skill_active'].append([skill_id, skill_id, resource, 4, 0])
        skills['m_skill_base'].append([skill_id, 1, 1, 1000, skill_id, text_id, 0, 0, battle_text, False])
        skills['m_skill_base_level'].append([skill_id, 1, skill_id])
        for seq, (target, kind, detail, hp_max) in enumerate(_base_effects(tier)):
            effect_id = skill_id * 10 + seq + 1
            condition = [1, 0, 0]
            if hp_max is not None:
                condition = [4, effect_id, 5]  # Native HP-range condition on Cloud.
                skills['m_skill_trigger_condition_hp'].append([effect_id, 0, hp_max])
            skills['m_skill_effect'].append([effect_id, target, kind, effect_id, 1000, 1000,
                                            *condition, False, 0, 0])
            skills['m_skill_effect_group'].append([skill_id, seq, effect_id, 0])
            skills[DETAIL_TABLES[kind]].append([effect_id, *detail])
    additions.update(skills)

    _add_support(recipe, additions, rebalance_changes, 'materia_slots', SUPPORT_SLOTS[0])
    _add_support(recipe, additions, rebalance_changes, 'lifeguard_wraps_slot', SUPPORT_SLOTS[1])

    spade = [[[ALL_ALLIES, STATUS, _status(EXPLOIT_WEAKNESS, duration, duration, potency)]]
             for duration, potency in zip((30, 40, 50, 60), (150, 200, 250, 300))]
    club = [_club_effects(tier) for tier in range(4)]
    recipe.setdefault('customizations', []).extend([
        {'weapon': weapon_id, 'type': 2, 'gil': 500000, 'ingredients': 103201, 'keep': True, 'tiers': spade},
        {'weapon': weapon_id, 'type': 4, 'gil': 500000, 'ingredients': 103401, 'keep': False, 'tiers': club},
        {'weapon': weapon_id, 'type': 3, 'gil': 500000, 'ingredients': 103301, 'passive': ULTIMATE_AWAKENING},
    ])
    # These are populated by the shared customization builder.
    for table in ('m_weapon_evolve', 'm_weapon_evolve_effect', 'm_weapon_evolve_weapon_skill',
                  'm_skill_status_condition_effect'):
        additions.setdefault(table, [])
