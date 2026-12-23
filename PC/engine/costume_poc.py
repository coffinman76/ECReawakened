"""Reviewed Global optional outfits and atomic local packs. No network calls or account-file edits.

Installed outfits remain available for the player to equip in game. Missing files
keep a compatible definition so owned gear never has an undefined costume ID.
"""
import copy
import errno
import hashlib
import json
import os
import marshal
import re
import secrets
import shutil
import stat
import zipfile
import threading
import logging
import sys
from collections import OrderedDict
from functools import lru_cache
from contextlib import contextmanager
from pathlib import Path


# Pack identities and all gameplay definitions are reviewed local code. A remote
# catalog can choose asset hashes, never a Python module, folder or gameplay ID.
PACK_ID = 'sailor-barret'
PACKS = (PACK_ID, 'alphreids-regalia', 'seventh-infantry-disguise', 'wall-market-matriarch', 'crimson-winged-soldier', 'lucia-academy', 'embodiment-of-darkness', 'wall-market-modest-dress', 'wall-market-charming-dress', 'wall-market-agile-dress', 'wall-market-alluring-dress', 'wall-market-minimalist-dress', 'wall-market-opulent-dress', 'tifa-gilded-rosa-gown', 'zack-seventh-high-rebel', 'vincent-clockwork-gunman', 'cid-highwind-legacy', 'cloud-seventh-infantry-captain', 'tifa-seventh-infantry-trooper', 'aerith-seventh-infantry-medic', 'matt-tactical-operator-armor', 'glenn-galactic-savior-armor', 'cait-sith-tri-elemental-puppet', 'angeal-soldier-first-class-white-wing', 'yuffie-crimson-shadow-shinobi', 'sephiroth-covert-operative-attire', 'sephiroth-yorha-type-51-attire', 'vincent-shinra-executive-attire', 'sephiroth-one-winged-angel', 'angeal-phantom-guardian', 'sephiroth-phantom-prodigy', 'yuffie-wro-scout-attire', 'yuffie-summer-orange', 'yuffie-undercover-operative', 'cloud-ocean-chocobo', 'zack-investigation-division-rogue', 'vincent-corel-outlaw', 'aerith-floral-delight', 'aerith-gilded-honeygirl', 'cid-enforcers-tailored-suit', 'cait-sith-fools-regalia', 'zack-honeybee-impresario', 'tifa-majestic-glamour', 'cloud-soldier-first-class', 'cloud-wild-surf', 'lucia-turks-marksman-attire', 'aerith-sector-5-sundress', 'angeal-turks-bulwark-suit', 'angeal-rhadoran-vanguard', 'glenn-chocobo-wrangler', 'matt-shinra-8-captains-uniform', 'matt-tactical-operatives-suit', 'matt-honeybee-cabaret-suit', 'lucia-crimson-regimental-coat', 'lucia-corel-gym-wear', 'zack-elite-public-security', 'angeal-kalm-innkeepers-attire', 'tifa-avalanche-sapper-gear', 'tifa-gilded-honeygirl')
TITLE = 'Sailor Barret'
FOLDER = 'costume-poc'
BACKUP = '.costume-poc-backup'
STAGE_PREFIX = '.costume-poc-import-'
KNOWN = 'optional-content-known.json'
HEALTH = 'optional-content-health.json'
REVISIONS = 'optional-content-revisions.json'
R_ABILITIES = (11101, 209901, 5, 10)
REWARD_TEMPLATE = 1002002
CONSUMPTION = 200000210001  # One standard 5-star Gear Voucher (item 21).
RARITY = 5

WEAPON_PACKS = ('bandaged-blade', 'twin-stinger-cloud', 'slipstream-saber', 'twin-stinger-zack', 'crescent-sickle', 'excalipoor', 'bandits-scimitar', 'resounding-megaphone', 'iron-megaphone', 'gilded-papillon', 'riot-suppressor', 'renos-em-rod', 'sailors-hook', 'iwatooshi', 'executives-shotgun', 'wall-market-double-barrel', 'savage-dagger', 'cacstar', 'rekka')


def get_pack(pack=None):
    if pack is None or pack == PACK_ID:
        return sys.modules[__name__]
    if pack == 'alphreids-regalia':
        from engine import alphreid
        return alphreid
    if pack == 'seventh-infantry-disguise':
        from engine import infantry
        return infantry
    if pack == 'wall-market-matriarch':
        from engine import matriarch
        return matriarch
    if pack == 'crimson-winged-soldier':
        from engine import crimson
        return crimson
    if pack == 'lucia-academy':
        from engine import academy
        return academy
    if pack == 'embodiment-of-darkness':
        from engine import embodiment
        return embodiment
    if pack == 'wall-market-modest-dress':
        from engine import modest
        return modest
    if pack == 'wall-market-charming-dress':
        from engine import charming
        return charming
    if pack == 'wall-market-agile-dress':
        from engine import agile
        return agile
    if pack == 'wall-market-alluring-dress':
        from engine import alluring
        return alluring
    if pack == 'wall-market-minimalist-dress':
        from engine import minimalist
        return minimalist
    if pack == 'wall-market-opulent-dress':
        from engine import opulent
        return opulent
    if pack == 'tifa-gilded-rosa-gown':
        from engine import gilded_rosa
        return gilded_rosa
    if pack == 'zack-seventh-high-rebel':
        from engine import seventh_high_rebel
        return seventh_high_rebel
    if pack == 'vincent-clockwork-gunman':
        from engine import clockwork_gunman
        return clockwork_gunman
    if pack == 'cid-highwind-legacy':
        from engine import highwind_legacy
        return highwind_legacy
    if pack == 'cloud-seventh-infantry-captain':
        from engine import seventh_infantry_captain
        return seventh_infantry_captain
    if pack == 'tifa-seventh-infantry-trooper':
        from engine import seventh_infantry_trooper
        return seventh_infantry_trooper
    if pack == 'aerith-seventh-infantry-medic':
        from engine import seventh_infantry_medic
        return seventh_infantry_medic
    if pack == 'matt-tactical-operator-armor':
        from engine import tactical_operator_armor
        return tactical_operator_armor
    if pack == 'glenn-galactic-savior-armor':
        from engine import galactic_savior_armor
        return galactic_savior_armor
    if pack == 'cait-sith-tri-elemental-puppet':
        from engine import tri_elemental_puppet
        return tri_elemental_puppet
    if pack == 'angeal-soldier-first-class-white-wing':
        from engine import angeal_white_wing
        return angeal_white_wing
    if pack == 'yuffie-crimson-shadow-shinobi':
        from engine import yuffie_crimson_shadow_shinobi
        return yuffie_crimson_shadow_shinobi
    if pack == 'sephiroth-covert-operative-attire':
        from engine import sephiroth_covert_operative_attire
        return sephiroth_covert_operative_attire
    if pack == 'sephiroth-yorha-type-51-attire':
        from engine import sephiroth_yorha_type_51_attire
        return sephiroth_yorha_type_51_attire
    if pack == 'vincent-shinra-executive-attire':
        from engine import shinra_executive_attire
        return shinra_executive_attire
    if pack == 'sephiroth-one-winged-angel':
        from engine import one_winged_angel
        return one_winged_angel
    if pack == 'angeal-phantom-guardian':
        from engine import phantom_guardian
        return phantom_guardian
    if pack == 'sephiroth-phantom-prodigy':
        from engine import phantom_prodigy
        return phantom_prodigy
    if pack == 'yuffie-wro-scout-attire':
        from engine import wro_scout_attire
        return wro_scout_attire
    if pack == 'yuffie-summer-orange':
        from engine import summer_orange
        return summer_orange
    if pack == 'yuffie-undercover-operative':
        from engine import undercover_operative
        return undercover_operative
    if pack == 'cloud-ocean-chocobo':
        from engine import ocean_chocobo
        return ocean_chocobo
    if pack == 'zack-investigation-division-rogue':
        from engine import investigation_division_rogue
        return investigation_division_rogue
    if pack == 'vincent-corel-outlaw':
        from engine import corel_outlaw
        return corel_outlaw
    if pack == 'aerith-floral-delight':
        from engine import floral_delight
        return floral_delight
    if pack == 'aerith-gilded-honeygirl':
        from engine import gilded_honeygirl
        return gilded_honeygirl
    if pack == 'cid-enforcers-tailored-suit':
        from engine import enforcers_tailored_suit
        return enforcers_tailored_suit
    if pack == 'cait-sith-fools-regalia':
        from engine import fools_regalia
        return fools_regalia
    if pack == 'zack-honeybee-impresario':
        from engine import honeybee_impresario
        return honeybee_impresario
    if pack == 'tifa-majestic-glamour':
        from engine import majestic_glamour
        return majestic_glamour
    if pack == 'cloud-soldier-first-class':
        from engine import soldier_first_class
        return soldier_first_class
    if pack == 'cloud-wild-surf':
        from engine import wild_surf
        return wild_surf
    if pack == 'lucia-turks-marksman-attire':
        from engine import turks_marksman_attire
        return turks_marksman_attire
    if pack == 'aerith-sector-5-sundress':
        from engine import sector_5_sundress
        return sector_5_sundress
    if pack == 'angeal-turks-bulwark-suit':
        from engine import turks_bulwark_suit
        return turks_bulwark_suit
    if pack == 'angeal-rhadoran-vanguard':
        from engine import rhadoran_vanguard
        return rhadoran_vanguard
    if pack == 'glenn-chocobo-wrangler':
        from engine import chocobo_wrangler
        return chocobo_wrangler
    if pack == 'matt-shinra-8-captains-uniform':
        from engine import shinra_8_captains_uniform
        return shinra_8_captains_uniform
    if pack == 'matt-tactical-operatives-suit':
        from engine import tactical_operatives_suit
        return tactical_operatives_suit
    if pack == 'matt-honeybee-cabaret-suit':
        from engine import honeybee_cabaret_suit
        return honeybee_cabaret_suit
    if pack == 'lucia-crimson-regimental-coat':
        from engine import crimson_regimental_coat
        return crimson_regimental_coat
    if pack == 'lucia-corel-gym-wear':
        from engine import corel_gym_wear
        return corel_gym_wear
    if pack == 'zack-elite-public-security':
        from engine import elite_public_security
        return elite_public_security
    if pack == 'angeal-kalm-innkeepers-attire':
        from engine import kalm_innkeepers_attire
        return kalm_innkeepers_attire
    if pack == 'tifa-avalanche-sapper-gear':
        from engine import avalanche_sapper_gear
        return avalanche_sapper_gear
    if pack == 'tifa-gilded-honeygirl':
        from engine import tifa_gilded_honeygirl
        return tifa_gilded_honeygirl
    if pack == 'bandaged-blade':
        from engine import kh_buster_sword
        return kh_buster_sword
    if pack == 'crescent-sickle':
        from engine import crescent_sickle
        return crescent_sickle.PACK
    if pack == 'excalipoor':
        from engine import excalipoor
        return excalipoor.PACK
    if pack == 'bandits-scimitar':
        from engine import bandits_scimitar
        return bandits_scimitar.PACK
    if pack == 'resounding-megaphone':
        from engine import resounding_megaphone
        return resounding_megaphone.PACK
    if pack == 'slipstream-saber':
        from engine import slipstream_saber
        return slipstream_saber.PACK
    if pack == 'gilded-papillon':
        from engine import gilded_papillon
        return gilded_papillon.PACK
    if pack == 'riot-suppressor':
        from engine import riot_suppressor
        return riot_suppressor.PACK
    if pack == 'renos-em-rod':
        from engine import renos_em_rod
        return renos_em_rod.PACK
    if pack == 'iron-megaphone':
        from engine import iron_megaphone
        return iron_megaphone.PACK
    if pack == 'sailors-hook':
        from engine import sailors_hook
        return sailors_hook.PACK
    if pack == 'iwatooshi':
        from engine import iwatooshi
        return iwatooshi.PACK
    if pack == 'executives-shotgun':
        from engine import executives_shotgun
        return executives_shotgun.PACK
    if pack == 'wall-market-double-barrel':
        from engine import wall_market_double_barrel
        return wall_market_double_barrel.PACK
    if pack == 'savage-dagger':
        from engine import savage_dagger
        return savage_dagger.PACK
    if pack == 'cacstar':
        from engine import cacstar
        return cacstar.PACK
    if pack == 'rekka':
        from engine import rekka
        return rekka.PACK
    if pack in WEAPON_PACKS:
        from engine import twin_stinger
        return twin_stinger.PACKS[pack]
    raise ValueError('Unknown optional-content pack.')


