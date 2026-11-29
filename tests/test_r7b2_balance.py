"""Constrain R7-B2 to recovery pacing and keep the full campaign playable."""
import unittest

import main
from tests.balance_driver import historical_recovery
from tools.r7b2_balance_qa import r7b2_recovery, sample


class R7B2BalanceTests(unittest.TestCase):
    @r7b2_recovery()
    def test_recovery_changes_preserve_warning_combat_and_entry_contracts(self):
        recovery = ('recovery_ticks', 'rook_recovery_ticks', 'knight_recovery_ticks',
                    'bishop_recovery_ticks', 'queen_recovery_ticks', 'king_recovery_ticks')
        measured = {
            1: (54, 90, 72, 240, 180, 90), 2: (54, 90, 72, 240, 180, 90),
            3: (45, 76, 61, 205, 180, 76), 5: (45, 90, 61, 205, 180, 76),
            10: (44, 75, 60, 240, 180, 79), 14: (35, 63, 46, 173, 174, 62),
            15: (30, 71, 46, 153, 128, 62), 19: (33, 59, 48, 163, 175, 62),
            20: (51, 86, 69, 231, 175, 87), 24: (30, 83, 65, 150, 180, 90),
            25: (30, 83, 65, 150, 180, 90),
        }
        warnings_and_movement = (
            'telegraph_ticks', 'rook_telegraph_ticks', 'knight_telegraph_ticks',
            'bishop_telegraph_ticks', 'queen_telegraph_ticks', 'king_telegraph_ticks',
            'move_ticks', 'rook_move_ticks', 'king_move_ticks', 'knight_retry_ticks',
        )
        resolver_fields = ('pawn_damage', 'rook_damage', 'knight_damage', 'bishop_damage',
                           'queen_damage', 'king_damage', 'player_invulnerability_ticks')
        for stage in range(1, 26):
            with self.subTest(stage=stage):
                current = main._new_stage_game(stage)
                with historical_recovery():
                    original = main._new_stage_game(stage)
                if stage in measured:
                    self.assertEqual(tuple(getattr(current.encounter, name) for name in recovery),
                                     measured[stage])
                for name in warnings_and_movement:
                    self.assertEqual(getattr(current.encounter, name), getattr(original.encounter, name), name)
                for name in resolver_fields:
                    self.assertEqual(getattr(current.resolver, name), getattr(original.resolver, name), name)
                actual = [(e.kind, e.position, e.initial_delay_ticks, e.health.max_hp) for e in current.encounter.enemies]
                expected = [(e.kind, e.position, e.initial_delay_ticks, e.health.max_hp) for e in original.encounter.enemies]
                self.assertEqual(actual, expected)
                self.assertEqual(current.player.position, original.player.position)
                self.assertEqual(current.player.health.max_hp, original.player.health.max_hp)
                if current.boss:
                    current.advance(265)
                    self.assertTrue(current.playing)
                    pulse = current.encounter.pulse.event
                    self.assertIsNotNone(pulse)
                    self.assertEqual((pulse.start_tick, pulse.hit_tick), (265, 385))

    def test_latest_growth_preserves_survival_and_escape_in_both_r7b_profiles(self):
        before, after = sample('r7b'), sample('r7b2')
        for mode in ('independent', 'campaigns'):
            for old, new in zip(before[mode], after[mode], strict=True):
                with self.subTest(mode=mode, style=new['style'], policy=new['policy']):
                    previous, current = old['rows'], new['rows']
                    self.assertEqual(len(previous), 25)
                    self.assertEqual(len(current), 25)
                    self.assertEqual(previous[:2], current[:2])
                    self.assertEqual([row['stage'] for row in current if row['result'] == 'BOSS_CLEAR'],
                                     [5, 10, 15, 20, 25])
                    for first, second in zip(previous, current, strict=True):
                        self.assertIn(second['result'], ('UPGRADE', 'BOSS_CLEAR'))
                        for key in ('trapped_damage', 'simultaneous_due', 'followup_hits'):
                            self.assertLessEqual(second[key], first[key], (second['stage'], key))
                    final = current[-1]
                    self.assertGreaterEqual(final['perfect_parries'], 1)
                    self.assertEqual([entry['hit'] - entry['start'] for entry in final['pulse']], [120])
