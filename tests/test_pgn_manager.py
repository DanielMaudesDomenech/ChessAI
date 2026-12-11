import chess
import pytest

from game.game_controller import GameController
from game.pgn_manager import PGNManager


# Guardar una partida
def test_save_game(tmp_path):

    game = GameController()

    game.make_move(
        chess.Move.from_uci("e2e4")
    )

    filename = tmp_path / "game.pgn"

    game.save_game(filename)

    assert filename.exists()

    content = filename.read_text(
        encoding="utf-8"
    )

    assert "e4" in content
    assert '[Event "ChessAI Game"]' in content


# Recuperar una partida completa
def test_load_game(tmp_path):

    original = GameController()

    moves = [
        "e2e4",
        "e7e5",
        "g1f3",
        "b8c6"
    ]

    for move in moves:

        assert original.make_move(
            chess.Move.from_uci(move)
        )

    filename = tmp_path / "game.pgn"

    original.save_game(filename)

    restored = GameController()

    original_board = restored.board

    restored.load_game(filename)

    assert restored.board.fen() == original.board.fen()

    assert (
        restored.get_move_history()
        == original.get_move_history()
    )

    assert restored.board is original_board

    assert not restored.can_redo()


# Guardar la partida desde una posición anterior
def test_save_complete_history(tmp_path):

    game = GameController()

    moves = [
        "e2e4",
        "e7e5",
        "g1f3"
    ]

    for move in moves:

        assert game.make_move(
            chess.Move.from_uci(move)
        )

    final_fen = game.board.fen()

    game.go_to_ply(1)

    current_fen = game.board.fen()

    filename = tmp_path / "complete_game.pgn"

    game.save_game(filename)

    restored = GameController()

    restored.load_game(filename)

    assert restored.board.fen() == final_fen

    assert game.board.fen() == current_fen

    assert game.get_current_ply() == 1

    assert restored.get_total_plies() == 3


# Cargar un archivo inexistente
def test_missing_file(tmp_path):

    filename = tmp_path / "missing.pgn"

    with pytest.raises(FileNotFoundError):

        PGNManager.load_game(filename)


# Cargar un archivo vacío
def test_empty_pgn(tmp_path):

    filename = tmp_path / "empty.pgn"

    filename.write_text(
        "",
        encoding="utf-8"
    )

    with pytest.raises(ValueError):

        PGNManager.load_game(filename)


# Cargar una partida con una posición inicial personalizada
def test_custom_starting_position(tmp_path):

    original = GameController()

    original.board.set_fen(
        "4k3/8/8/8/8/8/4P3/4K3 w - - 0 15"
    )

    assert original.make_move(
        chess.Move.from_uci("e2e4")
    )

    filename = tmp_path / "custom_game.pgn"

    original.save_game(filename)

    restored = GameController()

    restored.load_game(filename)

    assert restored.board.fen() == original.board.fen()

    assert restored.board.root().fullmove_number == 15

    assert restored.get_move_history() == ["e4"]


# Conservar la partida actual si falla la carga
def test_failed_load_preserves_game(tmp_path):

    game = GameController()

    assert game.make_move(
        chess.Move.from_uci("e2e4")
    )

    previous_fen = game.board.fen()

    filename = tmp_path / "empty.pgn"

    filename.write_text(
        "",
        encoding="utf-8"
    )

    with pytest.raises(ValueError):

        game.load_game(filename)

    assert game.board.fen() == previous_fen

    assert game.get_move_history() == ["e4"]
