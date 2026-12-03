import chess

from statistics import median

from engine.alpha_beta import AlphaBetaEngine
from engine.tapered_evaluation import TaperedEvaluator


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

        measurements = {}

        for enabled in [False, True]:

            engine = AlphaBetaEngine(
                evaluator=TaperedEvaluator,
                use_move_ordering=True,
                use_quiescence=True,
                quiescence_depth=8,
                use_transposition_table=enabled,
                tt_size=100_000
            )

            results = [
                engine.search(
                    board,
                    depth=depth
                )
                for _ in range(3)
            ]

            result = results[-1]

            elapsed = median(
                r.elapsed_time for r in results
            )

            stats = engine.tt.get_statistics()

            measurements[enabled] = (
                result,
                elapsed
            )

            move = (
                board.san(result.move)
                if result.move is not None
                else "-"
            )

            print(
                f"TT: {str(enabled):5} | "
                f"Move: {move:6} | "
                f"Score: {result.score:6} | "
                f"Nodes: {result.nodes:8} | "
                f"Time: {elapsed:.4f}s"
            )

            if enabled:

                print(
                    f"  TT entries: {stats['entries']}"
                )

                print(
                    f"  TT hits: {stats['hits']}"
                )

                print(
                    f"  TT cutoffs: {stats['cutoffs']}"
                )

                print(
                    f"  Hit rate: "
                    f"{stats['hit_rate']:.2%}"
                )

        original, original_time = measurements[False]

        optimized, optimized_time = measurements[True]

        reduction = 100 * (
            1 - optimized.nodes / original.nodes
        )

        speedup = original_time / optimized_time

        print(
            f"Node reduction: {reduction:.2f}%"
        )

        print(f"Speedup: {speedup:.2f}x")

        print(
            f"Same score: "
            f"{original.score == optimized.score}"
        )


if __name__ == "__main__":
    main()
