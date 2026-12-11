import chess
import random
import pytest

from engine.zobrist import ZobristHasher
from engine.incremental_zobrist import IncrementalZobrist
from engine.alpha_beta import AlphaBetaEngine
from engine.tapered_evaluation import TaperedEvaluator


@pytest.fixture
def incremental():

    return IncrementalZobrist()


def test_initialization(incremental):

    board = chess.Board()

    incremental.initialize(board)

    assert (
        incremental.value
        == incremental.hasher.hash(board)
    )


@pytest.mark.parametrize(
    "fen, move",
    [
        (chess.STARTING_FEN, "e2e4"),
        (chess.STARTING_FEN, "g1f3"),

        # Captura
        (
            "4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1",
            "e4d5"
        ),

        # Enroques blancos
        (
            "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
            "e1g1"
        ),
        (
            "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
            "e1c1"
        ),

        # Enroques negros
        (
            "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1",
            "e8g8"
        ),
        (
            "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1",
            "e8c8"
        ),

        # Promociones
        (
            "4k3/P7/8/8/8/8/8/4K3 w - - 0 1",
            "a7a8q"
        ),
        (
            "4k3/P7/8/8/8/8/8/4K3 w - - 0 1",
            "a7a8n"
        ),
        (
            "4k3/P7/8/8/8/8/8/4K3 w - - 0 1",
            "a7a8b"
        ),
        (
            "4k3/P7/8/8/8/8/8/4K3 w - - 0 1",
            "a7a8r"
        ),

        # Promocion con captura
        (
            "1r2k3/P7/8/8/8/8/8/4K3 w - - 0 1",
            "a7b8q"
        ),

        # Promocion negra
        (
            "4k3/8/8/8/8/8/p7/4K3 b - - 0 1",
            "a2a1q"
        ),

        # Perdida de derechos de enroque
        (
            "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
            "h1h2"
        ),

        # Captura de una torre con derecho de enroque
        (
            "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
            "a1a8"
        )
    ]
)
def test_special_moves(incremental, fen, move):

    board = chess.Board(fen)

    move = chess.Move.from_uci(move)

    assert move in board.legal_moves

    incremental.initialize(board)

    original_hash = incremental.value
    original_fen = board.fen()

    incremental.push(board, move)

    assert (
        incremental.value
        == incremental.hasher.hash(board)
    )

    incremental.pop(board)

    assert incremental.value == original_hash
    assert board.fen() == original_fen


@pytest.mark.parametrize(
    "fen, move",
    [
        (
            "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1",
            "e5d6"
        ),
        (
            "4k3/8/8/8/3Pp3/8/8/4K3 b - d3 0 1",
            "e4d3"
        )
    ]
)
def test_en_passant(incremental, fen, move):

    board = chess.Board(fen)

    incremental.initialize(board)

    move = chess.Move.from_uci(move)

    assert board.is_en_passant(move)

    original = incremental.value

    incremental.push(board, move)

    assert (
        incremental.value
        == incremental.hasher.hash(board)
    )

    incremental.pop(board)

    assert incremental.value == original


def test_en_passant_expiration(incremental):

    board = chess.Board(
        "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1"
    )

    incremental.initialize(board)

    move = chess.Move.from_uci("e1f1")

    assert move in board.legal_moves

    incremental.push(board, move)

    assert board.ep_square is None

    assert (
        incremental.value
        == incremental.hasher.hash(board)
    )


# Comparar el hash durante partidas aleatorias
@pytest.mark.parametrize("seed", [1, 42, 100])
def test_random_games(seed):

    rng = random.Random(seed)

    board = chess.Board()

    incremental = IncrementalZobrist()

    initial_hash = incremental.initialize(board)

    hashes = [initial_hash]

    for _ in range(150):

        if board.is_game_over():
            break

        move = rng.choice(
            list(board.legal_moves)
        )

        incremental.push(board, move)

        expected = incremental.hasher.hash(board)

        assert incremental.value == expected

        hashes.append(expected)

    # Deshacer todos los movimientos
    while incremental.stack:

        hashes.pop()

        incremental.pop(board)

        assert incremental.value == hashes[-1]

        assert (
            incremental.value
            == incremental.hasher.hash(board)
        )

    assert board.fen() == chess.STARTING_FEN

    assert incremental.value == initial_hash


def test_empty_stack(incremental):

    board = chess.Board()

    incremental.initialize(board)

    with pytest.raises(IndexError):

        incremental.pop(board)


def test_initialize_resets_stack(incremental):

    board = chess.Board()

    incremental.initialize(board)

    incremental.push(
        board,
        chess.Move.from_uci("e2e4")
    )

    assert len(incremental.stack) == 1

    incremental.initialize(board)

    assert len(incremental.stack) == 0


@pytest.mark.parametrize("depth", [1, 2, 3, 4])
@pytest.mark.parametrize("quiescence", [False, True])
def test_engine_equivalence(depth, quiescence):

    board = chess.Board()

    original = AlphaBetaEngine(
        evaluator=TaperedEvaluator,
        use_move_ordering=True,
        use_quiescence=quiescence,
        use_transposition_table=True,
        use_incremental_hashing=False
    )

    optimized = AlphaBetaEngine(
        evaluator=TaperedEvaluator,
        use_move_ordering=True,
        use_quiescence=quiescence,
        use_transposition_table=True,
        use_incremental_hashing=True
    )

    first = original.search(board, depth=depth)

    second = optimized.search(board, depth=depth)

    assert first.score == second.score
    assert first.move == second.move
    assert first.nodes == second.nodes

    assert original.tt.hits == optimized.tt.hits

    assert (
        original.tt.cutoffs
        == optimized.tt.cutoffs
    )

    assert optimized.incremental_hash.stack == []

    assert (
        optimized.incremental_hash.value
        == optimized.tt.hasher.hash(board)
    )


def test_engine_preserves_board():

    board = chess.Board()

    board.push_uci("e2e4")
    board.push_uci("e7e5")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    engine = AlphaBetaEngine(
        evaluator=TaperedEvaluator,
        use_move_ordering=True,
        use_quiescence=True,
        use_transposition_table=True,
        use_incremental_hashing=True
    )

    engine.search(board, depth=3)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves
