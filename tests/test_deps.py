import os

def test_pyproject_toml_exists():
    assert os.path.exists("pyproject.toml")

def test_pyproject_deps():
    if not os.path.exists("pyproject.toml"):
        return
    
    with open("pyproject.toml", "r") as f:
        content = f.read()
    
    assert "uvloop" in content
    assert "orjson" in content
    # questdb-rs might be just questdb
    assert "questdb" in content
