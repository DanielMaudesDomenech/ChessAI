import chess

from statistics import median

from engine.alpha_beta import AlphaBetaEngine
from engine.iterative_deepening import IterativeDeepeningEngine
from engine.tapered_evaluation import TaperedEvaluator


def create_engine():

    return AlphaBetaEngine(
        evaluator=TaperedEvaluator,
        use_move_ordering=True,
        use_quiescence=True,
        use_transposition_table=True,
        use_incremental_hashing=True
    )


def main():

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

    for name, board, depth in positions:

        print(f"\n{name} - Depth {depth}")

        fixed = create_engine()

        iterative = IterativeDeepeningEngine(
            create_engine()
        )

        fixed_results = [
            fixed.search(board, depth=depth)
            for _ in range(3)
        ]

        iterative_results = [
            iterative.search(board, depth=depth)
            for _ in range(3)
        ]

        fixed_result = fixed_results[-1]

        iterative_result = iterative_results[-1]

        fixed_time = median(
            r.elapsed_time for r in fixed_results
        )

        iterative_time = median(
            r.elapsed_time for r in iterative_results
        )

        print(
            f"Fixed depth | "
            f"Move: {board.san(fixed_result.move):6} | "
            f"Score: {fixed_result.score:6} | "
            f"Nodes: {fixed_result.nodes:8} | "
            f"Time: {fixed_time:.4f}s | "
            f"TT Hits: {fixed.tt.hits}"
        )

        print(
            f"Iterative   | "
            f"Move: {board.san(iterative_result.move):6} | "
            f"Score: {iterative_result.score:6} | "
            f"Nodes: {iterative_result.nodes:8} | "
            f"Time: {iterative_time:.4f}s | "
            f"TT Hits: {iterative_result.tt_hits}"
        )

        print("\nIterations:")

        for result in iterative_result.iterations:

            print(
                f"  Depth: {result.depth} | "
                f"Move: {board.san(result.move):6} | "
                f"Score: {result.score:6} | "
                f"Nodes: {result.nodes:8} | "
                f"Time: {result.elapsed_time:.4f}s"
            )

        reduction = 100 * (
            1 - iterative_result.nodes / fixed_result.nodes
        )

        speedup = fixed_time / iterative_time

        print(
            f"\nNode reduction: {reduction:.2f}%"
        )

        print(f"Speedup: {speedup:.2f}x")

        print(
            f"Same score: "
            f"{fixed_result.score == iterative_result.score}"
        )


if __name__ == "__main__":
    main()
