
import urllib3
import warnings
import ssl
import os

# Disable SSL warnings for development/testnet
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

# Set environment variable to disable SSL verification for testnet
os.environ['PYTHONHTTPSVERIFY'] = '0'
