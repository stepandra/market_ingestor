import os
import yaml

def test_docker_compose_exists():
    assert os.path.exists("docker-compose.yml")

def test_questdb_service_configured():
    if not os.path.exists("docker-compose.yml"):
        return

    with open("docker-compose.yml", "r") as f:
        compose_config = yaml.safe_load(f)
    
    assert "services" in compose_config
    assert "questdb" in compose_config["services"]
    questdb = compose_config["services"]["questdb"]
    assert "questdb/questdb" in questdb["image"]
    assert "9000:9000" in questdb["ports"] or "9000" in questdb["ports"]
    assert "9009:9009" in questdb["ports"] or "9009" in questdb["ports"]
