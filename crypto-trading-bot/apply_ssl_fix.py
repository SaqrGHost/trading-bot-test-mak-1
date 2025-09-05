#!/usr/bin/env python3
"""
Direct SSL Fix Application
Applies SSL fixes directly to the Binance client
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def apply_ssl_fix():
    print("🔧 Applying Direct SSL Fix...")
    
    # Apply SSL bypass
    try:
        import ssl_bypass
        print("✅ SSL bypass loaded")
    except ImportError:
        print("⚠️  SSL bypass not found, applying manual fix")
        
        import urllib3
        import warnings
        import ssl
        
        urllib3.disable_warnings()
        warnings.filterwarnings('ignore')
        os.environ['PYTHONHTTPSVERIFY'] = '0'
        
        # Monkey patch SSL
        _original_context = ssl.create_default_context
        def no_verify_context(*args, **kwargs):
            context = _original_context(*args, **kwargs)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            return context
        ssl.create_default_context = no_verify_context
        print("✅ Manual SSL fix applied")
    
    # Test the fix
    print("\n🧪 Testing Binance connection...")
    try:
        from utils.config import Config
        config = Config()
        
        from binance.client import Client
        
        # Create client with explicit SSL bypass
        client = Client(
            api_key=config.BINANCE_API_KEY,
            api_secret=config.BINANCE_SECRET_KEY,
            testnet=True,
            requests_params={
                'verify': False,
                'timeout': 30
            }
        )
        
        # Test connection
        result = client.ping()
        print("✅ Binance ping: OK")
        
        server_time = client.get_server_time()
        print("✅ Server time: OK")
        
        account = client.get_account()
        print("✅ Account access: OK")
        
        print("\n🎉 SSL fix successful!")
        print("The bot should work now.")
        return True
        
    except Exception as e:
        print(f"❌ SSL fix test failed: {e}")
        return False

def main():
    print("🚀 Crypto Trading Bot - Direct SSL Fix")
    print("=" * 50)
    
    success = apply_ssl_fix()
    
    if success:
        print("\n✅ SSL fix applied successfully!")
        print("\nNext steps:")
        print("1. python main.py")
        print("2. Or: python safe_start.py")
        print("\nThe bot is ready to run! 🚀")
    else:
        print("\n❌ SSL fix failed")
        print("\nTroubleshooting:")
        print("1. Check internet connection")
        print("2. Verify Binance API keys")
        print("3. Try using a VPN")
    
    input("\nPress Enter to exit...")
    return success

if __name__ == "__main__":
    main()