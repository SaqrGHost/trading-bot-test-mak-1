#!/usr/bin/env python3
"""
Simple Installation Test (Windows Compatible)
Tests if all required packages are properly installed
"""

import sys
import os

def test_installation():
    print("Crypto Trading Bot - Installation Test")
    print("=" * 50)
    print(f"Python: {sys.version}")
    print("-" * 50)
    
    # Essential packages for the bot
    packages_to_test = [
        ('telegram', 'python-telegram-bot', True),
        ('binance', 'python-binance', True), 
        ('pandas', 'pandas', True),
        ('numpy', 'numpy', True),
        ('sqlalchemy', 'SQLAlchemy', True),
        ('dotenv', 'python-dotenv', True),
        ('aiohttp', 'aiohttp', True),
        ('requests', 'requests', True),
        ('matplotlib', 'matplotlib', True),
        ('json', 'json (built-in)', True),
        ('sqlite3', 'sqlite3 (built-in)', True),
        ('datetime', 'datetime (built-in)', True),
        ('asyncio', 'asyncio (built-in)', True)
    ]
    
    # Optional packages
    optional_packages = [
        ('talib', 'TA-Lib', False),
        ('ta', 'ta (alternative)', False),
        ('seaborn', 'seaborn', False),
        ('openpyxl', 'openpyxl', False)
    ]
    
    failed_essential = []
    failed_optional = []
    
    print("Testing Essential Packages:")
    for module, package, required in packages_to_test:
        try:
            __import__(module)
            print(f"[OK] {package}")
        except ImportError as e:
            print(f"[FAIL] {package} - {str(e)}")
            if required:
                failed_essential.append(package)
    
    print("\nTesting Optional Packages:")
    for module, package, required in optional_packages:
        try:
            __import__(module)
            print(f"[OK] {package}")
        except ImportError:
            print(f"[SKIP] {package} - not installed")
            failed_optional.append(package)
    
    # Check for technical analysis library
    has_ta_lib = False
    try:
        import talib
        has_ta_lib = True
        print("\n[INFO] TA-Lib is available")
    except ImportError:
        try:
            import ta
            has_ta_lib = True  
            print("\n[INFO] Alternative TA library is available")
        except ImportError:
            print("\n[WARN] No technical analysis library found")
    
    # Results
    print("\n" + "=" * 50)
    print("INSTALLATION TEST RESULTS:")
    print("=" * 50)
    
    if failed_essential:
        print("FAILED ESSENTIAL PACKAGES:")
        for package in failed_essential:
            print(f"  - {package}")
        print("\nThe bot will NOT work without these packages!")
        return False
    else:
        print("*** ALL ESSENTIAL PACKAGES: OK ***")
    
    if failed_optional and not has_ta_lib:
        print("\nMISSING TECHNICAL ANALYSIS:")
        print("  - No TA-Lib or alternative found")
        print("  - Try: pip install TA-Lib")
        print("  - Or: pip install ta")
    
    print(f"\nEssential packages: {len(packages_to_test)} / {len(packages_to_test)} installed")
    print(f"Optional packages: {len(optional_packages) - len(failed_optional)} / {len(optional_packages)} installed")
    
    if not failed_essential:
        print("\n*** INSTALLATION SUCCESSFUL ***")
        print("The bot is ready to run!")
        return True
    else:
        print("\n*** INSTALLATION INCOMPLETE ***")
        return False

if __name__ == "__main__":
    success = test_installation()
    
    if success:
        print("\nNext steps:")
        print("1. Copy .env.example to .env")
        print("2. Edit .env with your API keys")
        print("3. Run: python main.py")
    else:
        print("\nPlease fix the failed packages and try again.")
        
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)