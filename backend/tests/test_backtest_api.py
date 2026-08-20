"""
Tests d'intégration des endpoints FastAPI de backtesting (/api/backtest/*).
"""

import pytest
from httpx import AsyncClient

from app.services.backtest_engine import BacktestEngine


@pytest.mark.asyncio
async def test_api_start_backtest_run_and_get_status(client: AsyncClient):
    # 1. Démarrer un run
    payload = {
        "name": "Test Backtest API",
        "start_date": "2023-01-01",
        "end_date": "2023-06-30",
        "initial_capital": 10000.0,
        "train_split_pct": 0.60,
        "val_split_pct": 0.20,
    }
    res = await client.post("/api/backtest/run", json=payload)
    assert res.status_code == 202
    data = res.json()
    assert "run_id" in data
    assert data["universe_mode"] == "survivor_only"
    assert "Attention" in data["survivorship_warning"]
    run_id = data["run_id"]

    # 2. Consulter le statut
    res_status = await client.get(f"/api/backtest/runs/{run_id}/status")
    assert res_status.status_code == 200
    status_data = res_status.json()
    assert status_data["run_id"] == run_id
    assert status_data["status"] in ["pending", "running", "completed", "failed"]


@pytest.mark.asyncio
async def test_api_duplicate_run_rejected_with_409(client: AsyncClient, monkeypatch):
    """Vérifie que lancer un 2e run pendant qu'un est actif renvoie HTTP 409 Conflict."""
    monkeypatch.setattr(BacktestEngine, "is_running", lambda: True)

    payload = {
        "name": "Run Concurrent",
        "start_date": "2023-01-01",
        "end_date": "2023-06-30",
    }
    res = await client.post("/api/backtest/run", json=payload)
    assert res.status_code == 409
    assert "déjà en cours" in res.json()["detail"]


@pytest.mark.asyncio
async def test_api_list_and_cancel_and_delete_runs(client: AsyncClient):
    # 1. Lister les runs
    res_list = await client.get("/api/backtest/runs")
    assert res_list.status_code == 200
    assert isinstance(res_list.json(), list)

    # 2. Créer un run
    res = await client.post(
        "/api/backtest/run",
        json={"name": "Run to Delete", "start_date": "2023-01-01", "end_date": "2023-03-01"},
    )
    assert res.status_code == 202
    run_id = res.json()["run_id"]

    # 3. Annuler le run
    res_cancel = await client.post(f"/api/backtest/runs/{run_id}/cancel")
    assert res_cancel.status_code == 200

    # 4. Consulter le rapport
    res_report = await client.get(f"/api/backtest/runs/{run_id}")
    assert res_report.status_code == 200
    assert res_report.json()["id"] == run_id

    # 5. Supprimer le run
    res_del = await client.delete(f"/api/backtest/runs/{run_id}")
    assert res_del.status_code == 204

    # 6. Vérifier la suppression
    res_not_found = await client.get(f"/api/backtest/runs/{run_id}")
    assert res_not_found.status_code == 404
