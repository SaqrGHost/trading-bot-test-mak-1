#!/usr/bin/env python3
"""
Emergency Test - Direct connection test
"""

# Emergency SSL bypass
import ssl
import urllib3
import warnings
import os

urllib3.disable_warnings()
warnings.filterwarnings('ignore')
os.environ['PYTHONHTTPSVERIFY'] = '0'

# Patch SSL
original_context = ssl.create_default_context
def bypass_ssl(*args, **kwargs):
    context = original_context(*args, **kwargs)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context
ssl.create_default_context = bypass_ssl

print("Emergency SSL bypass applied")

# Test connection
try:
    import requests
    response = requests.get('https://testnet.binance.vision/', verify=False, timeout=10)
    print(f"Testnet reachable: {response.status_code}")
    
    # Test with API keys
    from pathlib import Path
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    
    from utils.config import Config
    config = Config()
    
    from binance.client import Client
    client = Client(
        config.BINANCE_API_KEY,
        config.BINANCE_SECRET_KEY, 
        testnet=True,
        requests_params={'verify': False}
    )
    
    client.ping()
    print("Binance API: Connected!")
    
    account = client.get_account()
    print("Account access: OK!")
    
    print("\n*** SUCCESS! The bot should work now! ***")
    print("Run: python main.py")
    
except Exception as e:
    print(f"Error: {e}")

input("Press Enter to exit...")