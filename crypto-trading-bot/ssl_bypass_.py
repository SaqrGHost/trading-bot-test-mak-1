"""
SSL Bypass for Binance Testnet
Must be imported before any SSL connections
"""

import ssl
import urllib3
import warnings
import os
import socket

# Disable SSL warnings globally
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings('ignore', message='Unverified HTTPS request')
warnings.filterwarnings('ignore', category=urllib3.exceptions.InsecureRequestWarning)

# Set environment variables
os.environ['PYTHONHTTPSVERIFY'] = '0'
os.environ['SSL_VERIFY'] = 'false'

# Create a permissive SSL context
def create_unverified_ssl_context():
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context

# Monkey patch SSL context creation
_original_create_default_context = ssl.create_default_context

def patched_create_default_context(*args, **kwargs):
    context = _original_create_default_context(*args, **kwargs)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context

# Apply the patch
ssl.create_default_context = patched_create_default_context

# Patch socket.create_connection for additional safety
_original_create_connection = socket.create_connection

def patched_create_connection(*args, **kwargs):
    # Remove SSL context from kwargs if present
    if 'context' in kwargs:
        del kwargs['context']
    return _original_create_connection(*args, **kwargs)

socket.create_connection = patched_create_connection

print("🔓 SSL bypass applied for testnet development")