def content_identity(pack=None):
    definition = get_pack(pack)
    if definition.PACK_ID in WEAPON_PACKS:
        return {'weapon_id': definition.WEAPON, 'base_weapon': definition.STOCK_WEAPON}
    return {'costume_id': definition.COSTUME, 'base_costume': definition.BASE}

def _state_key(root, pack=None):
    key = str(Path(root).resolve())
    return key if get_pack(pack).PACK_ID == PACK_ID else (key, get_pack(pack).PACK_ID)

COSTUME=2099
BASE=2001
SHOP_ITEM=301001999
REWARD=1002099
REWARD_SET=160301001999
TEXT=102000000002099

# Sailor-specific gameplay IDs. Stock skills and passives are never edited.
BONUS_ROUND = 1020991
BONUS_ROUND_RESOURCE = 10203204  # Zone of Protection++, cloned into the costume lookup namespace.
ACTION_TEMPLATE = 'data/ability/action/character/active/weapon/dat_action_asset_ab_act10203204.a'
ACTION_NAME = 'data/ability/action/character/active/costume/dat_action_asset_ab_act10203204.a'


def _has_action(manifest, pack=None):
    ACTION_NAME = get_pack(pack).ACTION_NAME
    return any(entry['name'] == ACTION_NAME for entry in manifest['files'])

LIFESAVER = 209901
BOOST_HP_ALL = 11101
SKILL_TEXT = 540000001020991
BATTLE_TEXT = 541000001020991
LIFESAVER_TEXT = 542000000209901
HEAL_TEXT = 545000020990101
DEFENSE_TEXT = 545000020990102
PARTY_DEFENSE_TEXT = 545000020990103
# SkillWork scales physical healing by 450 permil and truncates twice.
# floor(floor(3667 * 450 / 1000) / 10) == 165.
HEAL_COEFFICIENT = 3667
COMPOSITE_KEYS = {
    'm_skill_base_level': [0, 1],
    'm_skill_effect_group': [0, 1],
    'm_skill_passive_level': [0, 1],
    'm_skill_passive_effect_group': [0, 1],
    'm_skill_passive_effect_level': [0, 1],
}


def _ability_rows(pack=None):
    """Supported stock effect shapes with IDs owned only by Sailor Barret.

    Regen and ATB use Ultra Paeon's party-effect pattern. The heal uses the
    ordinary Barret party-heal shape, scaled for 165% Healing Pot. Resistance
    and PDEF follow native support shapes. Lifesaver retains its self bonuses
    and adds Garish Stand's unconditional all-allies PDEF targeting.
    """
    if get_pack(pack).PACK_ID != 'sailor-barret':
        return get_pack(pack)._ability_rows()
    regen, atb, heal, resistance, pdef = (BONUS_ROUND * 10 + i for i in (1, 2, 3, 4, 5))
    rows = {
        'm_skill_character_costume': [[COSTUME, BONUS_ROUND, 0]],
        'm_skill_active': [[BONUS_ROUND, BONUS_ROUND, BONUS_ROUND_RESOURCE, 4, 3]],
        'm_skill_base': [[BONUS_ROUND, 2, 1, 500, BONUS_ROUND, SKILL_TEXT, 0, 0, BATTLE_TEXT, False]],
        'm_skill_base_level': [[BONUS_ROUND, 1, BONUS_ROUND]],
        'm_skill_effect_group': [[BONUS_ROUND, i, e, 0] for i, e in enumerate((regen, atb, heal, resistance, pdef))],
        'm_skill_effect': [[e, 4, kind, e, 1000, 1000, 1, 0, 0, False, 0, 0]
                           for e, kind in ((regen, 5), (atb, 16), (heal, 1), (resistance, 5), (pdef, 3))],
        'm_skill_status_change_effect': [[regen, 4, 30, 30, 30, 30, 300, 0],
                                         [resistance, 8, 30, 30, 0, 0, 500, 0]],
        'm_skill_buff_debuff': [[pdef, 2, 2, 3, 60, 60, 60, 60, False]],
        'm_skill_atb_change_effect': [[atb, 1, 1]],
        'm_skill_damage_effect': [[heal, 4, 1, 0, 1, HEAL_COEFFICIENT, HEAL_COEFFICIENT, 0, 0, False]],
        # Existing healing icon (205), unique-passive category (4).
        'm_skill_passive': [[LIFESAVER, LIFESAVER, 205, 4, LIFESAVER_TEXT]],
        'm_skill_passive_level': [[LIFESAVER, 1, 1], [LIFESAVER, 2, 10]],
        'm_skill_passive_effect_group': [],
        'm_skill_passive_effect_level': [],
    }
    # Parameter types: 6 HEAL, 4 PDEF, 5 MDEF. Target flag 0 keeps these self-only.
    for seq, parameter, text in ((0, 6, HEAL_TEXT), (1, 4, DEFENSE_TEXT), (2, 5, 0)):
        effect = LIFESAVER * 10 + seq + 1
        rows['m_skill_passive_effect_group'].append([LIFESAVER, seq, 1, parameter, effect, 0])
        for level, percent in ((1, 70), (2, 150)):
            rows['m_skill_passive_effect_level'].append([effect, level, 0, percent, 0, 1, text, 0, 0, 0, 0])
    # Garish Stand 634012: Parameter PDEF (4), unconditional, party flag 1.
    party_defense = LIFESAVER * 10 + 4
    rows['m_skill_passive_effect_group'].append([LIFESAVER, 3, 1, 4, party_defense, 0])
    for level, percent in ((1, 50), (2, 100)):
        rows['m_skill_passive_effect_level'].append(
            [party_defense, level, 0, percent, 0, 1, PARTY_DEFENSE_TEXT, 1, 0, 0, 0])
    return rows


