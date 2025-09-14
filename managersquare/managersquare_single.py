# Managersquare (Manager²) — Single-File PySide6 App (Pro) with Best-Practice Modules
# Run:
#   pip install PySide6
#   python managersquare_single.py
#
# Data is stored at: ~/.managersquare/manager.db
# Exports at:        ~/.managersquare/exports/
# -------------------------------------------------------------

from __future__ import annotations
import os, sys, sqlite3, csv, json, datetime, re, math
from typing import Any, Dict, List
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QListWidgetItem, QLineEdit, QComboBox,
    QMessageBox, QTableWidget, QTableWidgetItem, QSpinBox, QDoubleSpinBox,
    QTextEdit, QFormLayout, QFileDialog, QFrame, QDateTimeEdit, QHeaderView
)
from PySide6.QtCore import Qt, QDate, QDateTime
from PySide6.QtGui import QGuiApplication

APP_DIR    = os.path.expanduser("~/.managersquare")
DB_PATH    = os.path.join(APP_DIR, "manager.db")
EXPORT_DIR = os.path.join(APP_DIR, "exports")
os.makedirs(APP_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)

# -----------------------------
# Embedded data
# -----------------------------
NUDGES = [
    {"code":"psych_safety_check","title":"Psychological Safety Pulse","category":"Team Health","description":"Ask: What risk did you take this week? What did we learn?","reference":"Amy Edmondson — Psychological Safety"},
    {"code":"radical_candor_feedback","title":"Radical Candor Feedback","category":"Feedback","description":"Care personally; challenge directly. Share clear ask and next step.","reference":"Kim Scott — Radical Candor"},
    {"code":"daci_decision","title":"Decide with DACI","category":"Decision-Making","description":"Driver, Approver, Contributors, Informed — publish roles to prevent stalemates.","reference":"Atlassian Team Playbook"},
    {"code":"okr_weekly_sync","title":"Weekly OKR Sync","category":"Goals","description":"Update KR progress; surface blockers; adjust plan.","reference":"Measure What Matters"},
    {"code":"eisenhower_clean","title":"Eisenhower Clean-Up","category":"Focus","description":"Q1 Do now, Q2 Schedule, Q3 Delegate, Q4 Delete.","reference":"Eisenhower Matrix"},
    {"code":"one_on_one_flow","title":"1:1 Flow: Listen → Coach → Commit","category":"1:1","description":"Report’s agenda first; wins; blockers; growth; close with commitments.","reference":"Manager’s Path + Oxygen"},
    {"code":"meeting_cost_check","title":"Meeting Cost Check","category":"Meetings","description":"Estimate cost; if high and outcome unclear → async or smaller invite list.","reference":"Modern meeting hygiene"},
    {"code":"leverage_weekly","title":"Leverage Weekly Review","category":"Leverage","description":"Identify 3 leverage plays (automation, docs, training); stop/delegate; improve one system.","reference":"High Output Management"}
]

ONE_ON_ONE_TEMPLATE = """\
# 1:1 – ${member} (${date})
## Wins since last time
-
## Challenges / blockers
-
## Growth & learning
-
## Psychological safety pulse
- What risk did you take this week? What did we learn?
- Anything you hesitated to say?
## Feedback (Radical Candor)
- Manager → Report:
- Report → Manager:
## Commitments (SMART)
- [ ] ${commit1}
- [ ] ${commit2}
"""

MANAGER_README_TEMPLATE = """\
## How I work
- Communication preferences:
- Decision style:
- 1:1 rhythm and expectations:
## My promises to you
- Psychological safety: I welcome hard truths and experiments.
- Feedback: I'll care personally and challenge directly.
## What I expect
- Ownership, clarity before speed, visible progress on OKRs.
- Bring your agenda to 1:1s; tell me where I'm blocking you.
"""

# -----------------------------
# DB Schema & bootstrap
# -----------------------------
SCHEMA = """\
CREATE TABLE IF NOT EXISTS team_members(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT DEFAULT '',
    hourly_rate REAL DEFAULT 0.0
);
CREATE TABLE IF NOT EXISTS tasks(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    owner_id INTEGER,
    urgency INTEGER DEFAULT 0,
    importance INTEGER DEFAULT 1,
    status TEXT DEFAULT 'todo',
    due_date TEXT,
    quadrant INTEGER DEFAULT 2
);
CREATE TABLE IF NOT EXISTS objectives(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    owner_id INTEGER,
    start_date TEXT,
    end_date TEXT
);
CREATE TABLE IF NOT EXISTS key_results(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    objective_id INTEGER NOT NULL,
    description TEXT NOT NULL,
    target REAL DEFAULT 100.0,
    current REAL DEFAULT 0.0
);
CREATE TABLE IF NOT EXISTS one_on_one(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL,
    date_str TEXT NOT NULL,
    mood TEXT DEFAULT '',
    highlights TEXT DEFAULT '',
    blockers TEXT DEFAULT '',
    commitments TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS nudges(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    reference TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS applied_nudges(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nudge_id INTEGER,
    applied_at TEXT,
    note TEXT DEFAULT ''
);
-- New: incidents (crisis/escalation)
CREATE TABLE IF NOT EXISTS incidents(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    declared_at TEXT NOT NULL,
    resolved_at TEXT,
    driver TEXT,
    approver TEXT,
    summary TEXT DEFAULT '',
    lessons TEXT DEFAULT ''
);
-- New: bench projects
CREATE TABLE IF NOT EXISTS bench_projects(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    owner_id INTEGER,
    status TEXT DEFAULT 'backlog',
    impact_notes TEXT DEFAULT ''
);
-- New: big bets (giant leap)
CREATE TABLE IF NOT EXISTS big_bets(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    hypothesis TEXT DEFAULT '',
    owner_id INTEGER,
    stage TEXT DEFAULT 'Idea',
    expected_roi REAL DEFAULT 0.0,
    risk TEXT DEFAULT '',
    next_milestone TEXT
);
-- New: rendezvous (MoM)
CREATE TABLE IF NOT EXISTS rendezvous(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    title TEXT NOT NULL,
    participants TEXT DEFAULT '',
    agenda TEXT DEFAULT '',
    outcomes TEXT DEFAULT '',
    notes TEXT DEFAULT ''
);
-- New: permanent event log
CREATE TABLE IF NOT EXISTS event_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    actor TEXT DEFAULT 'system',
    event_type TEXT NOT NULL,
    title TEXT NOT NULL,
    detail TEXT DEFAULT '',
    meta TEXT DEFAULT '{}'
);
"""

def db_connect() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)

