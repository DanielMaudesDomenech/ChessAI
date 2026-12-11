import chess

from statistics import median

from engine.alpha_beta import AlphaBetaEngine

from engine.positional_evaluation import PositionalEvaluator
from engine.tapered_evaluation import TaperedEvaluator


def main():

    positions = {
        "Initial position": chess.Board(),

        "Middlegame": chess.Board(
            "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/"
            "2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
        ),

        "Rook endgame": chess.Board(
            "4k3/5pp1/8/8/8/8/5PP1/R3K2r w - - 0 1"
        ),

        "Pawn endgame": chess.Board(
            "4k3/4p3/8/8/8/8/4P3/4K3 w - - 0 1"
        )
    }

    evaluators = [
        ("Positional", PositionalEvaluator),
        ("Tapered", TaperedEvaluator)
    ]

    for name, board in positions.items():

        # Verificar la validez de la posicion
        if not board.is_valid():

            print(f"\nInvalid position: {name}")
            continue

        phase = TaperedEvaluator.calculate_phase(
            board
        )

        print(f"\n{name} - Phase: {phase}/24")

        for label, evaluator in evaluators:

            engine = AlphaBetaEngine(
                evaluator=evaluator,
                use_move_ordering=True,
                use_quiescence=True,
                quiescence_depth=8
            )

            results = [
                engine.search(
                    board,
                    depth=3
                )
                for _ in range(3)
            ]

            result = results[-1]

            elapsed = median(
                r.elapsed_time for r in results
            )

            move = (
                board.san(result.move)
                if result.move is not None
                else "-"
            )

            print(
                f"{label:12} | "
                f"Move: {move:6} | "
                f"Score: {result.score:6} | "
                f"Nodes: {result.nodes:7} | "
                f"QNodes: {engine.qnodes:7} | "
                f"Time: {elapsed:.4f}s"
            )


if __name__ == "__main__":
    main()
