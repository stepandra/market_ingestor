import pytest

def test_py_clob_client_installed():
    try:
        import py_clob_client
    except ImportError:
        pytest.fail("py-clob-client is not installed")
