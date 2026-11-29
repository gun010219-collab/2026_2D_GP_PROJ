"""Regression coverage for R7-B3 pressure, recovery and carried health."""
import unittest

import main
from combat_balance import r7b2_recovery_reductions, r7b3_recovery_reductions
from tools.r7b2_balance_qa import r7b3_recovery, sample


class R7B3BalanceTests(unittest.TestCase):
    @r7b3_recovery()
    def test_stage_recovery_changes_keep_boss_openings(self):
        # Expected recovery in ticks, paired with the matching encounter field.
        changes = {
            7: {'recovery_ticks': 40},
            10: {'recovery_ticks': 32},
            11: {'recovery_ticks': 24, 'rook_recovery_ticks': 47},
            12: {'bishop_recovery_ticks': 130},
            13: {'knight_recovery_ticks': 38},
            17: {'rook_recovery_ticks': 45, 'bishop_recovery_ticks': 134},
            18: {'bishop_recovery_ticks': 137},
            19: {'knight_recovery_ticks': 40},
            21: {'rook_recovery_ticks': 83},
            22: {'knight_recovery_ticks': 62},
            23: {'knight_recovery_ticks': 65},
        }
        changed_stages = []
        for stage in range(1, 26):
            with self.subTest(stage=stage):
                game = main._new_stage_game(stage)
                baseline = r7b2_recovery_reductions(game.chapter, stage=stage)
                if r7b3_recovery_reductions(game.chapter, stage=stage) != baseline:
                    changed_stages.append(stage)
                for field, ticks in changes.get(stage, {}).items():
                    self.assertEqual(getattr(game.encounter, field), ticks)
                if game.boss:
                    game.advance(265)
                    self.assertTrue(game.playing)
                    pulse = game.encounter.pulse.event
                    self.assertIsNotNone(pulse)
                    self.assertEqual((pulse.start_tick, pulse.hit_tick), (265, 385))
        self.assertEqual(changed_stages, list(changes))

    def test_campaigns_and_independent_fights_preserve_survival_and_escape(self):
        before, after = sample('r7b2'), sample('r7b3')
        for mode in ('campaigns', 'independent'):
            for old, new in zip(before[mode], after[mode], strict=True):
                with self.subTest(mode=mode, build=new['style'], strategy=new['policy']):
                    previous, current = old['rows'], new['rows']
                    self.assertEqual(len(current), 25)
                    self.assertEqual(previous[:5], current[:5])
                    self.assertEqual([r['stage'] for r in current if r['result'] == 'BOSS_CLEAR'],
                                     [5, 10, 15, 20, 25])
                    for first, second in zip(previous, current, strict=True):
                        self.assertIn(second['result'], ('UPGRADE', 'BOSS_CLEAR'))
                        for key in ('trapped_damage', 'simultaneous_due', 'followup_hits'):
                            self.assertLessEqual(second[key], first[key], (second['stage'], key))
                        if mode == 'campaigns':
                            self.assertGreaterEqual(second['hp'], first['hp'], second['stage'])