def db_init():
    conn = db_connect()
    cur = conn.cursor()
    cur.executescript(SCHEMA)
    conn.commit()
    # Migrations/backfills
    try:
        cur.execute("ALTER TABLE tasks ADD COLUMN objective_id INTEGER")
        conn.commit()
    except Exception:
        pass
    cur.execute("""
    CREATE TABLE IF NOT EXISTS skills(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL,
        skill TEXT NOT NULL,
        level INTEGER DEFAULT 2
    );""")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS team_health(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        week TEXT NOT NULL,
        item_code TEXT NOT NULL,
        score INTEGER NOT NULL
    );""")
    conn.commit()
    # Seeds
    if cur.execute("SELECT COUNT(*) FROM team_members").fetchone()[0] == 0:
        cur.executemany("INSERT INTO team_members(name, role, hourly_rate) VALUES(?,?,?)", [
            ("Alex Kumar", "Manager", 1500.0),
            ("Priya Sharma", "Senior Engineer", 1200.0),
            ("Rohit Verma", "Engineer", 900.0),
            ("Sara Iyer", "Designer", 1000.0),
        ])
    if cur.execute("SELECT COUNT(*) FROM nudges").fetchone()[0] == 0:
        cur.executemany("INSERT INTO nudges(code,title,category,description,reference) VALUES(?,?,?,?,?)",
                        [(n['code'], n['title'], n['category'], n['description'], n['reference']) for n in NUDGES])
    if cur.execute("SELECT COUNT(*) FROM skills").fetchone()[0] == 0:
        mids = [r[0] for r in cur.execute("SELECT id FROM team_members").fetchall()]
        rows = []
        for mid in mids:
            rows.extend([(mid,"Python",3),(mid,"Communication",4),(mid,"Planning",3)])
        cur.executemany("INSERT INTO skills(member_id,skill,level) VALUES(?,?,?)", rows)
    # Seed GVA default via skills as proxy
    cur.execute("""
    CREATE TABLE IF NOT EXISTS gva_map(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL,
        dimension TEXT NOT NULL,
        score REAL NOT NULL,
        UNIQUE(member_id, dimension)
    );""")
    dims = ["Delivery","Communication","Systems","Coaching","Innovation",
            "Resilience","Crisis Readiness","Opportunity Creation","Redeployability"]
    for (mid,) in cur.execute("SELECT id FROM team_members").fetchall():
        for d in dims:
            cur.execute("INSERT OR IGNORE INTO gva_map(member_id,dimension,score) VALUES(?,?,?)", (mid, d, 0.5))
    conn.commit()
    conn.close()

def q(sql:str, params:tuple=()):
    conn = db_connect(); cur = conn.cursor()
    cur.execute(sql, params); rows = cur.fetchall(); conn.close(); return rows

def x(sql:str, params:tuple=()):
    conn = db_connect(); cur = conn.cursor()
    cur.execute(sql, params); conn.commit(); lid = cur.lastrowid; conn.close(); return lid

def xm(sql:str, seq_params:list):
    conn = db_connect(); cur = conn.cursor()
    cur.executemany(sql, seq_params); conn.commit(); conn.close()

# -----------------------------
# Insights / helpers
# -----------------------------
def eisenhower_quadrant(urgency:int, importance:int) -> int:
    return (1 if urgency else 2) if importance else (3 if urgency else 4)

def burnout_risk_calc(tasks: List[Dict[str, Any]]) -> float:
    total = len(tasks) or 1
    q1 = [t for t in tasks if t.get('quadrant') == 1 and t.get('status') != 'done']
    overdue = [t for t in tasks if t.get('due_date') and t.get('status') != 'done']
    risk = (len(q1)*2 + len(overdue)) / (total*3) * 100
    return round(min(100, risk), 1)

def now_iso():
    return datetime.datetime.now().isoformat(timespec='seconds')

# -----------------------------
# Repo
# -----------------------------
class Repo:
    # Logging
    def log_event(self, event_type:str, title:str, detail:str="", meta:dict|None=None, actor:str="system"):
        x("INSERT INTO event_log(ts,actor,event_type,title,detail,meta) VALUES(?,?,?,?,?,?)",
          (now_iso(), actor, event_type, title, detail, json.dumps(meta or {})))

    # counts
    def count_tasks(self, quadrant=None):
        if quadrant:
            return q("SELECT COUNT(*) FROM tasks WHERE quadrant=?", (quadrant,))[0][0]
        return q("SELECT COUNT(*) FROM tasks")[0][0]

    def list_member_pairs(self):
        return q("SELECT id,name FROM team_members")

    def member_name(self, id_):
        if id_ is None: return None
        rows = q("SELECT name FROM team_members WHERE id=?", (id_,))
        return rows[0][0] if rows else None

    def all_tasks(self):
        rows = q("SELECT id,title,description,owner_id,urgency,importance,status,due_date,quadrant,COALESCE(objective_id,'') FROM tasks")
        keys = ["id","title","description","owner_id","urgency","importance","status","due_date","quadrant","objective_id"]
        return [dict(zip(keys,r)) for r in rows]

    def add_task(self, **kw):
        x("INSERT INTO tasks(title,description,owner_id,urgency,importance,status,due_date,quadrant,objective_id) VALUES(?,?,?,?,?,?,?,?,?)",
          (kw.get('title'), kw.get('description',''), kw.get('owner_id'), kw.get('urgency',0),
           kw.get('importance',1), kw.get('status','todo'), kw.get('due_date'), kw.get('quadrant',2), kw.get('objective_id')))
        self.log_event("task.add", kw.get('title',"task"), "Task created.")

    def auto_classify_all(self):
        rows = q("SELECT id, urgency, importance FROM tasks")
        updates = []
        for id_, urg, imp in rows:
            updates.append(((1 if urg else 2) if imp else (3 if urg else 4), id_))
        xm("UPDATE tasks SET quadrant=? WHERE id=?", updates)
        self.log_event("task.autoclassify", "Auto-classified tasks", f"{len(updates)} updated.")

    def burnout_risk(self):
        return burnout_risk_calc(self.all_tasks())

    # OKRs
    def all_objectives(self):
        rows = q("SELECT id,title,owner_id,start_date,end_date FROM objectives")
        keys = ["id","title","owner_id","start_date","end_date"]
        return [dict(zip(keys,r)) for r in rows]

    def add_objective(self, **kw):
        x("INSERT INTO objectives(title,owner_id,start_date,end_date) VALUES(?,?,?,?)",
          (kw.get('title'), kw.get('owner_id'), kw.get('start_date'), kw.get('end_date')))
        self.log_event("okr.add", kw.get('title',"objective"), "Objective added.")

    def key_results_for(self, objective_id):
        rows = q("SELECT id,objective_id,description,target,current FROM key_results WHERE objective_id=?", (objective_id,))
        keys = ["id","objective_id","description","target","current"]
        return [dict(zip(keys,r)) for r in rows]

    def link_q2_tasks_to_objective(self, objective_id:int):
        x("UPDATE tasks SET objective_id=? WHERE quadrant=2 AND (objective_id IS NULL OR objective_id='')", (objective_id,))
        self.log_event("okr.link", "Linked Q2 tasks to objective", meta={"objective_id":objective_id})

    # 1:1
    def add_one_on_one(self, member_id, date_str, mood, highlights, blockers, commitments):
        x("INSERT INTO one_on_one(member_id,date_str,mood,highlights,blockers,commitments) VALUES(?,?,?,?,?,?)",
          (member_id, date_str, mood, highlights, blockers, commitments))
        self.log_event("oneonone.save", f"1:1 saved for member {member_id}", meta={"date":date_str})

    # Nudges
    def all_nudges(self):
        rows = q("SELECT id,code,title,category,description,reference FROM nudges")
        keys = ["id","code","title","category","description","reference"]
        return [dict(zip(keys,r)) for r in rows]

    def apply_nudge(self, nudge_id, note=""):
        x("INSERT INTO applied_nudges(nudge_id, applied_at, note) VALUES(?,?,?)",
          (nudge_id, now_iso(), note))
        self.log_event("nudge.apply", f"Nudge {nudge_id} applied", note)

    # Members & skills (Coverage)
    def members(self):
        rows = q("SELECT id,name,role,hourly_rate FROM team_members")
        keys = ["id","name","role","hourly_rate"]
        return [dict(zip(keys,r)) for r in rows]

    def member_skills(self, member_id):
        rows = q("SELECT skill,level FROM skills WHERE member_id=?", (member_id,))
        return [{"skill": r[0], "level": r[1]} for r in rows]

    def set_skill(self, member_id, skill, level):
        try:
            x("INSERT INTO skills(member_id,skill,level) VALUES(?,?,?)", (member_id, skill, level))
        except Exception:
            x("UPDATE skills SET level=? WHERE member_id=? AND skill=?", (level, member_id, skill))
        self.log_event("coverage.set", f"Set {skill} for member {member_id}", meta={"level":level})

    def skills_all(self):
        return [r[0] for r in q("SELECT DISTINCT skill FROM skills ORDER BY skill")]

    # GVA map (+ added 4 dimensions for best practices)
    def gva_dimensions(self):
        return [r[0] for r in q("SELECT DISTINCT dimension FROM gva_map")]

    def gva_for_member(self, member_id):
        rows = q("SELECT dimension,score FROM gva_map WHERE member_id=?", (member_id,))
        return {r[0]: r[1] for r in rows}

    def set_gva(self, member_id, dimension, score):
        try:
            x("INSERT INTO gva_map(member_id,dimension,score) VALUES(?,?,?)", (member_id, dimension, score))
        except Exception:
            x("UPDATE gva_map SET score=? WHERE member_id=? AND dimension=?", (score, member_id, dimension))
        self.log_event("gva.set", f"GVA {dimension} updated", meta={"member_id":member_id,"score":score})

    def overall_gva(self, member_id):
        rows = q("SELECT avg(score) FROM gva_map WHERE member_id=?", (member_id,))
        return round(rows[0][0] or 0.0, 3)

    # Delegation assistant
    def current_load(self, member_id):
        rows = q("SELECT COUNT(*) FROM tasks WHERE owner_id=? AND status!='done'", (member_id,))
        return rows[0][0]

    def suggest_delegation(self, title_hint:str):
        hints = {
            "communication": 1 if re.search(r"(meet|sync|present|report)", title_hint, re.I) else 0,
            "planning": 1 if re.search(r"(plan|roadmap|strategy)", title_hint, re.I) else 0,
            "python": 1 if re.search(r"(python|data|script|automation)", title_hint, re.I) else 0
        }
        suggestions = []
        for m in self.members():
            skills = self.member_skills(m['id'])
            score = 0
            for s in skills:
                k = s['skill'].lower()
                if k in hints and hints[k]:
                    score += s['level']
            load = self.current_load(m['id'])
            gva = self.overall_gva(m['id'])
            score += (1.0 - min(1.0, load/10.0))*2 + gva*2
            suggestions.append({"member": m, "score": round(score,2), "load": load, "gva": gva})
        suggestions.sort(key=lambda x: x["score"], reverse=True)
        return suggestions[:5]

    # Health monitor
    def record_health(self, week:str, scores:dict):
        rows = [(week, k, int(v)) for k,v in scores.items()]
        xm("INSERT INTO team_health(week,item_code,score) VALUES(?,?,?)", rows)
        self.log_event("health.record", f"Team health {week}", meta=scores)

    def health_history(self, last_n=8):
        rows = q("SELECT week, item_code, avg(score) FROM team_health GROUP BY week,item_code ORDER BY week DESC")
        data = {}
        for w, item, val in rows:
            data.setdefault(w, {})[item] = val
        weeks = sorted(data.keys(), reverse=True)[:last_n]
        return [{ "week": w, **data[w]} for w in weeks]

    # Import/Export
    def export_tasks_csv(self, path:str):
        rows = q("SELECT id,title,description,owner_id,urgency,importance,status,due_date,quadrant,objective_id FROM tasks")
        headers = ["id","title","description","owner_id","urgency","importance","status","due_date","quadrant","objective_id"]
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(headers); w.writerows(rows)
        self.log_event("export.tasks", "Export tasks CSV", path)
        return path

    def import_tasks_csv(self, path:str):
        with open(path, newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            for row in r:
                x("INSERT INTO tasks(title,description,owner_id,urgency,importance,status,due_date,quadrant,objective_id) VALUES(?,?,?,?,?,?,?,?,?)",
                  (row.get('title'), row.get('description'), int(row['owner_id']) if row.get('owner_id') else None,
                   int(row.get('urgency',0)), int(row.get('importance',1)), row.get('status','todo'),
                   row.get('due_date'), int(row.get('quadrant',2)), int(row['objective_id']) if row.get('objective_id') else None))
        self.log_event("import.tasks", "Import tasks CSV", path)
        return True

    def export_manager_readme(self, manager_name:str, content:str):
        md = f"# Manager README — {manager_name}\n\n" + content
        path = os.path.join(EXPORT_DIR, f"manager_readme_{manager_name.replace(' ','_')}.md")
        with open(path, "w", encoding="utf-8") as f: f.write(md)
        self.log_event("export.readme", "Manager README exported", path)
        return path

    # Incidents (crisis / escalation)
    def incidents_all(self):
        rows = q("SELECT id,title,severity,status,declared_at,resolved_at,driver,approver,summary,lessons FROM incidents ORDER BY COALESCE(resolved_at, declared_at) DESC")
        keys = ["id","title","severity","status","declared_at","resolved_at","driver","approver","summary","lessons"]
        return [dict(zip(keys,r)) for r in rows]

    def incident_declare(self, title:str, severity:str, driver:str, approver:str):
        x("INSERT INTO incidents(title,severity,status,declared_at,driver,approver) VALUES(?,?,?,?,?,?)",
          (title, severity, "Open", now_iso(), driver, approver))
        self.log_event("incident.declare", title, meta={"severity":severity,"driver":driver,"approver":approver})

    def incident_resolve(self, incident_id:int, summary:str, lessons:str):
        x("UPDATE incidents SET status='Resolved', resolved_at=?, summary=?, lessons=? WHERE id=?",
          (now_iso(), summary, lessons, incident_id))
        self.log_event("incident.resolve", f"Incident {incident_id} resolved", summary)

    def incident_mttr(self, days:int=30):
        since = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec='seconds')
        rows = q("SELECT declared_at, resolved_at FROM incidents WHERE status='Resolved' AND declared_at>=?", (since,))
        durations = []
        for dec, res in rows:
            try:
                dt = datetime.datetime.fromisoformat(dec)
                rt = datetime.datetime.fromisoformat(res)
                durations.append((rt - dt).total_seconds()/3600.0)
            except Exception:
                pass
        return round(sum(durations)/len(durations), 2) if durations else None

    # Bench projects
    def bench_projects(self):
        rows = q("SELECT id,title,description,owner_id,status,impact_notes FROM bench_projects ORDER BY id DESC")
        keys = ["id","title","description","owner_id","status","impact_notes"]
        return [dict(zip(keys,r)) for r in rows]

    def bench_add(self, title, description, owner_id=None):
        x("INSERT INTO bench_projects(title,description,owner_id,status) VALUES(?,?,?,?)",
          (title, description, owner_id, "backlog"))
        self.log_event("bench.add", title, description)

    def bench_update(self, pid:int, status:str, impact_notes:str=""):
        x("UPDATE bench_projects SET status=?, impact_notes=? WHERE id=?", (status, impact_notes, pid))
        self.log_event("bench.update", f"Bench project {pid} -> {status}", impact_notes)

    # Big Bets
    def big_bets(self):
        rows = q("SELECT id,title,hypothesis,owner_id,stage,expected_roi,risk,next_milestone FROM big_bets ORDER BY id DESC")
        keys = ["id","title","hypothesis","owner_id","stage","expected_roi","risk","next_milestone"]
        return [dict(zip(keys,r)) for r in rows]

    def big_bet_add(self, title, hypothesis, owner_id=None, expected_roi=0.0):
        x("INSERT INTO big_bets(title,hypothesis,owner_id,stage,expected_roi) VALUES(?,?,?,?,?)",
          (title, hypothesis, owner_id, "Idea", expected_roi))
        self.log_event("bigbet.add", title, hypothesis)

    def big_bet_stage(self, bid:int, stage:str, risk:str="", next_milestone:str=""):
        x("UPDATE big_bets SET stage=?, risk=?, next_milestone=? WHERE id=?", (stage, risk, next_milestone, bid))
        self.log_event("bigbet.stage", f"Big Bet {bid} -> {stage}", risk, meta={"next":next_milestone})

    # Rendezvous (MoM)
    def rendezvous_all(self):
        rows = q("SELECT id,at,title,participants,agenda,outcomes,notes FROM rendezvous ORDER BY at DESC")
        keys = ["id","at","title","participants","agenda","outcomes","notes"]
        return [dict(zip(keys,r)) for r in rows]

    def rendezvous_add(self, at_iso:str, title:str, participants:str, agenda:str, outcomes:str, notes:str):
        x("INSERT INTO rendezvous(at,title,participants,agenda,outcomes,notes) VALUES(?,?,?,?,?,?)",
          (at_iso, title, participants, agenda, outcomes, notes))
        self.log_event("rdv.add", title, participants)

    # Exec QDB metrics
    def _iso_week(self, d:datetime.date):
        return d.strftime("%G-%V")

    def _last_week_labels(self, days:int):
        n_weeks = max(1, math.ceil(days/7))
        labels = []
        today = datetime.date.today()
        for i in range(n_weeks):
            dt = today - datetime.timedelta(days=7*i)
            labels.append(self._iso_week(dt))
        return list(dict.fromkeys(labels))

    def qdb_metrics(self, days:int=7) -> Dict[str, Any]:
        metrics = {}
        metrics["open_tasks"] = self.count_tasks()
        metrics["q1_tasks"] = self.count_tasks(quadrant=1)
        metrics["burnout_risk"] = self.burnout_risk()
        # Bench
        bench = []; members = self.members()
        for m in members:
            if self.current_load(m["id"]) == 0: bench.append(m["name"])
        metrics["bench_percent"] = round((len(bench)/max(1,len(members)))*100, 1)
        metrics["bench_names"] = bench[:8]
        # OKR
        objs = self.all_objectives()
        okr_progress = []
        for o in objs:
            krs = self.key_results_for(o["id"])
            if krs:
                okr_progress.append(sum(kr['current']/max(1,kr['target']) for kr in krs)/len(krs)*100)
        metrics["okr_objectives"] = len(objs)
        metrics["okr_avg_progress"] = round(sum(okr_progress)/len(okr_progress),1) if okr_progress else 0.0
        # Health
        weeks = self._last_week_labels(days)
        rows = q("SELECT week, item_code, avg(score) FROM team_health GROUP BY week,item_code ORDER BY week DESC")
        by_week = {}
        for w, code, avgv in rows:
            by_week.setdefault(w, {})[code] = avgv
        cur_vals = []
        for w in weeks:
            for v in by_week.get(w, {}).values():
                cur_vals.append(v)
        metrics["health_avg"] = round(sum(cur_vals)/len(cur_vals),1) if cur_vals else None
        prev_label = weeks[1] if len(weeks)>=2 else None
        prev_vals = list(by_week.get(prev_label, {}).values()) if prev_label else []
        prev_avg = sum(prev_vals)/len(prev_vals) if prev_vals else None
        metrics["health_delta_vs_prev"] = round((metrics["health_avg"] - prev_avg),1) if (metrics["health_avg"] is not None and prev_avg is not None) else None
        # Coverage proxy
        skills = q("SELECT DISTINCT skill FROM skills")
        covered = 0; total_sk = len(skills)
        for (sk,) in skills:
            c = q("SELECT COUNT(*) FROM skills WHERE skill=? AND level>=3", (sk,))[0][0]
            if c >= 2: covered += 1
        metrics["coverage_pct"] = round((covered/max(1,total_sk))*100,1) if total_sk else None
        # GVA avg
        gvas = [self.overall_gva(m["id"]) for m in members] if members else []
        metrics["gva_team_avg"] = round(sum(gvas)/len(gvas),2) if gvas else None
        # Nudges in period
        start = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec='seconds')
        cnt = q("SELECT COUNT(*) FROM applied_nudges WHERE applied_at>=?", (start,))[0][0]
        last5 = q("SELECT n.code, a.applied_at FROM applied_nudges a JOIN nudges n ON a.nudge_id=n.id WHERE a.applied_at>=? ORDER BY a.applied_at DESC LIMIT 5", (start,))
        metrics["nudges_applied"] = cnt
        metrics["nudges_recent"] = [{"code":c, "at":t} for c,t in last5]
        # Incidents & Big bets
        metrics["mttr_hours"] = self.incident_mttr(days=days)
        bb = self.big_bets()
        metrics["bigbets_count"] = len(bb)
        metrics["bigbets_gate2plus"] = sum(1 for b in bb if b["stage"] in ("G2","Build","Scale"))
        return metrics

# -----------------------------
# UI helpers
# -----------------------------
def pill(text:str) -> QWidget:
    w = QLabel(text)
    w.setStyleSheet('padding:6px 10px;border-radius:14px;background:#eef;')
    return w

def card(title:str, inner:QWidget) -> QWidget:
    box = QFrame()
    box.setFrameShape(QFrame.StyledPanel)
    layout = QVBoxLayout(box)
    head = QLabel(title)
    head.setStyleSheet('font-weight:600;margin-bottom:6px;')
    layout.addWidget(head)
    layout.addWidget(inner)
    return box

# -----------------------------
# Tabs
# -----------------------------
class Dashboard(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        t = QLabel("Manager² Dashboard"); t.setStyleSheet("font-size:22px;font-weight:600;"); lay.addWidget(t)
        row = QHBoxLayout(); lay.addLayout(row)
        row.addWidget(pill(f"Tasks: {self.repo.count_tasks()}"))
        row.addWidget(pill(f"Q1 Do Now: {self.repo.count_tasks(quadrant=1)}"))
        row.addWidget(pill(f"Burnout risk: {self.repo.burnout_risk()}%"))
        lay.addStretch(1)

class TaskBoard(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        h = QLabel("Eisenhower Task Board"); h.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(h)
        row = QHBoxLayout()
        self.title = QLineEdit(); self.title.setPlaceholderText("Quick add task title…")
        self.owner = QComboBox(); [self.owner.addItem(n, i) for (i,n) in self.repo.list_member_pairs()]
        self.urg = QComboBox(); self.urg.addItems(["Not Urgent","Urgent"])
        self.imp = QComboBox(); self.imp.addItems(["Not Important","Important"])
        btn = QPushButton("Add"); btn.clicked.connect(self.add_task)
        for w in (self.title,self.owner,self.urg,self.imp,btn): row.addWidget(w)
        lay.addLayout(row)
        cols = QHBoxLayout(); lay.addLayout(cols); self.lists = {}
        for qn,title in [(1,"Q1 Do"),(2,"Q2 Schedule"),(3,"Q3 Delegate"),(4,"Q4 Delete")]:
            lw = QListWidget(); lw.setObjectName(f"Q{qn}"); self.lists[qn]=lw; cols.addWidget(card(title, lw))
        self.refresh()

    def refresh(self):
        for lw in self.lists.values(): lw.clear()
        for t in self.repo.all_tasks():
            it = QListWidgetItem(f"{t['title']} • Owner:{self.repo.member_name(t['owner_id']) or '-'} • Due:{t['due_date'] or '-'} • Obj:{t.get('objective_id') or '-'}")
            it.setData(Qt.UserRole, t['id']); self.lists[t['quadrant']].addItem(it)

    def add_task(self):
        title = self.title.text().strip()
        if not title: QMessageBox.warning(self, "Empty", "Enter task title."); return
        owner_id = self.owner.currentData(); urg = 1 if self.urg.currentIndex()==1 else 0; imp = 1 if self.imp.currentIndex()==1 else 0
        qd = eisenhower_quadrant(urg, imp); self.repo.add_task(title=title, owner_id=owner_id, urgency=urg, importance=imp, quadrant=qd)
        self.title.clear(); self.refresh()

class OKRView(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        t = QLabel("OKRs — Objectives & Key Results"); t.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(t)
        row = QHBoxLayout()
        self.obj_title = QLineEdit(); self.obj_title.setPlaceholderText("New Objective title…")
        self.obj_owner = QComboBox(); [self.obj_owner.addItem(n,i) for (i,n) in self.repo.list_member_pairs()]
        btn_add = QPushButton("Add Objective"); btn_add.clicked.connect(self.add_objective)
        row.addWidget(self.obj_title); row.addWidget(self.obj_owner); row.addWidget(btn_add); lay.addLayout(row)
        self.table = QTableWidget(0, 5); self.table.setHorizontalHeaderLabels(["Objective","Owner","# KRs","Progress %","Link Tasks → Obj"]); lay.addWidget(self.table)
        self.refresh()

    def refresh(self):
        objs = self.repo.all_objectives(); self.table.setRowCount(0)
        for o in objs:
            krs = self.repo.key_results_for(o['id'])
            progress = int(sum(kr['current']/max(1,kr['target']) for kr in krs)/max(1,len(krs))*100) if krs else 0
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(o['title'])); self.table.setItem(r,1,QTableWidgetItem(self.repo.member_name(o['owner_id']) or "-"))
            self.table.setItem(r,2,QTableWidgetItem(str(len(krs)))); self.table.setItem(r,3,QTableWidgetItem(str(progress)))
            btn = QPushButton("Link Q2 tasks here"); btn.clicked.connect(lambda _, oid=o['id']: self.link_tasks(oid)); self.table.setCellWidget(r,4, btn)

    def add_objective(self):
        title = self.obj_title.text().strip(); 
        if not title: QMessageBox.warning(self, "Empty", "Enter objective title."); return
        owner_id = self.obj_owner.currentData(); self.repo.add_objective(title=title, owner_id=owner_id); self.obj_title.clear(); self.refresh()

    def link_tasks(self, objective_id:int):
        self.repo.link_q2_tasks_to_objective(objective_id); QMessageBox.information(self, "Linked", "Q2 tasks linked."); self.refresh()

class OneOnOne(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); t = QLabel("1:1 Journal"); t.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(t)
        row = QHBoxLayout(); lay.addLayout(row)
        self.member = QComboBox(); [self.member.addItem(n,i) for (i,n) in self.repo.list_member_pairs()]
        self.text = QTextEdit(); self.text.setPlaceholderText("Notes… Use the 'Template' button.")
        row.addWidget(self.member); lay.addWidget(self.text)
        actions = QHBoxLayout(); lay.addLayout(actions)
        tpl = QPushButton("Insert Template"); tpl.clicked.connect(self.insert_template); actions.addWidget(tpl)
        save = QPushButton("Save Note"); save.clicked.connect(self.save_note); actions.addWidget(save)

    def insert_template(self):
        from string import Template
        member = self.member.currentText(); today = QDate.currentDate().toString("yyyy-MM-dd")
        s = Template(ONE_ON_ONE_TEMPLATE).safe_substitute(member=member, date=today, commit1="", commit2=""); self.text.insertPlainText(s)

    def save_note(self):
        member_id = self.member.currentData()
        if not self.text.toPlainText().strip(): QMessageBox.information(self, "Empty", "Nothing to save."); return
        today = QDate.currentDate().toString("yyyy-MM-dd")
        self.repo.add_one_on_one(member_id, today, mood="", highlights="", blockers="", commitments=self.text.toPlainText())
        self.text.clear(); QMessageBox.information(self, "Saved", "1:1 note saved.")

class NudgeCenter(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); self.table = QTableWidget(0,4); self.table.setHorizontalHeaderLabels(["Title","Category","Description","Reference"]); lay.addWidget(self.table)
        btns = QHBoxLayout(); lay.addLayout(btns); apply_btn = QPushButton("Mark Nudge Applied"); apply_btn.clicked.connect(self.apply_nudge); btns.addWidget(apply_btn)
        self.refresh()

    def refresh(self):
        ns = self.repo.all_nudges(); self.table.setRowCount(0)
        for n in ns:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(n['title'])); self.table.setItem(r,1,QTableWidgetItem(n['category']))
            self.table.setItem(r,2,QTableWidgetItem(n['description'])); self.table.setItem(r,3,QTableWidgetItem(n['reference']))
            self.table.setVerticalHeaderItem(r, QTableWidgetItem(str(n['id'])))

    def apply_nudge(self):
        r = self.table.currentRow()
        if r < 0: QMessageBox.information(self, "Select", "Select a row."); return
        nid = int(self.table.verticalHeaderItem(r).text()); self.repo.apply_nudge(nid, note="applied via UI")
        QMessageBox.information(self, "Logged", "Nudge application logged.")

class CoachPanel(QWidget):
    GUIDES = {
        "Feedback (Radical Candor)": [
            "Start with Care Personally: acknowledge effort/context.",
            "Challenge Directly: say the observation and impact plainly.",
            "Invite dialogue: 'What am I missing?'",
            "Agree on a next step and date."
        ],
        "Delegation": [
            "Clarify outcome (Definition of Done).",
            "Explain constraints and context.",
            "Decide autonomy level (high/med/low).",
            "Set check‑in cadence; ask what support they need."
        ],
        "Difficult Conversation": [
            "State intent and desired relationship.",
            "Describe facts, then feelings, then effects.",
            "Ask their view; listen fully.",
            "Co‑create options; write down commitments."
        ],
        "Leverage Review (High Output Mgmt)": [
            "List 3 areas to create 10x leverage (automation, docs, training).",
            "What can you stop doing? What can be delegated?",
            "Which system/process will you improve this week?",
            "Communicate a 1‑to‑many update."
        ]
    }
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); t = QLabel("Coach Panel — Script Builder"); t.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(t)
        self.kind = QComboBox(); self.kind.addItems(list(self.GUIDES.keys())); lay.addWidget(self.kind)
        self.out = QTextEdit(); lay.addWidget(self.out); btn = QPushButton("Generate Script"); btn.clicked.connect(self.generate); lay.addWidget(btn)

    def generate(self):
        k = self.kind.currentText(); lines = self.GUIDES.get(k, []); now = QDateTime.currentDateTime().toString("yyyy-MM-dd hh:mm")
        script = f"[{k}] {now}\n" + "\n".join(f"{i+1}. {l}" for i,l in enumerate(lines)); self.out.setText(script)

class MeetingOptimizer(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); t = QLabel("Meeting Cost & Hygiene Checker"); t.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(t)
        form = QFormLayout()
        self.people = QSpinBox(); self.people.setRange(1,1000); self.people.setValue(6)
        self.minutes = QSpinBox(); self.minutes.setRange(5,480); self.minutes.setValue(30)
        self.rate = QDoubleSpinBox(); self.rate.setRange(0,100000); self.rate.setValue(1200.0); self.rate.setDecimals(2)
        form.addRow("People count", self.people); form.addRow("Duration (minutes)", self.minutes); form.addRow("Avg hourly rate (INR)", self.rate)
        lay.addLayout(form); self.output = QLabel(""); btn = QPushButton("Estimate Cost"); btn.clicked.connect(self.estimate); lay.addWidget(btn); lay.addWidget(self.output)

    def estimate(self):
        cost = self.people.value() * (self.minutes.value()/60.0) * self.rate.value()
        hygiene = "Consider async update or smaller group." if cost > 10000 else "Looks reasonable. Ensure agenda/outcomes."
        self.output.setText(f"Estimated cost: ₹{cost:,.0f} — {hygiene}")

class DelegationAssistant(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Delegation Assistant"))
        self.title = QLineEdit(); self.title.setPlaceholderText("Type task title or brief..."); lay.addWidget(self.title)
        btn = QPushButton("Suggest Owners"); btn.clicked.connect(self.suggest); lay.addWidget(btn)
        self.table = QTableWidget(0, 4); self.table.setHorizontalHeaderLabels(["Member","Score","Current Load","Overall GVA"]); lay.addWidget(self.table)

    def suggest(self):
        s = self.repo.suggest_delegation(self.title.text()); self.table.setRowCount(0)
        for rec in s:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(rec['member']['name'])); self.table.setItem(r,1,QTableWidgetItem(str(rec['score'])))
            self.table.setItem(r,2,QTableWidgetItem(str(rec['load']))); self.table.setItem(r,3,QTableWidgetItem(f"{rec['gva']:.2f}"))

class HealthMonitor(QWidget):
    ITEMS = [
        ("clarity","Work clarity"),("progress","Visible progress"),("safety","Psychological safety"),
        ("workload","Workload fairness"),("growth","Growth & learning"),("recognition","Recognition"),("alignment","Goal alignment")
    ]
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Team Health — weekly pulse (1..5)"))
        self.inputs = {}; form = QFormLayout()
        for code, label in self.ITEMS:
            s = QSpinBox(); s.setRange(1,5); s.setValue(4); self.inputs[code]=s; form.addRow(label, s)
        lay.addLayout(form); btn = QPushButton("Save this week's pulse"); btn.clicked.connect(self.save); lay.addWidget(btn)
        self.table = QTableWidget(0, len(self.ITEMS)+1); self.table.setHorizontalHeaderLabels(["Week"]+[lbl for _,lbl in self.ITEMS]); lay.addWidget(self.table); self.refresh()

    def save(self):
        week = QDate.currentDate().toString("yyyy-ww"); payload = { code: self.inputs[code].value() for code,_ in self.ITEMS }
        self.repo.record_health(week, payload); self.refresh()

    def refresh(self):
        rows = self.repo.health_history(8); self.table.setRowCount(0)
        for rec in rows:
            r = self.table.rowCount(); self.table.insertRow(r); self.table.setItem(r,0,QTableWidgetItem(rec['week']))
            for c,(code,_) in enumerate(self.ITEMS, start=1): self.table.setItem(r,c,QTableWidgetItem(str(int(rec.get(code,0)))))

class GVAMap(QWidget):
    DIMENSIONS = ["Delivery","Communication","Systems","Coaching","Innovation","Resilience","Crisis Readiness","Opportunity Creation","Redeployability"]
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); hdr = QLabel("GVA Map — Guaranteed Value Add (0..1)"); hdr.setStyleSheet("font-weight:600;"); lay.addWidget(hdr)
        row = QHBoxLayout(); lay.addLayout(row)
        self.member = QComboBox(); [self.member.addItem(m['name'], m['id']) for m in self.repo.members()]
        self.member.currentIndexChanged.connect(self.refresh); row.addWidget(self.member)
        self.table = QTableWidget(0, 2); self.table.setHorizontalHeaderLabels(["Dimension","Score (0..1)"]); lay.addWidget(self.table)
        self.btn = QPushButton("Save GVA"); self.btn.clicked.connect(self.save); lay.addWidget(self.btn)
        self.summary = QLabel("Overall GVA: 0.00"); lay.addWidget(self.summary); self.refresh()

    def refresh(self):
        mid = self.member.currentData(); gva = self.repo.gva_for_member(mid); self.table.setRowCount(0)
        for d in self.DIMENSIONS:
            r = self.table.rowCount(); self.table.insertRow(r); self.table.setItem(r,0,QTableWidgetItem(d))
            spin = QDoubleSpinBox(); spin.setRange(0.0,1.0); spin.setSingleStep(0.05); spin.setValue(float(gva.get(d,0.5))); self.table.setCellWidget(r,1,spin)
        ov = self.repo.overall_gva(mid); self.summary.setText(f"Overall GVA: {ov:.2f}")

    def save(self):
        mid = self.member.currentData()
        for r in range(self.table.rowCount()):
            d = self.table.item(r,0).text(); score = self.table.cellWidget(r,1).value(); self.repo.set_gva(mid, d, score)
        self.refresh()

# --- Best-practice modules ---
class Incidents(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Crisis / Escalation Management"))
        f = QFormLayout()
        self.title = QLineEdit(); self.sev = QComboBox(); self.sev.addItems(["SEV1","SEV2","SEV3"])
        self.driver = QLineEdit(); self.approver = QLineEdit()
        f.addRow("Title", self.title); f.addRow("Severity", self.sev); f.addRow("Driver", self.driver); f.addRow("Approver", self.approver)
        btn = QPushButton("Declare Incident"); btn.clicked.connect(self.declare); lay.addLayout(f); lay.addWidget(btn)
        self.table = QTableWidget(0, 8); self.table.setHorizontalHeaderLabels(["ID","Title","Sev","Status","Declared","Resolved","Driver","Approver"]); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        rbtn = QPushButton("Resolve Selected"); rbtn.clicked.connect(self.resolve); lay.addWidget(rbtn)
        self.mttr = QLabel("MTTR (30d): —"); lay.addWidget(self.mttr)
        self.refresh()

    def refresh(self):
        rows = self.repo.incidents_all(); self.table.setRowCount(0)
        for inc in rows:
            r = self.table.rowCount(); self.table.insertRow(r)
            for c, k in enumerate(["id","title","severity","status","declared_at","resolved_at","driver","approver"]):
                self.table.setItem(r,c,QTableWidgetItem(str(inc.get(k,""))))
        mttr = self.repo.incident_mttr(days=30); self.mttr.setText(f"MTTR (30d): {mttr} h" if mttr is not None else "MTTR (30d): —")

    def declare(self):
        t = self.title.text().strip()
        if not t: QMessageBox.information(self,"Empty","Enter title."); return
        self.repo.incident_declare(t, self.sev.currentText(), self.driver.text().strip(), self.approver.text().strip()); self.title.clear(); self.driver.clear(); self.approver.clear(); self.refresh()

    def resolve(self):
        r = self.table.currentRow()
        if r < 0: QMessageBox.information(self,"Select","Pick a row."); return
        inc_id = int(self.table.item(r,0).text())
        summary, lessons = "Resolved via Incidents tab.", "Add more automation."
        self.repo.incident_resolve(inc_id, summary, lessons); self.refresh()

class Coverage(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Skill Overlap / Absence Coverage"))
        row = QHBoxLayout(); lay.addLayout(row)
        self.member = QComboBox(); [self.member.addItem(m['name'], m['id']) for m in self.repo.members()]
        self.skill = QLineEdit(); self.skill.setPlaceholderText("Capability (e.g., Payments, On-call, Python)")
        self.level = QSpinBox(); self.level.setRange(1,5); self.level.setValue(3)
        add = QPushButton("Set Level"); add.clicked.connect(self.set_level)
        for w in (QLabel("Member:"), self.member, self.skill, QLabel("Level:"), self.level, add): row.addWidget(w)
        self.table = QTableWidget(0, 0); lay.addWidget(self.table)
        self.kpi = QLabel("Coverage (skills with ≥2 people @≥3): —"); lay.addWidget(self.kpi)
        self.refresh()

    def refresh(self):
        skills = self.repo.skills_all(); members = self.repo.members()
        self.table.setColumnCount(len(members)+1); self.table.setHorizontalHeaderLabels(["Skill"]+[m['name'] for m in members])
        self.table.setRowCount(len(skills))
        covered = 0
        for r,sk in enumerate(skills):
            self.table.setItem(r,0,QTableWidgetItem(sk))
            count = 0
            for c,m in enumerate(members, start=1):
                levels = { s["skill"]: s["level"] for s in self.repo.member_skills(m["id"]) }
                val = levels.get(sk, 0)
                self.table.setItem(r,c,QTableWidgetItem(str(val)))
                if val >= 3: count += 1
            if count >= 2: covered += 1
        total_sk = len(skills) or 1
        self.kpi.setText(f"Coverage (≥2 @≥3): {round(covered/total_sk*100,1)}% — {covered}/{total_sk}")

    def set_level(self):
        sk = self.skill.text().strip()
        if not sk: QMessageBox.information(self,"Empty","Enter capability."); return
        self.repo.set_skill(self.member.currentData(), sk, self.level.value()); self.refresh()

class Bench(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Bench Management"))
        row = QHBoxLayout(); lay.addLayout(row)
        self.title = QLineEdit(); self.title.setPlaceholderText("Bench project title")
        self.desc = QLineEdit(); self.desc.setPlaceholderText("Impact / force-multiplier")
        self.owner = QComboBox(); [self.owner.addItem(m['name'], m['id']) for m in self.repo.members()]
        add = QPushButton("Add"); add.clicked.connect(self.add_proj)
        for w in (self.title,self.desc,self.owner,add): row.addWidget(w)
        self.table = QTableWidget(0,6); self.table.setHorizontalHeaderLabels(["ID","Title","Owner","Status","Impact","Description"]); lay.addWidget(self.table)
        row2 = QHBoxLayout(); lay.addLayout(row2)
        self.status = QComboBox(); self.status.addItems(["backlog","active","done"])
        self.impact = QLineEdit(); self.impact.setPlaceholderText("Impact notes")
        upd = QPushButton("Update Selected"); upd.clicked.connect(self.update_sel)
        for w in (QLabel("Status→"), self.status, self.impact, upd): row2.addWidget(w)
        self.refresh()

    def refresh(self):
        rows = self.repo.bench_projects(); self.table.setRowCount(0)
        for p in rows:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(str(p["id"]))); self.table.setItem(r,1,QTableWidgetItem(p["title"]))
            self.table.setItem(r,2,QTableWidgetItem(self.repo.member_name(p["owner_id"]) or "-")); self.table.setItem(r,3,QTableWidgetItem(p["status"]))
            self.table.setItem(r,4,QTableWidgetItem(p["impact_notes"])); self.table.setItem(r,5,QTableWidgetItem(p["description"]))

    def add_proj(self):
        t = self.title.text().strip(); d = self.desc.text().strip()
        if not t: QMessageBox.information(self,"Empty","Enter title."); return
        self.repo.bench_add(t, d, self.owner.currentData()); self.title.clear(); self.desc.clear(); self.refresh()

    def update_sel(self):
        r = self.table.currentRow()
        if r < 0: QMessageBox.information(self,"Select","Pick a row."); return
        pid = int(self.table.item(r,0).text()); self.repo.bench_update(pid, self.status.currentText(), self.impact.text().strip()); self.refresh()

class BigBets(QWidget):
    STAGES = ["Idea","G1","G2","Build","Scale","Sunset"]
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Giant Leap — Big Bets Pipeline"))
        row = QHBoxLayout(); lay.addLayout(row)
        self.title = QLineEdit(); self.title.setPlaceholderText("Big bet title (10× hypothesis)")
        self.hyp = QLineEdit(); self.hyp.setPlaceholderText("Hypothesis / 10×")
        self.owner = QComboBox(); [self.owner.addItem(m['name'], m['id']) for m in self.repo.members()]
        self.roi = QDoubleSpinBox(); self.roi.setRange(0,1000); self.roi.setDecimals(1); self.roi.setValue(5.0)
        add = QPushButton("Add Idea"); add.clicked.connect(self.add_bet)
        for w in (self.title,self.hyp,self.owner,QLabel("ROI×"),self.roi,add): row.addWidget(w)
        self.table = QTableWidget(0,7); self.table.setHorizontalHeaderLabels(["ID","Title","Stage","Owner","ROI×","Risk","Next Milestone"]); lay.addWidget(self.table)
        row2 = QHBoxLayout(); lay.addLayout(row2)
        self.stage = QComboBox(); self.stage.addItems(self.STAGES)
        self.risk = QLineEdit(); self.risk.setPlaceholderText("Risks/assumptions")
        self.next = QLineEdit(); self.next.setPlaceholderText("Next milestone date")
        upd = QPushButton("Move Stage"); upd.clicked.connect(self.move_stage)
        for w in (QLabel("Stage→"), self.stage, self.risk, self.next, upd): row2.addWidget(w)
        self.refresh()

    def refresh(self):
        rows = self.repo.big_bets(); self.table.setRowCount(0)
        for b in rows:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(str(b["id"]))); self.table.setItem(r,1,QTableWidgetItem(b["title"]))
            self.table.setItem(r,2,QTableWidgetItem(b["stage"])); self.table.setItem(r,3,QTableWidgetItem(self.repo.member_name(b["owner_id"]) or "-"))
            self.table.setItem(r,4,QTableWidgetItem(str(b["expected_roi"]))); self.table.setItem(r,5,QTableWidgetItem(b.get("risk",""))); self.table.setItem(r,6,QTableWidgetItem(b.get("next_milestone","") or ""))

    def add_bet(self):
        t = self.title.text().strip(); h = self.hyp.text().strip()
        if not t: QMessageBox.information(self,"Empty","Enter title."); return
        self.repo.big_bet_add(t, h, self.owner.currentData(), self.roi.value()); self.title.clear(); self.hyp.clear(); self.refresh()

    def move_stage(self):
        r = self.table.currentRow()
        if r < 0: QMessageBox.information(self,"Select","Pick a row."); return
        bid = int(self.table.item(r,0).text()); self.repo.big_bet_stage(bid, self.stage.currentText(), self.risk.text().strip(), self.next.text().strip()); self.refresh()

class Rendezvous(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Rendezvous — Minutes of Meeting (MoM)"))
        f = QFormLayout()
        self.at = QDateTimeEdit(QDateTime.currentDateTime()); self.at.setCalendarPopup(True)
        self.title = QLineEdit(); self.part = QLineEdit(); self.agenda = QTextEdit(); self.outcomes = QTextEdit(); self.notes = QTextEdit()
        f.addRow("Date/Time", self.at); f.addRow("Title", self.title); f.addRow("Participants", self.part)
        f.addRow("Agenda", self.agenda); f.addRow("Outcomes", self.outcomes); f.addRow("Notes", self.notes); lay.addLayout(f)
        row = QHBoxLayout(); lay.addLayout(row)
        save = QPushButton("Save MoM"); save.clicked.connect(self.save); row.addWidget(save)
        export = QPushButton("Export Last to Markdown"); export.clicked.connect(self.export_last); row.addWidget(export)
        self.table = QTableWidget(0,4); self.table.setHorizontalHeaderLabels(["ID","When","Title","Participants"]); lay.addWidget(self.table)
        self.refresh()

    def refresh(self):
        rows = self.repo.rendezvous_all(); self.table.setRowCount(0)
        for rd in rows:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(str(rd["id"]))); self.table.setItem(r,1,QTableWidgetItem(rd["at"]))
            self.table.setItem(r,2,QTableWidgetItem(rd["title"])); self.table.setItem(r,3,QTableWidgetItem(rd["participants"]))

    def save(self):
        at_iso = self.at.dateTime().toString("yyyy-MM-dd hh:mm:ss")
        title = self.title.text().strip()
        if not title: QMessageBox.information(self,"Empty","Enter title."); return
        self.repo.rendezvous_add(at_iso, title, self.part.text().strip(), self.agenda.toPlainText(), self.outcomes.toPlainText(), self.notes.toPlainText())
        self.title.clear(); self.part.clear(); self.agenda.clear(); self.outcomes.clear(); self.notes.clear(); self.refresh()

    def export_last(self):
        rows = self.repo.rendezvous_all()
        if not rows: QMessageBox.information(self,"None","No records."); return
        rd = rows[0]
        md = f"""# MoM — {rd['title']} ({rd['at']})
