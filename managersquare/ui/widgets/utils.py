
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QPushButton
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

# Modern color palette
COLORS = {
    'primary': '#2563eb',
    'primary_dark': '#1d4ed8',
    'secondary': '#64748b',
    'success': '#059669',
    'warning': '#d97706',
    'danger': '#dc2626',
    'info': '#0891b2',
    'background': '#f8fafc',
    'surface': '#ffffff',
    'surface_dark': '#f1f5f9',
    'text': '#1e293b',
    'text_muted': '#64748b',
    'border': '#e2e8f0',
    'border_dark': '#cbd5e1'
}

def pill(text: str, color: str = 'info', size: str = 'medium') -> QWidget:
    """Create a modern pill-shaped label with color coding."""
    w = QLabel(text)
    
    # Size variants
    sizes = {
        'small': 'padding:4px 8px;font-size:12px;',
        'medium': 'padding:6px 12px;font-size:14px;',
        'large': 'padding:8px 16px;font-size:16px;'
    }
    
    # Color variants
    colors = {
        'primary': f'background:{COLORS["primary"]};color:white;',
        'secondary': f'background:{COLORS["secondary"]};color:white;',
        'success': f'background:{COLORS["success"]};color:white;',
        'warning': f'background:{COLORS["warning"]};color:white;',
        'danger': f'background:{COLORS["danger"]};color:white;',
        'info': f'background:{COLORS["info"]};color:white;',
        'light': f'background:{COLORS["surface_dark"]};color:{COLORS["text"]};',
        'muted': f'background:{COLORS["border"]};color:{COLORS["text_muted"]};'
    }
    
    style = f"""
        {sizes.get(size, sizes['medium'])}
        {colors.get(color, colors['info'])}
        border-radius:20px;
        font-weight:500;
        border:none;
    """
    w.setStyleSheet(style)
    w.setAlignment(Qt.AlignCenter)
    return w

def card(title: str, inner: QWidget, subtitle: str = None) -> QWidget:
    """Create a modern card container with title and optional subtitle."""
    box = QFrame()
    box.setFrameShape(QFrame.NoFrame)
    
    # Card styling
    box.setStyleSheet(f"""
        QFrame {{
            background-color: {COLORS['surface']};
            border: 1px solid {COLORS['border']};
            border-radius: 12px;
            margin: 4px;
        }}
    """)
    
    layout = QVBoxLayout(box)
    layout.setContentsMargins(16, 16, 16, 16)
    layout.setSpacing(8)
    
    # Title
    head = QLabel(title)
    head.setStyleSheet(f"""
        font-size: 16px;
        font-weight: 600;
        color: {COLORS['text']};
        margin-bottom: 4px;
    """)
    layout.addWidget(head)
    
    # Optional subtitle
    if subtitle:
        subtitle_label = QLabel(subtitle)
        subtitle_label.setStyleSheet(f"""
            font-size: 12px;
            color: {COLORS['text_muted']};
            margin-bottom: 8px;
        """)
        layout.addWidget(subtitle_label)
    
    # Content
    layout.addWidget(inner)
    return box