def _ability_texts(pack=None):
    if get_pack(pack).PACK_ID != 'sailor-barret':
        return get_pack(pack)._ability_texts()
    return {
        'm_skill_base': {SKILL_TEXT: 'Bonus Round', BATTLE_TEXT: 'Bonus Round'},
        'm_skill_passive': {LIFESAVER_TEXT: 'Lifesaver'},
        'm_skill_passive_effect_level': {
            HEAL_TEXT: 'Healing Pot. +{1}%',
            DEFENSE_TEXT: 'Phys. & Mag. Defense +{1}%',
            PARTY_DEFENSE_TEXT: "All allies' Phys. Defense +{1}%",
        },
    }


_CONTENT_LOCK = threading.RLock()
# Outfit file sets whose checksums were verified in this process: {(outfit folder, platforms): the stamps of the
# files as they were then}. One entry for each installed outfit, so checking one outfit does not make the next start
# hash another again (it held a single outfit before: with two installed, every start hashed every file of both).
# An entry answers only for exactly the same files: for each, its path, the file itself (_stamp: size, time and
# which file on the disk it is) and its expected checksum (_ready). A file put in another's place is a different
# file even with the same size and time, and is hashed. An entry is dropped when the outfit's folder is replaced
# (_forget_checked) or a verification fails, and the oldest goes when there are more than CHECKED_MAX.
_CHECKED = OrderedDict()
_CHECKED_GUARD = threading.Lock()
CHECKED_MAX = 64
# What the outfit steps have done in this process, for the start-up timing lines (optional_costumes): only ever
# added to. list reads: whole native lists read for the template check. files hashed / hashed bytes: outfit files
# verified against their checksums. sets kept: file sets not hashed again because their record still held.
# outfits ready: outfits put into the asset lists. Putting them in reads every outfit file again, and the copy of
# it the file store already has, to check both: source bytes are the outfit files read for that, store bytes the
# stored copies read (none on a first start, when there are no copies yet; a damaged copy is read, counted and
# written again). Both are apart from hashed bytes, which is the checksum step before.
STATS = {'list_reads': 0, 'files_hashed': 0, 'hashed_bytes': 0, 'sets_kept': 0, 'outfits_ready': 0,
         'source_bytes': 0, 'store_bytes': 0}
_NO_FILE_LOCK = set()


def _stamp(info):
    """What tells one file from another that took its place, from its stat: size, modification time, the file's
    identity on its disk (st_ino: the inode on a phone, the file index on Windows; a file moved into another's place
    has its own) and st_ctime_ns (on a phone, the last change of the file's own record, which setting a file's time
    back also moves; on Windows, when the file was made). As _source_signature below, with the change time added.
    Where a file system gives no identity (st_ino 0, as some FAT cards do) the other three are what is left: such a
    disk cannot tell a same-sized file with a copied time from the original, and never could."""
    return info.st_size, info.st_mtime_ns, info.st_ino, info.st_ctime_ns


def _checked_slot(folder, needed):
    return os.path.abspath(str(folder)), tuple(needed)


def _forget_checked(folder):
    """The outfit folder was replaced (an import, an update, a recovered backup): verify whatever is there now."""
    name = os.path.abspath(str(folder))
    with _CHECKED_GUARD:
        for slot in [slot for slot in _CHECKED if slot[0] == name]:
            del _CHECKED[slot]


def _lock_file(stream):
    if os.name == 'nt':
        import msvcrt
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextmanager
def content_lock(root):
    """Serialize writers/recovery across launchers and processes; status never takes it."""
    if not _CONTENT_LOCK.acquire(blocking=False):
        raise ValueError('Another optional-content operation is running.')
    stream = None
    try:
        parent = Path(root) / 'gameassets'
        parent.mkdir(parents=True, exist_ok=True)
        _plain_directory(parent, root)
        path = parent / 'optional-content.lock'
        if path.is_symlink() or (path.exists() and getattr(path.lstat(), 'st_file_attributes', 0) & 0x400):
            raise ValueError('Unsafe optional-content lock file.')
        stream = path.open('a+b')
        if stream.tell() == 0:
            stream.write(b'0'); stream.flush()
        stream.seek(0)
        try:
            _lock_file(stream)
        except OSError as error:
            from engine import edition
            unsupported = {errno.ENOSYS, getattr(errno, 'EOPNOTSUPP', errno.ENOSYS),
                           getattr(errno, 'ENOTSUP', errno.ENOSYS)}
            if edition.name() != 'android' or error.errno not in unsupported:
                raise  # never ignore contention, permission errors or desktop failures
            # The Android app has one Python process. Its job guard and this
            # process-wide RLock still serialize install, recovery and Start on
            # shared-storage drivers which cannot implement a filesystem lock.
            key = str(Path(root).resolve())
            if key not in _NO_FILE_LOCK:
                _NO_FILE_LOCK.add(key)
                logging.getLogger('svc').info('Optional content: file locking is unavailable on shared storage; '
                                               'using the app writer lock.')
        yield
    finally:
        try:
            if stream is not None:
                stream.close()
        finally:
            _CONTENT_LOCK.release()


def required_platforms(root, edition):
    if edition == 'android':
        return ['android']
    if edition == 'mobile':
        from engine import catalogs
        present = [p for p in ('steam', 'android', 'ios')
                   if catalogs.has_list(p, root)]
        return present or ['android', 'ios']
    return ['steam']


def _safe_asset(path, folder):
    try:
        if not path.resolve().is_relative_to(folder.resolve()):
            return False
        current = path
        while current != folder:
            info = current.lstat()
            if current.is_symlink() or getattr(info, 'st_file_attributes', 0) & 0x400:
                return False
            current = current.parent
        return True
    except OSError:
        return False


def _registered(root, pack=None):
    KNOWN = get_pack(pack).KNOWN
    return Path(root) / ('gameassets/' + KNOWN)


def _register(root, pack=None):
    PACK_ID = get_pack(pack).PACK_ID
    marker=_registered(root, pack=pack)
    temporary=marker.with_name(marker.name+'.'+secrets.token_hex(6)+'.tmp')
    try:
        with temporary.open('x',encoding='utf-8') as file:
            json.dump({'format':1,'id':PACK_ID},file)
            file.flush();os.fsync(file.fileno())
        temporary.replace(marker)
    finally:
        temporary.unlink(missing_ok=True)


def _manifest(folder, pack=None):
    data = json.loads((folder / 'manifest.json').read_bytes())
    _validate_manifest(data, pack=pack)
    return data


def _entries(manifest, platform):
    return [row for row in manifest['files'] if row['file'].split('/', 1)[0] == platform]


def _ready(folder, manifest, needed, verify=False):
    if manifest.get('unavailable'):
        return False
    present = set(manifest.get('platforms', [manifest.get('platform')]))
    if not set(needed) <= present:
        return False
    rows = [row for p in needed for row in _entries(manifest, p)]
    try:
        def stamps():
            found = []
            for row in rows:
                path = folder / row['file']
                info = path.stat()
                if not _safe_asset(path, folder) or info.st_size != row['size']:
                    return None
                found.append((str(path), _stamp(info), row['md5']))
            return tuple(found)
        key = stamps()
        if key is None:
            return False
        if verify and rows:
            slot = _checked_slot(folder, needed)
            with _CHECKED_GUARD:
                verified = _CHECKED.get(slot) == key
                if verified:
                    _CHECKED.move_to_end(slot)
                    STATS['sets_kept'] += 1
            if not verified:
                good = False
                same = False
                try:
                    good = all(_hash_file(folder / row['file']) == (row['md5'], row['size']) for row in rows)
                    # What was hashed is recorded only for the files as they were before and are after: a file
                    # replaced while the others were being read is not vouched for by the record of the old one.
                    same = good and stamps() == key
                finally:
                    with _CHECKED_GUARD:
                        if same:
                            _CHECKED[slot] = key
                            _CHECKED.move_to_end(slot)
                            while len(_CHECKED) > CHECKED_MAX:
                                _CHECKED.popitem(last=False)
                        else:
                            _CHECKED.pop(slot, None)       # a failure is never remembered as verified
                if not good:
                    return False
        return bool(rows)
    except OSError:
        return False


_BLOCKED = {}
_FALLBACK_VERSIONS = {}


def _selected(root, manifest):
    if manifest.get('format') == 3:
        if '_needed' in manifest:
            return manifest['_needed']
        from engine import edition
        return required_platforms(root, edition.name())
    return [manifest['platform']]


