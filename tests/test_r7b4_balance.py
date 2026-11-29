"""Keep the selected R7-B4 pacing and its inherited progression intact."""
import unittest

import main
from combat_balance import recovery_reductions, r7b2_recovery_reductions, r7b3_recovery_reductions
from tools.r7b2_balance_qa import sample


class R7B4BalanceTests(unittest.TestCase):
    def test_kept_profiles_and_chapter_four_recovery_ticks(self):
        expected = {
            16: {'rook': 20},
            17: {'bishop': 58},
            18: {'bishop': 77},
            19: {'knight': 6},
        }
        fields = {'rook': ('rook_recovery_ticks', 90), 'bishop': ('bishop_recovery_ticks', 240),
                  'knight': ('knight_recovery_ticks', 72)}
        for stage in range(1, 26):
            with self.subTest(stage=stage):
                game = main._new_stage_game(stage)
                reference = r7b2_recovery_reductions if game.chapter == 5 else r7b3_recovery_reductions
                adjustments = expected.get(stage, {})
                self.assertEqual(recovery_reductions(game.chapter, stage=stage),
                                 reference(game.chapter, stage=stage) | adjustments)
                for kind, cut in adjustments.items():
                    field, original_ticks = fields[kind]
                    self.assertEqual(getattr(game.encounter, field), original_ticks - cut)

    def test_preserved_chapters_and_mixed_fight_survival(self):
        b2, b3, b4 = sample('r7b2'), sample('r7b3'), sample('r7b4')
        for mode in ('campaigns', 'independent'):
            latest = []
            for previous, harder, current in zip(b2[mode], b3[mode], b4[mode], strict=True):
                with self.subTest(mode=mode, build=current['style'], strategy=current['policy']):
                    rows = current['rows']
                    self.assertEqual(len(rows), 25)
                    self.assertEqual(rows[:15], harder['rows'][:15])
                    self.assertEqual(rows[20:], previous['rows'][20:])
                    self.assertEqual([row['stage'] for row in rows if row['result'] == 'BOSS_CLEAR'],
                                     [5, 10, 15, 20, 25])
                    for old, new in zip(harder['rows'][15:20], rows[15:20], strict=True):
                        self.assertIn(new['result'], ('UPGRADE', 'BOSS_CLEAR'))
                        for key in ('trapped_damage', 'simultaneous_due', 'followup_hits'):
                            self.assertLessEqual(new[key], old[key], (new['stage'], key))
                        if mode == 'campaigns':
                            self.assertEqual((new['start_hp'], new['hp']), (old['start_hp'], old['hp']))
                    latest.extend(rows)
            for chapter, expected in ((4, 64.15), (5, 77.70)):
                group = [r for r in latest if (r['stage'] - 1) // 5 + 1 == chapter]
                rate = 3600 * sum(r['attack_starts'] for r in group) / sum(r['ticks'] for r in group)
                self.assertAlmostEqual(rate, expected, places=2)
