import chess

from enum import Enum, auto
from dataclasses import dataclass
from collections import Counter

from engine.zobrist import ZobristHasher


class TTFlag(Enum):

    EXACT = auto()
    LOWER_BOUND = auto()
    UPPER_BOUND = auto()


@dataclass(frozen=True)
class TTEntry:

    depth: int
    score: int
    flag: TTFlag
    best_move: chess.Move | None


class TranspositionTable:

    def __init__(self, max_entries=100_000):

        if max_entries < 1:
            raise ValueError(
                "Table size must be at least 1."
            )

        self.max_entries = max_entries
        self.hasher = ZobristHasher()

        self.table = {}

        self.hits = 0
        self.misses = 0
        self.stores = 0
        self.cutoffs = 0

    @staticmethod
    def position_signature(board):

        return " ".join(
            board.fen(
                en_passant="legal"
            ).split()[:4]
        )

    # Historial relevante para las repeticiones
    def repetition_context(self, board):

        temporary = board.copy()

        positions = Counter()

        positions[
            self.position_signature(temporary)
        ] += 1

        while temporary.move_stack:

            move = temporary.pop()

            if temporary.is_irreversible(move):
                break

            signature = self.position_signature(
                temporary
            )

            positions[signature] += 1

        return tuple(sorted(positions.items()))

    # Construir una clave segura para la busqueda
    def get_key(self, board, ply=0):

        return (
            self.hasher.hash(board),
            self.position_signature(board),
            board.halfmove_clock,
            self.repetition_context(board),
            ply
        )

    def clear(self):

        self.table.clear()

        self.hits = 0
        self.misses = 0
        self.stores = 0
        self.cutoffs = 0

    def probe(self, key) -> TTEntry | None:

        entry = self.table.get(key)

        if entry is None:
            self.misses += 1
        else:
            self.hits += 1

        return entry

    def store(
        self,
        key,
        depth: int,
        score: int,
        flag: TTFlag,
        best_move: chess.Move | None
    ):

        existing = self.table.get(key)

        # Conservar las busquedas mas profundas
        if existing is not None:

            if existing.depth > depth:
                return

            if (
                existing.depth == depth
                and existing.flag == TTFlag.EXACT
                and flag != TTFlag.EXACT
            ):
                return

        # Eliminar la entrada mas antigua
        # si hemos alcanzado la capacidad maxima
        if (
            existing is None
            and len(self.table) >= self.max_entries
        ):

            oldest_key = next(iter(self.table))

            del self.table[oldest_key]

        self.table[key] = TTEntry(
            depth=depth,
            score=score,
            flag=flag,
            best_move=best_move
        )

        self.stores += 1

    def get_statistics(self):

        probes = self.hits + self.misses

        hit_rate = (
            self.hits / probes
            if probes > 0
            else 0
        )

        return {
            "entries": len(self.table),
            "hits": self.hits,
            "misses": self.misses,
            "stores": self.stores,
            "cutoffs": self.cutoffs,
            "hit_rate": hit_rate
        }

    def __len__(self):

        return len(self.table)
