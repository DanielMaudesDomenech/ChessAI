import chess

from statistics import median
from engine.alpha_beta import AlphaBetaEngine
from engine.positional_evaluation import PositionalEvaluator


def main():

    positions = {
        "Initial position": chess.Board(),
        "Middlegame": chess.Board(
            "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/"
            "2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
        )
    }

    for name, board in positions.items():

        print(f"\n{name}")

        for ordered in [False, True]:

            engine = AlphaBetaEngine(
                evaluator=PositionalEvaluator,
                use_move_ordering=ordered
            )

            results = [
                engine.search(board, depth=3)
                for _ in range(3)
            ]

            result = results[-1]

            elapsed = median(
                r.elapsed_time for r in results
            )

            print(
                f"Ordering: {str(ordered):5} | "
                f"Move: {board.san(result.move):5} | "
                f"Score: {result.score:5} | "
                f"Nodes: {result.nodes:6} | "
                f"Time: {elapsed:.4f}s | "
                f"Cutoffs: {engine.cutoffs}"
            )


if __name__ == "__main__":
    main()
