#!/usr/bin/env python3
"""
Nexus ERP - Lines of Code (LOC) Counter
Measures meaningful lines of code across the ERP codebase.
Excludes build artifacts, virtual environments, VCS, and temporary files.
"""

import os
import sys
from pathlib import Path
from collections import defaultdict

# Extensions to track
EXTENSIONS = {
    'Python (Production)': ['.py'],
    'HTML / Templates': ['.html', '.jinja', '.jinja2'],
    'CSS / Styling': ['.css', '.scss'],
    'JavaScript': ['.js'],
    'SQL': ['.sql'],
    'Configuration & Data': ['.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.env.example', 'Dockerfile', 'docker-compose.yml'],
    'Documentation': ['.md', '.rst', '.txt'],
}

# Directories to strictly exclude
EXCLUDED_DIRS = {
    '.git', '.svn', '.hg', '__pycache__', '.pytest_cache', '.mypy_cache',
    'venv', '.venv', 'env', '.env', 'node_modules', 'dist', 'build',
    'staticfiles', 'static_root', 'media', 'htmlcov', '.tox',
    '.idea', '.vscode', '.system_generated', 'scratch', 'site-packages'
}

# Files to exclude
EXCLUDED_FILES = {
    'package-lock.json', 'yarn.lock', 'poetry.lock', 'Pipfile.lock'
}

def is_excluded(path: Path) -> bool:
    for part in path.parts:
        if part in EXCLUDED_DIRS or part.startswith('.gemini'):
            return True
    if path.name in EXCLUDED_FILES:
        return True
    return False

def count_file(filepath: Path):
    """Counts total lines, blank lines, and non-blank lines."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        total = len(lines)
        blank = 0
        comment = 0
        code = 0
        
        suffix = filepath.suffix.lower()
        is_py = suffix == '.py'
        is_js = suffix == '.js'
        is_css = suffix in ('.css', '.scss')
        is_html = suffix in ('.html', '.jinja')
        
        in_multiline_comment = False
        
        for line in lines:
            stripped = line.strip()
            if not stripped:
                blank += 1
                continue
            
            if is_py:
                if stripped.startswith('#'):
                    comment += 1
                elif stripped.startswith('"""') or stripped.startswith("'''"):
                    comment += 1
                    if len(stripped) == 3 or (stripped.count('"""') < 2 and stripped.count("'''") < 2):
                        in_multiline_comment = not in_multiline_comment
                elif in_multiline_comment:
                    comment += 1
                    if '"""' in stripped or "'''" in stripped:
                        in_multiline_comment = False
                else:
                    code += 1
            elif is_js or is_css:
                if stripped.startswith('//'):
                    comment += 1
                elif stripped.startswith('/*'):
                    comment += 1
                    if '*/' not in stripped:
                        in_multiline_comment = True
                elif in_multiline_comment:
                    comment += 1
                    if '*/' in stripped:
                        in_multiline_comment = False
                else:
                    code += 1
            elif is_html:
                if stripped.startswith('<!--'):
                    comment += 1
                    if '-->' not in stripped:
                        in_multiline_comment = True
                elif in_multiline_comment:
                    comment += 1
                    if '-->' in stripped:
                        in_multiline_comment = False
                else:
                    code += 1
            else:
                if stripped.startswith('#') or stripped.startswith('--'):
                    comment += 1
                else:
                    code += 1
                    
        return total, code, comment, blank
    except Exception as e:
        return 0, 0, 0, 0

def classify_file(filepath: Path) -> str:
    suffix = filepath.suffix.lower()
    name = filepath.name.lower()
    
    # Check test vs production python
    if suffix == '.py':
        parts = [p.lower() for p in filepath.parts]
        if 'tests' in parts or filepath.name.startswith('test_') or filepath.name.endswith('_test.py'):
            return 'Python (Tests)'
        return 'Python (Production)'
        
    for category, exts in EXTENSIONS.items():
        if suffix in exts or name in exts:
            return category
    return 'Other'

