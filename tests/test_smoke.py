"""
Basic smoke tests to ensure CI pipeline works
"""
import pytest
import os
import sys


@pytest.mark.unit
def test_python_version():
    """Test that Python version is correct"""
    assert sys.version_info >= (3, 11), "Python 3.11+ required"


@pytest.mark.unit  
def test_basic_math():
    """Sanity check that pytest is working"""
    assert 1 + 1 == 2
    assert 2 * 2 == 4


@pytest.mark.unit
def test_env_variables():
    """Test environment variable handling"""
    # Should not fail even if vars not set
    val = os.getenv("NON_EXISTENT_VAR", "default")
    assert val == "default"


@pytest.mark.unit
def test_project_structure():
    """Verify project structure exists"""
    assert os.path.exists("src/services"), "src/services directory should exist"
    assert os.path.exists("infra"), "infra directory should exist"
    assert os.path.exists("tests"), "tests directory should exist"

