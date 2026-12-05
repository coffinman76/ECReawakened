"""FF7EC offline account editor.

Run it with the server's own Python from the server folder (Account Editor.bat does this):

    python\\python.exe editor\\editor.py

It opens a page in your browser on 127.0.0.1 (a free port, never 443) and edits the accounts in saves\\.
Nothing is written until you press Save; every save backs up the account first.
"""
import json, os, re, shutil, socket, subprocess, sys, threading, time, traceback, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(HERE)
if not os.path.isdir(os.path.join(HOME, "engine")):
    sys.exit("Put the editor folder inside the server folder (the one with engine\\ and launcher.py).")
os.environ["EC_HOME"] = HOME
os.chdir(HOME)
sys.path.insert(0, HOME)
# the bundled Python (python\python312._pth) does not put the script's own folder on sys.path, so nevercrisis.py
# next to this file is added here
sys.path.insert(1, HERE)

import msgpack  # noqa: E402  (ships with the server's Python)
from engine import codec as C, wire as P  # noqa: E402
from engine import rules as R  # noqa: E402
from engine.vault import State, PLAY_FILES, ROW_CLASS, row_key  # noqa: E402
import nevercrisis as NC  # noqa: E402  (next to this file)

from engine import storage
SAVES = storage.path('saves', root=HOME)
LOGS = os.path.join(HOME, "logs")
GAMEDATA = os.path.join(HOME, "gamedata")
BACKUPS_KEPT = 15
now_ms = lambda: int(time.time() * 1000)


# ---------------------------------------------------------------- game data

def _read_enc(sub, name):
    for d in ("live", "stock"):
        p = storage.path('gamedata', d, sub, name + '.enc', root=HOME)
        if os.path.isfile(p):
            return C.decrypt_file(open(p, "rb").read())
    return None


def table(name):
    b = _read_enc("tables", name)
    return msgpack.unpackb(b, raw=False, strict_map_key=False) if b else []


_TEXT = {}


def text(name):
    if name not in _TEXT:
        b = _read_enc("language", name)
        try:
            _TEXT[name] = {r["id"]: r["value"] for r in json.loads(b)["data"]} if b else {}
        except ValueError:
            _TEXT[name] = {}
    return _TEXT[name]


TAG = re.compile(r"<[^>]*>")


def clean(s):
    return re.sub(r"\s+", " ", TAG.sub("", s or "")).strip()


RANKS = {v.number: v.name.rsplit("_", 1)[1].replace("Plus", "+") for v in P.Command_Enums_ChocoboRankType.DESCRIPTOR.values}
RARITY = {1: "R", 2: "SR", 3: "SSR", 101: "Legendary"}
STAT_TYPES = {1: "HP", 2: "PATK", 3: "MATK", 4: "PDEF", 5: "MDEF", 6: "Heal"}
SHAPES = {0: "", 1: "Circle", 2: "Triangle", 3: "Cross"}
RANK, LIMIT = 1, 2  # WeaponUpgradeType: Rank = overboost 0-10, Limit = overboost+ 1-20


