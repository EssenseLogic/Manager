
from typing import List, Dict, Any

def eisenhower_quadrant(urgency:int, importance:int) -> int:
    return (1 if urgency else 2) if importance else (3 if urgency else 4)

def burnout_risk(tasks: List[Dict[str, Any]]) -> float:
    total = len(tasks) or 1
    q1 = [t for t in tasks if t.get('quadrant') == 1 and t.get('status') != 'done']
    overdue = [t for t in tasks if t.get('due_date') and t.get('status') != 'done']
    risk = (len(q1)*2 + len(overdue)) / (total*3) * 100
    return round(min(100, risk), 1)