def modern_button(text: str, button_type: str = 'primary', size: str = 'medium') -> QPushButton:
    """Create a modern styled button."""
    btn = QPushButton(text)
    
    # Size variants
    sizes = {
        'small': 'padding:6px 12px;font-size:12px;min-height:28px;',
        'medium': 'padding:8px 16px;font-size:14px;min-height:36px;',
        'large': 'padding:12px 24px;font-size:16px;min-height:44px;'
    }
    
    # Button type variants
    types = {
        'primary': f"""
            background-color: {COLORS['primary']};
            color: white;
            border: none;
        """,
        'secondary': f"""
            background-color: {COLORS['surface_dark']};
            color: {COLORS['text']};
            border: 1px solid {COLORS['border']};
        """,
        'success': f"""
            background-color: {COLORS['success']};
            color: white;
            border: none;
        """,
        'danger': f"""
            background-color: {COLORS['danger']};
            color: white;
            border: none;
        """,
        'warning': f"""
            background-color: {COLORS['warning']};
            color: white;
            border: none;
        """,
        'ghost': f"""
            background-color: transparent;
            color: {COLORS['primary']};
            border: 1px solid {COLORS['primary']};
        """
    }
    
    hover_styles = {
        'primary': f'background-color: {COLORS["primary_dark"]};',
        'secondary': f'background-color: {COLORS["border"]};',
        'success': 'background-color: #047857;',
        'danger': 'background-color: #b91c1c;',
        'warning': 'background-color: #b45309;',
        'ghost': f'background-color: {COLORS["primary"]};color: white;'
    }
    
    style = f"""
        QPushButton {{
            {sizes.get(size, sizes['medium'])}
            {types.get(button_type, types['primary'])}
            border-radius: 8px;
            font-weight: 500;
        }}
        QPushButton:hover {{
            {hover_styles.get(button_type, hover_styles['primary'])}
        }}
        QPushButton:pressed {{
            transform: translateY(1px);
        }}
        QPushButton:disabled {{
            background-color: {COLORS['border']};
            color: {COLORS['text_muted']};
        }}
    """
    
    btn.setStyleSheet(style)
    return btn

def section_header(text: str, level: int = 1) -> QLabel:
    """Create a styled section header."""
    header = QLabel(text)
    
    # Header level styles
    styles = {
        1: f"""
            font-size: 24px;
            font-weight: 700;
            color: {COLORS['text']};
            margin: 16px 0 8px 0;
        """,
        2: f"""
            font-size: 20px;
            font-weight: 600;
            color: {COLORS['text']};
            margin: 12px 0 6px 0;
        """,
        3: f"""
            font-size: 18px;
            font-weight: 600;
            color: {COLORS['text']};
            margin: 8px 0 4px 0;
        """,
        4: f"""
            font-size: 16px;
            font-weight: 600;
            color: {COLORS['text']};
            margin: 6px 0 2px 0;
        """
    }
    
    header.setStyleSheet(styles.get(level, styles[1]))
    return header

def status_indicator(status: str, size: str = 'small') -> QWidget:
    """Create a status indicator with color coding."""
    status_colors = {
        'active': 'success',
        'completed': 'success',
        'done': 'success',
        'in_progress': 'warning',
        'pending': 'info',
        'todo': 'info',
        'cancelled': 'danger',
        'blocked': 'danger',
        'overdue': 'danger'
    }
    
    color = status_colors.get(status.lower(), 'muted')
    return pill(status.title(), color, size)

def metric_card(title: str, value: str, subtitle: str = None, trend: str = None) -> QWidget:
    """Create a metric display card."""
    container = QFrame()
    container.setFrameShape(QFrame.NoFrame)
    
    container.setStyleSheet(f"""
        QFrame {{
            background-color: {COLORS['surface']};
            border: 1px solid {COLORS['border']};
            border-radius: 12px;
            padding: 16px;
            margin: 4px;
        }}
    """)
    
    layout = QVBoxLayout(container)
    layout.setContentsMargins(16, 16, 16, 16)
    layout.setSpacing(4)
    
    # Title
    title_label = QLabel(title)
    title_label.setStyleSheet(f"""
        font-size: 12px;
        font-weight: 500;
        color: {COLORS['text_muted']};
        text-transform: uppercase;
        letter-spacing: 0.5px;
    """)
    layout.addWidget(title_label)
    
    # Value
    value_label = QLabel(value)
    value_label.setStyleSheet(f"""
        font-size: 28px;
        font-weight: 700;
        color: {COLORS['text']};
        margin: 4px 0;
    """)
    layout.addWidget(value_label)
    
    # Subtitle and trend
    if subtitle or trend:
        footer_layout = QVBoxLayout()
        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setStyleSheet(f"""
                font-size: 12px;
                color: {COLORS['text_muted']};
            """)
            footer_layout.addWidget(subtitle_label)
        
        if trend:
            trend_label = QLabel(trend)
            trend_label.setStyleSheet(f"""
                font-size: 12px;
                color: {COLORS['success']};
                font-weight: 500;
            """)
            footer_layout.addWidget(trend_label)
        
        layout.addLayout(footer_layout)
    
    return container
