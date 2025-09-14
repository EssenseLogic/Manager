"""
Manager development and career progression management.
Handles manager-as-employee development, mentoring, and growth tracking.
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import json
from .logger import get_logger
from .exceptions import ValidationError, TeamMemberError
from .hierarchy import ManagementLevel

logger = get_logger(__name__)

class DevelopmentArea(Enum):
    """Manager development areas."""
    LEADERSHIP = "Leadership"
    COMMUNICATION = "Communication"
    STRATEGIC_THINKING = "Strategic Thinking"
    TEAM_BUILDING = "Team Building"
    DECISION_MAKING = "Decision Making"
    CONFLICT_RESOLUTION = "Conflict Resolution"
    PERFORMANCE_MANAGEMENT = "Performance Management"
    DELEGATION = "Delegation"
    COACHING = "Coaching"
    CHANGE_MANAGEMENT = "Change Management"

class DevelopmentStatus(Enum):
    """Development plan status."""
    PLANNED = "Planned"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    ON_HOLD = "On Hold"
    CANCELLED = "Cancelled"

@dataclass
class DevelopmentGoal:
    """Individual development goal for a manager."""
    id: int
    manager_id: int
    area: DevelopmentArea
    current_level: float  # 0-1 scale
    target_level: float   # 0-1 scale
    description: str
    activities: List[str]
    success_criteria: List[str]
    mentor_id: Optional[int]
    start_date: str
    target_date: str
    status: DevelopmentStatus
    progress_notes: List[str]
    created_at: str
    updated_at: str

@dataclass
class ManagerAssessment:
    """Manager skill assessment."""
    manager_id: int
    assessment_date: str
    assessor_id: int  # Who conducted the assessment
    skills: Dict[DevelopmentArea, float]  # Skill level 0-1
    strengths: List[DevelopmentArea]
    improvement_areas: List[DevelopmentArea]
    overall_rating: float
    comments: str

class ManagerDevelopmentManager:
    """Manages manager development and career progression."""
    
    def __init__(self, storage, hierarchy_manager):
        self.storage = storage
        self.hierarchy_manager = hierarchy_manager
        self._init_development_tables()
    
    def _init_development_tables(self):
        """Initialize manager development tables."""
        schema = """
        CREATE TABLE IF NOT EXISTS manager_assessments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            manager_id INTEGER NOT NULL,
            assessment_date TEXT NOT NULL,
            assessor_id INTEGER NOT NULL,
            skills_json TEXT NOT NULL,
            strengths_json TEXT NOT NULL,
            improvement_areas_json TEXT NOT NULL,
            overall_rating REAL NOT NULL,
            comments TEXT DEFAULT '',
            created_at TEXT,
            FOREIGN KEY (manager_id) REFERENCES team_members(id),
            FOREIGN KEY (assessor_id) REFERENCES team_members(id)
        );
        
        CREATE TABLE IF NOT EXISTS development_goals(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            manager_id INTEGER NOT NULL,
            area TEXT NOT NULL,
            current_level REAL NOT NULL,
            target_level REAL NOT NULL,
            description TEXT NOT NULL,
            activities_json TEXT DEFAULT '[]',
            success_criteria_json TEXT DEFAULT '[]',
            mentor_id INTEGER,
            start_date TEXT NOT NULL,
            target_date TEXT NOT NULL,
            status TEXT DEFAULT 'Planned',
            progress_notes_json TEXT DEFAULT '[]',
            created_at TEXT,
            updated_at TEXT,
            FOREIGN KEY (manager_id) REFERENCES team_members(id),
            FOREIGN KEY (mentor_id) REFERENCES team_members(id)
        );
        
        CREATE TABLE IF NOT EXISTS mentoring_relationships(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mentor_id INTEGER NOT NULL,
            mentee_id INTEGER NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT,
            focus_areas_json TEXT DEFAULT '[]',
            meeting_frequency TEXT DEFAULT 'Monthly',
            status TEXT DEFAULT 'Active',
            notes TEXT DEFAULT '',
            created_at TEXT,
            FOREIGN KEY (mentor_id) REFERENCES team_members(id),
            FOREIGN KEY (mentee_id) REFERENCES team_members(id)
        );
        
        CREATE TABLE IF NOT EXISTS manager_training(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            manager_id INTEGER NOT NULL,
            training_name TEXT NOT NULL,
            training_type TEXT NOT NULL,
            provider TEXT,
            start_date TEXT,
            completion_date TEXT,
            status TEXT DEFAULT 'Planned',
            cost REAL DEFAULT 0.0,
            rating REAL DEFAULT 0.0,
            feedback TEXT DEFAULT '',
            certificate_url TEXT,
            created_at TEXT,
            FOREIGN KEY (manager_id) REFERENCES team_members(id)
        );
        """
        
        try:
            from .storage import execute
            execute(schema)
            logger.info("Manager development tables initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize development tables: {e}")
            raise
    
    def create_manager_assessment(self, manager_id: int, assessor_id: int, 
                                 skills: Dict[DevelopmentArea, float],
                                 strengths: List[DevelopmentArea],
                                 improvement_areas: List[DevelopmentArea],
                                 overall_rating: float, comments: str = "") -> int:
        """Create a new manager assessment."""
        try:
            from .storage import execute, query
            
            # Validate manager and assessor exist
            manager_check = query("SELECT id FROM team_members WHERE id = ?", (manager_id,))
            if not manager_check:
                raise TeamMemberError(f"Manager {manager_id} not found", member_id=str(manager_id))
            
            assessor_check = query("SELECT id FROM team_members WHERE id = ?", (assessor_id,))
            if not assessor_check:
                raise TeamMemberError(f"Assessor {assessor_id} not found", member_id=str(assessor_id))
            
            # Validate rating
            if not 0 <= overall_rating <= 1:
                raise ValidationError("Overall rating must be between 0 and 1", field="overall_rating")
            
            # Store assessment
            assessment_id = execute("""
                INSERT INTO manager_assessments 
                (manager_id, assessment_date, assessor_id, skills_json, strengths_json, 
                 improvement_areas_json, overall_rating, comments, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                manager_id, datetime.now().isoformat(), assessor_id,
                json.dumps({area.value: level for area, level in skills.items()}),
                json.dumps([area.value for area in strengths]),
                json.dumps([area.value for area in improvement_areas]),
                overall_rating, comments, datetime.now().isoformat()
            ))
            
            logger.info(f"Created assessment {assessment_id} for manager {manager_id}")
            return assessment_id
            
        except Exception as e:
            logger.error(f"Failed to create assessment for manager {manager_id}: {e}")
            raise
    
    def get_latest_assessment(self, manager_id: int) -> Optional[ManagerAssessment]:
        """Get the latest assessment for a manager."""
        try:
            from .storage import query
            
            data = query("""
                SELECT manager_id, assessment_date, assessor_id, skills_json,
                       strengths_json, improvement_areas_json, overall_rating, comments
                FROM manager_assessments 
                WHERE manager_id = ? 
                ORDER BY assessment_date DESC 
                LIMIT 1
            """, (manager_id,))
            
            if not data:
                return None
            
            row = data[0]
            skills_data = json.loads(row[3])
            skills = {DevelopmentArea(area): level for area, level in skills_data.items()}
            
            return ManagerAssessment(
                manager_id=row[0],
                assessment_date=row[1],
                assessor_id=row[2],
                skills=skills,
                strengths=[DevelopmentArea(area) for area in json.loads(row[4])],
                improvement_areas=[DevelopmentArea(area) for area in json.loads(row[5])],
                overall_rating=row[6],
                comments=row[7]
            )
            
        except Exception as e:
            logger.error(f"Failed to get latest assessment for manager {manager_id}: {e}")
            return None
    
    def create_development_goal(self, manager_id: int, area: DevelopmentArea,
                               current_level: float, target_level: float,
                               description: str, activities: List[str],
                               success_criteria: List[str], mentor_id: Optional[int],
                               start_date: str, target_date: str) -> int:
        """Create a development goal for a manager."""
        try:
            from .storage import execute
            
            # Validate levels
            if not 0 <= current_level <= 1:
                raise ValidationError("Current level must be between 0 and 1", field="current_level")
            if not 0 <= target_level <= 1:
                raise ValidationError("Target level must be between 0 and 1", field="target_level")
            if target_level <= current_level:
                raise ValidationError("Target level must be higher than current level", field="target_level")
            
            # Validate dates
            start_dt = datetime.fromisoformat(start_date)
            target_dt = datetime.fromisoformat(target_date)
            if target_dt <= start_dt:
                raise ValidationError("Target date must be after start date", field="target_date")
            
            goal_id = execute("""
                INSERT INTO development_goals 
                (manager_id, area, current_level, target_level, description,
                 activities_json, success_criteria_json, mentor_id, start_date, 
                 target_date, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                manager_id, area.value, current_level, target_level, description,
                json.dumps(activities), json.dumps(success_criteria), mentor_id,
                start_date, target_date, datetime.now().isoformat(), datetime.now().isoformat()
            ))
            
            logger.info(f"Created development goal {goal_id} for manager {manager_id}")
            return goal_id
            
        except Exception as e:
            logger.error(f"Failed to create development goal for manager {manager_id}: {e}")
            raise
    
    def get_development_goals(self, manager_id: int, status: Optional[DevelopmentStatus] = None) -> List[DevelopmentGoal]:
        """Get development goals for a manager."""
        try:
            from .storage import query
            
            sql = """
                SELECT id, manager_id, area, current_level, target_level, description,
                       activities_json, success_criteria_json, mentor_id, start_date,
                       target_date, status, progress_notes_json, created_at, updated_at
                FROM development_goals 
                WHERE manager_id = ?
            """
            params = [manager_id]
            
            if status:
                sql += " AND status = ?"
                params.append(status.value)
            
            sql += " ORDER BY created_at DESC"
            
            data = query(sql, tuple(params))
            goals = []
            
            for row in data:
                goal = DevelopmentGoal(
                    id=row[0],
                    manager_id=row[1],
                    area=DevelopmentArea(row[2]),
                    current_level=row[3],
                    target_level=row[4],
                    description=row[5],
                    activities=json.loads(row[6]) if row[6] else [],
                    success_criteria=json.loads(row[7]) if row[7] else [],
                    mentor_id=row[8],
                    start_date=row[9],
                    target_date=row[10],
                    status=DevelopmentStatus(row[11]),
                    progress_notes=json.loads(row[12]) if row[12] else [],
                    created_at=row[13],
                    updated_at=row[14]
                )
                goals.append(goal)
            
            return goals
            
        except Exception as e:
            logger.error(f"Failed to get development goals for manager {manager_id}: {e}")
            return []
    
    def update_goal_progress(self, goal_id: int, current_level: float, 
                           progress_note: str, status: Optional[DevelopmentStatus] = None) -> bool:
        """Update progress on a development goal."""
        try:
            from .storage import execute, query
            
            # Get current goal
            goal_data = query("SELECT * FROM development_goals WHERE id = ?", (goal_id,))
            if not goal_data:
                raise ValidationError(f"Development goal {goal_id} not found", field="goal_id")
            
            # Validate current level
            if not 0 <= current_level <= 1:
                raise ValidationError("Current level must be between 0 and 1", field="current_level")
            
            # Get existing progress notes
            existing_notes = json.loads(goal_data[0][12]) if goal_data[0][12] else []
            existing_notes.append(f"{datetime.now().isoformat()}: {progress_note}")
            
            # Update goal
            update_sql = """
                UPDATE development_goals 
                SET current_level = ?, progress_notes_json = ?, updated_at = ?
            """
            params = [current_level, json.dumps(existing_notes), datetime.now().isoformat()]
            
            if status:
                update_sql += ", status = ?"
                params.append(status.value)
            
            update_sql += " WHERE id = ?"
            params.append(goal_id)
            
            execute(update_sql, tuple(params))
            
            logger.info(f"Updated progress for development goal {goal_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update goal progress for {goal_id}: {e}")
            raise
    
    def create_mentoring_relationship(self, mentor_id: int, mentee_id: int,
                                    focus_areas: List[DevelopmentArea],
                                    meeting_frequency: str = "Monthly") -> int:
        """Create a mentoring relationship."""
        try:
            from .storage import execute, query
            
            # Validate mentor and mentee exist
            mentor_check = query("SELECT id FROM team_members WHERE id = ?", (mentor_id,))
            if not mentor_check:
                raise TeamMemberError(f"Mentor {mentor_id} not found", member_id=str(mentor_id))
            
            mentee_check = query("SELECT id FROM team_members WHERE id = ?", (mentee_id,))
            if not mentee_check:
                raise TeamMemberError(f"Mentee {mentee_id} not found", member_id=str(mentee_id))
            
            # Check if relationship already exists
            existing = query("""
                SELECT id FROM mentoring_relationships 
                WHERE mentor_id = ? AND mentee_id = ? AND status = 'Active'
            """, (mentor_id, mentee_id))
            
            if existing:
                raise ValidationError("Active mentoring relationship already exists between these managers")
            
            relationship_id = execute("""
                INSERT INTO mentoring_relationships 
                (mentor_id, mentee_id, start_date, focus_areas_json, 
                 meeting_frequency, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                mentor_id, mentee_id, datetime.now().isoformat(),
                json.dumps([area.value for area in focus_areas]),
                meeting_frequency, datetime.now().isoformat()
            ))
            
            logger.info(f"Created mentoring relationship {relationship_id} between {mentor_id} and {mentee_id}")
            return relationship_id
            
        except Exception as e:
            logger.error(f"Failed to create mentoring relationship: {e}")
            raise
    
    def get_mentoring_relationships(self, manager_id: int, role: str = "both") -> List[Dict]:
        """Get mentoring relationships for a manager (as mentor, mentee, or both)."""
        try:
            from .storage import query
            
            relationships = []
            
            if role in ["mentor", "both"]:
                mentor_data = query("""
                    SELECT mr.id, mr.mentee_id, tm.name, mr.focus_areas_json,
                           mr.start_date, mr.status, mr.notes
                    FROM mentoring_relationships mr
                    JOIN team_members tm ON mr.mentee_id = tm.id
                    WHERE mr.mentor_id = ?
                """, (manager_id,))
                
                for row in mentor_data:
                    relationships.append({
                        'id': row[0],
                        'role': 'mentor',
                        'partner_id': row[1],
                        'partner_name': row[2],
                        'focus_areas': json.loads(row[3]) if row[3] else [],
                        'start_date': row[4],
                        'status': row[5],
                        'notes': row[6]
                    })
            
            if role in ["mentee", "both"]:
                mentee_data = query("""
                    SELECT mr.id, mr.mentor_id, tm.name, mr.focus_areas_json,
                           mr.start_date, mr.status, mr.notes
                    FROM mentoring_relationships mr
                    JOIN team_members tm ON mr.mentor_id = tm.id
                    WHERE mr.mentee_id = ?
                """, (manager_id,))
                
                for row in mentee_data:
                    relationships.append({
                        'id': row[0],
                        'role': 'mentee',
                        'partner_id': row[1],
                        'partner_name': row[2],
                        'focus_areas': json.loads(row[3]) if row[3] else [],
                        'start_date': row[4],
                        'status': row[5],
                        'notes': row[6]
                    })
            
            return relationships
            
        except Exception as e:
            logger.error(f"Failed to get mentoring relationships for {manager_id}: {e}")
            return []
    
    def add_training_record(self, manager_id: int, training_name: str, training_type: str,
                          provider: str = None, start_date: str = None, completion_date: str = None,
                          status: str = "Planned", cost: float = 0.0, rating: float = 0.0,
                          feedback: str = "", certificate_url: str = None) -> int:
        """Add a training record for a manager."""
        try:
            from .storage import execute
            
            training_id = execute("""
                INSERT INTO manager_training 
                (manager_id, training_name, training_type, provider, start_date,
                 completion_date, status, cost, rating, feedback, certificate_url, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                manager_id, training_name, training_type, provider, start_date,
                completion_date, status, cost, rating, feedback, certificate_url,
                datetime.now().isoformat()
            ))
            
            logger.info(f"Added training record {training_id} for manager {manager_id}")
            return training_id
            
        except Exception as e:
            logger.error(f"Failed to add training record for manager {manager_id}: {e}")
            raise
    
    def get_training_history(self, manager_id: int) -> List[Dict]:
        """Get training history for a manager."""
        try:
            from .storage import query
            
            data = query("""
                SELECT id, training_name, training_type, provider, start_date,
                       completion_date, status, cost, rating, feedback, certificate_url
                FROM manager_training 
                WHERE manager_id = ? 
                ORDER BY created_at DESC
            """, (manager_id,))
            
            training_records = []
            for row in data:
                training_records.append({
                    'id': row[0],
                    'training_name': row[1],
                    'training_type': row[2],
                    'provider': row[3],
                    'start_date': row[4],
                    'completion_date': row[5],
                    'status': row[6],
                    'cost': row[7],
                    'rating': row[8],
                    'feedback': row[9],
                    'certificate_url': row[10]
                })
            
            return training_records
            
        except Exception as e:
            logger.error(f"Failed to get training history for manager {manager_id}: {e}")
            return []
    
    def get_manager_development_summary(self, manager_id: int) -> Dict:
        """Get comprehensive development summary for a manager."""
        try:
            # Get latest assessment
            assessment = self.get_latest_assessment(manager_id)
            
            # Get active development goals
            goals = self.get_development_goals(manager_id, DevelopmentStatus.IN_PROGRESS)
            
            # Get mentoring relationships
            mentoring = self.get_mentoring_relationships(manager_id)
            
            # Get recent training
            training = self.get_training_history(manager_id)[:5]  # Last 5 trainings
            
            # Get management metrics
            metrics = self.hierarchy_manager.get_management_metrics(manager_id)
            
            return {
                'manager_id': manager_id,
                'assessment': assessment,
                'active_goals': len(goals),
                'development_areas': [goal.area.value for goal in goals],
                'mentoring_relationships': len(mentoring),
                'recent_training': len(training),
                'management_metrics': metrics,
                'development_score': self._calculate_development_score(assessment, goals, training),
                'next_review_date': self._calculate_next_review_date(manager_id)
            }
            
        except Exception as e:
            logger.error(f"Failed to get development summary for manager {manager_id}: {e}")
            return {}
    
    def _calculate_development_score(self, assessment: Optional[ManagerAssessment],
                                   goals: List[DevelopmentGoal],
                                   training: List[Dict]) -> float:
        """Calculate overall development score (0-1)."""
        try:
            score = 0.0
            
            # Assessment contribution (40%)
            if assessment:
                score += assessment.overall_rating * 0.4
            
            # Goals progress (30%)
            if goals:
                avg_progress = sum(
                    (goal.current_level - 0) / (goal.target_level - 0) if goal.target_level > 0 else 0
                    for goal in goals
                ) / len(goals)
                score += avg_progress * 0.3
            
            # Training activity (30%)
            if training:
                completed_training = len([t for t in training if t['status'] == 'Completed'])
                score += min(1.0, completed_training / 3.0) * 0.3  # Normalize to max 3 trainings
            
            return min(1.0, score)
            
        except Exception:
            return 0.5  # Default score
    
    def _calculate_next_review_date(self, manager_id: int) -> str:
        """Calculate next review date based on manager level and last assessment."""
        try:
            from .storage import query
            
            # Get last assessment date
            last_assessment = query("""
                SELECT assessment_date FROM manager_assessments 
                WHERE manager_id = ? 
                ORDER BY assessment_date DESC 
                LIMIT 1
            """, (manager_id,))
            
            if last_assessment:
                last_date = datetime.fromisoformat(last_assessment[0][0])
                # Add 6 months for next review
                next_review = last_date + timedelta(days=180)
            else:
                # If no assessment, schedule in 3 months
                next_review = datetime.now() + timedelta(days=90)
            
            return next_review.isoformat()
            
        except Exception:
            # Default to 3 months from now
            return (datetime.now() + timedelta(days=90)).isoformat()
