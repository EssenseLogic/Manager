
import json, sys
from PySide6.QtWidgets import QApplication
#from .core import storage
#from .ui.main_window import MainWindow


# --- allow running both as package and as a script ---
import os, sys
if __package__ in (None, ""):
    # running as script: add parent-of-package to sys.path
    sys.path.append(os.path.dirname(os.path.dirname(__file__)))
    from managersquare.core import storage
    from managersquare.ui.main_window import MainWindow
else:
    from .core import storage
    from .ui.main_window import MainWindow
# -----------------------------------------------------

class Repo:
    def __init__(self):
        """Initialize repository with enhanced management features."""
        from .core.hierarchy import HierarchyManager
        from .core.manager_development import ManagerDevelopmentManager
        from .core.cross_level_management import CrossLevelManager
        
        # Initialize enhanced management systems
        self.hierarchy_manager = HierarchyManager(storage)
        self.development_manager = ManagerDevelopmentManager(storage, self.hierarchy_manager)
        self.cross_level_manager = CrossLevelManager(storage, self.hierarchy_manager)
    
    # counts
    def count_tasks(self, quadrant=None):
        if quadrant:
            return storage.query("SELECT COUNT(*) FROM tasks WHERE quadrant=?", (quadrant,))[0][0]
        return storage.query("SELECT COUNT(*) FROM tasks")[0][0]

    def list_member_pairs(self):
        return storage.query("SELECT id,name FROM team_members")

    def member_name(self, id_):
        if id_ is None: return None
        rows = storage.query("SELECT name FROM team_members WHERE id=?", (id_,))
        return rows[0][0] if rows else None

    def all_tasks(self):
        rows = storage.query("SELECT id,title,description,owner_id,urgency,importance,status,due_date,quadrant,COALESCE(objective_id,'') FROM tasks")
        keys = ["id","title","description","owner_id","urgency","importance","status","due_date","quadrant","objective_id"]
        return [dict(zip(keys,r)) for r in rows]

    def add_task(self, **kw):
        storage.execute("INSERT INTO tasks(title,description,owner_id,urgency,importance,status,due_date,quadrant,objective_id) VALUES(?,?,?,?,?,?,?,?,?)",
                        (kw.get('title'), kw.get('description',''), kw.get('owner_id'), kw.get('urgency',0),
                         kw.get('importance',1), kw.get('status','todo'), kw.get('due_date'), kw.get('quadrant',2), kw.get('objective_id')))

    def auto_classify_all(self):
        rows = storage.query("SELECT id, urgency, importance FROM tasks")
        updates = []
        for id_, urg, imp in rows:
            q = (1 if urg else 2) if imp else (3 if urg else 4)
            updates.append((q, id_))
        storage.executemany("UPDATE tasks SET quadrant=? WHERE id=?", updates)

    def burnout_risk(self):
        from .core.insights import burnout_risk as br
        return br(self.all_tasks())

    # OKRs
    def all_objectives(self):
        rows = storage.query("SELECT id,title,owner_id,start_date,end_date FROM objectives")
        keys = ["id","title","owner_id","start_date","end_date"]
        return [dict(zip(keys,r)) for r in rows]

    def add_objective(self, **kw):
        storage.execute("INSERT INTO objectives(title,owner_id,start_date,end_date) VALUES(?,?,?,?)",
                        (kw.get('title'), kw.get('owner_id'), kw.get('start_date'), kw.get('end_date')))

    def key_results_for(self, objective_id):
        rows = storage.query("SELECT id,objective_id,description,target,current FROM key_results WHERE objective_id=?", (objective_id,))
        keys = ["id","objective_id","description","target","current"]
        return [dict(zip(keys,r)) for r in rows]

    def link_q2_tasks_to_objective(self, objective_id:int):
        storage.execute("UPDATE tasks SET objective_id=? WHERE quadrant=2 AND (objective_id IS NULL OR objective_id='')", (objective_id,))

    # 1:1
    def add_one_on_one(self, member_id, date_str, mood, highlights, blockers, commitments):
        storage.execute("INSERT INTO one_on_one(member_id,date_str,mood,highlights,blockers,commitments) VALUES(?,?,?,?,?,?)",
                        (member_id, date_str, mood, highlights, blockers, commitments))

    # Nudges
    def all_nudges(self):
        rows = storage.query("SELECT id,code,title,category,description,reference FROM nudges")
        keys = ["id","code","title","category","description","reference"]
        return [dict(zip(keys,r)) for r in rows]

    def apply_nudge(self, nudge_id, note=""):
        import datetime
        storage.execute("INSERT INTO applied_nudges(nudge_id, applied_at, note) VALUES(?,?,?)",
                        (nudge_id, datetime.datetime.now().isoformat(timespec='seconds'), note))

    # Members & skills
    def members(self):
        rows = storage.query("SELECT id,name,role,hourly_rate FROM team_members")
        keys = ["id","name","role","hourly_rate"]
        return [dict(zip(keys,r)) for r in rows]

    def member_skills(self, member_id):
        rows = storage.query("SELECT skill,level FROM skills WHERE member_id=?", (member_id,))
        return [{"skill": r[0], "level": r[1]} for r in rows]

    def set_skill(self, member_id, skill, level):
        try:
            storage.execute("INSERT INTO skills(member_id,skill,level) VALUES(?,?,?)", (member_id, skill, level))
        except Exception:
            storage.execute("UPDATE skills SET level=? WHERE member_id=? AND skill=?", (level, member_id, skill))

    # GVA map
    def gva_dimensions(self):
        return [r[0] for r in storage.query("SELECT DISTINCT dimension FROM gva_map")]

    def gva_for_member(self, member_id):
        rows = storage.query("SELECT dimension,score FROM gva_map WHERE member_id=?", (member_id,))
        return {r[0]: r[1] for r in rows}

    def set_gva(self, member_id, dimension, score):
        try:
            storage.execute("INSERT INTO gva_map(member_id,dimension,score) VALUES(?,?,?)", (member_id, dimension, score))
        except Exception:
            storage.execute("UPDATE gva_map SET score=? WHERE member_id=? AND dimension=?", (score, member_id, dimension))

    def overall_gva(self, member_id):
        rows = storage.query("SELECT avg(score) FROM gva_map WHERE member_id=?", (member_id,))
        return round(rows[0][0] or 0.0, 3)

    # Delegation assistant
    def current_load(self, member_id):
        rows = storage.query("SELECT COUNT(*) FROM tasks WHERE owner_id=? AND status!='done'", (member_id,))
        return rows[0][0]

    def suggest_delegation(self, title_hint:str):
        import re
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
        storage.executemany("INSERT INTO team_health(week,item_code,score) VALUES(?,?,?)", rows)

    def health_history(self, last_n=8):
        rows = storage.query("SELECT week, item_code, avg(score) FROM team_health GROUP BY week,item_code ORDER BY week DESC")
        data = {}
        for w, item, val in rows:
            data.setdefault(w, {})[item] = val
        weeks = sorted(data.keys(), reverse=True)[:last_n]
        return [{ "week": w, **data[w]} for w in weeks]

    # Import/Export
    def export_tasks_csv(self, path:str):
        import csv
        rows = storage.query("SELECT id,title,description,owner_id,urgency,importance,status,due_date,quadrant,objective_id FROM tasks")
        headers = ["id","title","description","owner_id","urgency","importance","status","due_date","quadrant","objective_id"]
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(headers); w.writerows(rows)
        return path

    def import_tasks_csv(self, path:str):
        import csv
        with open(path, newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            for row in r:
                storage.execute("INSERT INTO tasks(title,description,owner_id,urgency,importance,status,due_date,quadrant,objective_id) VALUES(?,?,?,?,?,?,?,?,?)",
                                (row.get('title'), row.get('description'), int(row['owner_id']) if row.get('owner_id') else None,
                                 int(row.get('urgency',0)), int(row.get('importance',1)), row.get('status','todo'),
                                 row.get('due_date'), int(row.get('quadrant',2)), int(row['objective_id']) if row.get('objective_id') else None))
        return True

    # Manager README export
    def export_manager_readme(self, manager_name:str, content:str):
        md = f"# Manager README — {manager_name}\n\n" + content
        path = storage.export_markdown(f"manager_readme_{manager_name.replace(' ','_')}.md", md)
        return path

    # Enhanced Management Features
    
    # Hierarchy Management
    def add_manager_to_hierarchy(self, member_id: int, manager_id: Optional[int], level: int) -> bool:
        """Add a manager to the organizational hierarchy."""
        from .core.hierarchy import ManagementLevel
        return self.hierarchy_manager.add_manager(member_id, manager_id, ManagementLevel(level))
    
    def get_organizational_chart(self, root_id: Optional[int] = None) -> Dict:
        """Get the complete organizational chart."""
        return self.hierarchy_manager.get_org_chart(root_id)
    
    def get_management_chain(self, member_id: int) -> List[Dict]:
        """Get the complete management chain for a member."""
        return self.hierarchy_manager.get_management_chain(member_id)
    
    def get_team_recursive(self, manager_id: int) -> List[int]:
        """Get all team members under a manager (recursive, all levels)."""
        return self.hierarchy_manager.get_team_recursive(manager_id)
    
    def calculate_management_metrics(self, manager_id: int) -> Dict:
        """Calculate comprehensive management metrics for a manager."""
        metrics = self.hierarchy_manager.calculate_management_metrics(manager_id)
        return {
            'manager_id': metrics.manager_id,
            'level': metrics.level.name,
            'span_of_control': metrics.span_of_control,
            'team_size_total': metrics.team_size_total,
            'management_effectiveness_score': metrics.management_effectiveness_score,
            'delegation_ratio': metrics.delegation_ratio,
            'team_productivity_score': metrics.team_productivity_score,
            'manager_burnout_risk': metrics.manager_burnout_risk,
            'development_needs': metrics.development_needs
        }
    
    # Manager Development
    def create_manager_assessment(self, manager_id: int, assessor_id: int, 
                                 skills: Dict[str, float], strengths: List[str],
                                 improvement_areas: List[str], overall_rating: float,
                                 comments: str = "") -> int:
        """Create a manager skill assessment."""
        from .core.manager_development import DevelopmentArea
        
        # Convert string keys to DevelopmentArea enums
        skills_enum = {DevelopmentArea(skill): rating for skill, rating in skills.items()}
        strengths_enum = [DevelopmentArea(area) for area in strengths]
        improvement_areas_enum = [DevelopmentArea(area) for area in improvement_areas]
        
        return self.development_manager.create_manager_assessment(
            manager_id, assessor_id, skills_enum, strengths_enum, 
            improvement_areas_enum, overall_rating, comments
        )
    
    def get_manager_development_summary(self, manager_id: int) -> Dict:
        """Get comprehensive development summary for a manager."""
        return self.development_manager.get_manager_development_summary(manager_id)
    
    def create_development_goal(self, manager_id: int, area: str, current_level: float,
                               target_level: float, description: str, activities: List[str],
                               success_criteria: List[str], mentor_id: Optional[int],
                               start_date: str, target_date: str) -> int:
        """Create a development goal for a manager."""
        from .core.manager_development import DevelopmentArea
        return self.development_manager.create_development_goal(
            manager_id, DevelopmentArea(area), current_level, target_level,
            description, activities, success_criteria, mentor_id, start_date, target_date
        )
    
    def get_development_goals(self, manager_id: int, status: Optional[str] = None) -> List[Dict]:
        """Get development goals for a manager."""
        from .core.manager_development import DevelopmentStatus
        status_enum = DevelopmentStatus(status) if status else None
        
        goals = self.development_manager.get_development_goals(manager_id, status_enum)
        return [{
            'id': goal.id,
            'manager_id': goal.manager_id,
            'area': goal.area.value,
            'current_level': goal.current_level,
            'target_level': goal.target_level,
            'description': goal.description,
            'activities': goal.activities,
            'success_criteria': goal.success_criteria,
            'mentor_id': goal.mentor_id,
            'start_date': goal.start_date,
            'target_date': goal.target_date,
            'status': goal.status.value
        } for goal in goals]
    
    # Cross-Level Management
    def create_cascading_okr(self, parent_okr_id: int, child_okr_id: int,
                           cascading_type: str, alignment_strength: float,
                           created_by: int) -> int:
        """Create a cascading OKR relationship."""
        from .core.cross_level_management import CascadingType
        return self.cross_level_manager.create_cascading_okr(
            parent_okr_id, child_okr_id, CascadingType(cascading_type), 
            alignment_strength, created_by
        )
    
    def get_okr_hierarchy(self, root_okr_id: int) -> Dict:
        """Get the complete OKR hierarchy starting from a root OKR."""
        return self.cross_level_manager.get_okr_hierarchy(root_okr_id)
    
    def generate_organizational_report(self, report_type: str, generated_by: int,
                                     scope: str, level_filter: Optional[int] = None) -> int:
        """Generate an organizational-wide report."""
        return self.cross_level_manager.generate_organizational_report(
            report_type, generated_by, scope, level_filter
        )
    
    def create_cross_level_delegation(self, from_manager_id: int, to_manager_id: int,
                                    delegation_type: str, authority_level: str,
                                    scope: List[str], conditions: List[str],
                                    start_date: str, end_date: Optional[str] = None,
                                    notes: str = "") -> int:
        """Create a cross-level delegation."""
        return self.cross_level_manager.create_cross_level_delegation(
            from_manager_id, to_manager_id, delegation_type, authority_level,
            scope, conditions, start_date, end_date, notes
        )
    
    def get_active_delegations(self, manager_id: int, direction: str = "both") -> List[Dict]:
        """Get active delegations for a manager."""
        delegations = self.cross_level_manager.get_active_delegations(manager_id, direction)
        return [{
            'id': del_.id,
            'from_manager_id': del_.from_manager_id,
            'to_manager_id': del_.to_manager_id,
            'delegation_type': del_.delegation_type,
            'authority_level': del_.authority_level,
            'scope': del_.scope,
            'conditions': del_.conditions,
            'start_date': del_.start_date,
            'end_date': del_.end_date,
            'status': del_.status
        } for del_ in delegations]

def _seed_nudges():
    import pkgutil
    data = pkgutil.get_data('managersquare', 'data/nudges.json').decode('utf-8')
    return json.loads(data)

def main():
    storage.init_db(_seed_nudges())
    app = QApplication(sys.argv)
    repo = Repo()
    win = MainWindow(repo); win.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    main()