class Catalog:
    """Names and limits from the game's tables in gamedata\\ (no game data ships with the editor)."""

    def __init__(self):
        lc = text("m_character")
        self.characters = {r[0]: clean(lc.get(r[5], f"Character {r[0]}")) for r in table("m_character")}

        lw = text("m_weapon")
        self.weapons = {}
        for r in table("m_weapon"):
            self.weapons[r[0]] = {"id": r[0], "name": clean(lw.get(r[17])) or f"Weapon {r[0]}", "char": r[2],
                                  "legendary": r[11] == 2, "release_group": r[12]}
        self.weapon_level_exp = {r[1]: r[2] for r in table("m_weapon_level") if r[0] == 1}
        self.release_cap = {}
        for g, n, lvl, *_ in table("m_weapon_release_setting"):
            self.release_cap[(g, n)] = lvl
        self.max_release = {r[1]: r[3] for r in table("m_weapon_rarity_setting")}

        li = text("m_item")
        self.items = {}
        for r in table("m_item"):
            name = clean(li.get(r[5]))
            if name:
                self.items[r[0]] = {"id": r[0], "name": name, "type": r[1], "cap": r[3] or 2 ** 62}

        lr = text("m_materia_recipe")
        names, shapes = {}, {}
        for r in table("m_materia_recipe"):
            n = clean(lr.get(r[6], ""))
            n = re.sub(r"\s*Recipe$", "", n)
            n = re.sub(r"\s*\((Circle|Triangle|Cross)\)$", "", n)
            if n and r[1] not in names:
                names[r[1]] = n
            shapes.setdefault(r[1], set()).add(r[3])
        self.materia = {}
        for r in table("m_materia"):
            self.materia[r[0]] = {"id": r[0], "name": names.get(r[0], f"Materia {r[0]}"),
                                  "shapes": sorted(shapes.get(r[0], {0}))}
        self.params = {}
        for r in table("m_materia_parameter"):
            base = STAT_TYPES.get(r[1], f"Stat {r[1]}")
            pct = r[2] == 2
            special = r[23] == 2 if len(r) > 23 else False
            self.params[r[0]] = {"label": base + (" %" if pct else "") + (" (bonus)" if special else ""), "pct": pct,
                                 "max": {q: r[R.QV[q][1]] for q in R.QV}}

        lcs = text("m_character_costume")
        self.costumes = {r[0]: {"id": r[0], "name": clean(lcs.get(r[9])) or f"Outfit {r[0]}", "char": r[1]}
                         for r in table("m_character_costume")}

        lm = text("m_memoria")
        self.memoria = {r[0]: {"id": r[0], "name": clean(lm.get(r[10])) or f"Memoria {r[0]}"} for r in table("m_memoria")}

        pot = {r[0]: (r[1], r[2]) for r in table("m_chocobo_rank_potential")}
        lch = text("m_chocobo")
        self.chocobos = {}
        for r in table("m_chocobo"):
            rank, limit = pot.get(r[5], (0, 0))
            self.chocobos[r[0]] = {"id": r[0], "stars": r[3], "sex": "F" if r[2] == 2 else "M",
                                   "rank": RANKS.get(rank, "?"), "limit": RANKS.get(limit, "?"), "limit_n": limit,
                                   "group": r[4], "name": clean(lch.get(r[12])) if r[12] else ""}

        self.char_level_exp = {}
        for r in table("m_character_level"):
            self.char_level_exp.setdefault(r[0], {})[r[1]] = r[2]
        self.user_rank_exp = {r[0]: r[2] for r in table("m_user_rank")}

        lhb = text("m_home_background")
        self.wallpapers = {r[0]: {"id": r[0], "name": clean(lhb.get(r[2])) or f"Wallpaper {r[0]}"}
                           for r in table("m_home_background")}

        lsu = text("m_summon")
        self.summons = {r[0]: {"id": r[0], "name": clean(lsu.get(r[3])) or f"Summon {r[0]}"} for r in table("m_summon")}

        # limit breaks are special skills: type 1 belongs to a character, type 2 to a summon (column 2 is the owner)
        self.limit_breaks, self.summon_skills = {}, {}
        for r in table("m_skill_special"):
            if r[1] == 1 and r[2] in self.characters:
                self.limit_breaks.setdefault(r[2], []).append(r[0])
            elif r[1] == 2 and r[2] in self.summons:
                self.summon_skills.setdefault(r[2], []).append(r[0])
        self.skill_groups = {}  # special skill -> the mission groups that hand it out
        for g in table("m_mission_group"):
            if g[11]:
                self.skill_groups.setdefault(g[11], []).append(g[0])
        self.overaccel = {r[0]: r[19] for r in table("m_character") if r[19]}

        # node trees: board group type 1 (character) and 5 (character role) are owned by a character, 4 by a summon
        groups = {r[0]: r for r in table("m_growth_board_group")}
        self.boards = {}  # group id -> {"kind", "owner", "mask", "nodes"}
        for n in table("m_growth_board_node"):
            g = groups.get(n[15])
            kind = {1: "character", 5: "character", 4: "summon"}.get(g[3]) if g else None
            if kind:
                b = self.boards.setdefault(n[15], {"kind": kind, "owner": g[1], "mask": 0, "nodes": 0})
                b["mask"] |= 1 << n[16]
                b["nodes"] += 1

    def boards_of(self, kind, owner):
        return [(gid, b) for gid, b in self.boards.items() if b["kind"] == kind and b["owner"] == owner]

    def level_of(self, exp_by_level, exp):
        return max((lv for lv, e in exp_by_level.items() if e <= exp), default=1)

    def public(self):
        return {
            "characters": self.characters,
            "weapons": list(self.weapons.values()),
            "items": list(self.items.values()),
            "materia": list(self.materia.values()),
            "params": self.params,
            "costumes": list(self.costumes.values()),
            "memoria": list(self.memoria.values()),
            "chocobos": list(self.chocobos.values()),
            "wallpapers": list(self.wallpapers.values()),
            "summons": list(self.summons.values()),
            "ranks": RANKS,
            "max_user_rank": max(self.user_rank_exp),
        }


CAT = None


# ---------------------------------------------------------------- server and game

def server_running():
    try:
        with socket.create_connection(("127.0.0.1", 443), timeout=0.5):
            return True
    except OSError:
        return False


def game_running():
    if os.name != "nt":
        return False
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq FF7EC.exe", "/NH"], capture_output=True, text=True,
                             creationflags=0x08000000).stdout
        return "FF7EC.exe" in out
    except Exception:
        return False


def stop_server(timeout=30):
    """Ask the running server to stop the way the launcher does (logs\\stop.flag), then wait for port 443."""
    if not server_running():
        return True
    os.makedirs(LOGS, exist_ok=True)
    open(os.path.join(LOGS, "stop.flag"), "w").close()
    end = time.time() + timeout
    while time.time() < end:
        if not server_running():
            time.sleep(1)       # let it finish its last write
            return True
        time.sleep(0.5)
    return False


