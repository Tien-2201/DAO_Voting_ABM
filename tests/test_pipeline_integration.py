from src.dashboard_utils import load_processed
from src.simulation_runner import run_multiple_proposals

def test_pipeline_load_calibrate_profiles_and_batch_simulate():
    _,processed,calibrated,profiles=load_processed()
    assert len(calibrated)==836 and len(profiles)==836
    results, failures=run_multiple_proposals(profiles,processed['proposals'],processed['proposals'].proposal_id_norm.iloc[:3].tolist(),runs=1,seed=202)
    assert len(results)==3 and not failures
    assert results.participation_rate.between(0,1).all()
