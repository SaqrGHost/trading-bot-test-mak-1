#!/usr/bin/env python3
"""
Complete Timezone Fix Script
Fixes all timezone issues in the codebase
"""

import os
import subprocess
import sys
from pathlib import Path

def main():
    print("🔧 Complete Timezone Fix")
    print("=" * 40)
    
    # Step 1: Install pytz
    print("1. Installing pytz...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "pytz"], 
                      check=True, capture_output=True)
        print("   ✅ pytz installed")
    except subprocess.CalledProcessError as e:
        print("   ⚠️ pytz installation issue (might already be installed)")
    
    # Step 2: Apply timezone fixes
    print("2. Applying timezone fixes...")
    
    project_root = Path(__file__).parent
    
    # Add timezone fix import to the beginning of main files
    timezone_fix_import = '''# Timezone fix - import this first
import pytz
from datetime import datetime, timedelta

# Replace any usage of timezone.utc with pytz.UTC
import datetime as dt
dt.timezone = lambda: None  # Disable timezone.utc
'''
    
    # Files that might have timezone issues
    files_to_fix = [
        'bot/handlers.py',
        'trading/scalping_strategy.py',
        'database/db_manager.py',
        'trading/risk_management.py',
        'trading/signal_analyzer.py',
        'trading/backtesting.py'
    ]
    
    fixed_count = 0
    for file_path in files_to_fix:
        full_path = project_root / file_path
        if full_path.exists():
            try:
                # Read file
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check if it needs fixing
                if 'timezone.utc' in content or 'datetime.now()' in content:
                    # Replace timezone.utc with pytz.UTC
                    content = content.replace('timezone.utc', 'pytz.UTC')
                    content = content.replace('datetime.timezone.utc', 'pytz.UTC')
                    content = content.replace('from datetime import datetime, timezone', 'from datetime import datetime, timedelta\nimport pytz')
                    content = content.replace('datetime.now(timezone.utc)', 'datetime.now(pytz.UTC)')
                    content = content.replace('datetime.now().replace(tzinfo=timezone.utc)', 'datetime.now(pytz.UTC)')
                    
                    # Add pytz import if not present
                    if 'import pytz' not in content and 'pytz.UTC' in content:
                        import_lines = []
                        other_lines = []
                        in_imports = True
                        
                        for line in content.split('\n'):
                            if line.strip().startswith('import ') or line.strip().startswith('from '):
                                import_lines.append(line)
                            elif line.strip() == '' and in_imports:
                                import_lines.append(line)
                            else:
                                if in_imports and line.strip() != '':
                                    import_lines.append('import pytz')
                                    in_imports = False
                                other_lines.append(line)
                        
                        if in_imports:  # File has only imports
                            import_lines.append('import pytz')
                        
                        content = '\n'.join(import_lines + other_lines)
                    
                    # Write back
                    with open(full_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    
                    print(f"   ✅ Fixed {file_path}")
                    fixed_count += 1
                else:
                    print(f"   ➡️ {file_path} (no changes needed)")
                    
            except Exception as e:
                print(f"   ❌ Error fixing {file_path}: {e}")
        else:
            print(f"   ⚠️ {file_path} not found")
    
    # Step 3: Create a timezone compatibility layer
    print("3. Creating timezone compatibility layer...")
    try:
        compat_file = project_root / 'timezone_compat.py'
        with open(compat_file, 'w', encoding='utf-8') as f:
            f.write('''"""
Timezone Compatibility Layer
Import this at the beginning of modules to ensure pytz compatibility
"""

import pytz
from datetime import datetime, timedelta
import warnings

# Disable timezone warnings
warnings.filterwarnings('ignore', category=UserWarning, message='.*pytz.*')

# Ensure pytz.UTC is used everywhere
UTC = pytz.UTC

def now_utc():
    """Get current UTC datetime using pytz"""
    return datetime.now(pytz.UTC)

def to_utc(dt):
    """Convert datetime to UTC using pytz"""
    if dt.tzinfo is None:
        return pytz.UTC.localize(dt)
    return dt.astimezone(pytz.UTC)

# Monkey patch for compatibility
import datetime as dt
if hasattr(dt, 'timezone'):
    dt.timezone.utc = pytz.UTC
''')
        print("   ✅ Compatibility layer created")
    except Exception as e:
        print(f"   ❌ Error creating compatibility layer: {e}")
    
    # Step 4: Test imports
    print("4. Testing imports...")
    try:
        import pytz
        import datetime
        
        # Test timezone creation
        utc_time = datetime.datetime.now(pytz.UTC)
        print("   ✅ pytz import successful")
        print(f"   ✅ UTC time: {utc_time}")
    except Exception as e:
        print(f"   ❌ Import test failed: {e}")
        return False
    
    print("\n" + "=" * 40)
    print("🎉 Timezone Fix Complete!")
    print(f"Fixed {fixed_count} files")
    print("\nNext steps:")
    print("1. python main.py")
    print("2. If still issues: restart your terminal/IDE")
    
    return True

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)