# ---------------------------------------------------------------- accounts

def accounts():
    out = []
    try:
        active = open(os.path.join(SAVES, "active.txt"), encoding="utf-8").read().strip()
    except OSError:
        active = ""
    for d in sorted(os.listdir(SAVES)) if os.path.isdir(SAVES) else []:
        f = os.path.join(SAVES, d)
        if not d.isdigit() or not os.path.isdir(f):
            continue
        if not any(os.path.isfile(os.path.join(f, n)) for n in ("save.db", "base.pb", "state.json")):
            continue
        try:
            name = json.load(open(os.path.join(f, "info.json"))).get("name", "")
        except (OSError, ValueError):
            name = ""
        out.append({"id": d, "name": name or d, "active": d == active})
    return out


def load_state(uid):
    folder = os.path.join(SAVES, uid)
    st = State.load(folder)
    if st._conn is not None:
        st._conn.close()
        st._conn = None
    return st


def backup(uid):
    folder = os.path.join(SAVES, uid)
    root = os.path.join(folder, "editor-backups")
    dst = os.path.join(root, time.strftime("%Y%m%d-%H%M%S"))
    n = 1
    while os.path.exists(dst + ("" if n == 1 else f"-{n}")):
        n += 1
    dst += "" if n == 1 else f"-{n}"
    os.makedirs(dst)
    for name in PLAY_FILES + ("base.pb", "info.json"):
        p = os.path.join(folder, name)
        if os.path.isfile(p):
            shutil.copy2(p, dst)
    old = sorted(os.listdir(root))
    for d in old[:-BACKUPS_KEPT]:
        shutil.rmtree(os.path.join(root, d), ignore_errors=True)
    return dst


# ---------------------------------------------------------------- editing session

class Session:
    """A working copy of one account. Edits are applied to it at once (so the page shows them) and are also kept as
    row patches; Save reloads the account from disk, replays the patches and writes, so play that happened while the
    page was open is not lost."""

    def __init__(self, uid):
        self.uid = uid
        self.st = load_state(uid)
        self.patches = {}      # (table, key) -> serialized row, or None for a delete
        self.stones = {}       # stone_id -> count
        self.log = []          # human-readable list of pending changes
        self.lock = threading.RLock()

    # -- view

    def view(self):
        st, cat = self.st, CAT
        prof = st.one("user_profile_list")
        status = st.one("user_status_list")
        stones = {s.stone_id: s.count for s in (st.other_info.user_stone_list if st.other_info else [])}
        equipped_materia, equipped_weapons = set(), set()
        for row in st["user_party_member_list"].values():
            for f, v in row.ListFields():
                if f.name.startswith("active_materia_id"):
                    equipped_materia.add(v)
                if "weapon_id" in f.name:
                    equipped_weapons.add(v)
        for row in st["user_party_armoury_list"].values():
            equipped_materia.add(row.target_id)
            equipped_weapons.add(row.target_id)
        on_expedition = {d.user_chocobo_id for d in st["user_chocobo_expedition_deck_list"].values() if d.user_chocobo_id}

        items = []
        for r in st["user_item_list"].values():
            meta = cat.items.get(r.item_id)
            if meta:
                items.append({"id": r.item_id, "name": meta["name"], "count": r.count, "cap": meta["cap"]})
        weapons = []
        for w in st["user_weapon_list"].values():
            meta = cat.weapons.get(w.weapon_id, {"name": f"Weapon {w.weapon_id}", "char": 0, "legendary": False, "release_group": 0})
            ob = w.upgrade_count if w.weapon_upgrade_type != LIMIT else 10 + w.upgrade_count
            weapons.append({"id": w.weapon_id, "name": meta["name"], "char": meta["char"], "legendary": meta["legendary"],
                            "rarity": int(w.rarity_type), "ob": ob, "release": w.release_count,
                            "level": cat.level_of(cat.weapon_level_exp, w.exp),
                            "max_release": cat.max_release.get(int(w.rarity_type), 12),
                            "level_cap": cat.release_cap.get((meta["release_group"], w.release_count), 140),
                            "equipped": w.weapon_id in equipped_weapons})
        materia = []
        for m in st["user_materia_list"].values():
            meta = cat.materia.get(m.materia_id, {"name": f"Materia {m.materia_id}"})
            params = []
            for i in range(4):
                pid = getattr(m, f"parameter_id{i}")
                if pid:
                    pm = cat.params.get(pid, {"label": f"Stat {pid}", "pct": False})
                    params.append({"slot": i, "id": pid, "label": pm["label"], "pct": pm["pct"],
                                   "value": getattr(m, f"parameter_value{i}")})
            materia.append({"uid": str(m.user_materia_id), "id": m.materia_id, "name": meta["name"],
                            "shape": SHAPES.get(m.notes_set_id, ""), "quality": int(m.quality_type),
                            "open": m.parameter_open_count, "params": params, "lock": m.is_lock,
                            "equipped": m.user_materia_id in equipped_materia})
        chocobos = []
        for c in st["user_chocobo_list"].values():
            meta = cat.chocobos.get(c.chocobo_id, {})
            chocobos.append({"uid": str(c.user_chocobo_id), "id": c.chocobo_id, "name": c.name, "kind": meta.get("name") or "Chocobo",
                             "stars": meta.get("stars", 0), "sex": meta.get("sex", "?"),
                             "rank": int(c.rank_type), "limit": int(c.limit_rank_type),
                             "speed": c.speed, "stamina": c.stamina, "intelligence": c.intelligence,
                             "adaptability": c.adaptability, "lock": c.is_lock,
                             "expedition": c.user_chocobo_id in on_expedition})
        specials = st["user_skill_special_list"]
        board_rows = st["user_growth_board_group_list"]

        def nodes(kind, owner):
            have = total = 0
            for gid, b in cat.boards_of(kind, owner):
                row = board_rows.get((gid,))
                have += bin((row.group_idx_flags0 if row else 0) & b["mask"]).count("1")
                total += b["nodes"]
            return have, total

        chars = []
        for ch in st["user_character_list"].values():
            levels = cat.char_level_exp.get(ch.character_id, {1: 0})
            lbs = cat.limit_breaks.get(ch.character_id, [])
            nh, nt = nodes("character", ch.character_id)
            chars.append({"id": ch.character_id, "name": cat.characters.get(ch.character_id, f"Character {ch.character_id}"),
                          "level": cat.level_of(levels, ch.exp), "max": max(levels),
                          "lb": sum((s,) in specials for s in lbs), "lb_total": len(lbs), "nodes": nh, "nodes_total": nt})
        summons = []
        for sid, meta in cat.summons.items():
            sk = cat.summon_skills.get(sid, [])
            nh, nt = nodes("summon", sid)
            summons.append({"id": sid, "name": meta["name"], "owned": (sid,) in st["user_summon_list"],
                            "skills": sum((s,) in specials for s in sk), "skills_total": len(sk), "nodes": nh, "nodes_total": nt})
        return {
            "uid": self.uid,
            "name": prof.name if prof else "",
            "comment": prof.message if prof else "",
            "rank": cat.level_of(cat.user_rank_exp, status.exp) if status else 1,
            "stamina": status.stamina_count if status else 0,
            "stones": {"red": stones.get(1, 0), "blue": stones.get(2, 0)},
            "gil": st.get("user_item_list", 1).count if st.get("user_item_list", 1) else 0,
            "items": items, "weapons": weapons, "materia": materia, "chocobos": chocobos, "characters": chars,
            "costumes": [r.costume_id for r in st["user_character_costume_list"].values()],
            "memoria": [r.memoria_id for r in st["user_memoria_list"].values()],
            "wallpapers": [r.home_background_id for r in st["user_home_background_list"].values()],
            "summons": summons,
            "pending": self.log,
        }

    # -- applying edits

    def _record(self, tx, what):
        for f, rows in tx.up.ListFields():
            for r in rows:
                self.patches[(f.name, row_key(f.name, r))] = r.SerializeToString()
        for f, rows in tx.dl.ListFields():
            for r in rows:
                self.patches[(f.name, row_key(f.name, r))] = None
        if what:
            self.log.append(what)

    def apply(self, op):
        with self.lock:
            st = self.st
            kind = op.get("op")
            fn = getattr(self, "op_" + str(kind), None)
            if fn is None:
                raise ValueError(f"unknown edit {kind}")
            with st.transaction("editor") as tx:
                what = fn(st, tx, op)
            self._record(tx, what)

    def _stone(self, st, sid, count):
        count = max(0, int(count))
        for s in st.other_info.user_stone_list:
            if s.stone_id == sid:
                s.count = count
                break
        else:
            s = st.other_info.user_stone_list.add()
            s.user_id, s.stone_id, s.count = st.user_id, sid, count
        self.stones[sid] = count

    def _item(self, st, tx, item_id, count):
        meta = CAT.items.get(item_id)
        count = max(0, min(int(count), meta["cap"] if meta else 2 ** 62))
        row = st.get("user_item_list", item_id) or st.new_row("user_item_list", item_id=item_id, get_datetime=now_ms())
        if count > row.count:
            row.total_obtain_count += count - row.count
            row.last_get_datetime = now_ms()
        row.count = count
        tx.upsert("user_item_list", row)
        return count

    def op_account(self, st, tx, op):
        done = []
        prof = st.one("user_profile_list")
        if prof and "name" in op and op["name"] != prof.name:
            prof.name = str(op["name"])[:20]
            tx.upsert("user_profile_list", prof)
            done.append("name")
        if prof and "comment" in op and op["comment"] != prof.message:
            prof.message = str(op["comment"])[:100]
            tx.upsert("user_profile_list", prof)
            done.append("comment")
        status = st.one("user_status_list")
        if status and "rank" in op:
            rank = max(1, min(int(op["rank"]), max(CAT.user_rank_exp)))
            if rank != CAT.level_of(CAT.user_rank_exp, status.exp):
                status.exp = CAT.user_rank_exp[rank]
                tx.upsert("user_status_list", status)
                done.append(f"rank {rank}")
        if status and "stamina" in op and int(op["stamina"]) != status.stamina_count:
            status.stamina_count = max(0, int(op["stamina"]))
            status.stamina_last_recovered_datetime = now_ms()
            tx.upsert("user_status_list", status)
            done.append("stamina")
        for key, sid in (("red", 1), ("blue", 2)):
            if key in op:
                self._stone(st, sid, op[key])
                done.append(f"{key} crystals")
        if "gil" in op:
            self._item(st, tx, 1, op["gil"])
            done.append("gil")
        return "Account: " + ", ".join(done) if done else None

    def op_item(self, st, tx, op):
        iid = int(op["id"])
        n = self._item(st, tx, iid, op["count"])
        return f"{CAT.items.get(iid, {}).get('name', iid)}: {n:,}"

    def _weapon_fields(self, w, meta, op):
        if meta["legendary"]:
            w.rarity_type = 101
        elif "rarity" in op:
            w.rarity_type = max(1, min(3, int(op["rarity"])))
        maxr = CAT.max_release.get(int(w.rarity_type), 12)
        if "release" in op:
            w.release_count = max(0, min(int(op["release"]), maxr))
        w.release_count = min(w.release_count, maxr)
        cap = CAT.release_cap.get((meta["release_group"], w.release_count), 140)
        if "level" in op:
            lv = max(1, min(int(op["level"]), cap))
            w.exp = CAT.weapon_level_exp.get(lv, w.exp)
        elif CAT.level_of(CAT.weapon_level_exp, w.exp) > cap:
            w.exp = CAT.weapon_level_exp[cap]
        if meta["legendary"]:
            w.weapon_upgrade_type, w.upgrade_count = RANK, 0
        elif "ob" in op:
            ob = max(0, min(int(op["ob"]), 30))
            w.weapon_upgrade_type, w.upgrade_count = (RANK, ob) if ob <= 10 else (LIMIT, ob - 10)

    def op_weapon(self, st, tx, op):
        wid = int(op["id"])
        meta = CAT.weapons.get(wid)
        if not meta:
            raise ValueError(f"unknown weapon {wid}")
        w = st.get("user_weapon_list", wid)
        new = w is None
        if new:
            w = st.new_row("user_weapon_list", weapon_id=wid, rarity_type=1, weapon_upgrade_type=RANK, get_datetime=now_ms())
        if op.get("max"):
            op = dict(op, rarity=3, release=12, level=999, ob=30)
        self._weapon_fields(w, meta, op)
        tx.upsert("user_weapon_list", w)
        return ("Added " if new else "") + meta["name"]

    def op_weapon_delete(self, st, tx, op):
        w = st.get("user_weapon_list", int(op["id"]))
        if w:
            tx.delete("user_weapon_list", w)
            return "Removed " + CAT.weapons.get(w.weapon_id, {}).get("name", str(w.weapon_id))

    def op_weapons_all(self, st, tx, op):
        owned_chars = set(st["user_character_list"].keys())
        n = 0
        for wid, meta in CAT.weapons.items():
            if (meta["char"],) not in owned_chars or st.get("user_weapon_list", wid):
                continue
            w = st.new_row("user_weapon_list", weapon_id=wid, rarity_type=1, weapon_upgrade_type=RANK, get_datetime=now_ms())
            self._weapon_fields(w, meta, {"rarity": 3, "release": 12, "level": 999, "ob": 30} if op.get("max") else {})
            tx.upsert("user_weapon_list", w)
            n += 1
        return f"Added {n} weapons" if n else None

    def op_materia_add(self, st, tx, op):
        mid = int(op["id"])
        meta = CAT.materia.get(mid)
        if not meta:
            raise ValueError(f"unknown materia {mid}")
        q = max(1, min(5, int(op.get("quality", 5))))
        n = max(1, min(4, int(op.get("open", 4))))
        count = max(1, min(int(op.get("count", 1)), 50))
        shape = int(op.get("shape", meta["shapes"][0]))
        bias = R.CFG["materia"]["value_bias"]
        if op.get("best"):
            R.CFG["materia"]["value_bias"] = 1.0
        try:
            for _ in range(count):
                mc = st.new_row("user_materia_craft_list", idx=99, materia_id=mid, quality_type=q, parameter_open_count=n)
                m = R._mint_materia(st, tx, mc)
                m.notes_set_id = shape
                tx.upsert("user_materia_list", m)
                R._obtained(st, tx, m)
        finally:
            R.CFG["materia"]["value_bias"] = bias
        return f"Added {count} x {meta['name']} {q}★"

    def op_materia(self, st, tx, op):
        m = st.get("user_materia_list", int(op["uid"]))
        if not m:
            raise ValueError("that materia is gone")
        if "quality" in op:
            m.quality_type = max(1, min(5, int(op["quality"])))
        if "lock" in op:
            m.is_lock = bool(op["lock"])
        for p in op.get("params", []):
            i = int(p["slot"])
            if 0 <= i < 4 and getattr(m, f"parameter_id{i}"):
                setattr(m, f"parameter_value{i}", max(0, int(p["value"])))
        if op.get("max_values"):
            q = int(m.quality_type)
            for i in range(4):
                pid = getattr(m, f"parameter_id{i}")
                if pid in CAT.params:
                    setattr(m, f"parameter_value{i}", max(getattr(m, f"parameter_value{i}"), CAT.params[pid]["max"][q]))
        tx.upsert("user_materia_list", m)
        return "Edited " + CAT.materia.get(m.materia_id, {}).get("name", "materia")

    def op_materia_delete(self, st, tx, op):
        m = st.get("user_materia_list", int(op["uid"]))
        if m:
            tx.delete("user_materia_list", m)
            return "Removed " + CAT.materia.get(m.materia_id, {}).get("name", "materia")

    def op_costume(self, st, tx, op):
        ids = [int(x) for x in (op["ids"] if "ids" in op else [op["id"]])]
        added = 0
        for cid in ids:
            if cid in CAT.costumes and not st.get("user_character_costume_list", cid):
                tx.upsert("user_character_costume_list", st.new_row("user_character_costume_list", costume_id=cid))
                added += 1
        return f"Added {added} outfit(s)" if added else None

    def op_memoria(self, st, tx, op):
        ids = [int(x) for x in (op["ids"] if "ids" in op else [op["id"]])]
        added, t = 0, now_ms()
        for mid in ids:
            if mid in CAT.memoria and not st.get("user_memoria_list", mid):
                tx.upsert("user_memoria_list", st.new_row("user_memoria_list", memoria_id=mid, fragment_count=30,
                                                          fragment_first_get_datetime=t, equipable_datetime=t))
                added += 1
        return f"Added {added} memoria" if added else None

    def op_chocobo_add(self, st, tx, op):
        cid = int(op["id"])
        if cid not in CAT.chocobos:
            raise ValueError(f"unknown chocobo {cid}")
        count = max(1, min(int(op.get("count", 1)), 20))
        for _ in range(count):
            c = R.grant_chocobo(st, tx, cid)
            if c is None:
                raise ValueError(f"the server could not create chocobo {cid}")
            if op.get("max"):
                c.rank_type = c.limit_rank_type
                tx.upsert("user_chocobo_list", c)
        return f"Added {count} chocobo(s)"

    def op_chocobo(self, st, tx, op):
        c = st.get("user_chocobo_list", int(op["uid"]))
        if not c:
            raise ValueError("that chocobo is gone")
        if "limit" in op:
            c.limit_rank_type = max(1, min(18, int(op["limit"])))
        if "rank" in op:
            c.rank_type = max(1, min(int(op["rank"]), int(c.limit_rank_type)))
        for f in ("speed", "stamina", "intelligence", "adaptability"):
            if f in op:
                setattr(c, f, max(0, int(op[f])))
        if "name" in op:
            c.name = str(op["name"])[:12]
        if "lock" in op:
            c.is_lock = bool(op["lock"])
        tx.upsert("user_chocobo_list", c)
        return "Edited chocobo " + (c.name or "")

    def op_chocobo_delete(self, st, tx, op):
        c = st.get("user_chocobo_list", int(op["uid"]))
        if c:
            tx.delete("user_chocobo_list", c)
            return "Removed a chocobo"

    def op_character(self, st, tx, op):
        cid = int(op["id"])
        ch = st.get("user_character_list", cid)
        if ch is None:
            R.grant_character(st, tx, cid)
            ch = st.get("user_character_list", cid)
            what = "Added " + CAT.characters.get(cid, str(cid))
        else:
            what = CAT.characters.get(cid, str(cid))
        if ch is not None and "level" in op:
            levels = CAT.char_level_exp.get(cid, {1: 0})
            lv = max(1, min(int(op["level"]), max(levels)))
            ch.exp = levels.get(lv, ch.exp)
            tx.upsert("user_character_list", ch)
            what += f" Lv {lv}"
        return what

    def op_wallpaper(self, st, tx, op):
        ids = [int(x) for x in (op["ids"] if "ids" in op else [op["id"]])]
        added = 0
        for wid in ids:
            if wid in CAT.wallpapers and not st.get("user_home_background_list", wid):
                tx.upsert("user_home_background_list", st.new_row("user_home_background_list", home_background_id=wid))
                added += 1
        return f"Added {added} wallpaper(s)" if added else None

    def _special(self, st, tx, sk):
        """Give a limit break the way finishing its mission does: the skill, and its mission group marked received."""
        new = st.get("user_skill_special_list", sk) is None
        if new:
            tx.upsert("user_skill_special_list", st.new_row("user_skill_special_list", special_skill_id=sk))
        for gid in CAT.skill_groups.get(sk, []):
            gr = st.get("user_mission_group_list", gid) or st.new_row("user_mission_group_list", mission_group_id=gid)
            if not gr.is_received_special_mission:
                gr.is_received_special_mission = True
                tx.upsert("user_mission_group_list", gr)
        if new:
            R.mission_event(st, tx, "ProgressCharacterLimitBreakSkillLevelAll", 1)
            R.mission_event(st, tx, "ProgressLimitBreakLevel", 1, sk)
            for m in R._mt_index().get(R.MTYPE.get("SetLimitBreakGet", -1), []):
                if m[5] == sk:
                    R._achieve_set_mission(st, tx, m)
        return new

    def _specials_done(self, st, tx):
        pr = st.get("user_play_record_list", R.PR_LB) or st.new_row("user_play_record_list", play_record_type=R.PR_LB)
        pr.int_value = len(st["user_skill_special_list"])
        tx.upsert("user_play_record_list", pr)
        for ch in st["user_character_list"].values():   # a character's current limit break mission, once received, is cleared
            gr = st.get("user_mission_group_list", ch.mission_group_id) if ch.mission_group_id else None
            if gr and gr.is_received_special_mission:
                ch.mission_group_id = 0
                tx.upsert("user_character_list", ch)

    def _owned_ids(self, st, op, tbl):
        owned = {k[0] for k in st[tbl].keys()}
        return [int(x) for x in op["ids"] if int(x) in owned] if "ids" in op else sorted(owned)

    def op_limit_breaks(self, st, tx, op):
        added = 0
        for cid in self._owned_ids(st, op, "user_character_list"):
            for sk in CAT.limit_breaks.get(cid, []):
                added += self._special(st, tx, sk)
        self._specials_done(st, tx)
        return f"Unlocked {added} limit break(s)" if added else None

    def op_summon(self, st, tx, op):
        ids = [int(x) for x in op["ids"]] if "ids" in op else list(CAT.summons)
        added = skills = 0
        for sid in ids:
            if sid not in CAT.summons:
                continue
            if not st.get("user_summon_list", sid):
                tx.upsert("user_summon_list", st.new_row("user_summon_list", summon_id=sid))
                added += 1
            for sk in CAT.summon_skills.get(sid, []):
                skills += self._special(st, tx, sk)
        self._specials_done(st, tx)
        done = ([f"{added} summon(s)"] if added else []) + ([f"{skills} summon skill(s)"] if skills else [])
        return "Unlocked " + " and ".join(done) if done else None

    def op_nodes(self, st, tx, op):
        """Open every node of the character (or summon) node trees, without paying for them."""
        kind = "summon" if op.get("kind") == "summon" else "character"
        opened = 0
        for owner in self._owned_ids(st, op, "user_summon_list" if kind == "summon" else "user_character_list"):
            for gid, b in CAT.boards_of(kind, owner):
                row = st.get("user_growth_board_group_list", gid) or st.new_row("user_growth_board_group_list", growth_board_group_id=gid)
                new = b["mask"] & ~row.group_idx_flags0
                if new:
                    row.group_idx_flags0 |= b["mask"]
                    tx.upsert("user_growth_board_group_list", row)
                    opened += bin(new).count("1")
            oa = CAT.overaccel.get(owner) if kind == "character" else None
            if oa and not st.get("user_skill_overaccel_list", oa):   # the role tree's first node is the character's overaccel
                tx.upsert("user_skill_overaccel_list", st.new_row("user_skill_overaccel_list", overaccel_skill_id=oa))
        if not opened:
            return None
        ts = st.get("user_tutorial_step_list", 13)
        if ts is None or ts.current_step < 1:
            ts = ts or st.new_row("user_tutorial_step_list", tutorial_step_type=13)
            ts.current_step = 1
            tx.upsert("user_tutorial_step_list", ts)
        if kind == "character":
            R.mission_event(st, tx, "ProgressGrowthBoardCharacterOpen", opened)
        return f"Opened {opened} {kind} node(s)"

    # -- saving

    def save(self):
        with self.lock:
            if not self.patches and not self.stones:
                return {"ok": True, "saved": 0}
            if game_running():
                return {"ok": False, "error": "Close the game first, then save."}
            stopped = server_running()
            if stopped and not stop_server():
                return {"ok": False, "error": "Something on this PC is still using port 443 (another server?). "
                                              "Close it and save again."}
            bak = backup(self.uid)
            fresh = State.load(os.path.join(SAVES, self.uid))
            for (t, k), b in self.patches.items():
                if b is None:
                    fresh.tables[t].pop(k, None)
                else:
                    r = ROW_CLASS[t]()
                    r.ParseFromString(b)
                    fresh.tables[t][k] = r
            if self.stones:
                if fresh.other_info is None:
                    fresh.other_info = P.Command_Entity_UserOtherInfo()
                for sid, n in self.stones.items():
                    for s in fresh.other_info.user_stone_list:
                        if s.stone_id == sid:
                            s.count = n
                            break
                    else:
                        s = fresh.other_info.user_stone_list.add()
                        s.user_id, s.stone_id, s.count = fresh.user_id, sid, n
            fresh.save()
            if fresh._conn is not None:
                fresh._conn.close()
            n = len(self.log)
            self.__init__(self.uid)
            return {"ok": True, "saved": n, "backup": os.path.relpath(bak, HOME), "stopped_server": stopped}


