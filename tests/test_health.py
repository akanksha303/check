from fastapi.testclient import TestClient

from src.BackendBackendapi.deps import runtime_state
from src.BackendBackendmain import app

client = TestClient(app)


def test_health_and_fifty_clients_loaded() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}

    clients_res = client.get("/clients")
    assert clients_res.status_code == 200
    assert len(clients_res.json()) == 50


def test_simulation_status_and_compliance_endpoint() -> None:
    sim_id = runtime_state.runner.simulation_id
    status_res = client.get(f"/simulation/{sim_id}/status")
    assert status_res.status_code == 200
    assert status_res.json()["simulation_id"] == sim_id

    comp_res = client.get("/compliance/summary")
    assert comp_res.status_code == 200
    assert comp_res.json()["executed_compliance_violations"] == 0