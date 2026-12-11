import chess

from engine.principal_variation import (
    PrincipalVariationEngine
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
        ),
        (
            "Pawn endgame",
            chess.Board(
                "4k3/4p3/8/8/8/8/4P3/4K3 w - - 0 1"
            ),
            4
        ),
        (
            "Mate in one",
            chess.Board(
                "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
            ),
            3
        )
    ]

    engine = PrincipalVariationEngine()

    for name, board, depth in positions:

        print(f"\n{'=' * 60}")
        print(f"{name} - Depth {depth}")
        print("=" * 60)

        result = engine.search(
            board,
            depth=depth
        )

        move = (
            board.san(result.move)
            if result.move is not None
            else "-"
        )

        print(f"Best move: {move}")
        print(f"Score: {result.score}")
        print(f"Depth: {result.depth}")
        print(f"Nodes: {result.nodes:,}")
        print(f"QNodes: {result.total_qnodes:,}")
        print(f"Time: {result.elapsed_time:.4f}s")
        print(f"TT Hits: {result.tt_hits}")

        print(f"\nPV SAN: {result.pv_san}")
        print(f"PV UCI: {result.pv_uci}")

        print(
            f"PV Length: "
            f"{len(result.pv)}/{result.depth}"
        )

        temporary = board.copy()

        legal = True

        for move in result.pv:

            if move not in temporary.legal_moves:

                legal = False
                break

            temporary.push(move)

        print(f"Legal variation: {legal}")

        if (
            len(result.pv) < result.depth
            and not temporary.is_game_over()
        ):

            print(
                "Partial PV: missing exact TT entries."
            )

        print("\nIterations:")

        for iteration in result.iterations:

            move = (
                board.san(iteration.move)
                if iteration.move is not None
                else "-"
            )

            print(
                f"  Depth: {iteration.depth} | "
                f"Move: {move:6} | "
                f"Score: {iteration.score:6} | "
                f"Nodes: {iteration.nodes:8}"
            )


if __name__ == "__main__":
    main()
