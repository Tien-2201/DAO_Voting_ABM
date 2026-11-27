import numpy as np
import math
import pandas as pd
import pytest
from src.data_loader import load_uniswap_dataset
from src.data_processor import process_dataset
from src.data_validator import validate_dataset, check_required_columns
from src.calibration import calibrate_participation
from src.agent_profiles import build_agent_profiles
from src.agents import create_agents
from src.environment import DAOEnvironment
from src.model import DAOModel
from src.metrics import calculate_voting_power_metrics
from src.metrics import calculate_all_metrics
from src.scenarios import generate_synthetic_agents, apply_scenario


def test_local_dataset_pipeline_counts_and_validity():
    raw=load_uniswap_dataset(); report=validate_dataset(raw)
    processed=process_dataset(raw); cal=calibrate_participation(processed); profiles=build_agent_profiles(processed,cal)
    assert len(raw['votes']) == 4279
    assert raw['proposals'].proposal_id.nunique() == 20
    assert profiles.agent_id.nunique() == 836
    assert not report['errors']
    assert profiles.participation_propensity.between(0,1).all()
    assert profiles.vote_history.apply(lambda x: isinstance(x,list)).all()


def test_real_proposal_simulation_is_seed_reproducible():
    raw=load_uniswap_dataset(); processed=process_dataset(raw); cal=calibrate_participation(processed)
    profiles=build_agent_profiles(processed,cal); pid=processed['proposals'].proposal_id_norm.iloc[0]
    def run(): return DAOModel(create_agents(profiles),DAOEnvironment(processed['proposals']),42).run_proposal(pid)
    a,b=run(),run()
    assert a['participated_count']==b['participated_count']
    assert [v['participated'] for v in a['votes']]==[v['participated'] for v in b['votes']]
    assert math.isclose(a['total_participating_vp'],b['total_participating_vp'])


def test_metric_edgecases_and_top_percentile_definition():
    assert calculate_voting_power_metrics([])['hhi'] is None
    one=calculate_voting_power_metrics([{'voting_power':100,'participated':True}])
    assert one['hhi']==1 and one['gini']==0 and one['effective_voters']==1
    hundred=calculate_voting_power_metrics([{'voting_power':1,'participated':True} for _ in range(100)])
    assert math.isclose(hundred['hhi'],0.01)
    assert math.isclose(hundred['top1_share'],0.01) and math.isclose(hundred['top5_share'],0.05) and math.isclose(hundred['top10_share'],0.10)
    no_part=calculate_voting_power_metrics([{'voting_power':5,'participated':False}])
    assert no_part['participant_count']==0


def test_validator_does_not_silently_skip_missing_column():
    errors=check_required_columns(pd.DataFrame({'x':[1]}),['voter','vp'],'votes')
    assert errors and 'voter' in errors[0]
    rep=validate_dataset({'votes':pd.DataFrame({'voter':['a']}),'proposals':pd.DataFrame(), 'agent_profiles':pd.DataFrame()})
    assert rep['errors']


def test_synthetic_scenario_effects_are_seeded_and_valid():
    base=generate_synthetic_agents(200,'uniform',0.2,0.4,0.4,3,7)
    same=generate_synthetic_agents(200,'uniform',0.2,0.4,0.4,3,7)
    assert base.equals(same)
    concentrated=apply_scenario(base,'Voting Power Concentration')
    assert concentrated.voting_power.iloc[0] > base.voting_power.iloc[0]
    growth=apply_scenario(base,'Community Growth')
    assert len(growth)>len(base)
    assert growth.agent_id.is_unique
    with pytest.raises(ValueError): generate_synthetic_agents(5)


def test_multiple_proposal_runner_isolation_and_reproducibility():
    from src.simulation_runner import run_multiple_proposals
    raw=load_uniswap_dataset(); processed=process_dataset(raw); cal=calibrate_participation(processed)
    profiles=build_agent_profiles(processed,cal); ids=processed['proposals'].proposal_id_norm.iloc[:2].tolist()
    results, failures=run_multiple_proposals(profiles,processed['proposals'],ids,runs=2,seed=77)
    assert len(results)==4 and not failures
    assert set(results.proposal_id)==set(ids)
    again, fail2=run_multiple_proposals(profiles,processed['proposals'],ids,runs=2,seed=77)
    assert not fail2
    pd.testing.assert_frame_equal(results,again)


