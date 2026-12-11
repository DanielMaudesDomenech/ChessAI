import chess
import pytest

from engine.principal_variation import (
    PrincipalVariation,
    PrincipalVariationEngine,
    PrincipalVariationResult
)

from engine.iterative_deepening import (
    IterativeDeepeningEngine
)

from engine.transposition_table import (
    TranspositionTable,
    TTFlag
)

from engine.evaluation import MATE_SCORE


@pytest.fixture
def engine():

    return PrincipalVariationEngine()


def test_result_type(engine):

    result = engine.search(
        chess.Board(),
        depth=1
    )

    assert isinstance(
        result,
        PrincipalVariationResult
    )


def test_best_move_matches_pv(engine):

    result = engine.search(
        chess.Board(),
        depth=3
    )

    assert len(result.pv) > 0
    assert result.pv[0] == result.move


def test_pv_length(engine):

    result = engine.search(
        chess.Board(),
        depth=3
    )

    assert 1 <= len(result.pv) <= result.depth


def test_all_pv_moves_are_legal(engine):

    board = chess.Board()

    result = engine.search(
        board,
        depth=4
    )

    temporary = board.copy()

    for move in result.pv:

        assert move in temporary.legal_moves

        temporary.push(move)


def test_same_score_as_iterative(engine):

    board = chess.Board()

    original = IterativeDeepeningEngine()

    first = original.search(
        board,
        depth=3
    )

    second = engine.search(
        board,
        depth=3
    )

    assert first.score == second.score
    assert first.move == second.move
    assert first.nodes == second.nodes
    assert first.tt_hits == second.tt_hits


def test_san_notation():

    board = chess.Board()

    moves = [
        chess.Move.from_uci("g1f3"),
        chess.Move.from_uci("g8f6"),
        chess.Move.from_uci("b1c3"),
        chess.Move.from_uci("b8c6")
    ]

    notation = PrincipalVariation.to_san(
        board,
        moves
    )

    assert notation == "1. Nf3 Nf6 2. Nc3 Nc6"


def test_uci_notation():

    moves = [
        chess.Move.from_uci("e2e4"),
        chess.Move.from_uci("e7e5")
    ]

    assert (
        PrincipalVariation.to_uci(moves)
        == "e2e4 e7e5"
    )


def test_black_to_move_notation():

    board = chess.Board()

    board.push_uci("e2e4")

    moves = [
        chess.Move.from_uci("e7e5"),
        chess.Move.from_uci("g1f3")
    ]

    notation = PrincipalVariation.to_san(
        board,
        moves
    )

    assert notation == "1... e5 2. Nf3"


def test_custom_move_number():

    board = chess.Board(
        "4k3/8/8/8/8/8/4P3/4K3 w - - 0 25"
    )

    moves = [
        chess.Move.from_uci("e2e4")
    ]

    assert (
        PrincipalVariation.to_san(board, moves)
        == "25. e4"
    )


def test_illegal_move_notation():

    board = chess.Board()

    moves = [
        chess.Move.from_uci("e2e5")
    ]

    with pytest.raises(ValueError):

        PrincipalVariation.to_san(
            board,
            moves
        )


def test_extract_from_table():

    board = chess.Board()

    table = TranspositionTable()

    temporary = board.copy()

    moves = [
        chess.Move.from_uci("g1f3"),
        chess.Move.from_uci("g8f6"),
        chess.Move.from_uci("b1c3")
    ]

    for ply, move in enumerate(moves):

        key = table.get_key(
            temporary,
            ply=ply
        )

        table.store(
            key=key,
            depth=3 - ply,
            score=50,
            flag=TTFlag.EXACT,
            best_move=move
        )

        temporary.push(move)

    variation = PrincipalVariation.extract(
        board,
        table,
        depth=3
    )

    assert variation == moves


def test_empty_table():

    board = chess.Board()

    table = TranspositionTable()

    variation = PrincipalVariation.extract(
        board,
        table,
        depth=3
    )

    assert variation == []


@pytest.mark.parametrize(
    "flag",
    [
        TTFlag.LOWER_BOUND,
        TTFlag.UPPER_BOUND
    ]
)
def test_non_exact_entry(flag):

    board = chess.Board()

    table = TranspositionTable()

    table.store(
        key=table.get_key(board),
        depth=3,
        score=50,
        flag=flag,
        best_move=chess.Move.from_uci("g1f3")
    )

    variation = PrincipalVariation.extract(
        board,
        table,
        depth=3
    )

    assert variation == []


def test_wrong_depth():

    board = chess.Board()

    table = TranspositionTable()

    table.store(
        key=table.get_key(board),
        depth=1,
        score=50,
        flag=TTFlag.EXACT,
        best_move=chess.Move.from_uci("g1f3")
    )

    variation = PrincipalVariation.extract(
        board,
        table,
        depth=3
    )

    assert variation == []


def test_illegal_table_move():

    board = chess.Board()

    table = TranspositionTable()

    table.store(
        key=table.get_key(board),
        depth=3,
        score=50,
        flag=TTFlag.EXACT,
        best_move=chess.Move.from_uci("e2e5")
    )

    variation = PrincipalVariation.extract(
        board,
        table,
        depth=3
    )

    assert variation == []


def test_statistics_are_preserved():

    board = chess.Board()

    table = TranspositionTable()

    table.store(
        key=table.get_key(board),
        depth=1,
        score=50,
        flag=TTFlag.EXACT,
        best_move=chess.Move.from_uci("g1f3")
    )

    original = table.get_statistics()

    PrincipalVariation.extract(
        board,
        table,
        depth=1
    )

    assert table.get_statistics() == original


def test_mate_in_one(engine):

    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    result = engine.search(
        board,
        depth=3
    )

    assert result.score == MATE_SCORE - 1
    assert len(result.pv) == 1
    assert result.pv_san.endswith("#")

    board.push(result.pv[0])

    assert board.is_checkmate()


def test_terminal_position(engine):

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = engine.search(
        board,
        depth=3
    )

    assert result.move is None
    assert result.pv == []
    assert result.pv_san == ""
    assert result.pv_uci == ""


def test_preserves_board(engine):

    board = chess.Board()

    board.push_uci("e2e4")
    board.push_uci("e7e5")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    engine.search(board, depth=3)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves


def test_zero_depth_extraction():

    variation = PrincipalVariation.extract(
        chess.Board(),
        TranspositionTable(),
        depth=0
    )

    assert variation == []


def test_negative_depth_extraction():

    with pytest.raises(ValueError):

        PrincipalVariation.extract(
            chess.Board(),
            TranspositionTable(),
            depth=-1
        )
