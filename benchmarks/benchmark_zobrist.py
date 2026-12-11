import chess
import random

from time import perf_counter
from engine.zobrist import ZobristHasher


def generate_positions(amount=10_000):

    rng = random.Random(42)

    positions = []

    board = chess.Board()

    while len(positions) < amount:

        if (
            board.is_game_over()
            or len(board.move_stack) >= 100
        ):

            board.reset()

        moves = list(board.legal_moves)

        move = rng.choice(moves)

        board.push(move)

        positions.append(
            board.copy(stack=False)
        )

    return positions


def position_signature(board):

    return tuple(
        board.fen(
            en_passant="legal"
        ).split()[:4]
    )


def main():

    hasher = ZobristHasher()

    print("Generating positions...")

    positions = generate_positions()

    print(f"Positions: {len(positions)}")

    start = perf_counter()

    hashes = [
        hasher.hash(board)
        for board in positions
    ]

    elapsed = perf_counter() - start

    hashes_per_second = (
        len(positions) / elapsed
    )

    # Detectar posiciones repetidas y colisiones
    seen = {}

    duplicates = 0
    collisions = 0

    for board, value in zip(positions, hashes):

        signature = position_signature(board)

        if value in seen:

            if seen[value] == signature:

                duplicates += 1

            else:

                collisions += 1

        else:

            seen[value] = signature

    print("\nZOBRIST BENCHMARK")

    print(f"Positions: {len(positions)}")
    print(f"Unique hashes: {len(seen)}")
    print(f"Repeated positions: {duplicates}")
    print(f"Hash collisions: {collisions}")
    print(f"Time: {elapsed:.6f}s")

    print(
        f"Hashes per second: "
        f"{hashes_per_second:,.0f}"
    )

    print(
        f"Average hash time: "
        f"{elapsed / len(positions) * 1_000_000:.2f} us"
    )


if __name__ == "__main__":
    main()
