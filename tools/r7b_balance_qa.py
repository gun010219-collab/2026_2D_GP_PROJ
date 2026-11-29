"""Compare the historical and current recovery profiles with real combat and progression."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import main
from combat_balance import r7b_recovery_reductions
from tests.balance_driver import STYLES, historical_recovery, measure
from tools.action_pacing_experiment import observe, summarize
from tools.campaign_qa import campaign, trace_damage

CLEARED = ('UPGRADE', 'BOSS_CLEAR')


def r7b_recovery():
    return patch.object(main, 'recovery_reductions', r7b_recovery_reductions)


def independent(policy, style, stage):
    with trace_damage() as traces, observe() as observations:
        row = measure(style,stage,current=True,policy=policy)
    observation, = observations.values()
    ledger = observation['resolver'].encounter.ledger
    outcomes = Counter(record.outcome for record in ledger._records.values())
    status = summarize(observation)
    damage = [hit for hits in traces.values() for hit in hits]
    row.update(policy=policy, damage_taken=sum(hit['hp_before']-hit['hp_after'] for hit in damage),
               damage_dealt=sum(row['hp'])-sum(hp for _,hp in status['survivors']),
               normal_parries=outcomes['parried_normal'], perfect_parries=outcomes['parried_perfect'],
               attack_starts=status['attack_starts'], simultaneous_due=status['simultaneous_due'],
               trapped_damage=sum(hit['kind']!='king_pulse' and not hit['adjacent_safe_in_next18']
                                  for hit in damage),
               pulse=status['pulse'])
    return row


def sample(*, historical):
    with historical_recovery() if historical else r7b_recovery():
        rows = [independent(policy,style,stage)
                for policy in ('pursue','guard') for stage in range(1,26) for style in STYLES]
        campaigns = [campaign(style) for style in STYLES]
    return dict(rows=rows,campaigns=campaigns)


def compare(before, after):
    regression = {'new_losses': [], 'new_trapped_damage': [], 'more_same_tick_releases': []}
    for old,new in zip(before['rows'],after['rows'],strict=True):
        key = [old[name] for name in ('policy','stage','style')]
        assert key == [new[name] for name in ('policy','stage','style')]
        if old['stage'] <= 5 and old != new:
            raise AssertionError(f'Chapter1 changed: {key}')
        if old['result'] in CLEARED and new['result'] not in CLEARED:
            regression['new_losses'].append(key)
        if new['trapped_damage'] > old['trapped_damage']:
            regression['new_trapped_damage'].append(key)
        if new['simultaneous_due'] > old['simultaneous_due']:
            regression['more_same_tick_releases'].append(key)
        for pulse in new['pulse']:
            assert pulse['hit'] - pulse['start'] == 120, (key,pulse)
    return regression


def run():
    before, after = sample(historical=True), sample(historical=False)
    historical = json.loads((ROOT/'docs/QA_CAMPAIGN.json').read_text(encoding='utf-8'))
    assert json.loads(json.dumps(before['campaigns'])) == historical['campaigns']
    return dict(before=before,after=after,review=compare(before,after))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = run()
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    for policy in ('pursue','guard'):
        counts = [sum(row['result'] in CLEARED for row in result[phase]['rows']
                      if row['policy']==policy) for phase in ('before','after')]
        print(policy,'independent clears',counts)
    print('Pressure review',result['review'])
