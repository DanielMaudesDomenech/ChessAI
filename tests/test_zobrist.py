import chess
import pytest

from engine.zobrist import ZobristHasher


@pytest.fixture
def hasher():

    return ZobristHasher()


def test_key_count(hasher):

    assert len(hasher.piece_keys) == 12

    assert all(
        len(row) == 64
        for row in hasher.piece_keys
    )

    assert len(hasher.castling_keys) == 4
    assert len(hasher.en_passant_keys) == 8


def test_hash_size(hasher):

    board = chess.Board()

    value = hasher.hash(board)

    assert isinstance(value, int)
    assert 0 <= value < 2**64


def test_deterministic_hash(hasher):

    board = chess.Board()

    assert hasher.hash(board) == hasher.hash(board)


def test_same_seed():

    board = chess.Board()

    first = ZobristHasher(seed=42)
    second = ZobristHasher(seed=42)

    assert first.hash(board) == second.hash(board)


def test_different_seed():

    board = chess.Board()

    first = ZobristHasher(seed=42)
    second = ZobristHasher(seed=43)

    assert first.hash(board) != second.hash(board)


def test_same_position(hasher):

    first = chess.Board()
    second = chess.Board()

    assert hasher.hash(first) == hasher.hash(second)


def test_move_changes_hash(hasher):

    board = chess.Board()

    original = hasher.hash(board)

    board.push_uci("e2e4")

    assert hasher.hash(board) != original


def test_undo_restores_hash(hasher):

    board = chess.Board()

    original = hasher.hash(board)

    board.push_uci("e2e4")
    board.pop()

    assert hasher.hash(board) == original


def test_turn_changes_hash(hasher):

    first = chess.Board()
    second = first.copy()

    second.turn = chess.BLACK

    assert hasher.hash(first) != hasher.hash(second)


def test_castling_rights(hasher):

    first = chess.Board()
    second = first.copy()

    second.castling_rights = chess.BB_EMPTY

    assert hasher.hash(first) != hasher.hash(second)


def test_en_passant(hasher):

    board = chess.Board()

    for move in [
        "e2e4",
        "a7a6",
        "e4e5",
        "d7d5"
    ]:

        board.push_uci(move)

    assert board.has_legal_en_passant()

    original = hasher.hash(board)

    board.ep_square = None

    assert hasher.hash(board) != original


def test_irrelevant_en_passant(hasher):

    board = chess.Board()

    board.push_uci("e2e4")

    assert not board.has_legal_en_passant()

    original = hasher.hash(board)

    board.ep_square = None

    assert hasher.hash(board) == original


def test_transposition(hasher):

    first = chess.Board()
    second = chess.Board()

    first_moves = [
        "g1f3",
        "g8f6",
        "b1c3"
    ]

    second_moves = [
        "b1c3",
        "g8f6",
        "g1f3"
    ]

    for move in first_moves:

        first.push_uci(move)

    for move in second_moves:

        second.push_uci(move)

    assert first.fen() == second.fen()

    assert hasher.hash(first) == hasher.hash(second)


def test_repeated_position(hasher):

    board = chess.Board()

    original = hasher.hash(board)

    for move in [
        "g1f3",
        "g8f6",
        "f3g1",
        "f6g8"
    ]:

        board.push_uci(move)

    assert hasher.hash(board) == original


def test_piece_color(hasher):

    white = chess.Piece(
        chess.KNIGHT,
        chess.WHITE
    )

    black = chess.Piece(
        chess.KNIGHT,
        chess.BLACK
    )

    assert (
        hasher.piece_index(white)
        != hasher.piece_index(black)
    )


def test_capture_changes_hash(hasher):

    board = chess.Board()

    board.push_uci("e2e4")
    board.push_uci("d7d5")

    original = hasher.hash(board)

    board.push_uci("e4d5")

    assert hasher.hash(board) != original

    board.pop()

    assert hasher.hash(board) == original


def test_promotion_changes_hash(hasher):

    board = chess.Board(
        "4k3/P7/8/8/8/8/8/4K3 w - - 0 1"
    )

    original = hasher.hash(board)

    board.push_uci("a7a8q")

    assert hasher.hash(board) != original

    board.pop()

    assert hasher.hash(board) == original


def test_preserves_board(hasher):

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    hasher.hash(board)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves
