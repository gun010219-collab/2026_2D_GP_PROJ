"""Chapter HP and recovery pacing for the playable campaign."""
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True, slots=True)
class CombatProfile:
    chapter: int
    pawn: int
    rook: int
    knight: int
    bishop: int
    king: int
    queen: int | None = None

    def __post_init__(self):
        if type(self.chapter) is not int or not 1 <= self.chapter <= 5:
            raise ValueError('Invalid balance chapter')
        if any(type(v) is not int or v <= 0 for v in (self.pawn,self.rook,self.knight,self.bishop,self.king)):
            raise ValueError('HP must be positive integers')
        if self.queen is not None and (type(self.queen) is not int or self.queen <= 0 or self.chapter < 3):
            raise ValueError('Invalid Queen HP profile')

    def hp(self, kind):
        if kind == 'queen':
            if type(self.queen) is not int or self.queen <= 0:
                raise ValueError('Queen requires an approved chapter profile')
            return self.queen
        if kind not in ('pawn','rook','knight','bishop','king'):
            raise ValueError('Unsupported balance piece')
        return getattr(self,kind)


PROFILES = MappingProxyType({
    1: CombatProfile(1,4,8,7,7,28),
    2: CombatProfile(2,7,12,9,9,50),
    3: CombatProfile(3,9,16,13,13,75,18),
    4: CombatProfile(4,13,21,18,18,100,24),
    5: CombatProfile(5,13,20,16,16,110,22),
})


def profile_for(chapter):
    if type(chapter) is not int or chapter not in PROFILES:
        raise ValueError('Invalid balance chapter')
    return PROFILES[chapter]


# Ticks removed from post-attack recovery at 60 Hz. Missing pieces keep their
# baseline, including the late double-Queen and King melee schedules.
_RECOVERY_REDUCTIONS = MappingProxyType({
    1: MappingProxyType({}),
    2: MappingProxyType({'pawn': 3, 'rook': 4, 'knight': 4, 'bishop': 5}),
    3: MappingProxyType({'pawn': 4, 'rook': 4, 'knight': 4, 'bishop': 9, 'queen': 6, 'king': 4}),
    4: MappingProxyType({'pawn': 3, 'rook': 4, 'knight': 3, 'bishop': 9, 'queen': 5, 'king': 3}),
    5: MappingProxyType({'pawn': 6, 'rook': 7, 'knight': 7, 'bishop': 12}),
})


# Keep older recovery where shorter cycles caused a lost clear or a release
# overlap in the boss and mixed-encounter checks.
_STAGE_BASELINE_RECOVERY = {10: ('bishop',), 16: ('knight',),
                            21: ('rook', 'knight'), 22: ('knight',)}


def r7b_recovery_reductions(chapter, *, stage=None):
    chapter_reductions = _RECOVERY_REDUCTIONS[profile_for(chapter).chapter]
    baseline_kinds = _STAGE_BASELINE_RECOVERY.get(stage, ())
    return {kind: ticks for kind,ticks in chapter_reductions.items() if kind not in baseline_kinds}


# Total ticks removed from the original post-attack recovery. Only Stage 3
# onward uses the new profile. Keep the introductory fights at their old pace.
_R7B2_RECOVERY_REDUCTIONS = {
    1: {'pawn': 9, 'rook': 14, 'knight': 11, 'bishop': 35, 'king': 14},
    2: {'pawn': 10, 'rook': 15, 'knight': 12, 'bishop': 32, 'king': 11},
    3: {'pawn': 24, 'rook': 35, 'knight': 26, 'bishop': 87, 'queen': 52, 'king': 28},
    4: {'pawn': 21, 'rook': 31, 'knight': 24, 'bishop': 77, 'queen': 52, 'king': 28},
    5: {'pawn': 24, 'rook': 38, 'knight': 30, 'bishop': 90, 'queen': 52},
}

# Protect the original Bishop in Stage 10 and the Queen tempo in dense
# diagonal fights. Stage 17 Knight and Stage 18 Rook limit cumulative HP loss.
# Stage 11 retains the verified low-attack entry route. Stages 5 and 15 keep
# the approach to their first Pulse. Stages 24 and 25 keep
# Rook and Knight timing for low-HP entry and the first Pulse, respectively.
# Stage 20 retains R7-B to avoid overlap.
_R7B2_STAGE_OVERRIDES = {
    5: {'rook': 0},
    10: {'bishop': 0},
    11: {'knight': 18},
    12: {'rook': 28},
    14: {'pawn': 19, 'rook': 27, 'bishop': 67, 'queen': 6},
    15: {'rook': 19},
    16: {'knight': 0},
    17: {'pawn': 24, 'rook': 36, 'knight': 12, 'bishop': 90},
    18: {'rook': 4},
    19: {'queen': 5},
    21: {'rook': 36, 'knight': 28},
    22: {'rook': 40},
    24: {'rook': 7, 'knight': 7, 'queen': 0},
    25: {'rook': 7, 'knight': 7, 'queen': 0},
}


def r7b2_recovery_reductions(chapter, *, stage=None):
    chapter = profile_for(chapter).chapter
    if stage == 20 or (chapter == 1 and stage not in (3, 4, 5)):
        return r7b_recovery_reductions(chapter, stage=stage)
    return _R7B2_RECOVERY_REDUCTIONS[chapter] | _R7B2_STAGE_OVERRIDES.get(stage, {})


# R7-B3 adjusts only the encounters where a different recovery produced a
# useful pressure change. Chapter 1 and the dense boss support retain B2.
_R7B3_STAGE_OVERRIDES = {
    7: {'pawn': 14},
    10: {'pawn': 22},
    11: {'pawn': 30, 'rook': 43},
    12: {'bishop': 110},
    13: {'knight': 34},
    17: {'rook': 45, 'bishop': 106},
    18: {'bishop': 103},
    19: {'knight': 32},
    21: {'rook': 7},
    22: {'knight': 10},
    23: {'knight': 7},
}


def r7b3_recovery_reductions(chapter, *, stage=None):
    previous = r7b2_recovery_reductions(chapter, stage=stage)
    return previous | _R7B3_STAGE_OVERRIDES.get(stage, {})


# Ease Chapter 4 mixed encounters while preserving the Queen warning paths
# and the Stage 20 support timings around the first Pulse.
_R7B4_STAGE_OVERRIDES = {
    16: {'rook': 20},
    17: {'bishop': 58},
    18: {'bishop': 77},
    19: {'knight': 6},
}


def recovery_reductions(chapter, *, stage=None):
    if chapter == 5:
        return r7b2_recovery_reductions(chapter, stage=stage)
    previous = r7b3_recovery_reductions(chapter, stage=stage)
    if chapter == 4:
        return previous | _R7B4_STAGE_OVERRIDES.get(stage, {})
    return previous
