import chess
import pytest

from engine.transposition_table import (
    TranspositionTable,
    TTFlag
)

from engine.alpha_beta import AlphaBetaEngine
from engine.evaluation import Evaluator, MATE_SCORE
from engine.tapered_evaluation import TaperedEvaluator


@pytest.fixture
def table():

    return TranspositionTable()


def test_empty_table(table):

    assert len(table) == 0


def test_store_and_probe(table):

    board = chess.Board()

    key = table.get_key(board)

    move = chess.Move.from_uci("g1f3")

    table.store(
        key,
        depth=3,
        score=50,
        flag=TTFlag.EXACT,
        best_move=move
    )

    entry = table.probe(key)

    assert entry is not None

    assert entry.depth == 3
    assert entry.score == 50
    assert entry.flag == TTFlag.EXACT
    assert entry.best_move == move


def test_missing_entry(table):

    board = chess.Board()

    key = table.get_key(board)

    assert table.probe(key) is None
    assert table.misses == 1


def test_hit_counter(table):

    key = table.get_key(chess.Board())

    table.store(
        key, 3, 50, TTFlag.EXACT, None
    )

    table.probe(key)

    assert table.hits == 1


def test_keep_deeper_entry(table):

    key = table.get_key(chess.Board())

    table.store(
        key, 5, 100, TTFlag.EXACT, None
    )

    table.store(
        key, 2, 20, TTFlag.EXACT, None
    )

    entry = table.probe(key)

    assert entry.depth == 5
    assert entry.score == 100


def test_replace_with_deeper_entry(table):

    key = table.get_key(chess.Board())

    table.store(
        key, 2, 20, TTFlag.EXACT, None
    )

    table.store(
        key, 5, 100, TTFlag.EXACT, None
    )

    entry = table.probe(key)

    assert entry.depth == 5
    assert entry.score == 100


def test_prefer_exact_entry(table):

    key = table.get_key(chess.Board())

    table.store(
        key, 3, 50, TTFlag.EXACT, None
    )

    table.store(
        key, 3, 40, TTFlag.LOWER_BOUND, None
    )

    assert table.probe(key).flag == TTFlag.EXACT


def test_capacity():

    table = TranspositionTable(max_entries=2)

    board = chess.Board()

    first = table.get_key(board)

    table.store(
        first, 3, 0, TTFlag.EXACT, None
    )

    board.push_uci("e2e4")

    second = table.get_key(board)

    table.store(
        second, 3, 10, TTFlag.EXACT, None
    )

    board.push_uci("e7e5")

    third = table.get_key(board)

    table.store(
        third, 3, 0, TTFlag.EXACT, None
    )

    assert len(table) == 2

    assert table.probe(first) is None
    assert table.probe(second) is not None
    assert table.probe(third) is not None


def test_clear(table):

    key = table.get_key(chess.Board())

    table.store(
        key, 3, 50, TTFlag.EXACT, None
    )

    table.probe(key)

    table.clear()

    assert len(table) == 0
    assert table.hits == 0
    assert table.misses == 0
    assert table.stores == 0
    assert table.cutoffs == 0


def test_halfmove_clock(table):

    first = chess.Board()
    second = first.copy()

    second.halfmove_clock = 99

    assert table.get_key(first) != table.get_key(second)


def test_ply_context(table):

    board = chess.Board()

    assert (
        table.get_key(board, ply=1)
        != table.get_key(board, ply=3)
    )


def test_repetition_context(table):

    board = chess.Board()

    for move in [
        "g1f3",
        "g8f6",
        "f3g1",
        "f6g8"
    ]:

        board.push_uci(move)

    without_history = chess.Board(board.fen())

    assert board.fen() == without_history.fen()

    assert (
        table.hasher.hash(board)
        == table.hasher.hash(without_history)
    )

    assert (
        table.get_key(board)
        != table.get_key(without_history)
    )


