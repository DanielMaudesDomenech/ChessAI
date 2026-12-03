import chess
import random

from time import perf_counter
from statistics import median

from engine.zobrist import ZobristHasher
from engine.incremental_zobrist import IncrementalZobrist
from engine.alpha_beta import AlphaBetaEngine
from engine.tapered_evaluation import TaperedEvaluator


def generate_games(amount=100, max_plies=100):

    rng = random.Random(42)

    games = []

    for _ in range(amount):

        board = chess.Board()
        moves = []

        for _ in range(max_plies):

            if board.is_game_over():
                break

            move = rng.choice(
                list(board.legal_moves)
            )

            moves.append(move)

            board.push(move)

        games.append(moves)

    return games


def benchmark_hashing():

    games = generate_games()

    hasher = ZobristHasher()

    incremental = IncrementalZobrist(
        hasher=hasher
    )

    full_hashes = []
    incremental_hashes = []

    print("\nHASHING BENCHMARK")

    total_moves = sum(
        len(moves) for moves in games
    )

    print(f"Moves: {total_moves}")

    # Hash completo
    start = perf_counter()

    for moves in games:

        board = chess.Board()

        for move in moves:

            board.push(move)

            full_hashes.append(
                hasher.hash(board)
            )

    full_time = perf_counter() - start

    # Hash incremental
    start = perf_counter()

    for moves in games:

        board = chess.Board()

        incremental.initialize(board)

        for move in moves:

            incremental_hashes.append(
                incremental.push(board, move)
            )

    incremental_time = perf_counter() - start

    print(f"Full hashing: {full_time:.6f}s")

    print(
        f"Incremental hashing: "
        f"{incremental_time:.6f}s"
    )

    print(
        f"Full updates/s: "
        f"{total_moves / full_time:,.0f}"
    )

    print(
        f"Incremental updates/s: "
        f"{total_moves / incremental_time:,.0f}"
    )

    print(
        f"Speedup: "
        f"{full_time / incremental_time:.2f}x"
    )

    print(
        f"Same hashes: "
        f"{full_hashes == incremental_hashes}"
    )


def benchmark_engine():

    positions = [
        (
            "Initial position",
            chess.Board(),
            4
        ),
        (
            "Middlegame",
            chess.Board(
                "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/"
                "2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
            ),
            3
        ),
        (
            "Rook endgame",
            chess.Board(
                "4k3/5pp1/8/8/8/8/5PP1/R3K2r w - - 0 1"
            ),
            4
        )
    ]

    print("\nENGINE BENCHMARK")

    for name, board, depth in positions:

        print(f"\n{name} - Depth {depth}")

        measurements = {}

        for enabled in [False, True]:

            engine = AlphaBetaEngine(
                evaluator=TaperedEvaluator,
                use_move_ordering=True,
                use_quiescence=True,
                use_transposition_table=True,
                use_incremental_hashing=enabled
            )

            results = [
                engine.search(board, depth=depth)
                for _ in range(3)
            ]

            result = results[-1]

            elapsed = median(
                r.elapsed_time for r in results
            )

            measurements[enabled] = (
                result,
                elapsed
            )

            print(
                f"Incremental: {str(enabled):5} | "
                f"Move: {board.san(result.move):6} | "
                f"Score: {result.score:6} | "
                f"Nodes: {result.nodes:7} | "
                f"Time: {elapsed:.4f}s | "
                f"TT Hits: {engine.tt.hits}"
            )

        original, original_time = measurements[False]

        optimized, optimized_time = measurements[True]

        print(
            f"Speedup: "
            f"{original_time / optimized_time:.2f}x"
        )

        print(
            f"Same score: "
            f"{original.score == optimized.score}"
        )

        print(
            f"Same nodes: "
            f"{original.nodes == optimized.nodes}"
        )


def main():

    benchmark_hashing()
    benchmark_engine()


if __name__ == "__main__":
    main()
