"""
Cross-level management features for Manager Square.
Handles cascading OKRs, cross-level delegation, and organizational-wide reporting.
"""

from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import json
from .logger import get_logger
from .exceptions import ValidationError, TeamMemberError, OKRError
from .hierarchy import ManagementLevel, HierarchyManager

logger = get_logger(__name__)

class CascadingType(Enum):
    """Types of cascading for OKRs and initiatives."""
    TOP_DOWN = "Top Down"
    BOTTOM_UP = "Bottom Up"
    BIDIRECTIONAL = "Bidirectional"
    MATRIX = "Matrix"

@dataclass
class CascadingOKR:
    """Represents a cascading OKR relationship."""
    parent_okr_id: int
    child_okr_id: int
    cascading_type: CascadingType
    alignment_strength: float  # 0-1 scale
    created_at: str
    created_by: int

@dataclass
class CrossLevelDelegation:
    """Cross-level delegation record."""
    id: int
    from_manager_id: int
    to_manager_id: int
    delegation_type: str
    authority_level: str
    scope: List[str]
    conditions: List[str]
    start_date: str
    end_date: Optional[str]
    status: str
    notes: str

@dataclass
class OrganizationalReport:
    """Organizational-wide report."""
    report_id: int
    report_type: str
    generated_by: int
    generated_at: str
    scope: str  # "Organization", "Department", "Level"
    level_filter: Optional[int]
    data: Dict[str, Any]
    insights: List[str]
    recommendations: List[str]

