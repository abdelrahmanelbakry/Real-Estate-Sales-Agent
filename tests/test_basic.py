"""Basic test to verify testing setup works."""

import pytest


def test_pytest_basic():
    """Basic test to verify pytest is working."""
    assert True


def test_imports():
    """Test that basic imports work."""
    import sys
    import os
    assert "pytest" in sys.modules


def test_python_version():
    """Test Python version."""
    import sys
    assert sys.version_info >= (3, 11)


class TestBasicFunctionality:
    """Test basic functionality."""
    
    def test_math_operations(self):
        """Test basic math operations."""
        assert 1 + 1 == 2
        assert 2 * 2 == 4
        assert 10 / 2 == 5
    
    def test_string_operations(self):
        """Test basic string operations."""
        assert "hello".upper() == "HELLO"
        assert "world".lower() == "world"
        assert "test" in "testing"
    
    def test_list_operations(self):
        """Test basic list operations."""
        items = [1, 2, 3]
        assert len(items) == 3
        assert 2 in items
        assert items[0] == 1
