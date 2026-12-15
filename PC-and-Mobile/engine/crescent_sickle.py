from engine.twin_stinger import SalvationWeapon


TIMELINE = 'character/006/battle/action/weaponskill/ssr/wp_0007_none.d'
ACTION = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10600704.a'
ICON = 'data/ability/ui/dat_ui_asset_ab10600804.a'
WATER_EFFECT = 'effect/battle/common/weaponskill.d'
ANIMATION = 19800001


class CrescentSickle(SalvationWeapon):
    CATALOG_FORMAT = b'crescent-sickle-v1'
    element = 6
    statuses = {38: 40, 28: 30, 53: 18}
    amp_status = 18
    skill_name = 'Water Veil'
    potency_passive = 20601
    supports = (50202, 50202, 50801)
    spade_effect = (5, 3, [35, 3, 3, 45, 45, 9, 9, False])
    club_effect = (2, 2, [22, 50, 50, 10, 10, False, 300])
    fallback_animation = 10602201  # Watera Surge A if an owned weapon needs repair.
    SUPPLEMENTAL_DEPENDENCIES = {TIMELINE: (WATER_EFFECT,), ACTION: (WATER_EFFECT,)}

    def __init__(self):
        super().__init__('crescent-sickle', 'Crescent Sickle', 6, 'Yuffie', 6091, 6001, 1006024, ANIMATION, 2, 1)
        variants = {
            TIMELINE: 'character/006/battle/action/weaponskill/ssr/wp_6091_watr.d',
            ACTION: f'data/ability/action/character/active/weapon/dat_action_asset_ab_act{ANIMATION}.a',
            ICON: f'data/ability/ui/dat_ui_asset_ab{ANIMATION}.a',
        }
        self.ROUTES.update(variants)
        self._PLAN.update(variants)

PACK = CrescentSickle()