class CrossLevelManager:
    """Manages cross-level organizational features."""
    
    def __init__(self, storage, hierarchy_manager):
        self.storage = storage
        self.hierarchy_manager = hierarchy_manager
        self._init_cross_level_tables()
    
    def _init_cross_level_tables(self):
        """Initialize cross-level management tables."""
        schema = """
        CREATE TABLE IF NOT EXISTS cascading_okrs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_okr_id INTEGER NOT NULL,
            child_okr_id INTEGER NOT NULL,
            cascading_type TEXT NOT NULL,
            alignment_strength REAL DEFAULT 0.5,
            created_at TEXT,
            created_by INTEGER,
            FOREIGN KEY (parent_okr_id) REFERENCES objectives(id),
            FOREIGN KEY (child_okr_id) REFERENCES objectives(id),
            FOREIGN KEY (created_by) REFERENCES team_members(id)
        );
        
        CREATE TABLE IF NOT EXISTS cross_level_delegations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_manager_id INTEGER NOT NULL,
            to_manager_id INTEGER NOT NULL,
            delegation_type TEXT NOT NULL,
            authority_level TEXT NOT NULL,
            scope_json TEXT DEFAULT '[]',
            conditions_json TEXT DEFAULT '[]',
            start_date TEXT NOT NULL,
            end_date TEXT,
            status TEXT DEFAULT 'Active',
            notes TEXT DEFAULT '',
            created_at TEXT,
            FOREIGN KEY (from_manager_id) REFERENCES team_members(id),
            FOREIGN KEY (to_manager_id) REFERENCES team_members(id)
        );
        
        CREATE TABLE IF NOT EXISTS organizational_reports(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_type TEXT NOT NULL,
            generated_by INTEGER NOT NULL,
            generated_at TEXT,
            scope TEXT NOT NULL,
            level_filter INTEGER,
            data_json TEXT,
            insights_json TEXT DEFAULT '[]',
            recommendations_json TEXT DEFAULT '[]',
            FOREIGN KEY (generated_by) REFERENCES team_members(id)
        );
        
        CREATE TABLE IF NOT EXISTS management_spans(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            manager_id INTEGER NOT NULL,
            level INTEGER NOT NULL,
            optimal_span INTEGER DEFAULT 8,
            current_span INTEGER DEFAULT 0,
            efficiency_score REAL DEFAULT 0.0,
            workload_score REAL DEFAULT 0.0,
            calculated_at TEXT,
            FOREIGN KEY (manager_id) REFERENCES team_members(id)
        );
        """
        
        try:
            from .storage import execute
            execute(schema)
            logger.info("Cross-level management tables initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize cross-level tables: {e}")
            raise
    
    def create_cascading_okr(self, parent_okr_id: int, child_okr_id: int,
                           cascading_type: CascadingType, alignment_strength: float,
                           created_by: int) -> int:
        """Create a cascading OKR relationship."""
        try:
            from .storage import execute, query
            
            # Validate OKRs exist
            parent_check = query("SELECT id FROM objectives WHERE id = ?", (parent_okr_id,))
            if not parent_check:
                raise OKRError(f"Parent OKR {parent_okr_id} not found", okr_id=str(parent_okr_id))
            
            child_check = query("SELECT id FROM objectives WHERE id = ?", (child_okr_id,))
            if not child_check:
                raise OKRError(f"Child OKR {child_okr_id} not found", okr_id=str(child_okr_id))
            
            # Validate alignment strength
            if not 0 <= alignment_strength <= 1:
                raise ValidationError("Alignment strength must be between 0 and 1", field="alignment_strength")
            
            # Check for existing relationship
            existing = query("""
                SELECT id FROM cascading_okrs 
                WHERE parent_okr_id = ? AND child_okr_id = ?
            """, (parent_okr_id, child_okr_id))
            
            if existing:
                raise ValidationError("Cascading relationship already exists between these OKRs")
            
            cascading_id = execute("""
                INSERT INTO cascading_okrs 
                (parent_okr_id, child_okr_id, cascading_type, alignment_strength, 
                 created_at, created_by)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (parent_okr_id, child_okr_id, cascading_type.value, alignment_strength,
                  datetime.now().isoformat(), created_by))
            
            logger.info(f"Created cascading OKR {cascading_id} from {parent_okr_id} to {child_okr_id}")
            return cascading_id
            
        except Exception as e:
            logger.error(f"Failed to create cascading OKR: {e}")
            raise
    
    def get_okr_hierarchy(self, root_okr_id: int) -> Dict:
        """Get the complete OKR hierarchy starting from a root OKR."""
        try:
            from .storage import query
            
            def build_okr_tree(okr_id: int) -> Dict:
                # Get OKR details
                okr_data = query("""
                    SELECT o.id, o.title, o.owner_id, tm.name, o.start_date, o.end_date
                    FROM objectives o
                    JOIN team_members tm ON o.owner_id = tm.id
                    WHERE o.id = ?
                """, (okr_id,))
                
                if not okr_data:
                    return {}
                
                okr_id, title, owner_id, owner_name, start_date, end_date = okr_data[0]
                
                # Get child OKRs
                children_data = query("""
                    SELECT child_okr_id, alignment_strength 
                    FROM cascading_okrs 
                    WHERE parent_okr_id = ?
                """, (okr_id,))
                
                children = []
                for child_id, alignment in children_data:
                    child_tree = build_okr_tree(child_id)
                    if child_tree:
                        child_tree['alignment_strength'] = alignment
                        children.append(child_tree)
                
                return {
                    'id': okr_id,
                    'title': title,
                    'owner_id': owner_id,
                    'owner_name': owner_name,
                    'start_date': start_date,
                    'end_date': end_date,
                    'children': children,
                    'total_children': len(children)
                }
            
            return build_okr_tree(root_okr_id)
            
        except Exception as e:
            logger.error(f"Failed to get OKR hierarchy for {root_okr_id}: {e}")
            return {}
    
    def create_cross_level_delegation(self, from_manager_id: int, to_manager_id: int,
                                    delegation_type: str, authority_level: str,
                                    scope: List[str], conditions: List[str],
                                    start_date: str, end_date: Optional[str] = None,
                                    notes: str = "") -> int:
        """Create a cross-level delegation."""
        try:
            from .storage import execute, query
            
            # Validate managers exist
            from_check = query("SELECT id FROM team_members WHERE id = ?", (from_manager_id,))
            if not from_check:
                raise TeamMemberError(f"From manager {from_manager_id} not found", member_id=str(from_manager_id))
            
            to_check = query("SELECT id FROM team_members WHERE id = ?", (to_manager_id,))
            if not to_check:
                raise TeamMemberError(f"To manager {to_manager_id} not found", member_id=str(to_manager_id))
            
            # Validate dates
            start_dt = datetime.fromisoformat(start_date)
            if end_date:
                end_dt = datetime.fromisoformat(end_date)
                if end_dt <= start_dt:
                    raise ValidationError("End date must be after start date", field="end_date")
            
            delegation_id = execute("""
                INSERT INTO cross_level_delegations 
                (from_manager_id, to_manager_id, delegation_type, authority_level,
                 scope_json, conditions_json, start_date, end_date, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                from_manager_id, to_manager_id, delegation_type, authority_level,
                json.dumps(scope), json.dumps(conditions), start_date, end_date,
                notes, datetime.now().isoformat()
            ))
            
            logger.info(f"Created cross-level delegation {delegation_id} from {from_manager_id} to {to_manager_id}")
            return delegation_id
            
        except Exception as e:
            logger.error(f"Failed to create cross-level delegation: {e}")
            raise
    
    def get_active_delegations(self, manager_id: int, direction: str = "both") -> List[CrossLevelDelegation]:
        """Get active delegations for a manager."""
        try:
            from .storage import query
            
            delegations = []
            current_date = datetime.now().isoformat()
            
            if direction in ["from", "both"]:
                from_data = query("""
                    SELECT id, from_manager_id, to_manager_id, delegation_type, authority_level,
                           scope_json, conditions_json, start_date, end_date, status, notes
                    FROM cross_level_delegations 
                    WHERE from_manager_id = ? AND status = 'Active' 
                    AND start_date <= ? AND (end_date IS NULL OR end_date >= ?)
                """, (manager_id, current_date, current_date))
                
                for row in from_data:
                    delegation = CrossLevelDelegation(
                        id=row[0],
                        from_manager_id=row[1],
                        to_manager_id=row[2],
                        delegation_type=row[3],
                        authority_level=row[4],
                        scope=json.loads(row[5]) if row[5] else [],
                        conditions=json.loads(row[6]) if row[6] else [],
                        start_date=row[7],
                        end_date=row[8],
                        status=row[9],
                        notes=row[10]
                    )
                    delegations.append(delegation)
            
            if direction in ["to", "both"]:
                to_data = query("""
                    SELECT id, from_manager_id, to_manager_id, delegation_type, authority_level,
                           scope_json, conditions_json, start_date, end_date, status, notes
                    FROM cross_level_delegations 
                    WHERE to_manager_id = ? AND status = 'Active' 
                    AND start_date <= ? AND (end_date IS NULL OR end_date >= ?)
                """, (manager_id, current_date, current_date))
                
                for row in to_data:
                    delegation = CrossLevelDelegation(
                        id=row[0],
                        from_manager_id=row[1],
                        to_manager_id=row[2],
                        delegation_type=row[3],
                        authority_level=row[4],
                        scope=json.loads(row[5]) if row[5] else [],
                        conditions=json.loads(row[6]) if row[6] else [],
                        start_date=row[7],
                        end_date=row[8],
                        status=row[9],
                        notes=row[10]
                    )
                    delegations.append(delegation)
            
            return delegations
            
        except Exception as e:
            logger.error(f"Failed to get active delegations for {manager_id}: {e}")
            return []
    
    def generate_organizational_report(self, report_type: str, generated_by: int,
                                     scope: str, level_filter: Optional[int] = None) -> int:
        """Generate an organizational-wide report."""
        try:
            from .storage import execute
            
            # Generate report data based on type
            if report_type == "Management Effectiveness":
                data = self._generate_management_effectiveness_report(level_filter)
            elif report_type == "OKR Alignment":
                data = self._generate_okr_alignment_report(level_filter)
            elif report_type == "Span of Control":
                data = self._generate_span_of_control_report(level_filter)
            elif report_type == "Cross-Level Collaboration":
                data = self._generate_collaboration_report(level_filter)
            else:
                data = {"error": f"Unknown report type: {report_type}"}
            
            # Generate insights and recommendations
            insights = self._generate_insights(data, report_type)
            recommendations = self._generate_recommendations(data, report_type)
            
            report_id = execute("""
                INSERT INTO organizational_reports 
                (report_type, generated_by, generated_at, scope, level_filter,
                 data_json, insights_json, recommendations_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report_type, generated_by, datetime.now().isoformat(), scope, level_filter,
                json.dumps(data), json.dumps(insights), json.dumps(recommendations)
            ))
            
            logger.info(f"Generated organizational report {report_id} of type {report_type}")
            return report_id
            
        except Exception as e:
            logger.error(f"Failed to generate organizational report: {e}")
            raise
    
    def _generate_management_effectiveness_report(self, level_filter: Optional[int]) -> Dict:
        """Generate management effectiveness report."""
        try:
            from .storage import query
            
            # Get all managers or filter by level
            if level_filter is not None:
                managers_data = query("""
                    SELECT tm.id, tm.name, h.level, mm.management_effectiveness_score,
                           mm.span_of_control, mm.team_size_total
                    FROM team_members tm
                    JOIN org_hierarchy h ON tm.id = h.member_id
                    LEFT JOIN management_metrics mm ON tm.id = mm.manager_id
                    WHERE h.level = ? AND h.is_active = 1
                """, (level_filter,))
            else:
                managers_data = query("""
                    SELECT tm.id, tm.name, h.level, mm.management_effectiveness_score,
                           mm.span_of_control, mm.team_size_total
                    FROM team_members tm
                    JOIN org_hierarchy h ON tm.id = h.member_id
                    LEFT JOIN management_metrics mm ON tm.id = mm.manager_id
                    WHERE h.is_active = 1
                """)
            
            managers = []
            total_effectiveness = 0
            total_managers = 0
            
            for row in managers_data:
                manager_id, name, level, effectiveness, span, team_size = row
                effectiveness = effectiveness or 0.0
                span = span or 0
                team_size = team_size or 0
                
                managers.append({
                    'id': manager_id,
                    'name': name,
                    'level': level,
                    'effectiveness_score': effectiveness,
                    'span_of_control': span,
                    'team_size': team_size
                })
                
                total_effectiveness += effectiveness
                total_managers += 1
            
            avg_effectiveness = total_effectiveness / total_managers if total_managers > 0 else 0
            
            return {
                'total_managers': total_managers,
                'average_effectiveness': avg_effectiveness,
                'managers': managers,
                'level_distribution': self._get_level_distribution(managers),
                'effectiveness_ranges': self._get_effectiveness_ranges(managers)
            }
            
        except Exception as e:
            logger.error(f"Failed to generate management effectiveness report: {e}")
            return {"error": str(e)}
    
    def _generate_okr_alignment_report(self, level_filter: Optional[int]) -> Dict:
        """Generate OKR alignment report."""
        try:
            from .storage import query
            
            # Get cascading OKRs
            cascading_data = query("""
                SELECT co.parent_okr_id, co.child_okr_id, co.alignment_strength,
                       po.title as parent_title, co.title as child_title,
                       ptm.name as parent_owner, ctm.name as child_owner
                FROM cascading_okrs co
                JOIN objectives po ON co.parent_okr_id = po.id
                JOIN objectives co ON co.child_okr_id = co.id
                JOIN team_members ptm ON po.owner_id = ptm.id
                JOIN team_members ctm ON co.owner_id = ctm.id
            """)
            
            alignments = []
            total_alignment = 0
            total_relationships = 0
            
            for row in cascading_data:
                parent_id, child_id, strength, parent_title, child_title, parent_owner, child_owner = row
                
                alignments.append({
                    'parent_okr_id': parent_id,
                    'child_okr_id': child_id,
                    'alignment_strength': strength,
                    'parent_title': parent_title,
                    'child_title': child_title,
                    'parent_owner': parent_owner,
                    'child_owner': child_owner
                })
                
                total_alignment += strength
                total_relationships += 1
            
            avg_alignment = total_alignment / total_relationships if total_relationships > 0 else 0
            
            return {
                'total_cascading_relationships': total_relationships,
                'average_alignment': avg_alignment,
                'alignments': alignments,
                'alignment_distribution': self._get_alignment_distribution(alignments)
            }
            
        except Exception as e:
            logger.error(f"Failed to generate OKR alignment report: {e}")
            return {"error": str(e)}
    
    def _generate_span_of_control_report(self, level_filter: Optional[int]) -> Dict:
        """Generate span of control analysis report."""
        try:
            from .storage import query
            
            # Get span of control data
            if level_filter is not None:
                span_data = query("""
                    SELECT tm.id, tm.name, h.level, h.span_of_control,
                           ms.efficiency_score, ms.workload_score
                    FROM team_members tm
                    JOIN org_hierarchy h ON tm.id = h.member_id
                    LEFT JOIN management_spans ms ON tm.id = ms.manager_id
                    WHERE h.level = ? AND h.is_active = 1
                """, (level_filter,))
            else:
                span_data = query("""
                    SELECT tm.id, tm.name, h.level, h.span_of_control,
                           ms.efficiency_score, ms.workload_score
                    FROM team_members tm
                    JOIN org_hierarchy h ON tm.id = h.member_id
                    LEFT JOIN management_spans ms ON tm.id = ms.manager_id
                    WHERE h.is_active = 1
                """)
            
            spans = []
            total_span = 0
            total_managers = 0
            
            for row in span_data:
                manager_id, name, level, span, efficiency, workload = row
                span = span or 0
                efficiency = efficiency or 0.0
                workload = workload or 0.0
                
                spans.append({
                    'id': manager_id,
                    'name': name,
                    'level': level,
                    'span_of_control': span,
                    'efficiency_score': efficiency,
                    'workload_score': workload,
                    'optimal_range': self._get_optimal_span_range(level)
                })
                
                total_span += span
                total_managers += 1
            
            avg_span = total_span / total_managers if total_managers > 0 else 0
            
            return {
                'total_managers': total_managers,
                'average_span_of_control': avg_span,
                'spans': spans,
                'span_distribution': self._get_span_distribution(spans),
                'efficiency_analysis': self._get_efficiency_analysis(spans)
            }
            
        except Exception as e:
            logger.error(f"Failed to generate span of control report: {e}")
            return {"error": str(e)}
    
    def _generate_collaboration_report(self, level_filter: Optional[int]) -> Dict:
        """Generate cross-level collaboration report."""
        try:
            from .storage import query
            
            # Get delegation data
            delegation_data = query("""
                SELECT cld.id, cld.from_manager_id, cld.to_manager_id,
                       cld.delegation_type, cld.authority_level, cld.status,
                       ftm.name as from_name, ttm.name as to_name
                FROM cross_level_delegations cld
                JOIN team_members ftm ON cld.from_manager_id = ftm.id
                JOIN team_members ttm ON cld.to_manager_id = ttm.id
                WHERE cld.status = 'Active'
            """)
            
            delegations = []
            for row in delegation_data:
                del_id, from_id, to_id, del_type, auth_level, status, from_name, to_name = row
                
                delegations.append({
                    'id': del_id,
                    'from_manager_id': from_id,
                    'to_manager_id': to_id,
                    'from_name': from_name,
                    'to_name': to_name,
                    'delegation_type': del_type,
                    'authority_level': auth_level,
                    'status': status
                })
            
            return {
                'total_active_delegations': len(delegations),
                'delegations': delegations,
                'collaboration_patterns': self._analyze_collaboration_patterns(delegations),
                'authority_distribution': self._get_authority_distribution(delegations)
            }
            
        except Exception as e:
            logger.error(f"Failed to generate collaboration report: {e}")
            return {"error": str(e)}
    
    def _generate_insights(self, data: Dict, report_type: str) -> List[str]:
        """Generate insights from report data."""
        insights = []
        
        try:
            if report_type == "Management Effectiveness":
                avg_effectiveness = data.get('average_effectiveness', 0)
                if avg_effectiveness > 0.8:
                    insights.append("Management effectiveness is excellent across the organization")
                elif avg_effectiveness > 0.6:
                    insights.append("Management effectiveness is good with room for improvement")
                else:
                    insights.append("Management effectiveness needs significant improvement")
                
                total_managers = data.get('total_managers', 0)
                insights.append(f"Organization has {total_managers} active managers")
            
            elif report_type == "OKR Alignment":
                avg_alignment = data.get('average_alignment', 0)
                if avg_alignment > 0.7:
                    insights.append("Strong OKR alignment across organizational levels")
                elif avg_alignment > 0.5:
                    insights.append("Moderate OKR alignment with opportunities for improvement")
                else:
                    insights.append("Weak OKR alignment - needs attention")
            
            elif report_type == "Span of Control":
                avg_span = data.get('average_span_of_control', 0)
                if avg_span > 10:
                    insights.append("Average span of control is high - potential for burnout")
                elif avg_span < 5:
                    insights.append("Average span of control is low - potential for micromanagement")
                else:
                    insights.append("Span of control is within optimal range")
            
            elif report_type == "Cross-Level Collaboration":
                total_delegations = data.get('total_active_delegations', 0)
                if total_delegations > 20:
                    insights.append("High level of cross-level collaboration")
                elif total_delegations > 10:
                    insights.append("Moderate cross-level collaboration")
                else:
                    insights.append("Limited cross-level collaboration")
            
        except Exception as e:
            logger.error(f"Failed to generate insights: {e}")
            insights.append("Unable to generate insights due to data processing error")
        
        return insights
    
    def _generate_recommendations(self, data: Dict, report_type: str) -> List[str]:
        """Generate recommendations from report data."""
        recommendations = []
        
        try:
            if report_type == "Management Effectiveness":
                avg_effectiveness = data.get('average_effectiveness', 0)
                if avg_effectiveness < 0.6:
                    recommendations.append("Implement management training programs")
                    recommendations.append("Establish regular management coaching sessions")
                    recommendations.append("Review and improve management processes")
            
            elif report_type == "OKR Alignment":
                avg_alignment = data.get('average_alignment', 0)
                if avg_alignment < 0.5:
                    recommendations.append("Establish OKR cascading workshops")
                    recommendations.append("Implement OKR alignment review processes")
                    recommendations.append("Provide OKR training for all managers")
            
            elif report_type == "Span of Control":
                avg_span = data.get('average_span_of_control', 0)
                if avg_span > 10:
                    recommendations.append("Consider restructuring to reduce span of control")
                    recommendations.append("Implement delegation training")
                    recommendations.append("Add team leads to distribute management load")
                elif avg_span < 5:
                    recommendations.append("Consolidate teams to optimize management efficiency")
                    recommendations.append("Encourage manager development for larger teams")
            
            elif report_type == "Cross-Level Collaboration":
                total_delegations = data.get('total_active_delegations', 0)
                if total_delegations < 10:
                    recommendations.append("Encourage more cross-level collaboration")
                    recommendations.append("Establish delegation guidelines and training")
                    recommendations.append("Create cross-functional project opportunities")
            
        except Exception as e:
            logger.error(f"Failed to generate recommendations: {e}")
            recommendations.append("Unable to generate recommendations due to data processing error")
        
        return recommendations
    
    # Helper methods for data analysis
    def _get_level_distribution(self, managers: List[Dict]) -> Dict:
        """Get distribution of managers by level."""
        distribution = {}
        for manager in managers:
            level = manager['level']
            distribution[level] = distribution.get(level, 0) + 1
        return distribution
    
    def _get_effectiveness_ranges(self, managers: List[Dict]) -> Dict:
        """Get distribution of effectiveness scores."""
        ranges = {
            'excellent': 0,  # > 0.8
            'good': 0,       # 0.6 - 0.8
            'fair': 0,       # 0.4 - 0.6
            'poor': 0        # < 0.4
        }
        
        for manager in managers:
            score = manager['effectiveness_score']
            if score > 0.8:
                ranges['excellent'] += 1
            elif score > 0.6:
                ranges['good'] += 1
            elif score > 0.4:
                ranges['fair'] += 1
            else:
                ranges['poor'] += 1
        
        return ranges
    
    def _get_alignment_distribution(self, alignments: List[Dict]) -> Dict:
        """Get distribution of alignment strengths."""
        ranges = {
            'strong': 0,     # > 0.7
            'moderate': 0,   # 0.4 - 0.7
            'weak': 0        # < 0.4
        }
        
        for alignment in alignments:
            strength = alignment['alignment_strength']
            if strength > 0.7:
                ranges['strong'] += 1
            elif strength > 0.4:
                ranges['moderate'] += 1
            else:
                ranges['weak'] += 1
        
        return ranges
    
    def _get_span_distribution(self, spans: List[Dict]) -> Dict:
        """Get distribution of span of control."""
        ranges = {
            'optimal': 0,    # 6-10
            'high': 0,       # > 10
            'low': 0         # < 6
        }
        
        for span in spans:
            span_value = span['span_of_control']
            if 6 <= span_value <= 10:
                ranges['optimal'] += 1
            elif span_value > 10:
                ranges['high'] += 1
            else:
                ranges['low'] += 1
        
        return ranges
    
    def _get_optimal_span_range(self, level: int) -> str:
        """Get optimal span range for management level."""
        ranges = {
            1: "6-8",   # M1
            2: "4-6",   # M2
            3: "3-5",   # M3
            4: "2-4",   # M4
            5: "1-3",   # Director
            6: "1-2",   # VP
            7: "1-2"    # C-Level
        }
        return ranges.get(level, "5-8")
    
    def _get_efficiency_analysis(self, spans: List[Dict]) -> Dict:
        """Analyze efficiency based on span of control."""
        efficient_managers = 0
        total_managers = len(spans)
        
        for span in spans:
            span_value = span['span_of_control']
            efficiency = span['efficiency_score']
            
            # Consider efficient if within optimal range and efficiency > 0.7
            if 6 <= span_value <= 10 and efficiency > 0.7:
                efficient_managers += 1
        
        return {
            'efficient_managers': efficient_managers,
            'efficiency_percentage': (efficient_managers / total_managers * 100) if total_managers > 0 else 0
        }
    
    def _analyze_collaboration_patterns(self, delegations: List[Dict]) -> Dict:
        """Analyze patterns in cross-level collaboration."""
        patterns = {
            'upward_delegation': 0,    # To higher level
            'downward_delegation': 0,  # To lower level
            'lateral_delegation': 0    # Same level
        }
        
        # This would require level information from hierarchy
        # For now, return placeholder
        return patterns
    
    def _get_authority_distribution(self, delegations: List[Dict]) -> Dict:
        """Get distribution of delegation authority levels."""
        distribution = {}
        for delegation in delegations:
            auth_level = delegation['authority_level']
            distribution[auth_level] = distribution.get(auth_level, 0) + 1
        return distribution