def _source_signature(root, manifest, pack=None):
    from engine import catalogs
    FOLDER = get_pack(pack).FOLDER
    root = Path(root)
    clean = {key: value for key, value in manifest.items() if not key.startswith('_')}
    paths = [root / f'gameassets/{FOLDER}/manifest.json', _registered(root, pack=pack),
             root / 'gameassets/masterdata/stock/tables/m_character_costume.enc',
             root / 'gameassets/masterdata/stock/tables/m_reward.enc']
    for platform in _selected(root, manifest):
        for path in catalogs.list_files(platform, root)[0]:
            # The folders' times change with the notes in them, which say which list is used too.
            paths += [path, path.parent, catalogs.served_folder(root, catalogs.platform_ids(root)[platform], path.parent.name)]
    paths.append(root / 'gameassets/fileindex/platforms.json')
    paths.extend(root / f'gameassets/{FOLDER}' / row['file'] for row in manifest['files'])
    stamps = []
    for path in sorted(set(paths)):
        try:
            info = path.stat()
            stamps.append((str(path), info.st_mtime_ns, info.st_size, info.st_ino))
        except OSError:
            stamps.append((str(path), None))
    return hashlib.sha256(json.dumps(clean, sort_keys=True).encode()).hexdigest(), tuple(_selected(root, manifest)), tuple(stamps)


_PROBLEMS = {
    'game data now uses the reserved costume ID; its stock definition is preserved',
    'the original costume template is no longer in game data',
    'the installed asset list or game data no longer supports this pack',
    'the active asset catalog no longer supports this pack',
    'the completed installation could not be registered; check storage and repair',
}


def _health(root, pack=None):
    HEALTH = get_pack(pack).HEALTH
    return Path(root) / ('gameassets/' + HEALTH)


def _health_signature(root, manifest, pack=None):
    return hashlib.sha256(repr(_source_signature(root, manifest, pack=pack)).encode()).hexdigest()


def _problem(root, manifest, persisted=True, pack=None):
    blocked = _BLOCKED.get(_state_key(root, pack))
    if blocked and blocked[0] == _source_signature(root, manifest, pack=pack):
        return blocked[1]
    if not persisted:
        return None
    try:
        file = _health(root, pack=pack)
        if file.stat().st_size > 4096:
            return None
        health = json.loads(file.read_bytes())
        if (health.get('format') == 1 and health.get('reason') in _PROBLEMS
                and health.get('signature') == _health_signature(root, manifest, pack=pack)):
            return health['reason']
    except (OSError, ValueError, TypeError, AttributeError, RecursionError):
        pass
    return None


def _note_problem(root, manifest, reason, log=None, pack=None):
    key = _state_key(root, pack)
    value = _source_signature(root, manifest, pack=pack), reason
    if _BLOCKED.get(key) != value:
        _BLOCKED[key] = value
        _FALLBACK_VERSIONS[key] = _FALLBACK_VERSIONS.get(key, 0) + 1
        # A desktop server and its launcher are separate processes. Save only a
        # checked reason and metadata fingerprint, never paths or source addresses.
        target = _health(root, pack=pack)
        temp = target.with_name(target.name + '.' + secrets.token_hex(6) + '.tmp')
        try:
            temp.write_text(json.dumps({'format': 1, 'signature': _health_signature(root, manifest, pack=pack),
                                        'reason': reason}), encoding='utf8')
            temp.replace(target)
        except OSError:
            pass  # optional diagnostics cannot prevent the game server starting
        finally:
            try: temp.unlink(missing_ok=True)
            except OSError: pass
        (log or logging.getLogger('svc')).warning('Optional costume unavailable: %s. The optional offer is hidden; '
                                                  'update game data/ECR or repair the pack.', reason)


def begin_start(root, pack=None):
    # Re-evaluate a prior runtime overlay failure on every explicit new Start.
    # The on-disk observation remains available to launcher status meanwhile.
    _BLOCKED.pop(_state_key(root, pack), None)


def _clear_health(root, manifest, pack=None):
    if _problem(root, manifest, pack=pack) and not _problem(root, manifest, persisted=False, pack=pack):
        try: _health(root, pack=pack).unlink(missing_ok=True)
        except OSError: pass


def fallback_version(root, pack=None):
    return _FALLBACK_VERSIONS.get(_state_key(root, pack), 0)


def _scan_names(path, interesting, check=None):
    """Read one native asset list from start to end. -> (its revision, which of the names in `interesting` it has)."""
    from engine.catalogs import fields, MAX_CATALOG_SIZE
    if Path(path).stat().st_size > MAX_CATALOG_SIZE:
        raise ValueError('Native asset list is too large.')
    raw = Path(path).read_bytes()
    STATS['list_reads'] += 1
    revision = next((v for f, w, v, _ in fields(raw) if f == 1 and w == 0), -1)
    if revision < 0:
        raise ValueError('Invalid native asset list revision.')
    present = set()
    for field, wire, value, _ in fields(raw):
        if check is not None:
            check()
        if field not in (2, 4) or wire != 2:
            continue
        name = next((v.decode('utf8') for f, w, v, _ in fields(value) if f == 3 and w == 2), '')
        if name in interesting:
            present.add(name)
    return revision, frozenset(present)


def _added_asset_names(definition):
    legacy = getattr(definition, 'LEGACY_ASSET_PLAN', {})
    return set(definition._PLAN.values()) | {definition.ACTION_NAME} | set(legacy.values())


def _answer(present, wanted, pack=None):
    """One outfit's answer from the names a list has: every template it needs, and none of the names it would add."""
    return set(wanted) <= present and not (present & _added_asset_names(get_pack(pack)))


def _scan_native(path, wanted, check=None, pack=None):
    """-> (the list's revision, whether it supports this outfit), read now (install and repair, which can be stopped)."""
    pack_definition = get_pack(pack)
    interesting = frozenset(wanted) | _added_asset_names(pack_definition)
    revision, present = _scan_names(path, interesting, check)
    return revision, _answer(present, wanted, pack=pack)


def _asset_plan(definition, revision, action=True):
    legacy = getattr(definition, 'LEGACY_ASSET_PLAN', None)
    if legacy is not None and revision is not None and revision < definition.FIRST_CURRENT_ASSET_REVISION:
        return {template: name for template, name in legacy.items()
                if action or name != definition.ACTION_NAME}
    plan = dict(definition._PLAN)
    reveal_revision = getattr(definition, 'DRAW_REVEAL_REVISION', None)
    if reveal_revision is not None and revision is not None and revision < reveal_revision:
        plan.pop(definition.DRAW_REVEAL_TEMPLATE, None)
    if action:
        plan[definition.ACTION_TEMPLATE] = definition.ACTION_NAME
    return plan


def _all_outfit_names():
    """Every name any outfit asks a native list about: the templates it copies and the names it adds."""
    names = set()
    for pack in PACKS:
        definition = get_pack(pack)
        names |= set(definition._PLAN) | _added_asset_names(definition)
        names.add(definition.ACTION_TEMPLATE)
        names.update(getattr(definition, 'LEGACY_ASSET_PLAN', {}))
        for dependencies in getattr(definition, 'SUPPLEMENTAL_DEPENDENCIES', {}).values():
            names.update(dependencies)
    return frozenset(names)


# One read of a native list answers for every outfit: which of the names any outfit asks about it has. Kept for each
# list file as it is now (its path and _stamp: a changed file, or another file put in its place, is read again), a
# few hundred short names each, for at most INDEX_MAX files (three platforms, and the odd extra revision). Before,
# the answers were kept for each outfit separately, eight in all: with more outfits than that every start read the
# whole list once per outfit, twice.
INDEX_MAX = 12
_INDEX = OrderedDict()
_INDEX_GUARD = threading.Lock()


def _native_index(path, stamp, interesting):
    """-> (revision, which of the names in `interesting` the list has) for the list file at path as stamp describes
    it, read once and kept. A file that is no longer that file when the reading ends is answered for, not kept."""
    key = path, stamp, interesting
    with _INDEX_GUARD:
        found = _INDEX.get(key)
        if found is not None:
            _INDEX.move_to_end(key)
            return found
    found = _scan_names(path, interesting)
    try: unchanged = _stamp(Path(path).stat()) == stamp
    except OSError: unchanged = False
    if unchanged:
        with _INDEX_GUARD:
            _INDEX[key] = found
            _INDEX.move_to_end(key)
            while len(_INDEX) > INDEX_MAX:
                _INDEX.popitem(last=False)
    return found


def _cached_native(path, stamp, wanted, pack=None):
    """-> (the list's revision, whether it supports this outfit), from the shared index of that list file (stamp:
    _stamp of its stat). The outfit's own templates and names decide the answer; only the reading is shared."""
    pack_definition = get_pack(pack)
    interesting = _all_outfit_names()
    own = frozenset(wanted) | _added_asset_names(pack_definition)
    if not own <= interesting:           # an outfit outside PACKS (a test's): its names are part of what is asked
        interesting = interesting | own
    revision, present = _native_index(path, stamp, interesting)
    return revision, _answer(present, wanted, pack=pack)


