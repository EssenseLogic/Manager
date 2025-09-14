"""
Organizational hierarchy management for Manager Square.
Handles multi-level management structure and manager-as-employee duality.
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
from .logger import get_logger
from .exceptions import ValidationError, TeamMemberError

logger = get_logger(__name__)

class ManagementLevel(Enum):
    """Management hierarchy levels."""
    INDIVIDUAL_CONTRIBUTOR = 0
    TEAM_LEAD = 1
    MANAGER_M1 = 1  # First level manager
    MANAGER_M2 = 2  # Second level manager
    MANAGER_M3 = 3  # Third level manager
    MANAGER_M4 = 4  # Fourth level manager
    DIRECTOR = 5
    VP = 6
    C_LEVEL = 7

@dataclass
class OrgNode:
    """Represents a node in the organizational hierarchy."""
    id: int
    name: str
    role: str
    level: ManagementLevel
    manager_id: Optional[int] = None
    direct_reports: List[int] = None
    span_of_control: int = 0
    is_manager: bool = False
    
    def __post_init__(self):
        if self.direct_reports is None:
            self.direct_reports = []
        self.is_manager = len(self.direct_reports) > 0 or self.level.value >= 1

@dataclass
class ManagementMetrics:
    """Metrics specific to management roles."""
    manager_id: int
    level: ManagementLevel
    span_of_control: int
    team_size_total: int  # Including all levels below
    management_effectiveness_score: float
    delegation_ratio: float
    team_productivity_score: float
    manager_burnout_risk: float
    development_needs: List[str]

class HierarchyManager:
    """Manages organizational hierarchy and manager relationships."""
    
    def __init__(self, storage):
        self.storage = storage
        self._hierarchy_cache = {}
        self._init_hierarchy_tables()
    
    def _init_hierarchy_tables(self):
        """Initialize hierarchy-specific database tables."""
        schema = """
        CREATE TABLE IF NOT EXISTS org_hierarchy(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL,
            manager_id INTEGER,
            level INTEGER NOT NULL,
            span_of_control INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            effective_date TEXT,
            FOREIGN KEY (member_id) REFERENCES team_members(id),
            FOREIGN KEY (manager_id) REFERENCES team_members(id)
        );
        
        CREATE TABLE IF NOT EXISTS management_metrics(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            manager_id INTEGER NOT NULL,
            level INTEGER NOT NULL,
            span_of_control INTEGER DEFAULT 0,
            team_size_total INTEGER DEFAULT 0,
            management_effectiveness_score REAL DEFAULT 0.0,
            delegation_ratio REAL DEFAULT 0.0,
            team_productivity_score REAL DEFAULT 0.0,
            manager_burnout_risk REAL DEFAULT 0.0,
            development_needs TEXT DEFAULT '[]',
            calculated_at TEXT,
            FOREIGN KEY (manager_id) REFERENCES team_members(id)
        );
        
        CREATE TABLE IF NOT EXISTS management_development(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            manager_id INTEGER NOT NULL,
            skill_area TEXT NOT NULL,
            current_level REAL DEFAULT 0.0,
            target_level REAL DEFAULT 0.0,
            development_plan TEXT DEFAULT '',
            progress_notes TEXT DEFAULT '',
            assigned_mentor_id INTEGER,
            status TEXT DEFAULT 'active',
            created_at TEXT,
            updated_at TEXT,
            FOREIGN KEY (manager_id) REFERENCES team_members(id),
            FOREIGN KEY (assigned_mentor_id) REFERENCES team_members(id)
        );
        """
        
        try:
            from .storage import execute
            execute(schema)
            logger.info("Hierarchy tables initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize hierarchy tables: {e}")
            raise
    
    def add_manager(self, member_id: int, manager_id: Optional[int], level: ManagementLevel) -> bool:
        """Add or update a manager in the hierarchy."""
        try:
            from .storage import execute, query
            
            # Check if member exists
            member_check = query("SELECT id FROM team_members WHERE id = ?", (member_id,))
            if not member_check:
                raise TeamMemberError(f"Member {member_id} not found", member_id=str(member_id))
            
            # If manager_id is provided, verify manager exists
            if manager_id:
                manager_check = query("SELECT id FROM team_members WHERE id = ?", (manager_id,))
                if not manager_check:
                    raise TeamMemberError(f"Manager {manager_id} not found", member_id=str(manager_id))
            
            # Insert or update hierarchy record
            execute("""
                INSERT OR REPLACE INTO org_hierarchy 
                (member_id, manager_id, level, effective_date)
                VALUES (?, ?, ?, datetime('now'))
            """, (member_id, manager_id, level.value))
            
            # Update span of control for manager
            if manager_id:
                self._update_span_of_control(manager_id)
            
            # Clear cache
            self._hierarchy_cache.clear()
            
            logger.info(f"Added manager {member_id} at level {level.name} reporting to {manager_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add manager {member_id}: {e}")
            raise
    
    def get_org_chart(self, root_id: Optional[int] = None) -> Dict:
        """Get organizational chart starting from root or top-level managers."""
        try:
            if root_id is None:
                # Find top-level managers (no manager_id)
                from .storage import query
                top_managers = query("""
                    SELECT m.id, m.name, m.role, h.level 
                    FROM team_members m 
                    JOIN org_hierarchy h ON m.id = h.member_id 
                    WHERE h.manager_id IS NULL AND h.is_active = 1
                """)
                
                if not top_managers:
                    return {}
                
                # Build chart for each top manager
                chart = {}
                for manager_id, name, role, level in top_managers:
                    chart[manager_id] = self._build_org_node(manager_id, name, role, ManagementLevel(level))
                
                return chart
            else:
                return {root_id: self._build_org_node(root_id)}
                
        except Exception as e:
            logger.error(f"Failed to get org chart: {e}")
            raise
    
    def _build_org_node(self, manager_id: int, name: str = None, role: str = None, level: ManagementLevel = None) -> Dict:
        """Build organizational node with all direct reports."""
        try:
            from .storage import query
            
            if name is None or role is None or level is None:
                member_data = query("""
                    SELECT m.name, m.role, h.level 
                    FROM team_members m 
                    JOIN org_hierarchy h ON m.id = h.member_id 
                    WHERE m.id = ? AND h.is_active = 1
                """, (manager_id,))
                
                if not member_data:
                    return {}
                
                name, role, level_value = member_data[0]
                level = ManagementLevel(level_value)
            
            # Get direct reports
            direct_reports = query("""
                SELECT m.id, m.name, m.role, h.level 
                FROM team_members m 
                JOIN org_hierarchy h ON m.id = h.member_id 
                WHERE h.manager_id = ? AND h.is_active = 1
            """, (manager_id,))
            
            # Build node
            node = {
                'id': manager_id,
                'name': name,
                'role': role,
                'level': level.name,
                'direct_reports': []
            }
            
            # Recursively build direct reports
            for report_id, report_name, report_role, report_level in direct_reports:
                report_node = self._build_org_node(report_id, report_name, report_role, ManagementLevel(report_level))
                node['direct_reports'].append(report_node)
            
            return node
            
        except Exception as e:
            logger.error(f"Failed to build org node for {manager_id}: {e}")
            return {}
    
    def get_management_chain(self, member_id: int) -> List[Dict]:
        """Get the complete management chain for a member (from direct manager to CEO)."""
        try:
            from .storage import query
            
            chain = []
            current_id = member_id
            
            while current_id:
                manager_data = query("""
                    SELECT h.manager_id, m.name, m.role, h.level
                    FROM org_hierarchy h
                    JOIN team_members m ON h.member_id = m.id
                    WHERE h.member_id = ? AND h.is_active = 1
                """, (current_id,))
                
                if not manager_data:
                    break
                
                manager_id, name, role, level = manager_data[0]
                
                chain.append({
                    'id': current_id,
                    'name': name,
                    'role': role,
                    'level': ManagementLevel(level).name
                })
                
                current_id = manager_id
            
            return chain
            
        except Exception as e:
            logger.error(f"Failed to get management chain for {member_id}: {e}")
            return []
    
    def get_team_recursive(self, manager_id: int) -> List[int]:
        """Get all team members under a manager (recursive, all levels)."""
        try:
            from .storage import query
            
            team_members = []
            
            # Get direct reports
            direct_reports = query("""
                SELECT member_id FROM org_hierarchy 
                WHERE manager_id = ? AND is_active = 1
            """, (manager_id,))
            
            for (report_id,) in direct_reports:
                team_members.append(report_id)
                # Recursively get their reports
                team_members.extend(self.get_team_recursive(report_id))
            
            return team_members
            
        except Exception as e:
            logger.error(f"Failed to get recursive team for {manager_id}: {e}")
            return []
    
    def calculate_management_metrics(self, manager_id: int) -> ManagementMetrics:
        """Calculate comprehensive management metrics."""
        try:
            from .storage import query
            
            # Get manager level
            level_data = query("SELECT level FROM org_hierarchy WHERE member_id = ? AND is_active = 1", (manager_id,))
            if not level_data:
                raise TeamMemberError(f"Manager {manager_id} not found in hierarchy", member_id=str(manager_id))
            
            level = ManagementLevel(level_data[0][0])
            
            # Calculate span of control
            span_of_control = query("""
                SELECT COUNT(*) FROM org_hierarchy 
                WHERE manager_id = ? AND is_active = 1
            """, (manager_id,))[0][0]
            
            # Calculate total team size (recursive)
            team_size_total = len(self.get_team_recursive(manager_id))
            
            # Calculate management effectiveness (placeholder - implement based on your metrics)
            management_effectiveness_score = self._calculate_management_effectiveness(manager_id)
            
            # Calculate delegation ratio
            delegation_ratio = self._calculate_delegation_ratio(manager_id)
            
            # Calculate team productivity
            team_productivity_score = self._calculate_team_productivity(manager_id)
            
            # Calculate manager burnout risk
            manager_burnout_risk = self._calculate_manager_burnout_risk(manager_id)
            
            # Identify development needs
            development_needs = self._identify_development_needs(manager_id)
            
            metrics = ManagementMetrics(
                manager_id=manager_id,
                level=level,
                span_of_control=span_of_control,
                team_size_total=team_size_total,
                management_effectiveness_score=management_effectiveness_score,
                delegation_ratio=delegation_ratio,
                team_productivity_score=team_productivity_score,
                manager_burnout_risk=manager_burnout_risk,
                development_needs=development_needs
            )
            
            # Store metrics
            self._store_management_metrics(metrics)
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to calculate management metrics for {manager_id}: {e}")
            raise
    
    def _update_span_of_control(self, manager_id: int):
        """Update span of control for a manager."""
        try:
            from .storage import execute, query
            
            span = query("""
                SELECT COUNT(*) FROM org_hierarchy 
                WHERE manager_id = ? AND is_active = 1
            """, (manager_id,))[0][0]
            
            execute("""
                UPDATE org_hierarchy 
                SET span_of_control = ? 
                WHERE member_id = ? AND is_active = 1
            """, (span, manager_id))
            
        except Exception as e:
            logger.error(f"Failed to update span of control for {manager_id}: {e}")
    
    def _calculate_management_effectiveness(self, manager_id: int) -> float:
        """Calculate management effectiveness score (0-1)."""
        # Placeholder implementation - customize based on your metrics
        try:
            from .storage import query
            
            # Example: Based on team performance, OKR completion, etc.
            team_performance = query("""
                SELECT AVG(progress) FROM objectives o
                JOIN org_hierarchy h ON o.owner_id = h.member_id
                WHERE h.manager_id = ? AND h.is_active = 1
            """, (manager_id,))[0][0] or 0.0
            
            return min(1.0, team_performance / 100.0)
            
        except Exception:
            return 0.5  # Default value
    
    def _calculate_delegation_ratio(self, manager_id: int) -> float:
        """Calculate delegation ratio (0-1)."""
        # Placeholder implementation
        try:
            from .storage import query
            
            # Example: Ratio of tasks delegated vs self-executed
            total_tasks = query("""
                SELECT COUNT(*) FROM tasks t
                JOIN org_hierarchy h ON t.owner_id = h.member_id
                WHERE h.manager_id = ? AND h.is_active = 1
            """, (manager_id,))[0][0]
            
            manager_tasks = query("""
                SELECT COUNT(*) FROM tasks WHERE owner_id = ?
            """, (manager_id,))[0][0]
            
            if total_tasks == 0:
                return 0.0
            
            return manager_tasks / total_tasks
            
        except Exception:
            return 0.5  # Default value
    
    def _calculate_team_productivity(self, manager_id: int) -> float:
        """Calculate team productivity score (0-1)."""
        # Placeholder implementation
        try:
            from .storage import query
            
            # Example: Based on task completion rates
            team_tasks = query("""
                SELECT COUNT(*) FROM tasks t
                JOIN org_hierarchy h ON t.owner_id = h.member_id
                WHERE h.manager_id = ? AND h.is_active = 1
            """, (manager_id,))[0][0]
            
            completed_tasks = query("""
                SELECT COUNT(*) FROM tasks t
                JOIN org_hierarchy h ON t.owner_id = h.member_id
                WHERE h.manager_id = ? AND h.is_active = 1 AND t.status = 'done'
            """, (manager_id,))[0][0]
            
            if team_tasks == 0:
                return 0.0
            
            return completed_tasks / team_tasks
            
        except Exception:
            return 0.5  # Default value
    
    def _calculate_manager_burnout_risk(self, manager_id: int) -> float:
        """Calculate manager burnout risk (0-1)."""
        # Placeholder implementation
        try:
            from .storage import query
            
            # Example: Based on workload, span of control, etc.
            span_of_control = query("""
                SELECT span_of_control FROM org_hierarchy 
                WHERE member_id = ? AND is_active = 1
            """, (manager_id,))[0][0]
            
            # Higher span of control = higher burnout risk
            return min(1.0, span_of_control / 10.0)
            
        except Exception:
            return 0.3  # Default value
    
    def _identify_development_needs(self, manager_id: int) -> List[str]:
        """Identify development needs for a manager."""
        needs = []
        
        try:
            # Check various metrics and identify gaps
            metrics = self.get_management_metrics(manager_id)
            
            if metrics.delegation_ratio > 0.8:
                needs.append("Delegation Skills")
            
            if metrics.span_of_control > 8:
                needs.append("Team Management")
            
            if metrics.management_effectiveness_score < 0.6:
                needs.append("Leadership Development")
            
            if metrics.manager_burnout_risk > 0.7:
                needs.append("Stress Management")
            
            if metrics.team_productivity_score < 0.6:
                needs.append("Performance Management")
            
        except Exception as e:
            logger.error(f"Failed to identify development needs for {manager_id}: {e}")
            needs = ["General Leadership Development"]
        
        return needs
    
    def _store_management_metrics(self, metrics: ManagementMetrics):
        """Store management metrics in database."""
        try:
            from .storage import execute
            from datetime import datetime
            
            execute("""
                INSERT INTO management_metrics 
                (manager_id, level, span_of_control, team_size_total, 
                 management_effectiveness_score, delegation_ratio, team_productivity_score, 
                 manager_burnout_risk, development_needs, calculated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metrics.manager_id, metrics.level.value, metrics.span_of_control,
                metrics.team_size_total, metrics.management_effectiveness_score,
                metrics.delegation_ratio, metrics.team_productivity_score,
                metrics.manager_burnout_risk, json.dumps(metrics.development_needs),
                datetime.now().isoformat()
            ))
            
        except Exception as e:
            logger.error(f"Failed to store management metrics: {e}")
    
    def get_management_metrics(self, manager_id: int) -> Optional[ManagementMetrics]:
        """Get latest management metrics for a manager."""
        try:
            from .storage import query
            
            data = query("""
                SELECT manager_id, level, span_of_control, team_size_total,
                       management_effectiveness_score, delegation_ratio, team_productivity_score,
                       manager_burnout_risk, development_needs
                FROM management_metrics 
                WHERE manager_id = ? 
                ORDER BY calculated_at DESC 
                LIMIT 1
            """, (manager_id,))
            
            if not data:
                return None
            
            row = data[0]
            return ManagementMetrics(
                manager_id=row[0],
                level=ManagementLevel(row[1]),
                span_of_control=row[2],
                team_size_total=row[3],
                management_effectiveness_score=row[4],
                delegation_ratio=row[5],
                team_productivity_score=row[6],
                manager_burnout_risk=row[7],
                development_needs=json.loads(row[8]) if row[8] else []
            )
            
        except Exception as e:
            logger.error(f"Failed to get management metrics for {manager_id}: {e}")
            return None
