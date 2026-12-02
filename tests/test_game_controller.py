import chess
import pytest

from game.game_controller import GameController


@pytest.fixture
def game():
    return GameController()


# Ejecutar una secuencia de movimientos
def play_moves(game, moves):

    for move in moves:
        assert game.make_move(
            chess.Move.from_uci(move)
        )


# Comprobar la posición inicial
def test_initial_position(game):

    assert game.board.fen() == chess.STARTING_FEN
    assert game.board.turn == chess.WHITE
    assert len(list(game.board.legal_moves)) == 20
    assert game.get_current_ply() == 0


# Comprobar los movimientos legales de un peón
def test_legal_moves(game):

    moves = game.get_legal_moves(chess.E2)

    destinations = {
        move.to_square for move in moves
    }

    assert destinations == {chess.E3, chess.E4}


# Ejecutar un movimiento legal
def test_legal_move(game):

    move = chess.Move.from_uci("e2e4")

    assert game.make_move(move)
    assert game.board.piece_at(chess.E2) is None

    assert game.board.piece_at(chess.E4) == chess.Piece(
        chess.PAWN,
        chess.WHITE
    )

    assert game.board.turn == chess.BLACK


# Rechazar un movimiento ilegal
def test_illegal_move(game):

    initial_fen = game.board.fen()

    move = chess.Move.from_uci("e2e5")

    assert not game.make_move(move)

    assert game.board.fen() == initial_fen
    assert game.get_current_ply() == 0


# Comprobar que no podemos mover piezas del rival
def test_wrong_turn(game):

    move = chess.Move.from_uci("e7e5")

    assert not game.make_move(move)
    assert game.board.turn == chess.WHITE


# Comprobar las capturas
def test_capture(game):

    play_moves(game, [
        "e2e4",
        "d7d5",
        "e4d5"
    ])

    piece = game.board.piece_at(chess.D5)

    assert piece == chess.Piece(
        chess.PAWN,
        chess.WHITE
    )

    assert len(game.board.piece_map()) == 31


# Comprobar el enroque
def test_castling(game):

    play_moves(game, [
        "e2e4",
        "e7e5",
        "g1f3",
        "b8c6",
        "f1c4",
        "g8f6",
        "e1g1"
    ])

    assert game.board.piece_at(chess.G1) == chess.Piece(
        chess.KING,
        chess.WHITE
    )

    assert game.board.piece_at(chess.F1) == chess.Piece(
        chess.ROOK,
        chess.WHITE
    )


# Comprobar la captura al paso
def test_en_passant(game):

    play_moves(game, [
        "e2e4",
        "a7a6",
        "e4e5",
        "d7d5",
        "e5d6"
    ])

    assert game.board.piece_at(chess.D5) is None

    assert game.board.piece_at(chess.D6) == chess.Piece(
        chess.PAWN,
        chess.WHITE
    )


# Comprobar todos los tipos de promoción
@pytest.mark.parametrize(
    "suffix, piece_type",
    [
        ("q", chess.QUEEN),
        ("r", chess.ROOK),
        ("b", chess.BISHOP),
        ("n", chess.KNIGHT)
    ]
)
def test_promotion(game, suffix, piece_type):

    game.board.set_fen(
        "4k3/P7/8/8/8/8/8/4K3 w - - 0 1"
    )

    move = chess.Move.from_uci(
        f"a7a8{suffix}"
    )

    assert game.make_move(move)

    assert game.board.piece_at(chess.A8) == chess.Piece(
        piece_type,
        chess.WHITE
    )


# Comprobar el jaque mate
def test_checkmate(game):

    play_moves(game, [
        "f2f3",
        "e7e5",
        "g2g4",
        "d8h4"
    ])

    assert game.board.is_checkmate()
    assert game.is_game_over()

    outcome = game.get_outcome()

    assert outcome.winner == chess.BLACK
    assert outcome.termination == chess.Termination.CHECKMATE


# Impedir movimientos después del mate
def test_move_after_checkmate(game):

    play_moves(game, [
        "f2f3",
        "e7e5",
        "g2g4",
        "d8h4"
    ])

    assert not game.make_move(
        chess.Move.from_uci("a2a3")
    )


# Comprobar tablas por ahogado
def test_stalemate(game):

    game.board.set_fen(
        "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
    )

    assert game.board.is_stalemate()
    assert game.is_game_over()
    assert game.get_outcome().winner is None


# Comprobar tablas por material insuficiente
def test_insufficient_material(game):

    game.board.set_fen(
        "4k3/8/8/8/8/8/8/4K3 w - - 0 1"
    )

    assert game.is_game_over()
    assert game.get_outcome().winner is None

    assert (
        game.get_outcome().termination
        == chess.Termination.INSUFFICIENT_MATERIAL
    )


# Comprobar el historial SAN
def test_move_history(game):

    play_moves(game, [
        "e2e4",
        "e7e5",
        "g1f3"
    ])

    assert game.get_move_history() == [
        "e4",
        "e5",
        "Nf3"
    ]


# Deshacer un movimiento
def test_undo(game):

    play_moves(game, ["e2e4"])

    assert game.undo_move()

    assert game.board.fen() == chess.STARTING_FEN

    assert game.can_redo()
    assert not game.can_undo()


# Rehacer un movimiento
def test_redo(game):

    play_moves(game, ["e2e4"])

    expected_fen = game.board.fen()

    assert game.undo_move()
    assert game.redo_move()

    assert game.board.fen() == expected_fen


# Deshacer sin movimientos anteriores
def test_empty_undo(game):

    assert not game.undo_move()


# Rehacer sin movimientos posteriores
def test_empty_redo(game):

    assert not game.redo_move()


# Eliminar una continuación anterior
def test_new_continuation(game):

    play_moves(game, [
        "e2e4",
        "e7e5",
        "g1f3"
    ])

    game.undo_move()

    assert game.can_redo()

    assert game.make_move(
        chess.Move.from_uci("f1c4")
    )

    assert not game.can_redo()

    assert game.get_move_history() == [
        "e4",
        "e5",
        "Bc4"
    ]


# Navegar por el historial
def test_go_to_ply(game):

    play_moves(game, [
        "e2e4",
        "e7e5",
        "g1f3",
        "b8c6"
    ])

    final_fen = game.board.fen()

    assert game.go_to_ply(0)

    assert game.board.fen() == chess.STARTING_FEN

    assert game.get_current_ply() == 0
    assert game.get_total_plies() == 4

    assert game.go_to_ply(2)

    assert game.get_current_ply() == 2

    assert game.go_to_ply(4)

    assert game.board.fen() == final_fen


# Conservar el historial al retroceder
def test_history_after_undo(game):

    play_moves(game, [
        "e2e4",
        "e7e5",
        "g1f3"
    ])

    game.undo_move()

    assert game.get_current_ply() == 2
    assert game.get_total_plies() == 3

    assert game.get_move_history() == [
        "e4",
        "e5",
        "Nf3"
    ]


# Rechazar posiciones inexistentes
def test_invalid_ply(game):

    assert not game.go_to_ply(-1)
    assert not game.go_to_ply(100)

    assert game.get_current_ply() == 0


# Reiniciar la partida
def test_reset_game(game):

    play_moves(game, [
        "e2e4",
        "e7e5",
        "g1f3"
    ])

    game.undo_move()

    original_board = game.board

    game.reset_game()

    assert game.board.fen() == chess.STARTING_FEN
    assert game.get_move_history() == []
    assert game.get_total_plies() == 0
    assert not game.can_undo()
    assert not game.can_redo()

    # La interfaz conserva la referencia al tablero
    assert game.board is original_board