def check_indexes(root, needed, action=True, check=None, pack=None, revision=None):
    """Pure local template preflight, shared by install and Start; never downloads."""
    pack_definition = get_pack(pack)
    plan = _asset_plan(pack_definition, revision, action)
    from engine import catalogs
    supplemental = getattr(pack_definition, 'SUPPLEMENTAL_DEPENDENCIES', {})
    extra = {dependency for template in plan for dependency in supplemental.get(template, ())}
    wanted = tuple(sorted(set(plan) | extra))
    for platform in needed:
        if check is not None:
            check()
        chosen = catalogs.active(platform, root)[0]        # the one a start uses
        supported = False
        if chosen:
            path = chosen.path
            info = path.stat()
            supported = (_scan_native(path, wanted, check, pack=pack) if check is not None else
                         _cached_native(str(path), _stamp(info), wanted, pack=pack))[1]
        if not supported:
            raise ValueError('The installed asset list lacks compatible costume templates.')


@lru_cache(maxsize=8)
def _stock_ids(path, modified, size):
    from engine.masterdata_patches import _read_rows
    return frozenset(row[0] for row in _read_rows(Path(path)))


def stock_problem(root, pack=None):
    identity = content_identity(pack)
    weapon = 'weapon_id' in identity
    kind = 'weapon' if weapon else 'costume'
    added, base = identity.values()
    table = 'm_weapon' if weapon else 'm_character_costume'
    path = Path(root) / f'gameassets/masterdata/stock/tables/{table}.enc'
    if path.is_file():
        info = path.stat()
        ids = _stock_ids(str(path), info.st_mtime_ns, info.st_size)
        if added in ids:
            return f'game data now uses the reserved {kind} ID; its stock definition is preserved'
        if base not in ids:
            return f'the original {kind} template is no longer in game data'
    return None


def content_state(root, needed, pack=None):
    """Read-only poll: never recovers folders, hashes assets or waits on a writer."""
    FOLDER = get_pack(pack).FOLDER
    folder = Path(root) / f'gameassets/{FOLDER}'
    known = _registered(root, pack=pack).is_file()
    try:
        manifest = _manifest(folder, pack=pack)
        problem = _problem(root, dict(manifest, _needed=needed), pack=pack)
        ready = _ready(folder, manifest, needed) and not problem
        return {'installed': True, 'ready': ready,
                'revision': manifest.get('revision', 0), 'repair': not ready, 'problem': problem}
    except (OSError, ValueError, TypeError, KeyError):
        return {'installed': known, 'ready': False, 'revision': 0, 'repair': known}


def config(root, pack=None):
    pack_definition = get_pack(pack)
    BACKUP = pack_definition.BACKUP
    FOLDER = pack_definition.FOLDER
    folder=Path(root)/f'gameassets/{FOLDER}'
    known=_registered(root, pack=pack).is_file()
    if not (folder/'manifest.json').is_file() and not (folder.parent/BACKUP).exists() and not known:return None
    with content_lock(root):
        folder,backup=_recover(root, pack=pack)
        try:
            manifest=_manifest(folder, pack=pack)
        except (OSError,ValueError,TypeError,KeyError):
            if not known:raise
            manifest={'format':3,'platforms':[],'files':[],'revision':0,'unavailable':True}
        registration_problem=None
        if manifest['format']==3 and not manifest.get('unavailable') and not _registered(root, pack=pack).is_file():
            try:
                # Recover a kill after promotion but before the durable marker.
                _register(root, pack=pack)
            except OSError:
                registration_problem='the completed installation could not be registered; check storage and repair'
                _note_problem(root,manifest,registration_problem, pack=pack)
        enabled=True  # Retired enabled.json flags cannot disable an installed outfit.
        from engine import edition
        needed=_selected(root,manifest)
        manifest=dict(manifest,_needed=needed)
        ready=_ready(folder,manifest,needed,verify=True) if manifest['format']==3 else True
        problem=_problem(root,manifest,persisted=False, pack=pack)
        if ready and not problem:
            try:
                from engine import catalogs
                selected=_selected(root,manifest)
                # Legacy authoring ZIP tests can supply an in-memory catalog only.
                if manifest['format']==3 or any(catalogs.has_list(p, root) for p in selected):
                    check_indexes(root, selected, action=_has_action(manifest, pack=pack),
                                  pack=pack, revision=manifest.get('revision', 1))
                problem=stock_problem(root, pack=pack)
            except (OSError,ValueError,TypeError):
                problem='the installed asset list or game data no longer supports this pack'
            if problem:_note_problem(root,manifest,problem, pack=pack)
        ready=ready and not problem
        manifest=dict(manifest,_ready=ready,_problem=problem)
        try:code=Path(__file__).read_bytes()
        except OSError:code=marshal.dumps(__spec__.loader.get_code(__name__))
        definition = get_pack(pack)
        if pack is not None and pack != 'sailor-barret':
            try: code += Path(definition.__file__).read_bytes()
            except OSError: code += marshal.dumps(definition.__spec__.loader.get_code(definition.__name__))
        fingerprint=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()+str(enabled).encode()+code).hexdigest()
        return folder,manifest,enabled,fingerprint


def apply_recipe(root,recipe, pack=None):
    pack_definition = get_pack(pack)
    BASE = pack_definition.BASE
    CONSUMPTION = pack_definition.CONSUMPTION
    COSTUME = pack_definition.COSTUME
    PACK_ID = pack_definition.PACK_ID
    RARITY = pack_definition.RARITY
    REWARD = pack_definition.REWARD
    REWARD_SET = pack_definition.REWARD_SET
    REWARD_TEMPLATE = pack_definition.REWARD_TEMPLATE
    SHOP_ITEM = pack_definition.SHOP_ITEM
    TEXT = pack_definition.TEXT
    TITLE = pack_definition.TITLE
    own=config(root, pack=pack)
    if own is None:return
    folder,manifest,enabled,fingerprint=own
    from engine import storage
    from engine.masterdata_patches import _read_rows
    tables=Path(storage.path('gamedata','stock','tables',root=root,legacy_fallback=False))
    reference=Path(storage.path('gamedata','language-path.txt',root=root,legacy_fallback=False))
    if reference.is_file() and '/ja/' in reference.read_text(encoding='utf-8'):
        return  # Optional Global definitions never prevent starting an installed Japan edition.
    stock=_read_rows(tables/'m_character_costume.enc')
    if any(r[0]==COSTUME for r in stock):
        _note_problem(root,manifest,'game data now uses the reserved costume ID; its stock definition is preserved', pack=pack)
        return
    base=next((r for r in stock if r[0]==BASE),None)
    if base is None:
        _note_problem(root,manifest,'the original costume template is no longer in game data', pack=pack)
        return
    row=list(base)
    ready=manifest.get('_ready',True)
    row[0]=COSTUME;row[2]=COSTUME if ready else BASE;row[9]=TEXT
    if RARITY is not None:row[12:14]=[RARITY, 100]
    # Older visual-only packs have no costume action asset: never expose a C
    # ability whose native lookup cannot succeed. Keep their R abilities.
    row[14]=COSTUME if ready and _has_action(manifest, pack=pack) else 0
    # Menu presentation is independent of the outfit model and battle action.
    if ready:
        row[11] = getattr(pack_definition, 'PANEL_RENDER_ENVIRONMENT', row[11])
    # Preserve the base appearance/parameter links; gameplay belongs only to this new row.
    label=(TITLE if ready else TITLE + ' (needs repair)') if manifest['format']==3 else TITLE + ' (POC)'
    gameplay = getattr(pack_definition, 'gameplay_for_revision', None)
    if gameplay is None:
        r_abilities, ability_rows, ability_texts = (
            pack_definition.R_ABILITIES, _ability_rows(pack=pack), _ability_texts(pack=pack))
    else:
        r_abilities, ability_rows, ability_texts = gameplay(manifest.get('revision', 1))
    row[5:9] = r_abilities
    additions={'m_character_costume':[row], **ability_rows}
    text={'m_character_costume':{TEXT:label}, **ability_texts}
    # Retain definitions for acquired gear and shop history even when files need
    # repair. Complete installed outfits always use their own appearance.
    if manifest:
        reward_template=next(r for r in _read_rows(tables/'m_reward.enc') if r[0]==REWARD_TEMPLATE)
        reward=list(reward_template);reward[0]=REWARD;reward[2]=COSTUME;reward[3]=TEXT
        additions.update({
            'm_reward':[reward],
            'm_reward_set':[[REWARD_SET,1,0,0,0]],
            'm_reward_set_reward_rel':[[REWARD_SET*100+1,REWARD_SET,REWARD,1,1,0,False]],
            # One free, non-refilling Gear Exchange entry, deliberately acquired by the player.
            'm_shop_item':[[SHOP_ITEM,301001,0,1,0,0,REWARD_SET,0,CONSUMPTION,0,0,1,False,TEXT,0,2,0,0,0,0,False,0]],
        })
        text.update({'m_reward':{TEXT:label},'m_shop_item':{TEXT:label}})
        if manifest['format']==3 and not ready:
            additions['m_shop_item'][0][4]=620009999001
    for table,rows in additions.items():
        keys=COMPOSITE_KEYS.get(table,[0])
        spec=recipe['tables'].setdefault(table,{'key_columns':keys,'cells':[]})
        if spec['key_columns']!=keys:raise ValueError('Unexpected key columns for the local costume POC')
        recipe.setdefault('added_rows',{}).setdefault(table,[]).extend(rows)
    for table,values in text.items():recipe.setdefault('added_texts',{}).setdefault(table,{}).update(values)
    recipe.setdefault('_local_costume_packs', {})[PACK_ID] = fingerprint
    recipe['_local_costume_poc'] = hashlib.sha256(json.dumps(recipe['_local_costume_packs'], sort_keys=True).encode()).hexdigest()

