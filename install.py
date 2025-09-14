#!/usr/bin/env python3
"""
Installation script for Manager Square (Manager²)
Automates the setup process for the management productivity tool.
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8 or higher is required")
        print(f"Current version: {version.major}.{version.minor}.{version.micro}")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} detected")
    return True

def install_dependencies():
    """Install required dependencies."""
    print("\n📦 Installing dependencies...")
    
    try:
        # Upgrade pip first
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        
        # Install requirements
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        
        print("✅ Dependencies installed successfully")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def create_desktop_shortcut():
    """Create desktop shortcut (Windows/Linux)."""
    system = platform.system()
    
    if system == "Windows":
        create_windows_shortcut()
    elif system == "Linux":
        create_linux_shortcut()
    elif system == "Darwin":  # macOS
        create_macos_shortcut()

def create_windows_shortcut():
    """Create Windows desktop shortcut."""
    try:
        import winshell
        from win32com.client import Dispatch
        
        desktop = winshell.desktop()
        path = os.path.join(desktop, "Manager Square.lnk")
        target = os.path.join(os.getcwd(), "managersquare_single.py")
        wDir = os.getcwd()
        icon = target
        
        shell = Dispatch('WScript.Shell')
        shortcut = shell.CreateShortCut(path)
        shortcut.Targetpath = sys.executable
        shortcut.Arguments = f'"{target}"'
        shortcut.WorkingDirectory = wDir
        shortcut.IconLocation = icon
        shortcut.save()
        
        print("✅ Windows desktop shortcut created")
        
    except ImportError:
        print("⚠️  Desktop shortcut creation skipped (requires pywin32)")

def create_linux_shortcut():
    """Create Linux desktop shortcut."""
    desktop_file = Path.home() / "Desktop" / "manager-square.desktop"
    
    desktop_entry = f"""[Desktop Entry]
Version=1.0
Type=Application
Name=Manager Square
Comment=Management Productivity Tool
Exec={sys.executable} {os.path.abspath('managersquare_single.py')}
Icon=applications-office
Terminal=false
Categories=Office;
"""
    
    try:
        with open(desktop_file, 'w') as f:
            f.write(desktop_entry)
        
        # Make executable
        os.chmod(desktop_file, 0o755)
        
        print("✅ Linux desktop shortcut created")
        
    except Exception as e:
        print(f"⚠️  Desktop shortcut creation failed: {e}")

def create_macos_shortcut():
    """Create macOS application bundle."""
    print("⚠️  macOS shortcut creation not implemented")
    print("   You can run the app with: python managersquare_single.py")

def setup_directories():
    """Create necessary directories."""
    print("\n📁 Setting up directories...")
    
    try:
        # Create config directory
        config_dir = Path.home() / ".managersquare"
        config_dir.mkdir(exist_ok=True)
        
        # Create exports directory
        exports_dir = config_dir / "exports"
        exports_dir.mkdir(exist_ok=True)
        
        # Create logs directory
        logs_dir = config_dir / "logs"
        logs_dir.mkdir(exist_ok=True)
        
        print(f"✅ Directories created in {config_dir}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to create directories: {e}")
        return False

def test_installation():
    """Test the installation by importing modules."""
    print("\n🧪 Testing installation...")
    
    try:
        # Test PySide6 import
        import PySide6
        print("✅ PySide6 imported successfully")
        
        # Test managersquare import
        sys.path.insert(0, os.getcwd())
        import managersquare
        print("✅ Manager Square modules imported successfully")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import test failed: {e}")
        return False

def main():
    """Main installation process."""
    print("🚀 Manager Square (Manager²) Installation")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        sys.exit(1)
    
    # Setup directories
    if not setup_directories():
        sys.exit(1)
    
    # Test installation
    if not test_installation():
        sys.exit(1)
    
    # Create desktop shortcut
    create_desktop_shortcut()
    
    print("\n" + "=" * 50)
    print("🎉 Installation completed successfully!")
    print("\n📋 Next steps:")
    print("1. Run the application:")
    print("   python managersquare_single.py")
    print("\n2. Or use the modular version:")
    print("   python -m managersquare.app")
    print("\n3. Check the README.md for detailed usage instructions")
    print("\n💡 Tip: The application stores data in ~/.managersquare/")
    print("=" * 50)

if __name__ == "__main__":
    main()