def analyze_directory(root_dir: Path):
    stats = defaultdict(lambda: {'files': 0, 'total': 0, 'code': 0, 'comment': 0, 'blank': 0})
    app_stats = defaultdict(lambda: {'files': 0, 'total': 0, 'code': 0})
    
    for root, dirs, files in os.walk(root_dir):
        # Prune excluded dirs
        dirs[:] = [d for d in dirs if d not in EXCLUDED_DIRS and not d.startswith('.')]
        
        for file in files:
            filepath = Path(root) / file
            if is_excluded(filepath):
                continue
            
            category = classify_file(filepath)
            if category == 'Other':
                continue
                
            total, code, comment, blank = count_file(filepath)
            stats[category]['files'] += 1
            stats[category]['total'] += total
            stats[category]['code'] += code
            stats[category]['comment'] += comment
            stats[category]['blank'] += blank
            
            # Track app level stats
            try:
                rel = filepath.relative_to(root_dir)
                if len(rel.parts) > 1 and rel.parts[0] == 'apps':
                    app_name = rel.parts[1]
                    app_stats[app_name]['files'] += 1
                    app_stats[app_name]['total'] += total
                    app_stats[app_name]['code'] += code
            except Exception:
                pass
                
    return stats, app_stats

def main():
    root = Path(__file__).resolve().parent.parent
    if len(sys.argv) > 1:
        root = Path(sys.argv[1]).resolve()
        
    print("=" * 80)
    print(f" NEXUS ERP - LINES OF CODE (LOC) AUDIT REPORT")
    print(f" Root Directory: {root}")
    print("=" * 80)
    
    stats, app_stats = analyze_directory(root)
    
    header = f"{'Category':<24} | {'Files':>6} | {'Code LOC':>10} | {'Comments':>9} | {'Blank':>8} | {'Total LOC':>10}"
    print(header)
    print("-" * len(header))
    
    grand_files = 0
    grand_code = 0
    grand_comment = 0
    grand_blank = 0
    grand_total = 0
    
    # Priority order
    order = [
        'Python (Production)',
        'Python (Tests)',
        'HTML / Templates',
        'CSS / Styling',
        'JavaScript',
        'SQL',
        'Configuration & Data',
        'Documentation',
    ]
    
    for cat in order:
        if cat in stats:
            s = stats[cat]
            print(f"{cat:<24} | {s['files']:>6} | {s['code']:>10,} | {s['comment']:>9,} | {s['blank']:>8,} | {s['total']:>10,}")
            grand_files += s['files']
            grand_code += s['code']
            grand_comment += s['comment']
            grand_blank += s['blank']
            grand_total += s['total']
            
    print("=" * len(header))
    print(f"{'GRAND TOTAL':<24} | {grand_files:>6} | {grand_code:>10,} | {grand_comment:>9,} | {grand_blank:>8,} | {grand_total:>10,}")
    print("=" * len(header))
    
    if app_stats:
        print("\n--- APP-BY-APP BREAKDOWN (apps/) ---")
        app_header = f"{'App Name':<22} | {'Files':>6} | {'Code LOC':>10} | {'Total LOC':>10}"
        print(app_header)
        print("-" * len(app_header))
        for app, data in sorted(app_stats.items()):
            print(f"{app:<22} | {data['files']:>6} | {data['code']:>10,} | {data['total']:>10,}")
        print("-" * len(app_header))
        
    print(f"\nTarget Requirement: 50,000+ LOC")
    if grand_total >= 50000:
        print(f"STATUS: [PASS] Target achieved with {grand_total:,} Total LOC ({grand_code:,} Code LOC).\n")
    else:
        print(f"STATUS: [IN PROGRESS] Current: {grand_total:,} Total LOC ({grand_code:,} Code LOC). Remaining to target: {50000 - grand_total:,} lines.\n")

if __name__ == '__main__':
    main()