**Participants:** {rd['participants']}

## Agenda
{rd['agenda']}

## Outcomes
{rd['outcomes']}

## Notes
{rd['notes']}
"""
        path = os.path.join(EXPORT_DIR, f"MoM_{rd['id']}_{rd['at'].replace(':','-')}.md")
        with open(path, "w", encoding="utf-8") as f: f.write(md)
        QMessageBox.information(self,"Exported", f"Saved to:\n{path}")

class ExecQDB(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self)
        title = QLabel("Executive Quick Dashboard (QDB) — 1‑page"); title.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(title)
        row = QHBoxLayout(); lay.addLayout(row)
        self.period = QComboBox(); self.period.addItems(["Weekly (7d)","Bi‑weekly (14d)","Monthly (30d)","Custom…"]); row.addWidget(QLabel("Time scale:")); row.addWidget(self.period)
        self.days = QSpinBox(); self.days.setRange(1,365); self.days.setValue(7); self.days.setEnabled(False); row.addWidget(QLabel("Days:")); row.addWidget(self.days)
        self.period.currentIndexChanged.connect(self._changed)
        btn = QPushButton("Generate QDB"); btn.clicked.connect(self.generate); lay.addWidget(btn)
        self.preview = QTextEdit(); self.preview.setPlaceholderText("QDB preview (Markdown)…"); lay.addWidget(self.preview)
        copy_btn = QPushButton("Copy to clipboard"); copy_btn.clicked.connect(self.copy_clip); lay.addWidget(copy_btn)
        export_btn = QPushButton("Export Markdown"); export_btn.clicked.connect(self.export_md); lay.addWidget(export_btn)
        self.status = QLabel(""); lay.addWidget(self.status)

    def _changed(self, idx:int):
        self.days.setEnabled(idx==3)
        if idx==0: self.days.setValue(7)
        elif idx==1: self.days.setValue(14)
        elif idx==2: self.days.setValue(30)

    def _resolve_days(self):
        idx = self.period.currentIndex()
        return self.days.value() if idx==3 else [7,14,30][idx]

    def _mk_md(self, m:Dict[str,Any], days:int):
        today = datetime.date.today().isoformat()
        lines = [
            f"# Executive Quick Dashboard — last {days} days (as of {today})",
            "",
            "## Headlines",
            f"- **Open tasks:** {m['open_tasks']}  • **Q1 Do‑now:** {m['q1_tasks']}  • **Burnout risk:** {m['burnout_risk']}%",
            f"- **Team GVA (avg):** {m.get('gva_team_avg','–')}  • **Coverage ≥2 (skills):** {m.get('coverage_pct','–')}%",
            f"- **Bench:** {m['bench_percent']}%  " + (f"({', '.join(m['bench_names'])})" if m['bench_names'] else ""),
            "",
            "## Incidents",
            f"- **MTTR (hours):** {m.get('mttr_hours','–')}",
            "",
            "## OKRs",
            f"- **Objectives:** {m['okr_objectives']}  • **Avg KR progress:** {m['okr_avg_progress']}%",
            "",
            "## Big Bets",
            f"- **Total:** {m.get('bigbets_count',0)}  • **Gate2+ count:** {m.get('bigbets_gate2plus',0)}",
            "",
            "## Team Health",
            f"- **Average (period):** {m['health_avg'] if m['health_avg'] is not None else '–'}" + (f"  • **Δ vs prev week:** {m['health_delta_vs_prev']:+.1f}" if m['health_delta_vs_prev'] is not None else ""),
            "",
            "## Nudges & Hygiene",
            f"- **Nudges applied in period:** {m['nudges_applied']}",
        ]
        if m['nudges_recent']:
            lines.append("  - Recent: " + ", ".join(f"{n['code']} ({n['at'][:10]})" for n in m['nudges_recent']))
        lines += ["", "_Auto‑generated from Managersquare_"]
        return "\n".join(lines)

    def generate(self):
        days = self._resolve_days(); m = self.repo.qdb_metrics(days=days); md = self._mk_md(m, days); self.preview.setPlainText(md); self.status.setText("Generated.")
        self.repo.log_event("qdb.generate", f"QDB generated ({days}d)", meta=m)

    def copy_clip(self):
        md = self.preview.toPlainText();
        if not md.strip(): QMessageBox.information(self, "Empty", "Generate first."); return
        QGuiApplication.clipboard().setText(md); self.status.setText("Copied to clipboard.")

    def export_md(self):
        md = self.preview.toPlainText();
        if not md.strip(): QMessageBox.information(self, "Empty", "Generate first."); return
        days = self._resolve_days(); today = datetime.date.today().isoformat()
        path = os.path.join(EXPORT_DIR, f"QDB_{days}d_{today}.md")
        with open(path, "w", encoding="utf-8") as f: f.write(md)
        self.status.setText(f"Saved: {path}"); QMessageBox.information(self, "Exported", f"Saved to:\n{path}")
        self.repo.log_event("qdb.export", "QDB exported", path)

class ImportExport(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Import/Export Tasks as CSV"))
        btn_e = QPushButton("Export Tasks → CSV"); btn_e.clicked.connect(self.export_csv); lay.addWidget(btn_e)
        btn_i = QPushButton("Import Tasks ← CSV"); btn_i.clicked.connect(self.import_csv); lay.addWidget(btn_i); self.status = QLabel(""); lay.addWidget(self.status)

    def export_csv(self):
        default = os.path.join(EXPORT_DIR, "tasks.csv")
        path, _ = QFileDialog.getSaveFileName(self, "Save CSV", default, "CSV Files (*.csv)")
        if not path: return
        p = self.repo.export_tasks_csv(path); self.status.setText(f"Exported: {p}"); QMessageBox.information(self, "Exported", f"Tasks CSV saved to:\n{p}")

    def import_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open CSV", "", "CSV Files (*.csv)")
        if not path: return
        self.repo.import_tasks_csv(path); self.status.setText("Import complete."); QMessageBox.information(self, "Imported", "Tasks imported.")

class Logs(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Permanent Event Logs"))
        self.table = QTableWidget(0,6); self.table.setHorizontalHeaderLabels(["TS","Type","Title","Detail","Actor","Meta"]); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        export = QPushButton("Export Logs → CSV"); export.clicked.connect(self.export_csv); lay.addWidget(export)
        self.refresh()

    def refresh(self):
        rows = q("SELECT ts,event_type,title,detail,actor,meta FROM event_log ORDER BY ts DESC")
        self.table.setRowCount(0)
        for ts, et, title, detail, actor, meta in rows:
            r = self.table.rowCount(); self.table.insertRow(r)
            for c, val in enumerate([ts,et,title,detail,actor,meta]):
                self.table.setItem(r,c,QTableWidgetItem(str(val)))

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save CSV", os.path.join(EXPORT_DIR,"event_log.csv"), "CSV Files (*.csv)")
        if not path: return
        rows = q("SELECT ts,event_type,title,detail,actor,meta FROM event_log ORDER BY ts DESC")
        with open(path,"w",newline="",encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["ts","event_type","title","detail","actor","meta"]); w.writerows(rows)
        QMessageBox.information(self,"Exported", f"Logs saved to:\n{path}")

class ManagerReadme(QWidget):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        lay = QVBoxLayout(self); lay.addWidget(QLabel("Manager README — set expectations proactively"))
        self.name = QLineEdit(); self.name.setPlaceholderText("Manager name"); lay.addWidget(self.name)
        self.body = QTextEdit(); self.body.setPlainText(MANAGER_README_TEMPLATE); lay.addWidget(self.body)
        btn = QPushButton("Export Markdown"); btn.clicked.connect(self.export_md); lay.addWidget(btn); self.out = QLabel(""); lay.addWidget(self.out)

    def export_md(self):
        name = self.name.text().strip() or "Manager"; path = self.repo.export_manager_readme(name, self.body.toPlainText())
        self.out.setText(f"Saved to: {path}"); QMessageBox.information(self, "Exported", f"README saved to:\n{path}")

# -----------------------------
# Main Window
# -----------------------------
class MainWindow(QMainWindow):
    def __init__(self, repo:Repo):
        super().__init__(); self.repo = repo
        self.setWindowTitle("Managersquare — Manager² (Pro)")
        self.resize(1280, 860)
        tabs = QTabWidget()
        tabs.addTab(Dashboard(repo), "Dashboard")
        tabs.addTab(TaskBoard(repo), "Tasks")
        tabs.addTab(OKRView(repo), "OKRs")
        tabs.addTab(OneOnOne(repo), "1:1")
        tabs.addTab(NudgeCenter(repo), "Nudges")
        tabs.addTab(CoachPanel(repo), "Coach")
        tabs.addTab(MeetingOptimizer(repo), "Meetings")
        tabs.addTab(DelegationAssistant(repo), "Delegate")
        tabs.addTab(HealthMonitor(repo), "Health")
        tabs.addTab(GVAMap(repo), "GVA Map")
        tabs.addTab(Coverage(repo), "Coverage")
        tabs.addTab(Incidents(repo), "Incidents")
        tabs.addTab(Bench(repo), "Bench")
        tabs.addTab(BigBets(repo), "Big Bets")
        tabs.addTab(Rendezvous(repo), "Rendezvous")
        tabs.addTab(ExecQDB(repo), "Exec QDB")
        tabs.addTab(ManagerReadme(repo), "Mgr README")
        tabs.addTab(ImportExport(repo), "Import/Export")
        tabs.addTab(Logs(repo), "Logs")
        self.setCentralWidget(tabs)

# -----------------------------
# Entrypoint
# -----------------------------
def main():
    db_init()
    app = QApplication(sys.argv)
    repo = Repo()
    win = MainWindow(repo); win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
