#!/usr/bin/env python3
"""
Simple Timezone Fix - Replace all timezone.utc with pytz.UTC
"""

import os
import re
from pathlib import Path

def fix_file(file_path):
    """Fix timezone issues in a single file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Add pytz import if not present but needed
        if ('timezone.utc' in content or 'datetime.timezone.utc' in content) and 'import pytz' not in content:
            # Find the best place to add pytz import
            lines = content.split('\n')
            import_section_end = 0
            
            for i, line in enumerate(lines):
                if (line.strip().startswith('import ') or 
                    line.strip().startswith('from ') or 
                    line.strip() == '' or 
                    line.strip().startswith('#')):
                    import_section_end = i
                else:
                    break
            
            # Insert pytz import
            lines.insert(import_section_end, 'import pytz')
            content = '\n'.join(lines)
        
        # Replace timezone references
        replacements = [
            ('from datetime import datetime, timezone', 'from datetime import datetime, timedelta\nimport pytz'),
            ('datetime.timezone.utc', 'pytz.UTC'),
            ('timezone.utc', 'pytz.UTC'),
            ('datetime.now(timezone.utc)', 'datetime.now(pytz.UTC)'),
            ('datetime.now().replace(tzinfo=timezone.utc)', 'datetime.now(pytz.UTC)'),
        ]
        
        for old, new in replacements:
            content = content.replace(old, new)
        
        # Fix any remaining import issues
        content = re.sub(r'import pytz, timedelta', 'from datetime import timedelta\nimport pytz', content)
        
        # Only write if content changed
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        return False
        
    except Exception as e:
        print(f"Error fixing {file_path}: {e}")
        return False

def main():
    print("🔧 Simple Timezone Fix")
    print("=" * 30)
    
    project_root = Path(__file__).parent
    
    # Files that need fixing
    files_to_check = [
        'trading/scalping_strategy.py',
        'database/db_manager.py', 
        'trading/risk_management.py',
        'trading/signal_analyzer.py',
        'trading/backtesting.py',
        'utils/logger.py'
    ]
    
    fixed_count = 0
    for file_rel_path in files_to_check:
        file_path = project_root / file_rel_path
        if file_path.exists():
            if fix_file(file_path):
                print(f"✅ Fixed {file_rel_path}")
                fixed_count += 1
            else:
                print(f"➡️ {file_rel_path} (no changes needed)")
        else:
            print(f"⚠️ {file_rel_path} not found")
    
    print(f"\n🎉 Fixed {fixed_count} files")
    print("\nNow try: python main.py")

if __name__ == "__main__":
    main()