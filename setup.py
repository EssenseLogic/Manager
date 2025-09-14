"""
Setup script for Manager Square (Manager²) package distribution.
"""

from setuptools import setup, find_packages
import os

# Read the README file
def read_readme():
    with open("README.md", "r", encoding="utf-8") as fh:
        return fh.read()

# Read requirements
def read_requirements():
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        return [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="managersquare",
    version="1.0.0",
    author="Manager Square Team",
    author_email="",
    description="A comprehensive PySide6 desktop application for management productivity",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/managersquare",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business",
        "Topic :: Office/Business :: Scheduling",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=0.991",
        ],
        "optional": [
            "requests>=2.28.0",
            "matplotlib>=3.6.0",
            "pandas>=1.5.0",
            "python-dateutil>=2.8.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "managersquare=managersquare.app:main",
            "managersquare-single=managersquare_single:main",
        ],
    },
    include_package_data=True,
    package_data={
        "managersquare": [
            "data/*.json",
            "data/templates/*.md",
            "resources/icons/*",
        ],
    },
    keywords="management, productivity, okr, tasks, team, manager, eisenhower, pyside6",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/managersquare/issues",
        "Source": "https://github.com/yourusername/managersquare",
        "Documentation": "https://github.com/yourusername/managersquare/blob/main/README.md",
    },
)