def _revision(folder,ident,base,fingerprint, pack=None):
    REVISIONS = get_pack(pack).REVISIONS
    path=folder.parent/REVISIONS
    try:state=json.loads(path.read_text())
    except (OSError,ValueError):
        try:state=json.loads((folder/'state.json').read_text())
        except (OSError,ValueError):state={}
    if not isinstance(state,dict):state={}
    old=state.get(ident,{})
    if old.get('fingerprint')==fingerprint and old.get('base')==base:
        return old['revision']
    revision=max(base,int(old.get('revision',base)))+1
    if revision>=2**31:raise ValueError('POC asset-list revision is out of range')
    state[ident]={'base':base,'fingerprint':fingerprint,'revision':revision}
    temporary=path.with_name(path.name+'.'+secrets.token_hex(6)+'.tmp');temporary.write_text(json.dumps(state,indent=2));temporary.replace(path)
    return revision

def _entry_parts(pack_definition, entry, source, replacements, remap, native):
    # Older costume action metadata still points at stock bundles. An outfit
    # that ships its own action timeline may opt into remapping those pointers.
    remap_action = (getattr(pack_definition, 'REMAP_ACTION_DEPENDENCIES', False)
                    and entry['template'] == getattr(pack_definition, 'REMAP_ACTION_TEMPLATE',
                                                     pack_definition.ACTION_TEMPLATE))
    remap_dependencies = remap_action or entry['name'] != pack_definition.ACTION_NAME
    parts = [(field, wire, remap.get(value, value) if field == 8 and wire == 0 and remap_dependencies
              else replacements.get(field, value)) for field, wire, value in source]
    supplemental = getattr(pack_definition, 'SUPPLEMENTAL_DEPENDENCIES', {}).get(entry['template'], ())
    existing = {value for field, wire, value in parts if field == 8 and wire == 0}
    for dependency in supplemental:
        ident = next(value for field, _, value in native[dependency][1] if field == 1)
        if ident not in existing:
            parts.append((8, 0, ident))
            existing.add(ident)
    return parts


def extend(registry,root,log=None, pack=None):
    pack_definition = get_pack(pack)
    COSTUME = pack_definition.COSTUME
    own=config(root, pack=pack)
    if own is None:return registry
    folder,manifest,enabled,fingerprint=own
    from engine import storage
    reference=Path(storage.path('gamedata','language-path.txt',root=root,legacy_fallback=False))
    if reference.is_file() and '/ja/' in reference.read_text(encoding='utf-8'):
        return registry
    from engine import files,storyart
    from engine.catalogs import Catalog,CatalogRegistry,fields,inspect_catalog
    used=set(registry.objects);catalogs={}
    for ident,catalog in registry.catalogs.items():
        selected=manifest.get('platforms',[manifest.get('platform')])
        if manifest['format']==3:
            from engine import edition
            selected=set(required_platforms(root,edition.name()))
        if catalog.platform not in selected:catalogs[ident]=catalog;continue
        raw=catalog.data
        # Publish the complete outfit. Old appearance-only flags are ignored.
        entries=_entries(manifest,catalog.platform) if manifest.get('_ready',True) else []
        if entries:
            wanted={f['template'] for f in entries}
            supplemental=getattr(pack_definition,'SUPPLEMENTAL_DEPENDENCIES',{})
            wanted.update(dep for entry in entries for dep in supplemental.get(entry['template'], ()))
            templates={};top=0;known=set()
            for ff,ww,v,_ in fields(raw):
                if ff not in (2,4) or ww!=2:continue
                item=list(storyart._frames(v));data={f:x for f,_,x in item}
                top=max(top,data[1]);name=data.get(3,b'').decode('utf8','replace');known.add(name)
                if name in wanted:templates[name]=(ff,item,data[1])
            if set(templates)!=wanted or any(f['name'] in known for f in entries):
                _note_problem(root,manifest,'the active asset catalog no longer supports this pack',log, pack=pack)
                return extend(registry,root,log, pack=pack)
            ids={entry['template']:top+i+1 for i,entry in enumerate(entries)}
            remap={templates[name][2]:ids[name] for name in ids}
            adds=[]
            for entry in entries:
                rel=Path(entry['file'])
                if rel.is_absolute() or '..' in rel.parts:raise ValueError('Unsafe local POC asset path')
                path=folder/rel
                if not path.resolve().is_relative_to(folder.resolve()):raise ValueError('Local POC asset path escapes its folder')
                payload=path.read_bytes();md5=hashlib.md5(payload).hexdigest()
                if md5!=entry['md5'] or len(payload)!=entry['size']:raise ValueError('Local POC asset checksum mismatch')
                stored=Path(files.store_path(md5,root));stored.parent.mkdir(parents=True,exist_ok=True)
                if not stored.is_file() or hashlib.md5(stored.read_bytes()).hexdigest()!=md5:
                    tmp=stored.with_suffix('.poc.tmp');tmp.write_bytes(payload);tmp.replace(stored)
                obj=next(n for n in ('CP'+md5[k:k+4] for k in range(29)) if n not in used);used.add(obj)
                ff,source,_=templates[entry['template']]
                replace={1:ids[entry['template']],3:entry['name'].encode(),4:entry['size'],5:entry['crc'],9:1,10:md5.encode(),11:obj.encode()}
                parts=_entry_parts(pack_definition,entry,source,replace,remap,templates)
                adds.append((ff,2,storyart._encode(parts)))
            raw+=storyart._encode(adds)
        revision=_revision(folder,ident,catalog.revision,fingerprint, pack=pack)
        raw=storyart._set_revision(raw,revision)
        rev,url,md5s,count,total=inspect_catalog(raw)
        catalogs[ident]=Catalog(ident,catalog.label,raw,rev,url,md5s,count,total)
        if log:log.info('optional costume: %s, costume %d, %d additional assets',
                        'ready' if manifest.get('_ready',True) else 'needs repair',COSTUME,len(entries))
    if manifest.get('_ready',True):_clear_health(root,manifest, pack=pack)
    return CatalogRegistry(catalogs)

def _japanese(root):
    from engine import storage
    reference=Path(storage.path('gamedata','language-path.txt',root=root,legacy_fallback=False))
    return reference.is_file() and '/ja/' in reference.read_text(encoding='utf-8')


def _selected_catalogs(registry,root,manifest):
    """The identifiers of the asset lists this outfit goes into, as extend() selects them."""
    selected=manifest.get('platforms',[manifest.get('platform')])
    if manifest['format']==3:
        from engine import edition
        selected=set(required_platforms(root,edition.name()))
    return [ident for ident,catalog in registry.catalogs.items() if catalog.platform in selected]


