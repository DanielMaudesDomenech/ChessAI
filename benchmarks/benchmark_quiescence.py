import chess

from statistics import median

from engine.alpha_beta import AlphaBetaEngine
from engine.positional_evaluation import PositionalEvaluator
from engine.evaluation import Evaluator


def main():

    positions = [
        (
            "Initial position",
            chess.Board(),
            3,
            PositionalEvaluator
        ),
        (
            "Middlegame",
            chess.Board(
                "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/"
                "2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
            ),
            3,
            PositionalEvaluator
        ),
        (
            "Tactical trap",
            chess.Board(
                "7k/8/4p3/3r4/8/8/8/K2Q4 w - - 0 1"
            ),
            1,
            Evaluator
        )
    ]

    for name, board, depth, evaluator in positions:

        print(f"\n{name} - Depth {depth}")

        for enabled in [False, True]:

            engine = AlphaBetaEngine(
                evaluator=evaluator,
                use_move_ordering=True,
                use_quiescence=enabled,
                quiescence_depth=8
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

            print(
                f"Quiescence: {str(enabled):5} | "
                f"Move: {board.san(result.move):5} | "
                f"Score: {result.score:6} | "
                f"Nodes: {result.nodes:7} | "
                f"QNodes: {engine.qnodes:7} | "
                f"Time: {elapsed:.4f}s | "
                f"Cutoffs: {engine.cutoffs}"
            )


if __name__ == "__main__":
    main()
