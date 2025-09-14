# Manager² (Managersquare) — single-file app
# Features: Settings, Incidents (with responders), Rewards (coins), Talent Picks, Delegations,
# Dashboard (AHA + Scores), Bench, Big Bets, QDB, Scratch-Pad, GVA Map, Org Digest (lite), Event Log
# DB: SQLite in ~/.managersquare/manager.db
# Run: pip install PySide6 && python managersquare_single.py

import os, sys, sqlite3, json, datetime, re
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QTabWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QTextEdit, QPushButton, QTableWidget, QTableWidgetItem, QComboBox,
    QSpinBox, QDoubleSpinBox, QHeaderView, QMessageBox, QFileDialog
)
from PySide6.QtCore import Qt

HOME = os.path.expanduser("~")
APP_DIR = os.path.join(HOME, ".managersquare")
DB_PATH = os.path.join(APP_DIR, "manager.db")
EXPORT_DIR = os.path.join(APP_DIR, "exports")

SCHEMA = """
CREATE TABLE IF NOT EXISTS team_members(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT,
  role TEXT,
  hourly_rate REAL,
  manager_id INTEGER,
  skill_score REAL DEFAULT 0.0,
  training_hours REAL DEFAULT 0.0,
  training_spend REAL DEFAULT 0.0
);
CREATE TABLE IF NOT EXISTS incidents(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT,
  severity TEXT,
  status TEXT,
  declared_at TEXT,
  resolved_at TEXT,
  driver TEXT,
  approver TEXT,
  responders TEXT
);
CREATE TABLE IF NOT EXISTS bench_projects(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT,
  description TEXT,
  owner_id INTEGER,
  status TEXT,
  notes TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS big_bets(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT,
  rationale TEXT,
  owner_id INTEGER,
  stage TEXT,
  notes TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS tasks(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT,
  owner_id INTEGER,
  urgency INTEGER,
  importance INTEGER,
  status TEXT,
  due_date TEXT,
  quadrant INTEGER,
  objective_id INTEGER,
  description TEXT
);
CREATE TABLE IF NOT EXISTS settings(
  key TEXT PRIMARY KEY,
  value TEXT
);
CREATE TABLE IF NOT EXISTS event_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT,
  event_type TEXT,
  actor TEXT,
  title TEXT,
  meta TEXT
);
CREATE TABLE IF NOT EXISTS delegations(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  manager_id INTEGER,
  delegate_id INTEGER,
  actions_json TEXT,
  risk_max TEXT,
  start_at TEXT,
  end_at TEXT,
  requires_dual INTEGER DEFAULT 0,
  notes TEXT
);
"""

def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")

