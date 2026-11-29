"""Live stage recovery and pressure checks for the current campaign profile."""
import unittest

import main
from tests.balance_driver import STYLES, historical_recovery
from tools.r7b_balance_qa import compare, independent, r7b_recovery


class R7BalanceTests(unittest.TestCase):
    @r7b_recovery()
    def test_live_factory_applies_only_the_expected_recovery(self):
        baseline = (54,90,72,240,180,90)
        fields = ('recovery_ticks','rook_recovery_ticks','knight_recovery_ticks',
                  'bishop_recovery_ticks','queen_recovery_ticks','king_recovery_ticks')
        chapters = ((54,90,72,240,180,90), (51,86,68,235,180,90),
                    (50,86,68,231,174,86), (51,86,69,231,175,87),
                    (48,83,65,228,180,90))
        stages = {10: (51,86,68,240,180,90), 16: (51,86,72,231,175,87), 21: (48,90,72,228,180,90),
                  22: (48,83,72,228,180,90)}
        for stage in range(1,26):
            with self.subTest(stage=stage):
                encounter = main._new_stage_game(stage).encounter
                self.assertEqual(tuple(getattr(encounter,field) for field in fields),
                                 stages.get(stage,chapters[(stage-1)//5]))
                self.assertEqual((encounter.telegraph_ticks,encounter.rook_telegraph_ticks,
                                  encounter.knight_telegraph_ticks,encounter.bishop_telegraph_ticks,
                                  encounter.queen_telegraph_ticks,encounter.king_telegraph_ticks),
                                 (39,48,36,108,72,48))
                self.assertEqual((encounter.move_ticks,encounter.rook_move_ticks,
                                  encounter.king_move_ticks,encounter.knight_retry_ticks),(132,72,72,72))
                with historical_recovery():
                    old = main._new_stage_game(stage).encounter
                self.assertEqual(tuple(getattr(old,field) for field in fields),baseline)
                layout = lambda e: [(x.data_id,x.position,x.initial_delay_ticks,x.health.max_hp)
                                    for x in e.enemies]
                self.assertEqual(layout(encounter),layout(old))

    def test_dense_stages_preserve_clears_and_do_not_add_overlap_or_trapped_hits(self):
        def sample():
            return {'rows': [independent(policy,build,stage)
                             for stage in (10,16,21,22,24,25) for policy in ('pursue','guard')
                             for build in STYLES]}
        with historical_recovery():
            before = sample()
        with r7b_recovery():
            after = sample()
        result = compare(before,after)
        self.assertEqual(result,dict(new_losses=[],new_trapped_damage=[],more_same_tick_releases=[]))
