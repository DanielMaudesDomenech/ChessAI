from time import perf_counter, sleep

import os
import sys
import chess
import chess.engine

from engine.evaluation import MATE_SCORE

from engine.engine_interface import (
    EngineInterface,
    EngineResult
)


class UCIAdapter(EngineInterface):

    def __init__(
        self,
        info,
        executable,
        options=None
    ):

        self._info = info
        self.executable = executable
        self.options = options or {}

        self.engine = None
        self.persistent = False

    @property
    def info(self):

        return self._info

    @property
    def is_open(self):

        return self.engine is not None

    def open(self):

        if self.is_open:
            return

        command = [self.executable]

        options = self.options.copy()

        if self.info.engine_id == "lc0":

            weights = options.pop(
                "WeightsFile", None
            )

            backend = options.pop(
                "Backend", "cuda-fp16"
            )

            if weights is not None:

                command.append(
                    f"--weights={weights}"
                )

            command.extend([
                f"--backend={backend}",
                "--preload"
            ])

        env = os.environ.copy()

        if getattr(sys, "frozen", False):

            original_path = env.get("LD_LIBRARY_PATH_ORIG")

            if original_path is not None:
                env["LD_LIBRARY_PATH"] = original_path
            else:
                env.pop("LD_LIBRARY_PATH", None)

        try:

            self.engine = (
                chess.engine.SimpleEngine.popen_uci(
                    command,
                    timeout=15.0,
                    env=env
                )
            )

            if options:

                self.engine.configure(options)

            self.engine.ping()

        except Exception:

            self.close()

            raise

    def close(self):

        if self.engine is None:
            return

        engine = self.engine

        self.engine = None

        try:

            engine.quit()

        except Exception:

            engine.close()

    def convert_score(self, score):

        if score is None:
            return None

        score = score.white()

        if score.is_mate():

            mate = score.mate()

            if mate == 0:

                return score.score(
                    mate_score=MATE_SCORE
                )

            distance = max(
                1,
                2 * abs(mate)
                - (1 if mate > 0 else 0)
            )

            if mate > 0:

                return MATE_SCORE - distance

            return -MATE_SCORE + distance

        return score.score()

    def convert_result(
        self,
        board,
        data,
        start_time,
        stop_reason,
        time_limit,
        best_move=None
    ):

        pv = list(
            data.get("pv", [])
        )

        move = best_move

        if move is None and pv:

            move = pv[0]

        if move not in board.legal_moves:

            move = None

        pv_san = ""

        if pv:

            try:

                pv_san = board.variation_san(pv)

            except ValueError:

                pv = []

        score = self.convert_score(
            data.get("score")
        )

        win = None
        draw = None
        loss = None

        wdl = data.get("wdl")

        if wdl is not None:

            wdl = wdl.white()

            total = (
                wdl.wins
                + wdl.draws
                + wdl.losses
            )

            if total > 0:

                win = wdl.wins / total
                draw = wdl.draws / total
                loss = wdl.losses / total

        return EngineResult(
            engine_id=self.info.engine_id,
            move=move,
            score=score,
            elapsed_time=data.get(
                "time",
                perf_counter() - start_time
            ),
            depth=data.get("depth"),
            nodes=data.get("nodes"),
            win_probability=win,
            draw_probability=draw,
            loss_probability=loss,
            pv=pv,
            pv_san=pv_san,
            pv_uci=" ".join(
                move.uci() for move in pv
            ),
            stop_reason=stop_reason,
            time_limit=time_limit
        )

    def search(
        self,
        board,
        time_limit=None,
        max_depth=64,
        cancel_event=None,
        on_iteration=None
    ):

        board = board.copy()

        outcome = board.outcome()

        if outcome is not None:

            score = 0

            if outcome.winner == chess.WHITE:

                score = MATE_SCORE

            elif outcome.winner == chess.BLACK:

                score = -MATE_SCORE

            return EngineResult(
                engine_id=self.info.engine_id,
                move=None,
                score=score,
                depth=0,
                nodes=0,
                elapsed_time=0.0,
                stop_reason="game_over",
                time_limit=time_limit
            )

        if (
            cancel_event is not None
            and cancel_event.is_set()
        ):

            return EngineResult(
                engine_id=self.info.engine_id,
                move=None,
                score=None,
                elapsed_time=0.0,
                stop_reason="cancelled",
                time_limit=time_limit
            )

        was_open = self.is_open

        latest = {}

        reason = "completed"

        try:

            self.open()

            start_time = perf_counter()

            limit = chess.engine.Limit(
                time=time_limit,
                depth=max_depth
            )

            last_update = 0.0

            deadline = (
                start_time + time_limit + 5.0
                if time_limit is not None
                else None
            )

            with self.engine.analysis(
                board,
                limit,
                info=chess.engine.INFO_ALL
            ) as analysis:

                stop_requested = None

                while True:

                    now = perf_counter()

                    cancelled = (
                        cancel_event is not None
                        and cancel_event.is_set()
                    )

                    timed_out = (
                        deadline is not None
                        and now >= deadline
                    )

                    if (
                        cancelled or timed_out
                    ) and stop_requested is None:

                        reason = (
                            "cancelled"
                            if cancelled
                            else "timeout"
                        )

                        analysis.stop()

                        stop_requested = now

                    if stop_requested is not None:

                        if now - stop_requested > 3.0:

                            raise TimeoutError(
                                "Engine did not stop"
                            )

                    if analysis.would_block():

                        sleep(0.01)

                        continue

                    data = analysis.next()

                    if data is None:

                        break

                    latest.update(data)

                    if (
                        on_iteration is not None
                        and "pv" in data
                        and now - last_update >= 0.1
                        and stop_requested is None
                    ):

                        last_update = now

                        on_iteration(
                            self.convert_result(
                                board,
                                latest,
                                start_time,
                                "searching",
                                time_limit
                            )
                        )

                best = analysis.wait()

                latest.update(
                    analysis.info
                )

            return self.convert_result(
                board,
                latest,
                start_time,
                reason,
                time_limit,
                best.move
            )

        except Exception:

            self.close()

            raise

        finally:

            if (
                not self.persistent
                and not was_open
            ):

                self.close()