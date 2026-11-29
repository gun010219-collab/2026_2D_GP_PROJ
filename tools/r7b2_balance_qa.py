"""Compare current growth and combat with each approved recovery profile."""
import argparse
from contextlib import contextmanager, nullcontext
from functools import wraps
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main
from combat_balance import r7b2_recovery_reductions, r7b3_recovery_reductions
from combat_resolution import CombatResolver
from release_game import launch
from tests.balance_driver import historical_recovery
from tools import r7c3_growth_qa as growth
from tools.action_pacing_experiment import observe, summarize
from tools.campaign_qa import trace_damage
from tools.chapter_art_play import session
from tools.r7b_balance_qa import r7b_recovery

def r7b2_recovery():
    return patch.object(main, 'recovery_reductions', r7b2_recovery_reductions)


def r7b3_recovery():
    return patch.object(main, 'recovery_reductions', r7b3_recovery_reductions)


PROFILES = {'remote': historical_recovery, 'r7b': r7b_recovery,
            'r7b2': r7b2_recovery, 'r7b3': r7b3_recovery, 'r7b4': nullcontext}
FOCUS_STAGES = (14, 19, 24, 25)
POLICIES = ('pursue', 'guard')


@contextmanager
def parry_opportunities(enabled):
    """Follow the live selector with the actual cooldown and prior inputs."""
    targets = set()
    if not enabled:
        yield targets
        return
    settle = CombatResolver.resolve_current_tick

    def sample(resolver):
        result = settle(resolver)
        next_tick = resolver.combat.tick + 1
        if resolver.parry.can_request(next_tick):
            target = resolver.parry_target(next_tick)
            if target is not None:
                targets.add(target.key)
        return result

    with patch.object(CombatResolver, 'resolve_current_tick', sample):
        yield targets


@contextmanager
def exclusive_pulse():
    adjudicate = CombatResolver.resolve_enemy_attack

    def check(resolver, event):
        pulse = resolver.encounter.pulse
        if pulse is not None and pulse.freeze_tick is not None:
            assert event.attack_kind == 'king_pulse', (resolver.combat.tick, event)
        return adjudicate(resolver, event)

    with patch.object(CombatResolver, 'resolve_enemy_attack', check):
        yield


def measure_battle(battle, stage, *args, **kwargs):
    with trace_damage() as traces, observe() as observations, exclusive_pulse(), \
         parry_opportunities(stage in FOCUS_STAGES) as targets:
        result = battle(*args, **kwargs)
    observation, = observations.values()
    resolver = observation['resolver']
    ledger = resolver.encounter.ledger
    records = list(ledger._records.values())
    observations = summarize(observation)
    hits = next(iter(traces.values()), [])
    pulse = observations['pulse']
    for entry in pulse:
        assert entry['hit'] - entry['start'] == 120
    blocked = [hit for hit in hits if hit['kind'] != 'king_pulse' and not hit['adjacent_safe_in_next18']]
    stats = dict(
        attack_starts=observations['attack_starts'],
        simultaneous_due=observations['simultaneous_due'],
        damage_taken=sum(hit['hp_before'] - hit['hp_after'] for hit in hits),
        damage_dealt=sum(enemy.health.max_hp - enemy.health.current_hp for enemy in resolver.encounter.enemies),
        followup_hits=sum(later['tick'] - first['tick'] <= 60 for first,later in zip(hits, hits[1:])),
        trapped_damage=len(blocked),
        normal_parries=sum(r.outcome == 'parried_normal' for r in records),
        perfect_parries=sum(r.outcome == 'parried_perfect' for r in records),
        pulse=pulse,
    )
    if stage in FOCUS_STAGES:
        stats.update(
            ready_parry_targets=len(targets),
            trapped_with_parry_opportunity=sum(
                r.outcome == 'hit' and r.event.key in targets
                and any(hit['tick'] == r.event.hit_tick for hit in blocked)
                for r in records),
            damage_trace=hits,
        )
    return result, stats


def sample(profile):
    campaigns = []
    independent = []
    fight, measure = growth.fight, growth.measure

    @wraps(fight)
    def record_campaign(flow, **kwargs):
        result, stats = measure_battle(fight, flow.game.stage_number, flow, **kwargs)
        campaign_stats.append(stats)
        return result

    @wraps(measure)
    def record_independent(style, stage, **kwargs):
        result, stats = measure_battle(measure, stage, style, stage, **kwargs)
        return result | stats

    with PROFILES[profile](), patch.object(growth, 'fight', record_campaign), \
         patch.object(growth, 'measure', record_independent):
        for style in growth.PRIORITIES:
            for policy in POLICIES:
                campaign_stats = []
                result = growth.campaign(style, policy)
                for row, stats in zip(result['rows'], campaign_stats, strict=True):
                    assert row['damage'] == stats['damage_taken']
                    row.update(stats)
                campaigns.append(result)
                independent.append(growth.independent(style, policy))
    return dict(campaigns=campaigns, independent=independent)


def play(profile, stage):
    with PROFILES[profile]():
        if stage:
            game, flow = session(stage)
            main.run_session(game, flow, default_art=True)
        else:
            with TemporaryDirectory(prefix=f'checkmate-{profile}-play-') as folder:
                launch(main._new_stage_game, main.run_session, path=Path(folder) / 'save.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output', type=Path)
    mode.add_argument('--play', type=int, choices=range(26), metavar='STAGE',
                      help='0 opens the title with an isolated save; 1-25 open developer stages')
    parser.add_argument('--profile', choices=PROFILES, default='r7b4')
    args = parser.parse_args()
    if args.output:
        results = {}
        for profile in PROFILES:
            results[profile] = sample(profile)
            print(profile, 'campaigns completed:', sum(row['completed'] for row in results[profile]['campaigns']), flush=True)
        args.output.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    else:
        play(args.profile, args.play)
