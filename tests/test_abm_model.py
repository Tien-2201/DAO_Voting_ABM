import pandas as pd
from src.agents import Agent
from src.environment import DAOEnvironment
from src.model import DAOModel

def test_agent_model_seeded_participation_and_proposal_reset():
    profile={'agent_id':'test-wallet','voter':'0xabc','participation_propensity':1.0,
             'observed_participation_rate':1.0,'vote_history':[
                 {'proposal_id_norm':'p1','proposal_id':'p1','voting_power':10,'choice':'1'},
                 {'proposal_id_norm':'p2','proposal_id':'p2','voting_power':20,'choice':'2'}]}
    proposals=pd.DataFrame([{'proposal_id':'p1','proposal_id_norm':'p1','title':'One','choices_parsed':['Yes','No']},
                          {'proposal_id':'p2','proposal_id_norm':'p2','title':'Two','choices_parsed':['Yes','No']}])
    agents=[Agent(profile)]; model=DAOModel(agents,DAOEnvironment(proposals),random_seed=5)
    r1=model.run_proposal('p1'); assert r1['votes'][0]['participated'] and r1['votes'][0]['voting_power']==10
    r2=model.run_proposal('p2'); assert r2['votes'][0]['participated'] and r2['votes'][0]['voting_power']==20
    assert agents[0].current_proposal_id=='p2'