def test_validator_categorizes_invalid_voting_power():
    data={"votes":pd.DataFrame({"dao_id":["d"],"proposal_id":["p"],"vote_id":["v"],"voter":["0x"],"voting_power":[0],"choice":[1],"created":["bad"]}),
           "proposals":pd.DataFrame({"dao_id":["d"],"proposal_id":["p"],"title":["t"],"choices":["[]"],"start":[0],"end":[1]}),
           "agent_profiles":pd.DataFrame({"voter":["0x"]})}
    report=validate_dataset(data)
    assert report["errors"] and any("invalid Voting Power" in e for e in report["errors"])
    assert report["warnings"] and any("invalid timestamps" in w for w in report["warnings"])


def test_vectorized_synthetic_metrics_match_standard_metrics():
    from src.scenarios import summarize_voting_power_array
    vals=np.array([1.0,2.0,3.0,4.0,10.0])
    vector=summarize_voting_power_array(vals)
    regular=calculate_voting_power_metrics([{"voting_power":float(v),"participated":True} for v in vals])
    for key in ["hhi","gini","effective_voters","largest_holder_share","top1_share","top5_share","top10_share"]:
        assert math.isclose(vector[key],regular[key],rel_tol=1e-10,abs_tol=1e-10)


def test_synthetic_monte_carlo_output_seeded():
    from src.scenarios import run_synthetic_monte_carlo
    pop=generate_synthetic_agents(150,"skewed",0.25,0.45,0.2,3,101)
    a=run_synthetic_monte_carlo(pop,5,99); b=run_synthetic_monte_carlo(pop,5,99)
    pd.testing.assert_frame_equal(a,b)
    assert len(a)==5 and a.participation_rate.between(0,1).all()


def test_result_export_helpers_create_and_cleanup_files():
    from src.simulation_runner import save_real_result, save_batch_results
    from src.scenarios import save_synthetic_results, save_scenario_sweep, run_synthetic_monte_carlo
    from pathlib import Path
    raw=load_uniswap_dataset(); processed=process_dataset(raw); cal=calibrate_participation(processed)
    profiles=build_agent_profiles(processed,cal); pid=processed['proposals'].proposal_id_norm.iloc[0]
    result=DAOModel(create_agents(profiles),DAOEnvironment(processed['proposals']),42).run_proposal(pid)
    metrics=calculate_all_metrics(result); files=save_real_result(result,metrics)
    batch=pd.DataFrame([{"proposal_id":pid,"run":1,"participation_rate":metrics['participation']['participation_rate']}])
    batch_path=save_batch_results(batch)
    pop=generate_synthetic_agents(50,"uniform",0.1,0.4,0.2,2,22)
    syn=run_synthetic_monte_carlo(pop,2,11); syn_files=save_synthetic_results(syn,pop,{"seed":11})
    sweep_path=save_scenario_sweep(pd.DataFrame([{"scenario":"baseline"}]))
    created=[Path(x) for x in files+syn_files+[batch_path,sweep_path]]
    assert all(p.exists() and p.stat().st_size>0 for p in created)
    for path in created: path.unlink()


def test_validator_accepts_snapshot_structured_choice_map():
    sample={"votes":pd.DataFrame({"dao_id":["d"],"proposal_id":["p"],"vote_id":["v"],"voter":["wallet"],"voting_power":[1],"choice":["{\"1\": 1, \"2\": 1}"],"created":[1]}),
            "proposals":pd.DataFrame({"dao_id":["d"],"proposal_id":["p"],"title":["title"],"choices":["[\"A\", \"B\"]"],"start":[0],"end":[2]}),
            "agent_profiles":pd.DataFrame({"voter":["wallet"]})}
    report=validate_dataset(sample)
    assert not any("choice records malformed" in w for w in report["warnings"])
    assert any("structured JSON choice-map" in info for info in report["info"])