def extend_all(registry,root,log=None,packs=None):
    """Every installed outfit added to the asset lists: what calling extend() for each outfit in turn gives, with each
    list read once and checked once instead of three times for every outfit (which was most of a start's time).

    The outfits are still taken one after another, in the order of `packs`, and each keeps its own readiness, its
    own problem report and fallback, its own revision record and its own log line. What is shared is the work on
    the lists:
      - each list is read once, for the templates and names of all the outfits (storyart._entries);
      - an outfit's templates are the game's own entries only. An entry another outfit added in this start is never
        taken for a template: it counts as a name already in use;
      - names, entry ids and object names carry on from one outfit to the next, as they did when each outfit saw the
        list the one before it had made;
      - a list's revision goes up once for every outfit put into it, each from the one before (_revision), so the
        numbers are the ones the outfits' records already hold;
      - each changed list is parsed and checked once at the end, and the registry is built once.
    The bytes of the lists are the same as before, and so are the outfits' revision records. That includes an
    outfit that goes into several lists (the Mobile edition) and is refused by a later one: extend() had by then
    recorded a revision for the earlier lists, and the same record is made here (see below). One thing extend() did
    in that case is not repeated: it had also copied that outfit's files for the earlier lists into the file store
    before starting over without them. Those copies were never listed, so no list or client sees a difference."""
    packs=PACKS if packs is None else tuple(packs)
    configured=[]
    for pack in packs:
        own=config(root, pack=pack)
        if own is not None:configured.append((pack,own))
    if not configured or _japanese(root):
        return registry                     # as extend(): Global outfits never go into an installed Japan edition
    from engine import files,storyart
    from engine.catalogs import Catalog,CatalogRegistry,inspect_catalog
    # Which lists does any outfit go into, and which names does any outfit ask them about.
    plans={}
    asked={}
    for pack,(folder,manifest,enabled,fingerprint) in configured:
        idents=_selected_catalogs(registry,root,manifest)
        plans[pack]=idents
        if not manifest.get('_ready',True):continue
        supplemental=getattr(get_pack(pack),'SUPPLEMENTAL_DEPENDENCIES',{})
        for ident in idents:
            for entry in _entries(manifest,registry.catalogs[ident].platform):
                asked.setdefault(ident,set()).update((entry['template'],entry['name']))
                asked[ident].update(supplemental.get(entry['template'],()))
    native={}                               # ident -> ({name: (field, frames)} of the asked names it has, highest id)
    for ident,names in asked.items():
        native[ident]=storyart._entries(registry.catalogs[ident].data,names)
    top={ident:found[1] for ident,found in native.items()}
    taken={ident:set() for ident in registry.catalogs}     # names outfits have added to each list in this start
    used=set(registry.objects)
    chunks={}                               # ident -> the encoded entries to append, in order
    revisions={ident:catalog.revision for ident,catalog in registry.catalogs.items()}
    ready_packs=[]
    for pack,own in configured:
        pack_definition=get_pack(pack)
        supplemental=getattr(pack_definition,'SUPPLEMENTAL_DEPENDENCIES',{})
        COSTUME=pack_definition.COSTUME
        folder,manifest,enabled,fingerprint=own
        idents=plans[pack]
        def entries_for(ident):
            return _entries(manifest,registry.catalogs[ident].platform) if manifest.get('_ready',True) else []
        # Does every list still support this outfit? Decided for all its lists before anything is added.
        problem=False
        passed=[]
        for ident in idents:
            entries=entries_for(ident)
            if entries:
                found=native[ident][0]
                if (any(entry['template'] not in found or entry['template'] in taken[ident] for entry in entries)
                        or any(dep not in found for entry in entries for dep in supplemental.get(entry['template'],()))
                        or any(entry['name'] in found or entry['name'] in taken[ident] for entry in entries)):
                    problem=True
                    break
            passed.append(ident)
        if problem:
            # One outfit at a time, extend() had already put the outfit into the lists before the one that refused
            # it, and recorded their new revisions, when it started over without the outfit's files; starting over
            # then moved those lists on once more. The same records are made here, so a list ends on the same
            # revision either way (two steps for this outfit on the lists before the refusing one, one on the rest)
            # and a client that fetched in between is not left with a number that now means other contents.
            for ident in passed:
                _revision(folder,ident,revisions[ident],fingerprint, pack=pack)
            _note_problem(root,manifest,'the active asset catalog no longer supports this pack',log, pack=pack)
            own=config(root, pack=pack)     # as extend() starts over: now without its files, keeping its definitions
            if own is None:continue
            folder,manifest,enabled,fingerprint=own
            idents=_selected_catalogs(registry,root,manifest)
        for ident in idents:
            catalog=registry.catalogs[ident]
            entries=entries_for(ident)
            if entries:
                found=native[ident][0]
                templates={}
                for entry in entries:
                    ff,item=found[entry['template']]
                    templates[entry['template']]=(ff,item,{f:x for f,_,x in item}[1])
                ids={entry['template']:top[ident]+i+1 for i,entry in enumerate(entries)}
                remap={templates[name][2]:ids[name] for name in ids}
                adds=[]
                for entry in entries:
                    rel=Path(entry['file'])
                    if rel.is_absolute() or '..' in rel.parts:raise ValueError('Unsafe local POC asset path')
                    path=folder/rel
                    if not path.resolve().is_relative_to(folder.resolve()):raise ValueError('Local POC asset path escapes its folder')
                    payload=path.read_bytes();md5=hashlib.md5(payload).hexdigest()
                    STATS['source_bytes']+=len(payload)
                    if md5!=entry['md5'] or len(payload)!=entry['size']:raise ValueError('Local POC asset checksum mismatch')
                    stored=Path(files.store_path(md5,root));stored.parent.mkdir(parents=True,exist_ok=True)
                    copy_=stored.read_bytes() if stored.is_file() else None      # the one read of the stored copy
                    if copy_ is not None:STATS['store_bytes']+=len(copy_)
                    if copy_ is None or hashlib.md5(copy_).hexdigest()!=md5:
                        tmp=stored.with_suffix('.poc.tmp');tmp.write_bytes(payload);tmp.replace(stored)
                    del copy_
                    obj=next(n for n in ('CP'+md5[k:k+4] for k in range(29)) if n not in used);used.add(obj)
                    ff,source,_=templates[entry['template']]
                    replace={1:ids[entry['template']],3:entry['name'].encode(),4:entry['size'],5:entry['crc'],9:1,10:md5.encode(),11:obj.encode()}
                    parts=_entry_parts(pack_definition,entry,source,replace,remap,found)
                    adds.append((ff,2,storyart._encode(parts)))
                chunks.setdefault(ident,[]).append(storyart._encode(adds))
                top[ident]+=len(entries)
                taken[ident].update(entry['name'] for entry in entries)
            revisions[ident]=_revision(folder,ident,revisions[ident],fingerprint, pack=pack)
            chunks.setdefault(ident,[])
            if log:log.info('optional costume: %s, costume %d, %d additional assets',
                            'ready' if manifest.get('_ready',True) else 'needs repair',COSTUME,len(entries))
        if manifest.get('_ready',True):
            ready_packs.append((manifest,pack))
            STATS['outfits_ready']+=1
    if not chunks:
        for manifest,pack in ready_packs:_clear_health(root,manifest, pack=pack)
        return registry                     # no outfit goes into any list here
    catalogs={}
    for ident,catalog in registry.catalogs.items():
        if ident not in chunks:catalogs[ident]=catalog;continue
        raw=storyart._set_revision(catalog.data+b''.join(chunks[ident]),revisions[ident])
        rev,url,md5s,count,total=inspect_catalog(raw)
        catalogs[ident]=Catalog(ident,catalog.label,raw,rev,url,md5s,count,total)
    built=CatalogRegistry(catalogs)
    for manifest,pack in ready_packs:_clear_health(root,manifest, pack=pack)
    return built


# This is a deliberately narrow test-pack format, not a remote content installer.
_PLAN = {
    'character/002/model/001.d': 'character/002/model/099.d',
    'character/002/pfb_ch002_001.a': 'character/002/pfb_ch002_099.a',
    'data/character/3d/002/dat_asset_character_002001.a': 'data/character/3d/002/dat_asset_character_002099.a',
    'data/costume/ui/dat_ui_asset_costume0002001.a': 'data/costume/ui/dat_ui_asset_costume0002099.a',
    'data/costume/ui/detail/dat_ui_asset_costume_detail0002001.a': 'data/costume/ui/detail/dat_ui_asset_costume_detail0002099.a',
}
MAX_PACK = 80 * 1024 * 1024
MANIFEST = f'gameassets/{FOLDER}/manifest.json'


def _validate_manifest(manifest, pack=None):
    pack_definition = get_pack(pack)
    identity = content_identity(pack)
    MAX_PACK = pack_definition.MAX_PACK
    if isinstance(manifest,dict) and manifest.get('format')==3:
        platforms=manifest.get('platforms')
        rows=manifest.get('files')
        if (not isinstance(platforms,list) or not platforms or len(platforms)!=len(set(platforms))
                or set(platforms)-{'steam','android','ios'} or manifest.get('definition')!=1
                or type(manifest.get('revision')) is not int or not 1<=manifest['revision']<2**31
                or not isinstance(rows,list)
                or len(rows) != len(_asset_plan(pack_definition, manifest['revision'])) * len(platforms)):
            raise ValueError('Invalid multi-platform optional-content manifest.')
        for platform in platforms:
            _validate_manifest({'format': 2, 'platform': platform, 'revision': manifest['revision'],
                                'files': _entries(manifest, platform),
                                **{key: manifest.get(key) for key in identity}}, pack=pack)
        if sum(row['size'] for row in rows)>MAX_PACK:raise ValueError('The optional-content set exceeds its size limit.')
        return
    if (not isinstance(manifest, dict) or manifest.get('format') not in (1, 2)
            or manifest.get('platform') not in ('steam', 'android', 'ios')
            or any(manifest.get(key) != value for key, value in identity.items())):
        raise ValueError('Unsupported optional costume pack.')
    revision = manifest.get('revision', 1)
    if type(revision) is not int or not 1 <= revision < 2**31:
        raise ValueError('Invalid optional-content pack revision.')
    plan = _asset_plan(pack_definition, revision, action=manifest['format'] == 2)
    entries = manifest.get('files')
    if not isinstance(entries, list) or len(entries) != len(plan):
        raise ValueError('The costume pack must contain its complete fixed asset set.')
    seen, total = set(), 0
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError('Invalid costume asset entry.')
        template = entry.get('template')
        if (not isinstance(template, str) or template not in plan or template in seen
                or entry.get('name') != plan[template]
                or entry.get('file') != manifest['platform'] + '/' + plan[template]):
            raise ValueError('Unexpected costume asset path.')
        seen.add(template)
        if (not isinstance(entry.get('md5'), str)
                or not re.fullmatch('[0-9a-f]{32}', entry['md5'])
                or type(entry.get('size')) is not int or not 0 < entry['size'] <= MAX_PACK
                or type(entry.get('crc')) is not int or not 0 <= entry['crc'] < 2 ** 32):
            raise ValueError('Invalid costume asset checksum or size.')
        total += entry['size']
    if total > MAX_PACK:
        raise ValueError('The costume pack exceeds its size limit.')