SESSION = None
SLOCK = threading.Lock()


def session(uid=None):
    global SESSION
    with SLOCK:
        if uid and (SESSION is None or SESSION.uid != uid):
            if not os.path.isdir(os.path.join(SAVES, uid)):
                raise ValueError(f"no account {uid}")
            SESSION = Session(uid)
        if SESSION is None:
            acc = accounts()
            pick = next((a for a in acc if a["active"]), acc[0] if acc else None)
            if not pick:
                raise ValueError("No accounts yet. Import your account in the launcher first.")
            SESSION = Session(pick["id"])
        return SESSION


# ---------------------------------------------------------------- Never Crisis import

def nc_preview(data):
    nc = NC.read(data)
    out = NC.summary(nc)
    out["exists"] = os.path.isdir(os.path.join(SAVES, out["player_id"]))
    return {"ok": True, "preview": out}


def nc_import(data, mode, target=None):
    """mode: new, overwrite (target) or merge (target). Backs the target up first, like Save."""
    global SESSION
    nc = NC.read(data)
    if mode not in ("new", "overwrite", "merge"):
        raise ValueError(f"unknown import mode {mode}")
    if mode != "new" and not (target and target.isdigit() and os.path.isdir(os.path.join(SAVES, target))):
        raise ValueError("Pick the account to import into.")
    if game_running():
        return {"ok": False, "error": "Close the game first, then import."}
    stopped = server_running()
    if stopped and not stop_server():
        return {"ok": False, "error": "Something on this PC is still using port 443 (another server?). "
                                      "Close it and import again."}
    with SLOCK:
        bak = backup(target) if mode != "new" else None
        os.makedirs(SAVES, exist_ok=True)
        if mode == "new":
            r = NC.import_new(SAVES, nc)
        elif mode == "overwrite":
            r = NC.import_overwrite(SAVES, target, nc)
        else:
            r = NC.import_merge(SAVES, target, nc)
        if SESSION is not None and SESSION.uid == r["id"]:
            SESSION = None      # unsaved edits to that account are gone; the page reloads it
    r.update(ok=True, mode=mode, stopped_server=stopped, backup=os.path.relpath(bak, HOME) if bak else None)
    return r