def db_init():
    os.makedirs(APP_DIR, exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.executescript(SCHEMA)
    conn.commit()

    # --- idempotent migrations (safe on old DBs) ---
    def add_col(table, col, type_sql):
        cur.execute(f"PRAGMA table_info({table})")
        cols = [r[1] for r in cur.fetchall()]
        if col not in cols:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {type_sql}")

    try:
        add_col("bench_projects", "notes", "TEXT")
        add_col("big_bets", "notes", "TEXT")
        add_col("incidents", "responders", "TEXT DEFAULT ''")
        add_col("team_members", "manager_id", "INTEGER")
        add_col("team_members", "skill_score", "REAL DEFAULT 0.0")
        add_col("team_members", "training_hours", "REAL DEFAULT 0.0")
        add_col("team_members", "training_spend", "REAL DEFAULT 0.0")
        conn.commit()
    finally:
        conn.close()

def connect():
    return sqlite3.connect(DB_PATH)

def x(sql, params=()):
    conn = connect(); cur = conn.cursor()
    cur.execute(sql, params)
    conn.commit(); conn.close()
    return True

def q(sql, params=()):
    conn = connect(); cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall(); conn.close()
    return rows

DEFAULT_SETTINGS = {
    # Thresholds
    "th_burnout_red": "70", "th_mttr_red": "24", "th_bench_red": "20", "th_okr_red": "0.4",
    # Coin weights
    "coin_sev1": "50", "coin_sev2": "30", "coin_sev3": "10",
    "coin_bench_done": "10",
    "coin_stage_Idea": "0", "coin_stage_G1": "5", "coin_stage_G2": "15", "coin_stage_Build": "20", "coin_stage_Scale": "30",
    # Dominance cap
    "dominance_frac": "0.6", "dominance_penalty": "0.2",
    # Guardrail-fix bonus (reserved)
    "guardrail_fix_bonus": "5"
}

class Repo:
    def __init__(self):
        # ensure defaults
        for k, v in DEFAULT_SETTINGS.items():
            if not q("SELECT value FROM settings WHERE key=?", (k,)):
                x("INSERT INTO settings(key,value) VALUES(?,?)", (k, v))

    # --- Basics ---
    def members(self):
        rows = q("SELECT id,name,role,hourly_rate,manager_id,skill_score,training_hours,training_spend FROM team_members ORDER BY name")
        keys = ["id","name","role","hourly_rate","manager_id","skill_score","training_hours","training_spend"]
        return [dict(zip(keys,r)) for r in rows]

    def reports_of(self, manager_id:int):
        rows = q("SELECT id FROM team_members WHERE manager_id=?", (manager_id,))
        return [r[0] for r in rows]

    def team_recursive(self, manager_id:int):
        res = [manager_id]; seen=set(res); queue=[manager_id]
        while queue:
            mid = queue.pop(0)
            for r in self.reports_of(mid):
                if r not in seen:
                    seen.add(r); res.append(r); queue.append(r)
        return res

    # --- Settings ---
    def set_setting(self, key, value):
        if q("SELECT 1 FROM settings WHERE key=?", (key,)):
            x("UPDATE settings SET value=? WHERE key=?", (str(value), key))
        else:
            x("INSERT INTO settings(key,value) VALUES(?,?)", (key, str(value)))

    def get_setting(self, key, default=None):
        r = q("SELECT value FROM settings WHERE key=?", (key,))
        return (r[0][0] if r else default)

    def get_settings_dict(self, keys:List[str]):
        return {k: float(self.get_setting(k, DEFAULT_SETTINGS.get(k,"0"))) for k in keys}

    # --- Event Log ---
    def log_event(self, event_type:str, title:str, meta:Any=None, actor:str="system"):
        x("INSERT INTO event_log(ts,event_type,actor,title,meta) VALUES(?,?,?,?,?)", (now_iso(), event_type, actor, title, json.dumps(meta) if meta is not None else None))

    # --- Incidents ---
    def incident_declare(self, title:str, severity:str, driver:str, approver:str, responders:str=""):
        x("INSERT INTO incidents(title,severity,status,declared_at,driver,approver,responders) VALUES(?,?,?,?,?,?,?)",
          (title, severity, "Open", now_iso(), driver, approver, responders))
        iid = q("SELECT last_insert_rowid()")[0][0]
        self.log_event("incident.declare", f"Incident {iid} declared", {"title": title, "severity": severity, "driver": driver, "responders": responders})
        return iid

    def incident_resolve(self, iid:int, resolution_note:str, followup:str=""):
        x("UPDATE incidents SET status=?, resolved_at=? WHERE id=?", ("Resolved", now_iso(), iid))
        self.log_event("incident.resolve", f"Incident {iid} resolved", {"note": resolution_note, "followup": followup})

    def incidents_all(self):
        rows = q("SELECT id,title,severity,status,declared_at,resolved_at,driver,approver,responders FROM incidents ORDER BY id DESC")
        keys = ["id","title","severity","status","declared_at","resolved_at","driver","approver","responders"]
        return [dict(zip(keys,r)) for r in rows]

    # --- Bench ---
    def bench_add(self, title:str, description:str, owner_id:Optional[int]):
        x("INSERT INTO bench_projects(title,description,owner_id,status,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
          (title, description, owner_id, "todo", "", now_iso(), now_iso()))
        pid = q("SELECT last_insert_rowid()")[0][0]
        self.log_event("bench.add", f"Bench project {pid} added", {"title": title, "owner_id": owner_id})
        return pid

    def bench_update(self, pid:int, status:str, notes:str=""):
        x("UPDATE bench_projects SET status=?, notes=?, updated_at=? WHERE id=?", (status, notes, now_iso(), pid))
        self.log_event("bench.update", f"Bench project {pid} -> {status}", {"notes": notes})

    # --- Big Bets ---
    def big_bet_add(self, title:str, rationale:str, owner_id:Optional[int]):
        x("INSERT INTO big_bets(title,rationale,owner_id,stage,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
          (title, rationale, owner_id, "Idea", "", now_iso(), now_iso()))
        bid = q("SELECT last_insert_rowid()")[0][0]
        self.log_event("bigbet.add", f"Big Bet {bid} added", {"title": title, "owner_id": owner_id})
        return bid

    def big_bet_stage(self, bid:int, stage:str, notes:str="", evidence:str=""):
        x("UPDATE big_bets SET stage=?, notes=?, updated_at=? WHERE id=?", (stage, notes, now_iso(), bid))
        self.log_event("bigbet.stage", f"Big Bet {bid} -> {stage}", {"notes": notes, "evidence": evidence})

    # --- Tasks / guardrails ---
    def create_followup_task(self, title:str, owner_id:int, quadrant:int=1, description:str=""):
        x("INSERT INTO tasks(title,owner_id,urgency,importance,status,due_date,quadrant,objective_id,description) VALUES(?,?,?,?,?,?,?,?,?)",
          (title, owner_id, 1, 1, "todo", None, quadrant, None, description))
        self.log_event("task.create", f"Task created: {title}", {"owner_id": owner_id})

    # --- Talent data helpers ---
    def set_member_skill(self, member_id:int, score:float):
        x("UPDATE team_members SET skill_score=? WHERE id=?", (float(score), member_id))
        self.log_event("talent.skill_update", f"Skill score set for {member_id}", {"score": score})

    def set_member_training(self, member_id:int, hours:Optional[float]=None, spend:Optional[float]=None):
        if hours is not None:
            x("UPDATE team_members SET training_hours=? WHERE id=?", (float(hours), member_id))
        if spend is not None:
            x("UPDATE team_members SET training_spend=? WHERE id=?", (float(spend), member_id))
        self.log_event("talent.training_update", f"Training updated for {member_id}", {"hours": hours, "spend": spend})

    def top_skilled(self, member_ids:Optional[List[int]], top:int=5):
        if member_ids:
            ph = ",".join("?"*len(member_ids))
            rows = q(f"SELECT id,name,role,skill_score,training_hours,training_spend FROM team_members WHERE id IN ({ph}) ORDER BY skill_score DESC, name ASC LIMIT ?", tuple(member_ids)+(top,))
        else:
            rows = q("SELECT id,name,role,skill_score,training_hours,training_spend FROM team_members ORDER BY skill_score DESC, name ASC LIMIT ?", (top,))
        keys=["id","name","role","skill_score","training_hours","training_spend"]
        return [dict(zip(keys,r)) for r in rows]

    def top_trained(self, member_ids:Optional[List[int]], top:int=5, by:str="spend"):
        col = "training_spend" if by == "spend" else "training_hours"
        if member_ids:
            ph = ",".join("?"*len(member_ids))
            rows = q(f"SELECT id,name,role,skill_score,training_hours,training_spend FROM team_members WHERE id IN ({ph}) ORDER BY {col} DESC, name ASC LIMIT ?", tuple(member_ids)+(top,))
        else:
            rows = q(f"SELECT id,name,role,skill_score,training_hours,training_spend FROM team_members ORDER BY {col} DESC, name ASC LIMIT ?", (top,))
        keys=["id","name","role","skill_score","training_hours","training_spend"]
        return [dict(zip(keys,r)) for r in rows]

    # --- Coins engine ---
    def coins_compute(self, days:int=30):
        since = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec='seconds')
        evs = q("SELECT ts, event_type, actor, title, meta FROM event_log WHERE ts>=? ORDER BY ts ASC", (since,))

        # Settings
        sev_map = {
            "SEV1": float(self.get_setting("coin_sev1", 50)),
            "SEV2": float(self.get_setting("coin_sev2", 30)),
            "SEV3": float(self.get_setting("coin_sev3", 10)),
        }
        bench_done = float(self.get_setting("coin_bench_done", 10))
        stage_weight = {
            "Idea": float(self.get_setting("coin_stage_Idea", 0)),
            "G1": float(self.get_setting("coin_stage_G1", 5)),
            "G2": float(self.get_setting("coin_stage_G2", 15)),
            "Build": float(self.get_setting("coin_stage_Build", 20)),
            "Scale": float(self.get_setting("coin_stage_Scale", 30)),
        }
        dominance_frac = float(self.get_setting("dominance_frac", 0.6))
        dominance_penalty = float(self.get_setting("dominance_penalty", 0.2))

        totals = {}
        bycat = {}
        def add(mid, amt, cat):
            if mid is None: return
            totals[mid] = totals.get(mid, 0.0) + amt
            if mid not in bycat: bycat[mid] = {}
            bycat[mid][cat] = bycat[mid].get(cat, 0.0) + amt

        def member_id_by_name(name:str):
            if not name: return None
            r = q("SELECT id FROM team_members WHERE name=?", (name,))
            return r[0][0] if r else None

        stage_order = {"Idea":0,"G1":1,"G2":2,"Build":3,"Scale":4,"Sunset":5}
        last_stage = {}

        for ts, et, actor, title, meta in evs:
            meta_obj = {}
            try:
                meta_obj = json.loads(meta) if meta else {}
            except Exception:
                pass

            if et == "incident.resolve":
                m = re.search(r"Incident (\d+)", title or "")
                if not m: continue
                iid = int(m.group(1))
                inc = q("SELECT severity, driver, responders FROM incidents WHERE id=?", (iid,))
                if not inc: continue
                sev, driver, responders = inc[0][0], (inc[0][1] or ""), (inc[0][2] or "")
                base = sev_map.get(sev, 10.0)
                driver_id = member_id_by_name(driver.strip())
                responder_names = [r.strip() for r in responders.split(",") if r.strip()]
                if responder_names:
                    add(driver_id, 0.5*base, "incidents")
                    share = 0.5*base / max(1, len(responder_names))
                    for rn in responder_names:
                        add(member_id_by_name(rn), share, "incidents")
                else:
                    add(driver_id, base, "incidents")

            elif et == "bench.update":
                m = re.search(r"Bench project (\d+) -> (\w+)", title or "")
                if not m: continue
                pid, status = int(m.group(1)), m.group(2)
                if status.lower() == "done":
                    row = q("SELECT owner_id FROM bench_projects WHERE id=?", (pid,))
                    if row and row[0][0] is not None:
                        add(row[0][0], bench_done, "bench")

            elif et == "bigbet.stage":
                m = re.search(r"Big Bet (\d+) -> (\w+)", title or "")
                if not m: continue
                bid, stage = int(m.group(1)), m.group(2)
                w = stage_weight.get(stage, 0.0)
                if bid not in last_stage:
                    last_stage[bid] = stage_order.get(stage, 0)
                    owner = q("SELECT owner_id FROM big_bets WHERE id=?", (bid,))
                    if owner: add(owner[0][0], w, "bigbet")
                else:
                    prev = last_stage[bid]; cur = stage_order.get(stage, prev)
                    if cur > prev:
                        owner = q("SELECT owner_id FROM big_bets WHERE id=?", (bid,))
                        if owner: add(owner[0][0], w, "bigbet")
                        last_stage[bid] = cur

        # Dominance cap
        for mid, total in list(totals.items()):
            if total <= 0: continue
            cat_map = bycat.get(mid, {})
            max_cat_val = max(cat_map.values()) if cat_map else 0.0
            if max_cat_val > dominance_frac * total:
                excess = max_cat_val - dominance_frac * total
                penalty = dominance_penalty * excess
                totals[mid] = max(0.0, total - penalty)

        return totals, bycat

    def coins_leaderboard(self, days:int=30, top:int=10):
        totals, _ = self.coins_compute(days=days)
        names = {m['id']: m['name'] for m in self.members()}
        board = [{"member_id": mid, "name": names.get(mid,"?"), "coins": round(v,1)} for mid,v in totals.items()]
        board.sort(key=lambda r: r["coins"], reverse=True)
        return board[:top]

    def coins_leaderboard_scoped(self, member_ids:Optional[List[int]], days:int=30, top:int=5):
        board = self.coins_leaderboard(days=days, top=1000)
        if member_ids:
            member_set = set(member_ids)
            board = [b for b in board if b["member_id"] in member_set]
        return board[:top]

    # --- Delegations ---
    def delegate_add(self, manager_id:int, delegate_id:int, actions:List[str], risk_max:str, start_at:Optional[str], end_at:Optional[str], requires_dual:bool, notes:str=""):
        x("INSERT INTO delegations(manager_id,delegate_id,actions_json,risk_max,start_at,end_at,requires_dual,notes) VALUES(?,?,?,?,?,?,?,?)",
          (manager_id, delegate_id, json.dumps(actions), risk_max, start_at, end_at, 1 if requires_dual else 0, notes))
        self.log_event("delegate.add", f"Delegation {manager_id}->{delegate_id}", {"actions": actions, "risk_max": risk_max})

    def delegate_revoke(self, did:int):
        x("DELETE FROM delegations WHERE id=?", (did,))
        self.log_event("delegate.revoke", f"Delegation revoked {did}", {})

    def delegations_active(self, manager_id:Optional[int]=None, now_str:Optional[str]=None):
        now_str = now_str or now_iso()
        if manager_id is None:
            rows = q("SELECT id,manager_id,delegate_id,actions_json,risk_max,start_at,end_at,requires_dual,notes FROM delegations WHERE (start_at IS NULL OR start_at<=?) AND (end_at IS NULL OR end_at>=?)", (now_str, now_str))
        else:
            rows = q("SELECT id,manager_id,delegate_id,actions_json,risk_max,start_at,end_at,requires_dual,notes FROM delegations WHERE manager_id=? AND (start_at IS NULL OR start_at<=?) AND (end_at IS NULL OR end_at>=?)",
                     (manager_id, now_str, now_str))
        keys = ["id","manager_id","delegate_id","actions_json","risk_max","start_at","end_at","requires_dual","notes"]
        out = [dict(zip(keys,r)) for r in rows]
        for d in out:
            try:
                d["actions"] = json.loads(d.get("actions_json") or "[]")
            except Exception:
                d["actions"] = []
        return out

    # --- Org digest (lite) ---
    def org_digest_for_manager(self, manager_id:Optional[int]=None, days:int=14):
        managers = [m for m in self.members() if self.reports_of(m['id'])] if manager_id is None else [next(m for m in self.members() if m['id']==manager_id)]
        names = {m['id']: m['name'] for m in self.members()}
        lines = [f"# Org Digest — last {days} days"]
        for m in managers:
            team = self.team_recursive(m['id'])
            reds = 0
            board = self.coins_leaderboard_scoped(team, days=days, top=3)
            lines.append("")
            lines.append(f"## {names.get(m['id'],'?')} — Reds:{reds}  (Team:{len(team)})")
            lines.append("**Top performers:**")
            for b in board:
                lines.append(f"- {b['name']}: {b['coins']} coins")
        return "\n".join(lines)

    # ---- Score helpers (v1.1) ----
    def open_tasks_for_member(self, member_id:int):
        return q("SELECT COUNT(1) FROM tasks WHERE owner_id=? AND (status IS NULL OR status!='done')", (member_id,))[0][0]

    def incidents_for_member(self, member_name:str, days:int):
        since = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec='seconds')
        rows = q("SELECT id,title,severity,declared_at,resolved_at,driver,responders FROM incidents WHERE declared_at>=?", (since,))
        out = []
        for r in rows:
            driver = (r[5] or "").strip()
            responders = [n.strip() for n in (r[6] or "").split(",") if n.strip()]
            if member_name == driver or member_name in responders:
                out.append({"id": r[0], "severity": r[2], "declared_at": r[3], "resolved_at": r[4]})
        return out

    def burnout_score_member(self, member_id:int, days:int=14):
        m = next((mm for mm in self.members() if mm["id"]==member_id), None)
        if not m: return 0.0
        name = m["name"]
        incs = self.incidents_for_member(name, days)
        open_tasks = self.open_tasks_for_member(member_id)
        inc_score = min(1.0, len(incs) / 3.0)
        task_score = min(1.0, open_tasks / 10.0)
        return round(100.0 * (0.6*inc_score + 0.4*task_score), 1)

    def team_ids_under(self, manager_id:int):
        try:
            return self.team_recursive(manager_id)
        except Exception:
            return [manager_id]

    def resource_gap_team(self, manager_id:int, days:int=30):
        team = self.team_ids_under(manager_id)
        if not team: return 0.0, {"team_size":0}
        target_train = float(self.get_setting("target_training_hours", 20))
        avg_train = 0.0
        mems = [m for m in self.members() if m["id"] in team]
        if mems:
            avg_train = sum(m.get("training_hours",0.0) or 0.0 for m in mems) / len(mems)
        train_gap = max(0.0, (target_train - avg_train) / max(1.0, target_train))
        nominal_tasks = float(self.get_setting("nominal_open_tasks_per_person", 5))
        open_tasks = sum(self.open_tasks_for_member(m["id"]) for m in mems)
        per_capita = open_tasks / max(1, len(mems))
        man_gap = max(0.0, (per_capita - nominal_tasks) / max(1.0, nominal_tasks))
        bench_todo = q("SELECT COUNT(1) FROM bench_projects WHERE status IS NULL OR lower(status)!='done'")[0][0]
        tools_gap = min(1.0, bench_todo / max(1.0, len(mems)/5.0))
        gap = 100.0 * max(train_gap, man_gap, tools_gap)
        details = {"team_size": len(mems), "avg_training_hours": round(avg_train,1), "per_capita_open_tasks": round(per_capita,1), "bench_todo": bench_todo}
        return round(gap,1), details

    def maturity_index_team(self, manager_id:int, days:int=28):
        team = self.team_ids_under(manager_id)
        mems = [m for m in self.members() if m["id"] in team]
        total = q("SELECT COUNT(1) FROM tasks WHERE owner_id IN (%s)" % (",".join("?"*len(team))) if team else "SELECT 0", tuple(team))[0][0] if team else 0
        done = q("SELECT COUNT(1) FROM tasks WHERE owner_id IN (%s) AND status='done'" % (",".join("?"*len(team))) if team else "SELECT 0", tuple(team))[0][0] if team else 0
        hygiene = (done / total) if total else 0.6
        since = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec='seconds')
        incs = q("SELECT declared_at,resolved_at,driver,responders FROM incidents WHERE declared_at>=?", (since,))
        mttrs = []
        names = {m["id"]: m["name"] for m in mems}
        name_set = set(names.values())
        for dec,res,drv,resp in incs:
            involves = (drv or "").strip() in name_set or any(r.strip() in name_set for r in (resp or "").split(","))
            if involves and dec and res:
                try:
                    d = datetime.datetime.fromisoformat(dec)
                    r = datetime.datetime.fromisoformat(res)
                    mttrs.append(abs((r-d).total_seconds())/3600.0)
                except Exception:
                    pass
        avg_mttr = sum(mttrs)/len(mttrs) if mttrs else float(self.get_setting("th_mttr_red",24))
        th = float(self.get_setting("th_mttr_red",24))
        reliability = max(0.0, min(1.0, 1.0 - (avg_mttr / max(1.0, th))))
        process = 0.6 + (0.1 if done else 0.0)
        quality = 0.7
        maturity = max(0.0, min(1.0, 0.25*(hygiene + reliability + process + quality)))
        return round(maturity,2), {"hygiene": round(hygiene,2), "reliability": round(reliability,2)}

    def drift_score_team(self, manager_id:int, days:int=14):
        team = self.team_ids_under(manager_id)
        mems = [m for m in self.members() if m["id"] in team]
        since = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec='seconds')
        inc = q("SELECT COUNT(1) FROM incidents WHERE declared_at>=?", (since,))[0][0]
        created = q("SELECT COUNT(1) FROM event_log WHERE ts>=? AND event_type='task.create'", (since,))[0][0]
        stages = q("SELECT COUNT(1) FROM event_log WHERE ts>=? AND event_type='bigbet.stage'", (since,))[0][0]
        team_size = max(1, len(mems))
        raw = (inc*1.0 + created*0.5 + stages*0.5) / team_size
        return round(max(0.0, min(100.0, raw*20.0)), 1), {"incidents": inc, "tasks": created, "stages": stages, "team_size": team_size}

    def aha_scan(self, days:int=14, top:int=3):
        self.log_event("aha.scan", f"AHA scan {days}d", {})
        members = self.members()
        b_scores = [{"member_id": m["id"], "name": m["name"], "score": self.burnout_score_member(m["id"], days=days)} for m in members]
        b_scores.sort(key=lambda r: r["score"], reverse=True)
        burnout_top = [r for r in b_scores if r["score"]>0][:top]
        mgrs = [m for m in members if self.reports_of(m["id"])]
        res = []
        for m in mgrs:
            s, det = self.resource_gap_team(m["id"], days=days)
            res.append({"manager_id": m["id"], "name": m["name"], "score": s, "details": det})
        res.sort(key=lambda r: r["score"], reverse=True)
        res_top = [r for r in res if r["score"]>0][:top]
        d = []
        for m in mgrs:
            s, det = self.drift_score_team(m["id"], days=days)
            d.append({"manager_id": m["id"], "name": m["name"], "score": s, "details": det})
        d.sort(key=lambda r: r["score"], reverse=True)
        drift_top = [r for r in d if r["score"]>0][:top]
        candidates = []
        for m in members:
            open_tasks = self.open_tasks_for_member(m["id"])
            candidates.append({"member_id": m["id"], "name": m["name"], "skill": m.get("skill_score",0.0) or 0.0, "open_tasks": open_tasks})
        candidates.sort(key=lambda r: (-(r["skill"]), r["open_tasks"]))
        redeploy_top = candidates[:top]
        return {"burnout": burnout_top, "resource": res_top, "drift": drift_top, "redeploy": redeploy_top}

    def aha_score(self, days:int=14):
        members = self.members()
        has_hierarchy = any(self.reports_of(m["id"]) for m in members)
        setup = 0
        if members: setup += 7
        if has_hierarchy: setup += 8
        since = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec='seconds')
        scans = q("SELECT COUNT(1) FROM event_log WHERE ts>=? AND event_type='aha.scan'", (since,))[0][0]
        texp = q("SELECT COUNT(1) FROM event_log WHERE ts>=? AND event_type='talent.export'", (since,))[0][0]
        insight = min(35, 20*bool(scans) + 15*bool(texp))
        res_inc = q("SELECT COUNT(1) FROM event_log WHERE ts>=? AND event_type='incident.resolve'", (since,))[0][0]
        bench_done = q("SELECT COUNT(1) FROM event_log WHERE ts>=? AND event_type='bench.update' AND title LIKE '%-> done%'", (since,))[0][0]
        stages = q("SELECT COUNT(1) FROM event_log WHERE ts>=? AND event_type='bigbet.stage'", (since,))[0][0]
        action = min(50, 20*bool(res_inc) + 15*bool(bench_done) + 15*bool(stages))
        return setup + insight + action

    # ---- 1-click fixes ----
    def create_guardrail_fix_for_member(self, member_id:int):
        m = next((mm for mm in self.members() if mm["id"]==member_id), None)
        if not m: return
        owner = m["manager_id"] or member_id
        self.create_followup_task(f"Guardrail Fix: Lower burnout for {m['name']}", owner_id=owner, quadrant=1, description="Auto-created from AHA scan")

    def create_training_cohort_for_manager(self, manager_id:int):
        n = next((mm["name"] for mm in self.members() if mm["id"]==manager_id), f"Mgr {manager_id}")
        self.create_followup_task(f"Training Cohort: {n}'s team", owner_id=manager_id, quadrant=2, description="Auto-created from AHA scan")

    def create_stabilize_sprint_for_manager(self, manager_id:int):
        n = next((mm["name"] for mm in self.members() if mm["id"]==manager_id), f"Mgr {manager_id}")
        self.create_followup_task(f"Stabilize Sprint: {n}'s team", owner_id=manager_id, quadrant=1, description="Auto-created from AHA scan")

