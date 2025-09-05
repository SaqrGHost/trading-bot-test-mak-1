"""
Tests Package
Unit tests for the trading bot
"""

# Test configuration
import os
import sys

# Add project root to Python path for testing
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

__all__ = []