# ---------------------------------------------------------------- web

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)
        except (ConnectionError, OSError):
            pass    # the browser closed or reloaded the page before the answer arrived; nothing to do

    def _guard(self):
        # only the page this program served may call it (stops other websites from posting to 127.0.0.1)
        host = self.headers.get("Host", "")
        return host == f"127.0.0.1:{PORT}"

    def do_GET(self):
        if not self._guard():
            return self._send(403, {"ok": False})
        try:
            if self.path in ("/", "/index.html"):
                return self._send(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
            if self.path == "/api/catalog":
                return self._send(200, CAT_JSON)
            if self.path.startswith("/api/state"):
                uid = self.path.partition("id=")[2] or None
                acc = accounts()
                view = session(uid).view() if acc else None     # no accounts yet: the page offers only the import
                return self._send(200, {"ok": True, "accounts": acc, "server": server_running(),
                                        "game": game_running(), "account": view})
            self._send(404, {"ok": False})
        except Exception as e:
            traceback.print_exc()
            self._send(500, {"ok": False, "error": str(e)})

    def do_POST(self):
        if not self._guard() or self.headers.get("X-Editor") != TOKEN:
            return self._send(403, {"ok": False})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/nc/preview":
                return self._send(200, nc_preview(body["data"]))
            if self.path == "/api/nc/import":
                return self._send(200, nc_import(body["data"], body["mode"], body.get("target")))
            s = session(body.get("uid"))
            if self.path == "/api/op":
                s.apply(body["edit"])
                return self._send(200, {"ok": True, "account": s.view()})
            if self.path == "/api/discard":
                s.__init__(s.uid)
                return self._send(200, {"ok": True, "account": s.view()})
            if self.path == "/api/save":
                r = s.save()
                r["account"] = s.view()
                r["server"] = server_running()
                return self._send(200, r)
            self._send(404, {"ok": False})
        except Exception as e:
            traceback.print_exc()
            self._send(400, {"ok": False, "error": str(e)})


PORT = 0
TOKEN = os.urandom(12).hex()
CAT_JSON = b""


def main():
    global CAT, CAT_JSON, PORT
    print("FF7EC account editor: reading the game data...")
    CAT = Catalog()
    CAT_JSON = json.dumps(dict(CAT.public(), token=TOKEN)).encode()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    PORT = srv.server_address[1]
    url = f"http://127.0.0.1:{PORT}/"
    print(f"Open {url} if your browser did not open by itself.")
    print("Close this window when you are done editing.")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