# ------------------ UI ------------------

class Dashboard(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        head = QHBoxLayout(); lay.addLayout(head)
        self.aha = QLabel("AHA Score: —"); head.addWidget(self.aha); head.addStretch(1)
        scan = QPushButton("Scan Org Now"); scan.clicked.connect(self.scan); head.addWidget(scan)

        self.tb_burn = QTableWidget(0,3); self.tb_burn.setHorizontalHeaderLabels(["Member","Score","Member ID"]); self.tb_burn.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tb_res  = QTableWidget(0,4); self.tb_res.setHorizontalHeaderLabels(["Manager","Score","Team Size","Manager ID"]); self.tb_res.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tb_drift= QTableWidget(0,4); self.tb_drift.setHorizontalHeaderLabels(["Manager","Score","Signals","Manager ID"]); self.tb_drift.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tb_redp = QTableWidget(0,3); self.tb_redp.setHorizontalHeaderLabels(["Member","Skill","Open Tasks"]); self.tb_redp.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        lay.addWidget(QLabel("Top Burnout Risks")); lay.addWidget(self.tb_burn)
        btn1 = QPushButton("Create Guardrail Fix for Selected"); btn1.clicked.connect(self.fix_burnout); lay.addWidget(btn1)
        lay.addWidget(QLabel("Top Resource Gaps")); lay.addWidget(self.tb_res)
        btn2 = QPushButton("Create Training Cohort for Selected"); btn2.clicked.connect(self.fix_resource); lay.addWidget(btn2)
        lay.addWidget(QLabel("Top Plan Drift")); lay.addWidget(self.tb_drift)
        btn3 = QPushButton("Create Stabilize Sprint for Selected"); btn3.clicked.connect(self.fix_drift); lay.addWidget(btn3)
        lay.addWidget(QLabel("Quick Redeploy Candidates")); lay.addWidget(self.tb_redp)

        self.refresh_score()

    def refresh_score(self):
        self.aha.setText(f"AHA Score: {self.repo.aha_score()}")

    def scan(self):
        ins = self.repo.aha_scan(days=14, top=3)
        self.tb_burn.setRowCount(0)
        for r in ins["burnout"]:
            i = self.tb_burn.rowCount(); self.tb_burn.insertRow(i)
            self.tb_burn.setItem(i,0,QTableWidgetItem(r["name"]))
            self.tb_burn.setItem(i,1,QTableWidgetItem(f"{r['score']:.1f}"))
            self.tb_burn.setItem(i,2,QTableWidgetItem(str(r["member_id"])))

        self.tb_res.setRowCount(0)
        for r in ins["resource"]:
            i = self.tb_res.rowCount(); self.tb_res.insertRow(i)
            self.tb_res.setItem(i,0,QTableWidgetItem(r["name"]))
            self.tb_res.setItem(i,1,QTableWidgetItem(f"{r['score']:.1f}"))
            self.tb_res.setItem(i,2,QTableWidgetItem(str(r['details'].get('team_size',0))))
            self.tb_res.setItem(i,3,QTableWidgetItem(str(r["manager_id"])))

        self.tb_drift.setRowCount(0)
        for r in ins["drift"]:
            i = self.tb_drift.rowCount(); self.tb_drift.insertRow(i)
            self.tb_drift.setItem(i,0,QTableWidgetItem(r["name"]))
            self.tb_drift.setItem(i,1,QTableWidgetItem(f"{r['score']:.1f}"))
            sig = f"inc:{r['details'].get('incidents',0)}, tasks:{r['details'].get('tasks',0)}, stages:{r['details'].get('stages',0)}"
            self.tb_drift.setItem(i,2,QTableWidgetItem(sig))
            self.tb_drift.setItem(i,3,QTableWidgetItem(str(r["manager_id"])))

        self.tb_redp.setRowCount(0)
        for r in ins["redeploy"]:
            i = self.tb_redp.rowCount(); self.tb_redp.insertRow(i)
            self.tb_redp.setItem(i,0,QTableWidgetItem(r["name"]))
            self.tb_redp.setItem(i,1,QTableWidgetItem(f"{r['skill']:.1f}"))
            self.tb_redp.setItem(i,2,QTableWidgetItem(str(r["open_tasks"])))

        self.refresh_score()
        QMessageBox.information(self, "AHA", "Scan complete.")

    def _selected_id(self, table:QTableWidget, id_col:int):
        r = table.currentRow()
        if r < 0: return None
        item = table.item(r, id_col)
        return int(item.text()) if item and item.text().isdigit() else None

    def fix_burnout(self):
        mid = self._selected_id(self.tb_burn, 2)
        if mid is None: QMessageBox.information(self,"Select","Pick a person in Burnout list."); return
        self.repo.create_guardrail_fix_for_member(mid)
        QMessageBox.information(self,"Created","Guardrail Fix task created.")

    def fix_resource(self):
        gid = self._selected_id(self.tb_res, 3)
        if gid is None: QMessageBox.information(self,"Select","Pick a manager in Resource list."); return
        self.repo.create_training_cohort_for_manager(gid)
        QMessageBox.information(self,"Created","Training Cohort task created.")

    def fix_drift(self):
        gid = self._selected_id(self.tb_drift, 3)
        if gid is None: QMessageBox.information(self,"Select","Pick a manager in Drift list."); return
        self.repo.create_stabilize_sprint_for_manager(gid)
        QMessageBox.information(self,"Created","Stabilize Sprint task created.")

class SettingsView(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Settings — thresholds & coin weights"))
        form = QFormLayout(); lay.addLayout(form)

        self.burnout = QSpinBox(); self.burnout.setRange(0,100); self.burnout.setValue(int(float(repo.get_setting("th_burnout_red",70))))
        self.mttr = QDoubleSpinBox(); self.mttr.setRange(0,10000); self.mttr.setDecimals(1); self.mttr.setValue(float(repo.get_setting("th_mttr_red",24)))
        self.bench = QDoubleSpinBox(); self.bench.setRange(0,100); self.bench.setDecimals(1); self.bench.setValue(float(repo.get_setting("th_bench_red",20)))
        self.okr = QDoubleSpinBox(); self.okr.setRange(0,1); self.okr.setDecimals(2); self.okr.setValue(float(repo.get_setting("th_okr_red",0.4)))
        form.addRow("Burnout Red ≥", self.burnout)
        form.addRow("MTTR Red ≥ (hours)", self.mttr)
        form.addRow("Bench Red ≥ (%)", self.bench)
        form.addRow("OKR Red ≤", self.okr)

        self.sev1 = QDoubleSpinBox(); self.sev1.setRange(0,1000); self.sev1.setValue(float(repo.get_setting("coin_sev1",50)))
        self.sev2 = QDoubleSpinBox(); self.sev2.setRange(0,1000); self.sev2.setValue(float(repo.get_setting("coin_sev2",30)))
        self.sev3 = QDoubleSpinBox(); self.sev3.setRange(0,1000); self.sev3.setValue(float(repo.get_setting("coin_sev3",10)))
        self.bench_done = QDoubleSpinBox(); self.bench_done.setRange(0,1000); self.bench_done.setValue(float(repo.get_setting("coin_bench_done",10)))
        form.addRow("SEV1 coins", self.sev1)
        form.addRow("SEV2 coins", self.sev2)
        form.addRow("SEV3 coins", self.sev3)
        form.addRow("Bench→Done coins", self.bench_done)

        self.stage_Idea = QDoubleSpinBox(); self.stage_Idea.setRange(0,1000); self.stage_Idea.setValue(float(repo.get_setting("coin_stage_Idea",0)))
        self.stage_G1 = QDoubleSpinBox(); self.stage_G1.setRange(0,1000); self.stage_G1.setValue(float(repo.get_setting("coin_stage_G1",5)))
        self.stage_G2 = QDoubleSpinBox(); self.stage_G2.setRange(0,1000); self.stage_G2.setValue(float(repo.get_setting("coin_stage_G2",15)))
        self.stage_Build = QDoubleSpinBox(); self.stage_Build.setRange(0,1000); self.stage_Build.setValue(float(repo.get_setting("coin_stage_Build",20)))
        self.stage_Scale = QDoubleSpinBox(); self.stage_Scale.setRange(0,1000); self.stage_Scale.setValue(float(repo.get_setting("coin_stage_Scale",30)))
        form.addRow("Stage Idea", self.stage_Idea)
        form.addRow("Stage G1", self.stage_G1)
        form.addRow("Stage G2", self.stage_G2)
        form.addRow("Stage Build", self.stage_Build)
        form.addRow("Stage Scale", self.stage_Scale)

        self.dfrac = QDoubleSpinBox(); self.dfrac.setRange(0,1); self.dfrac.setDecimals(2); self.dfrac.setValue(float(repo.get_setting("dominance_frac",0.6)))
        self.dpen = QDoubleSpinBox(); self.dpen.setRange(0,1); self.dpen.setDecimals(2); self.dpen.setValue(float(repo.get_setting("dominance_penalty",0.2)))
        form.addRow("Dominance fraction", self.dfrac)
        form.addRow("Dominance penalty", self.dpen)

        save = QPushButton("Save"); save.clicked.connect(self.save); lay.addWidget(save)

    def save(self):
        r = self.repo
        r.set_setting("th_burnout_red", self.burnout.value())
        r.set_setting("th_mttr_red", self.mttr.value())
        r.set_setting("th_bench_red", self.bench.value())
        r.set_setting("th_okr_red", self.okr.value())
        r.set_setting("coin_sev1", self.sev1.value())
        r.set_setting("coin_sev2", self.sev2.value())
        r.set_setting("coin_sev3", self.sev3.value())
        r.set_setting("coin_bench_done", self.bench_done.value())
        r.set_setting("coin_stage_Idea", self.stage_Idea.value())
        r.set_setting("coin_stage_G1", self.stage_G1.value())
        r.set_setting("coin_stage_G2", self.stage_G2.value())
        r.set_setting("coin_stage_Build", self.stage_Build.value())
        r.set_setting("coin_stage_Scale", self.stage_Scale.value())
        r.set_setting("dominance_frac", self.dfrac.value())
        r.set_setting("dominance_penalty", self.dpen.value())
        QMessageBox.information(self, "Saved", "Settings updated.")

class Incidents(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Incidents — declare & resolve"))
        f = QFormLayout(); lay.addLayout(f)
        self.title = QLineEdit()
        self.sev = QComboBox(); self.sev.addItems(["SEV1","SEV2","SEV3"])
        self.driver = QLineEdit(); self.approver = QLineEdit(); self.responders = QLineEdit(); self.responders.setPlaceholderText("Responder names, comma-separated")
        f.addRow("Title", self.title); f.addRow("Severity", self.sev); f.addRow("Driver", self.driver); f.addRow("Approver", self.approver); f.addRow("Responders", self.responders)
        row = QHBoxLayout(); lay.addLayout(row)
        b = QPushButton("Declare"); b.clicked.connect(self.declare); row.addWidget(b)
        self.table = QTableWidget(0, 6); self.table.setHorizontalHeaderLabels(["ID","Title","Severity","Status","Driver","Responders"]); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        row2 = QHBoxLayout(); lay.addLayout(row2)
        self.res_note = QLineEdit(); row2.addWidget(self.res_note)
        rb = QPushButton("Resolve Selected"); rb.clicked.connect(self.resolve); row2.addWidget(rb)
        self.refresh()

    def declare(self):
        t = self.title.text().strip()
        if not t: QMessageBox.warning(self, "Missing", "Title required"); return
        self.repo.incident_declare(t, self.sev.currentText(), self.driver.text().strip(), self.approver.text().strip(), responders=self.responders.text().strip())
        self.title.clear(); self.sev.setCurrentIndex(0); self.driver.clear(); self.approver.clear(); self.responders.clear()
        self.refresh()

    def refresh(self):
        items = self.repo.incidents_all()
        self.table.setRowCount(0)
        for inc in items:
            r = self.table.rowCount(); self.table.insertRow(r)
            for c, key in enumerate(["id","title","severity","status","driver","responders"]):
                self.table.setItem(r, c, QTableWidgetItem(str(inc.get(key,""))))

    def resolve(self):
        r = self.table.currentRow()
        if r < 0: QMessageBox.information(self, "Select", "Pick an incident row"); return
        iid = int(self.table.item(r,0).text())
        self.repo.incident_resolve(iid, self.res_note.text().strip(), "")
        self.refresh()

class Rewards(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Rewards (Coins) — fairness and recognition"))
        row = QHBoxLayout(); lay.addLayout(row)
        self.days = QSpinBox(); self.days.setRange(1,365); self.days.setValue(30); row.addWidget(QLabel("Window (days)")); row.addWidget(self.days)
        btn = QPushButton("Refresh"); btn.clicked.connect(self.refresh); row.addWidget(btn)
        self.table = QTableWidget(0,3); self.table.setHorizontalHeaderLabels(["Member","Coins","Member ID"]); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        self.refresh()

    def refresh(self):
        board = self.repo.coins_leaderboard(days=self.days.value(), top=50)
        self.table.setRowCount(0)
        for b in board:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(b["name"]))
            self.table.setItem(r,1,QTableWidgetItem(str(b["coins"])))
            self.table.setItem(r,2,QTableWidgetItem(str(b["member_id"])))

class TalentPicks(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        title = QLabel("Talent Picks — Top Performers / Skilled / Trained"); title.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(title)

        scope = QHBoxLayout(); lay.addLayout(scope)
        self.mgr = QComboBox(); self.mgr.addItem("Entire Org", None)
        for m in self.repo.members():
            self.mgr.addItem(m['name'], m['id'])
        self.scope_choice = QComboBox(); self.scope_choice.addItems(["Entire Pool", "Sub-Pool of Selected Mx"])
        scope.addWidget(QLabel("Scope:")); scope.addWidget(self.mgr); scope.addWidget(self.scope_choice)

        params = QHBoxLayout(); lay.addLayout(params)
        self.days = QSpinBox(); self.days.setRange(1, 365); self.days.setValue(30)
        self.top_perf = QSpinBox(); self.top_perf.setRange(1, 50); self.top_perf.setValue(5)
        self.top_skill = QSpinBox(); self.top_skill.setRange(1, 50); self.top_skill.setValue(5)
        self.top_train = QSpinBox(); self.top_train.setRange(1, 50); self.top_train.setValue(5)
        self.train_metric = QComboBox(); self.train_metric.addItems(["Spend", "Hours"])
        for w in (QLabel("Perf window (days)"), self.days,
                  QLabel("Top performers"), self.top_perf,
                  QLabel("Top skilled"), self.top_skill,
                  QLabel("Top trained"), self.top_train,
                  QLabel("By"), self.train_metric):
            params.addWidget(w)

        rowb = QHBoxLayout(); lay.addLayout(rowb)
        gen = QPushButton("Generate"); gen.clicked.connect(self.generate); rowb.addWidget(gen)
        exp = QPushButton("Export Markdown"); exp.clicked.connect(self.export_md); rowb.addWidget(exp)

        edit = QHBoxLayout(); lay.addLayout(edit)
        self.person = QComboBox(); [self.person.addItem(m['name'], m['id']) for m in self.repo.members()]
        self.skill = QDoubleSpinBox(); self.skill.setRange(0, 100); self.skill.setDecimals(1)
        self.thours = QDoubleSpinBox(); self.thours.setRange(0, 10000); self.thours.setDecimals(1)
        self.tspend = QDoubleSpinBox(); self.tspend.setRange(0, 1000000); self.tspend.setDecimals(2)
        savep = QPushButton("Save Talent Data"); savep.clicked.connect(self.save_person)
        for w in (QLabel("Member"), self.person, QLabel("Skill score"), self.skill, QLabel("Training hours"), self.thours, QLabel("Training spend"), self.tspend, savep):
            edit.addWidget(w)

        self.t1 = QTableWidget(0,3); self.t1.setHorizontalHeaderLabels(["Name","Role","Coins (window)"]); self.t1.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.t2 = QTableWidget(0,4); self.t2.setHorizontalHeaderLabels(["Name","Role","Skill score","Training (hrs)"]); self.t2.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.t3 = QTableWidget(0,4); self.t3.setHorizontalHeaderLabels(["Name","Role","Training spend","Training (hrs)"]); self.t3.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(QLabel("Top performers")); lay.addWidget(self.t1)
        lay.addWidget(QLabel("Top skilled")); lay.addWidget(self.t2)
        lay.addWidget(QLabel("Top trained")); lay.addWidget(self.t3)

        self.status = QLabel(""); lay.addWidget(self.status)

    def _resolve_scope_ids(self):
        mgr_id = self.mgr.currentData()
        if self.scope_choice.currentIndex() == 0 or mgr_id is None:
            return None
        return self.repo.team_recursive(mgr_id)

    def save_person(self):
        mid = self.person.currentData()
        self.repo.set_member_skill(mid, self.skill.value())
        self.repo.set_member_training(mid, hours=self.thours.value(), spend=self.tspend.value())
        QMessageBox.information(self, "Saved", "Skill/training updated.")

    def generate(self):
        mids = self._resolve_scope_ids()
        days = self.days.value()
        top_perf = self.repo.coins_leaderboard_scoped(mids, days=days, top=self.top_perf.value())
        top_skill = self.repo.top_skilled(mids, top=self.top_skill.value())
        top_trnd = self.repo.top_trained(mids, top=self.top_train.value(), by=("spend" if self.train_metric.currentIndex()==0 else "hours"))

        self.t1.setRowCount(0)
        for r in top_perf:
            i = self.t1.rowCount(); self.t1.insertRow(i)
            self.t1.setItem(i,0,QTableWidgetItem(r["name"])); self.t1.setItem(i,1,QTableWidgetItem("-"))
            self.t1.setItem(i,2,QTableWidgetItem(f"{r['coins']:.1f}"))

        self.t2.setRowCount(0)
        for r in top_skill:
            i = self.t2.rowCount(); self.t2.insertRow(i)
            self.t2.setItem(i,0,QTableWidgetItem(r["name"])); self.t2.setItem(i,1,QTableWidgetItem(r["role"] or "-"))
            self.t2.setItem(i,2,QTableWidgetItem(f"{r.get('skill_score',0):.1f}")); self.t2.setItem(i,3,QTableWidgetItem(f"{r.get('training_hours',0):.1f}"))

        self.t3.setRowCount(0)
        for r in top_trnd:
            i = self.t3.rowCount(); self.t3.insertRow(i)
            self.t3.setItem(i,0,QTableWidgetItem(r["name"])); self.t3.setItem(i,1,QTableWidgetItem(r["role"] or "-"))
            self.t3.setItem(i,2,QTableWidgetItem(f"{r.get('training_spend',0):.2f}")); self.t3.setItem(i,3,QTableWidgetItem(f"{r.get('training_hours',0):.1f}"))

        self.status.setText("Generated.")

    def export_md(self):
        mids = self._resolve_scope_ids()
        days = self.days.value()
        perf = self.repo.coins_leaderboard_scoped(mids, days=days, top=self.top_perf.value())
        skill = self.repo.top_skilled(mids, top=self.top_skill.value())
        trnd = self.repo.top_trained(mids, top=self.top_train.value(), by=("spend" if self.train_metric.currentIndex()==0 else "hours"))
        lines = [f"# Talent Picks (last {days} days)", "", "## Top performers"]
        for r in perf: lines.append(f"- {r['name']}: {r['coins']:.1f} coins")
        lines += ["", "## Top skilled"]
        for r in skill: lines.append(f"- {r['name']}: skill {r.get('skill_score',0):.1f}")
        lines += ["", "## Top trained"]
        for r in trnd: lines.append(f"- {r['name']}: spend {r.get('training_spend',0):.2f}; hours {r.get('training_hours',0):.1f}")
        p = os.path.join(EXPORT_DIR, f"talent_picks_{days}d_{datetime.date.today().isoformat()}.md")
        with open(p, "w", encoding="utf-8") as f: f.write("\n".join(lines))
        self.repo.log_event("talent.export", "Talent picks exported", p)
        QMessageBox.information(self, "Exported", f"Saved to:\n{p}")

class Delegations(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Delegations — Pre-authorized Mx Bypass"))
        f = QFormLayout()
        self.manager = QComboBox(); [self.manager.addItem(m['name'], m['id']) for m in self.repo.members()]
        self.delegate = QComboBox(); [self.delegate.addItem(m['name'], m['id']) for m in self.repo.members()]
        self.actions = QLineEdit(); self.actions.setPlaceholderText("Actions (comma-separated), e.g., bigbet.stage,task.approve")
        self.risk = QComboBox(); self.risk.addItems(["Low","Medium","High"])
        self.start = QLineEdit(); self.start.setPlaceholderText("Start ISO (or blank)")
        self.end = QLineEdit(); self.end.setPlaceholderText("End ISO (or blank)")
        self.dual = QComboBox(); self.dual.addItems(["No Dual Control","Require Dual Control"])
        self.notes = QLineEdit()
        f.addRow("Manager", self.manager); f.addRow("Delegate", self.delegate)
        f.addRow("Actions", self.actions); f.addRow("Risk max", self.risk)
        f.addRow("Start", self.start); f.addRow("End", self.end)
        f.addRow("Dual control", self.dual); f.addRow("Notes", self.notes)
        add = QPushButton("Add Delegation"); add.clicked.connect(self.add_del)
        lay.addLayout(f); lay.addWidget(add)
        self.table = QTableWidget(0, 8); self.table.setHorizontalHeaderLabels(["ID","Manager","Delegate","Actions","Risk","Start","End","Dual"]); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        rm = QPushButton("Revoke Selected"); rm.clicked.connect(self.revoke); lay.addWidget(rm)
        self.refresh()

    def refresh(self):
        rows = self.repo.delegations_active(manager_id=None)
        self.table.setRowCount(0); names = {m['id']: m['name'] for m in self.repo.members()}
        for d in rows:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(str(d['id'])))
            self.table.setItem(r,1,QTableWidgetItem(names.get(d['manager_id'],"?")))
            self.table.setItem(r,2,QTableWidgetItem(names.get(d['delegate_id'],"?")))
            self.table.setItem(r,3,QTableWidgetItem(", ".join(d.get('actions',[]))))
            self.table.setItem(r,4,QTableWidgetItem(d.get('risk_max',"")))
            self.table.setItem(r,5,QTableWidgetItem(d.get('start_at',"") or "-"))
            self.table.setItem(r,6,QTableWidgetItem(d.get('end_at',"") or "-"))
            self.table.setItem(r,7,QTableWidgetItem("Dual" if d.get('requires_dual') else "Single"))

    def add_del(self):
        mgr = self.manager.currentData(); dlg = self.delegate.currentData()
        acts = [a.strip() for a in self.actions.text().split(",") if a.strip()]
        risk = self.risk.currentText()
        start = self.start.text().strip() or None
        end = self.end.text().strip() or None
        dual = self.dual.currentIndex()==1
        self.repo.delegate_add(mgr, dlg, acts, risk, start, end, dual, self.notes.text().strip())
        self.refresh()

    def revoke(self):
        r = self.table.currentRow()
        if r < 0: QMessageBox.information(self,"Select","Pick a row."); return
        did = int(self.table.item(r,0).text())
        self.repo.delegate_revoke(did); self.refresh()

class OrgDigestView(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Org Digest — quick generator"))
        row = QHBoxLayout(); lay.addLayout(row)
        self.mgr = QComboBox(); self.mgr.addItem("All managers", None)
        for m in self.repo.members():
            self.mgr.addItem(m['name'], m['id'])
        self.days = QSpinBox(); self.days.setRange(1,90); self.days.setValue(14)
        row.addWidget(QLabel("Scope:")); row.addWidget(self.mgr); row.addWidget(QLabel("Days:")); row.addWidget(self.days)
        gen = QPushButton("Generate"); gen.clicked.connect(self.generate); lay.addWidget(gen)
        self.out = QTextEdit(); lay.addWidget(self.out)
        exp = QPushButton("Export Markdown"); exp.clicked.connect(self.export_md); lay.addWidget(exp)

    def generate(self):
        mid = self.mgr.currentData()
        md = self.repo.org_digest_for_manager(mid, days=self.days.value())
        self.out.setPlainText(md)

    def export_md(self):
        txt = self.out.toPlainText().strip()
        if not txt:
            QMessageBox.information(self,"Empty","Generate digest first."); return
        p = os.path.join(EXPORT_DIR, f"org_digest_{datetime.date.today().isoformat()}.md")
        with open(p,"w",encoding="utf-8") as f: f.write(txt)
        QMessageBox.information(self,"Exported", f"Saved to:\n{p}")

class ImportExport(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Quick seed — add a few members to try things out"))
        r = QHBoxLayout(); lay.addLayout(r)
        add = QPushButton("Add sample members"); add.clicked.connect(self.add_sample); r.addWidget(add)
        exp = QPushButton("Export DB (SQLite)"); exp.clicked.connect(self.export_db); r.addWidget(exp)

    def add_sample(self):
        names = [("Kumar","Manager",150.0,None),("Aadya","Manager",140.0,1),("Bala","Engineer",100.0,2),("Chitra","Engineer",100.0,2)]
        for i,(n,ro,hr,mid) in enumerate(names, start=1):
            x("INSERT INTO team_members(name,role,hourly_rate,manager_id) VALUES(?,?,?,?)", (n,ro,hr,mid))
        QMessageBox.information(self,"Seeded","Added sample members.")

    def export_db(self):
        dest, _ = QFileDialog.getSaveFileName(self, "Save DB copy", os.path.join(EXPORT_DIR, "manager.db"))
        if dest:
            with open(DB_PATH, "rb") as src, open(dest, "wb") as out:
                out.write(src.read())
            QMessageBox.information(self,"Exported", f"Saved to:\n{dest}")

class BenchView(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Bench — internal projects for bench capacity"))
        form = QFormLayout(); lay.addLayout(form)
        self.title = QLineEdit(); self.desc = QLineEdit()
        self.owner = QComboBox(); [self.owner.addItem(m['name'], m['id']) for m in self.repo.members()]
        form.addRow("Title", self.title); form.addRow("Description", self.desc); form.addRow("Owner", self.owner)
        add = QPushButton("Add Bench Project"); add.clicked.connect(self.add_proj); lay.addWidget(add)
        self.table = QTableWidget(0,5); self.table.setHorizontalHeaderLabels(["ID","Title","Owner","Status","Notes"]); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        row = QHBoxLayout(); lay.addLayout(row)
        self.notes = QLineEdit(); row.addWidget(self.notes)
        for st in ["todo","in_progress","done"]:
            b = QPushButton(f"Mark {st}"); b.clicked.connect(lambda _,s=st:self.mark(s)); row.addWidget(b)
        self.refresh()

    def add_proj(self):
        t = self.title.text().strip()
        if not t: QMessageBox.warning(self,"Missing","Title required"); return
        self.repo.bench_add(t, self.desc.text().strip(), self.owner.currentData())
        self.title.clear(); self.desc.clear(); self.refresh()

    def refresh(self):
        rows = q("SELECT b.id,b.title,coalesce(m.name,'-'),coalesce(b.status,'-'),coalesce(b.notes,'') FROM bench_projects b LEFT JOIN team_members m ON b.owner_id=m.id ORDER BY b.id DESC")
        self.table.setRowCount(0)
        for r in rows:
            i = self.table.rowCount(); self.table.insertRow(i)
            for c,v in enumerate(r):
                self.table.setItem(i,c,QTableWidgetItem(str(v)))

    def mark(self, status:str):
        r = self.table.currentRow()
        if r < 0: QMessageBox.information(self,"Select","Pick a project row."); return
        pid = int(self.table.item(r,0).text())
        self.repo.bench_update(pid, status, self.notes.text().strip())
        self.refresh()

class BigBetsView(QWidget):
    STAGES = ["Idea","G1","G2","Build","Scale","Sunset"]
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Big Bets — create & progress"))
        f = QFormLayout(); lay.addLayout(f)
        self.title = QLineEdit(); self.rationale = QLineEdit()
        self.owner = QComboBox(); [self.owner.addItem(m['name'], m['id']) for m in self.repo.members()]
        f.addRow("Title", self.title); f.addRow("Rationale", self.rationale); f.addRow("Owner", self.owner)
        add = QPushButton("Add Big Bet"); add.clicked.connect(self.add_bet); lay.addWidget(add)

        self.table = QTableWidget(0,5); self.table.setHorizontalHeaderLabels(["ID","Title","Owner","Stage","Notes"]); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)

        row = QHBoxLayout(); lay.addLayout(row)
        self.stage = QComboBox(); self.stage.addItems(self.STAGES)
        self.notes = QLineEdit(); self.notes.setPlaceholderText("Notes/evidence")
        row.addWidget(QLabel("Move to:")); row.addWidget(self.stage); row.addWidget(self.notes)
        mv = QPushButton("Move Stage"); mv.clicked.connect(self.move_stage); row.addWidget(mv)

        self.refresh()

    def add_bet(self):
        t = self.title.text().strip()
        if not t: QMessageBox.warning(self,"Missing","Title required"); return
        self.repo.big_bet_add(t, self.rationale.text().strip(), self.owner.currentData())
        self.title.clear(); self.rationale.clear(); self.refresh()

    def refresh(self):
        rows = q("SELECT b.id,b.title,coalesce(m.name,'-'),coalesce(b.stage,'Idea'),coalesce(b.notes,'') FROM big_bets b LEFT JOIN team_members m ON b.owner_id=m.id ORDER BY b.id DESC")
        self.table.setRowCount(0)
        for r in rows:
            i = self.table.rowCount(); self.table.insertRow(i)
            for c,v in enumerate(r):
                self.table.setItem(i,c,QTableWidgetItem(str(v)))

    def move_stage(self):
        r = self.table.currentRow()
        if r < 0: QMessageBox.information(self,"Select","Pick a big bet row."); return
        bid = int(self.table.item(r,0).text())
        self.repo.big_bet_stage(bid, self.stage.currentText(), self.notes.text().strip(), "")
        self.refresh()

class QDBView(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        head = QHBoxLayout(); lay.addLayout(head)
        self.cad = QComboBox(); self.cad.addItems(["Weekly","Bi-Weekly","Monthly"])
        head.addWidget(QLabel("Cadence:")); head.addWidget(self.cad)
        run = QPushButton("Render QDB"); run.clicked.connect(self.render); head.addWidget(run)
        self.out = QTextEdit(); lay.addWidget(self.out)

    def render(self):
        cad = self.cad.currentText()
        snap = self.repo.qdb_snapshot(cad)
        lines = [f"# QDB ({snap['cadence']}, last {snap['days']}d)", "", f"AHA Score: {snap['aha']}", f"Reds (burnout): {snap['reds_count']}", "", "## Top performers"]
        for b in snap["top_performers"]:
            lines.append(f"- {b['name']}: {b['coins']} coins")
        lines += ["", "## Worst resource gaps"]
        for n,s in snap["worst_resource"]:
            lines.append(f"- {n}: {s}")
        lines += ["", "## Worst plan drift"]
        for n,s in snap["worst_drift"]:
            lines.append(f"- {n}: {s}")
        self.out.setPlainText("\n".join(lines))

class ScratchPad(QWidget):
    PAD_PATH = os.path.join(APP_DIR, "scratchpad.md")
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Scratch-Pad — quick notes (local only)"))
        self.text = QTextEdit(); lay.addWidget(self.text)
        row = QHBoxLayout(); lay.addLayout(row)
        load = QPushButton("Load"); load.clicked.connect(self.load); row.addWidget(load)
        save = QPushButton("Save"); save.clicked.connect(self.save); row.addWidget(save)
        self.load()

    def load(self):
        if os.path.exists(self.PAD_PATH):
            with open(self.PAD_PATH, "r", encoding="utf-8") as f:
                self.text.setPlainText(f.read())
        else:
            self.text.setPlainText("# Scratch-Pad\n")

    def save(self):
        with open(self.PAD_PATH, "w", encoding="utf-8") as f:
            f.write(self.text.toPlainText())
        self.repo.log_event("scratch.save", "Scratch-Pad saved", {})
        QMessageBox.information(self,"Saved","Scratch-Pad saved.")

class GVAMap(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        head = QHBoxLayout(); lay.addLayout(head)
        self.days = QSpinBox(); self.days.setRange(7,90); self.days.setValue(30)
        head.addWidget(QLabel("Window (days):")); head.addWidget(self.days)
        run = QPushButton("Compute"); run.clicked.connect(self.render); head.addWidget(run)
        self.tm = QTableWidget(0,3); self.tm.setHorizontalHeaderLabels(["Member","GVA (0..1)","Member ID"]); self.tm.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.mgr = QTableWidget(0,3); self.mgr.setHorizontalHeaderLabels(["Manager","Team GVA (0..1)","Manager ID"]); self.mgr.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(QLabel("GVA — People")); lay.addWidget(self.tm)
        lay.addWidget(QLabel("GVA — Managers")); lay.addWidget(self.mgr)

    def render(self):
        days = self.days.value()
        mems = self.repo.members()
        self.tm.setRowCount(0)
        rows = []
        for m in mems:
            g = self.repo.gva_member(m["id"], days=days)
            rows.append((m["name"], g, m["id"]))
        rows.sort(key=lambda r: r[1], reverse=True)
        for name,g,mid in rows:
            i = self.tm.rowCount(); self.tm.insertRow(i)
            self.tm.setItem(i,0,QTableWidgetItem(name))
            self.tm.setItem(i,1,QTableWidgetItem(f"{g:.3f}"))
            self.tm.setItem(i,2,QTableWidgetItem(str(mid)))

        mgrs = [m for m in mems if self.repo.reports_of(m["id"])]
        self.mgr.setRowCount(0)
        mrows = []
        for m in mgrs:
            g = self.repo.gva_manager(m["id"], days=days)
            mrows.append((m["name"], g, m["id"]))
        mrows.sort(key=lambda r: r[1], reverse=True)
        for name,g,mid in mrows:
            i = self.mgr.rowCount(); self.mgr.insertRow(i)
            self.mgr.setItem(i,0,QTableWidgetItem(name))
            self.mgr.setItem(i,1,QTableWidgetItem(f"{g:.3f}"))
            self.mgr.setItem(i,2,QTableWidgetItem(str(mid)))

class MainWindow(QMainWindow):
    def __init__(self, repo:Repo):
        super().__init__()
        self.setWindowTitle("Manager² (Managersquare)")
        tabs = QTabWidget(); self.setCentralWidget(tabs)
        tabs.addTab(Dashboard(repo), "Dashboard")
        tabs.addTab(SettingsView(repo), "Settings")
        tabs.addTab(OrgDigestView(repo), "Org")
        tabs.addTab(BenchView(repo), "Bench")
        tabs.addTab(BigBetsView(repo), "Big Bets")
        tabs.addTab(GVAMap(repo), "GVA Map")
        tabs.addTab(QDBView(repo), "QDB")
        tabs.addTab(ScratchPad(repo), "Scratch-Pad")
        tabs.addTab(Incidents(repo), "Incidents")
        tabs.addTab(Rewards(repo), "Rewards")
        tabs.addTab(TalentPicks(repo), "Talent")
        tabs.addTab(Delegations(repo), "Delegations")
        tabs.addTab(ImportExport(repo), "Import/Export")

def main():
    db_init()
    repo = Repo()
    app = QApplication(sys.argv)
    win = MainWindow(repo); win.resize(1100, 720); win.show()
    sys.exit(app.exec())
    
if __name__ == "__main__":
    main()
