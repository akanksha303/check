from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from src.BackendBackendapi.deps import RuntimeState, get_runtime
from src.BackendBackendsimulation.metrics import SimulationSummary

router = APIRouter(prefix="/simulation", tags=["simulation"])


class SimulationRunRequest(BaseModel):
    max_steps: int | None = None


@router.post("/start", response_model=SimulationSummary)
def start_simulation(
    req: SimulationRunRequest | None = None,
    runtime: RuntimeState = Depends(get_runtime),
) -> SimulationSummary:
    steps = req.max_steps if req is not None else None
    return runtime.runner.run_until_complete(max_steps=steps)


@router.post("/pause", response_model=dict[str, str])
def pause_simulation(runtime: RuntimeState = Depends(get_runtime)) -> dict[str, str]:
    status_val = runtime.runner.pause()
    return {"simulation_id": runtime.runner.simulation_id, "status": status_val.value}


@router.post("/resume", response_model=dict[str, str])
def resume_simulation(runtime: RuntimeState = Depends(get_runtime)) -> dict[str, str]:
    status_val = runtime.runner.resume()
    return {"simulation_id": runtime.runner.simulation_id, "status": status_val.value}


@router.get("/{simulation_id}/status", response_model=SimulationSummary)
def get_simulation_status(
    simulation_id: str,
    runtime: RuntimeState = Depends(get_runtime),
) -> SimulationSummary:
    if simulation_id != runtime.runner.simulation_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return runtime.runner.summarize()