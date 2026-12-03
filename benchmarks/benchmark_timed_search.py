import chess

from engine.timed_search import TimedSearchEngine


def main():

    positions = [
        (
            "Initial position",
            chess.Board()
        ),
        (
            "Middlegame",
            chess.Board(
                "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/"
                "2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
            )
        ),
        (
            "Rook endgame",
            chess.Board(
                "4k3/5pp1/8/8/8/8/5PP1/R3K2r w - - 0 1"
            )
        )
    ]

    time_limits = [
        0.5,
        1.0,
        3.0,
        5.0
    ]

    engine = TimedSearchEngine()

    for name, board in positions:

        print(f"\n{'=' * 70}")
        print(name)
        print("=" * 70)

        for time_limit in time_limits:

            result = engine.search(
                board,
                time_limit=time_limit,
                max_depth=64
            )

            move = (
                board.san(result.move)
                if result.move is not None
                else "-"
            )

            print(
                f"\nLimit: {time_limit:.1f}s | "
                f"Actual: {result.elapsed_time:.4f}s | "
                f"Depth: {result.depth:2} | "
                f"Move: {move:6} | "
                f"Score: {result.score:6}"
            )

            print(
                f"Nodes: {result.nodes:,} | "
                f"QNodes: {result.total_qnodes:,} | "
                f"NPS: {result.nps:,} | "
                f"TT Hits: {result.tt_hits}"
            )

            print(
                f"Stop reason: "
                f"{result.stop_reason}"
            )

            print(f"PV: {result.pv_san}")

            print(
                f"Completed iterations: "
                f"{len(result.iterations)}"
            )

            difference = (
                result.elapsed_time
                - time_limit
            )

            print(
                f"Time difference: "
                f"{difference * 1000:+.2f} ms"
            )


if __name__ == "__main__":
    main()