def _hash_file(path):
    digest, size = hashlib.md5(), 0
    with Path(path).open('rb') as source:
        while chunk := source.read(1024 * 1024):
            size += len(chunk)
            digest.update(chunk)
    STATS['files_hashed'] += 1
    STATS['hashed_bytes'] += size
    return digest.hexdigest(), size


def _store(source, target, md5, size):
    if _hash_file(source) != (md5, size):
        raise ValueError('Local costume asset checksum mismatch.')
    if target.is_file() and _hash_file(target) == (md5, size):
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + '.' + secrets.token_hex(6) + '.poc.tmp')
    try:
        digest, count = hashlib.md5(), 0
        with Path(source).open('rb') as incoming, temporary.open('xb') as out:
            while chunk := incoming.read(1024 * 1024):
                count += len(chunk)
                if count > size:
                    raise ValueError('Local costume asset changed while reading.')
                digest.update(chunk)
                out.write(chunk)
        if (digest.hexdigest(), count) != (md5, size):
            raise ValueError('Local costume asset changed while reading.')
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def _plain_directory(path, root):
    # Reject junctions as well as symlinks on Windows, and never escape the install.
    if not path.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError('Unsafe costume folder.')
    if path.exists() or path.is_symlink():
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or path.is_symlink()
                or getattr(info, 'st_file_attributes', 0) & 0x400):
            raise ValueError('The costume folder must be an ordinary directory.')


def _recover(root, keep=None, pack=None):
    pack_definition = get_pack(pack)
    BACKUP = pack_definition.BACKUP
    FOLDER = pack_definition.FOLDER
    STAGE_PREFIX = pack_definition.STAGE_PREFIX
    root = Path(root)
    parent = root / 'gameassets'
    folder, backup = parent / FOLDER, parent / BACKUP
    _plain_directory(parent, root)
    _plain_directory(folder, root)
    _plain_directory(backup, root)
    if backup.exists():
        if folder.exists():
            shutil.rmtree(backup)
        else:
            backup.rename(folder)
            _forget_checked(folder)
    for left in parent.glob(STAGE_PREFIX + '*'):
        if keep is not None and left==keep:continue
        _plain_directory(left, root)
        shutil.rmtree(left)
    return folder, backup


def is_pack(file, pack=None):
    MANIFEST = get_pack(pack).MANIFEST
    with zipfile.ZipFile(file) as archive:
        return MANIFEST in archive.namelist()


def identify_pack(file):
    """Recognize one reviewed local archive; never take a module name from a ZIP."""
    with zipfile.ZipFile(file) as archive:
        names = set(archive.namelist())
    found = [pack for pack in (*PACKS, *WEAPON_PACKS) if get_pack(pack).MANIFEST in names]
    if len(found) > 1:
        raise ValueError('Import one optional-content pack at a time.')
    return found[0] if found else None


def import_zip(root, file, platform='android', pack=None, durable=False):
    with content_lock(root):
        return _import_zip(root,file,platform, pack=pack, durable=durable)


def _import_zip(root, file, platform='android', pack=None, durable=False):
    """Install a fully verified local test pack; caller must hold the stopped/import lock.

    A fixed backup restores the previous complete pack after a process death between
    directory renames. Asset files are never published individually.
    """
    pack_definition = get_pack(pack)
    identity = content_identity(pack)
    result_identity = {key: value for key, value in identity.items() if key.endswith('_id')}
    FOLDER = pack_definition.FOLDER
    MANIFEST = pack_definition.MANIFEST
    STAGE_PREFIX = pack_definition.STAGE_PREFIX
    folder, backup = _recover(root, pack=pack)
    folder.parent.mkdir(parents=True, exist_ok=True)
    stage = folder.parent / (STAGE_PREFIX + secrets.token_hex(6))
    try:
        with zipfile.ZipFile(file) as archive:
            infos = archive.infolist()
            names = [entry.filename for entry in infos]
            if len(names) != len(set(names)):
                raise ValueError('Duplicate costume archive entries.')
            info = archive.getinfo(MANIFEST)
            if info.file_size > 65536:
                raise ValueError('The costume manifest is too large.')
            manifest = json.loads(archive.read(info).decode('utf-8'))
            _validate_manifest(manifest, pack=pack)
            if durable is None:
                # Revisioned local test packs opt into registered publication.
                # Unversioned legacy Sailor ZIPs retain their original import API.
                durable = 'revision' in manifest
            if manifest['format'] == 3:
                raise ValueError('Install multi-platform optional content through its launcher card.')
            if manifest['platform'] != platform:
                raise ValueError('This costume pack is for a different game platform.')
            expected = {MANIFEST, *(('gameassets/' + FOLDER + '/') + e['file'] for e in manifest['files'])}
            if {e.filename for e in infos if not e.is_dir()} != expected:
                raise ValueError('Unexpected or missing costume archive files.')
            if durable:
                # Phone test imports use the same registered, repairable state as
                # a downloaded pack. Released Sailor ZIP imports keep their API.
                check_indexes(root, [platform], action=_has_action(manifest, pack=pack),
                              pack=pack, revision=manifest.get('revision', 1))
                problem = stock_problem(root, pack=pack)
                if problem:
                    raise ValueError('The installed game data does not support this optional outfit.')
                revision = manifest.get('revision', 1)
                complete = dict(manifest, format=3, platforms=[platform], definition=1, revision=revision)
                complete.pop('platform', None)
                _validate_manifest(complete, pack=pack)
                if revision < content_state(root, [platform], pack=pack).get('revision', 0):
                    raise ValueError('This optional-content archive is older than the installed pack.')
            stage.mkdir()
            for entry in manifest['files']:
                info = archive.getinfo(('gameassets/' + FOLDER + '/') + entry['file'])
                if info.file_size != entry['size'] or stat.S_ISLNK(info.external_attr >> 16):
                    raise ValueError('Invalid costume archive file.')
                target = stage / entry['file']
                target.parent.mkdir(parents=True, exist_ok=True)
                digest, count = hashlib.md5(), 0
                with archive.open(info) as source, target.open('xb') as out:
                    while chunk := source.read(1024 * 1024):
                        count += len(chunk)
                        if count > entry['size']:
                            raise ValueError('Costume file exceeds its stated size.')
                        digest.update(chunk)
                        out.write(chunk)
                if (digest.hexdigest(), count) != (entry['md5'], entry['size']):
                    raise ValueError('Costume asset checksum mismatch.')
            if durable:
                manifest = complete
            (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        if durable:
            publish_staged(root, stage, manifest, pack=pack)
            return {**result_identity, 'files': len(manifest['files']), 'platform': platform}
        # Keep monotonic catalog revisions, including when importing an older pack.
        if (folder / 'state.json').is_file():
            shutil.copy2(folder / 'state.json', stage / 'state.json')
        _forget_checked(folder)
        if folder.exists():
            folder.rename(backup)
        try:
            stage.rename(folder)
        except BaseException:
            if backup.exists() and not folder.exists():
                backup.rename(folder)
            raise
        if backup.exists():
            shutil.rmtree(backup)
        return {**result_identity, 'files': len(manifest['files']), 'platform': platform}
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def publish_staged(root, stage, manifest, pack=None):
    """Caller holds content_lock and has verified every payload before this commit."""
    folder, backup = _recover(root, keep=stage, pack=pack)
    _validate_manifest(manifest, pack=pack)
    for row in manifest['files']:
        path=stage/row['file']
        if not _safe_asset(path,stage) or _hash_file(path)!=(row['md5'],row['size']):
            raise ValueError('Optional-content verification failed.')
    _forget_checked(folder)
    if folder.exists():folder.rename(backup)
    try:
        stage.rename(folder)
    except BaseException:
        if backup.exists() and not folder.exists():backup.rename(folder)
        raise
    _register(root, pack=pack)
    if backup.exists():shutil.rmtree(backup)