def test_transposition_after_pawn_move(table):

    first = chess.Board()
    second = chess.Board()

    for move in [
        "g1f3",
        "g8f6",
        "b1c3",
        "e7e5"
    ]:

        first.push_uci(move)

    for move in [
        "b1c3",
        "g8f6",
        "g1f3",
        "e7e5"
    ]:

        second.push_uci(move)

    assert table.get_key(first) == table.get_key(second)


def test_collision_verification(table, monkeypatch):

    first = chess.Board()
    second = chess.Board()

    second.push_uci("e2e4")

    monkeypatch.setattr(
        table.hasher,
        "hash",
        lambda board: 42
    )

    assert (
        table.get_key(first)
        != table.get_key(second)
    )


@pytest.mark.parametrize(
    "flag, score, alpha, beta",
    [
        (TTFlag.EXACT, 50, -100, 100),
        (TTFlag.LOWER_BOUND, 100, -100, 100),
        (TTFlag.UPPER_BOUND, -100, -100, 100)
    ]
)
def test_tt_cutoffs(flag, score, alpha, beta):

    board = chess.Board()

    engine = AlphaBetaEngine(
        use_transposition_table=True
    )

    key = engine.tt.get_key(board)

    engine.tt.store(
        key, 2, score, flag, None
    )

    result = engine.alpha_beta(
        board,
        depth=2,
        alpha=alpha,
        beta=beta
    )

    assert result == score
    assert engine.nodes == 1
    assert engine.tt.cutoffs == 1


def test_insufficient_depth():

    board = chess.Board()

    engine = AlphaBetaEngine(
        use_transposition_table=True
    )

    key = engine.tt.get_key(board)

    engine.tt.store(
        key, 1, 999, TTFlag.EXACT, None
    )

    result = engine.alpha_beta(
        board,
        depth=2,
        alpha=float("-inf"),
        beta=float("inf")
    )

    assert result == 0
    assert engine.nodes > 1


@pytest.mark.parametrize(
    "evaluator",
    [Evaluator, TaperedEvaluator]
)
@pytest.mark.parametrize(
    "fen",
    [
        chess.STARTING_FEN,
        "4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1",
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    ]
)
def test_same_score(evaluator, fen):

    board = chess.Board(fen)

    original = AlphaBetaEngine(
        evaluator=evaluator,
        use_move_ordering=True
    )

    optimized = AlphaBetaEngine(
        evaluator=evaluator,
        use_move_ordering=True,
        use_transposition_table=True
    )

    first = original.search(board, depth=3)

    second = optimized.search(board, depth=3)

    assert first.score == second.score

    assert second.move in board.legal_moves


def test_quiescence_compatibility():

    board = chess.Board()

    original = AlphaBetaEngine(
        evaluator=TaperedEvaluator,
        use_move_ordering=True,
        use_quiescence=True
    )

    optimized = AlphaBetaEngine(
        evaluator=TaperedEvaluator,
        use_move_ordering=True,
        use_quiescence=True,
        use_transposition_table=True
    )

    first = original.search(board, depth=3)

    second = optimized.search(board, depth=3)

    assert first.score == second.score


def test_mate_score():

    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    engine = AlphaBetaEngine(
        use_transposition_table=True
    )

    result = engine.search(board, depth=3)

    assert result.score == MATE_SCORE - 1

    board.push(result.move)

    assert board.is_checkmate()


def test_preserves_board():

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    engine = AlphaBetaEngine(
        use_transposition_table=True
    )

    engine.search(board, depth=3)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves


def test_statistics(table):

    key = table.get_key(chess.Board())

    table.probe(key)

    table.store(
        key, 3, 50, TTFlag.EXACT, None
    )

    table.probe(key)

    stats = table.get_statistics()

    assert stats["entries"] == 1
    assert stats["hits"] == 1
    assert stats["misses"] == 1
    assert stats["hit_rate"] == 0.5


@pytest.mark.parametrize("size", [0, -1])
def test_invalid_capacity(size):

    with pytest.raises(ValueError):

        TranspositionTable(max_entries=size)
