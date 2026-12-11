from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import chess


@dataclass(frozen=True)
class EngineInfo:

    engine_id: str
    name: str
    algorithm: str
    color: str
    external: bool = False


@dataclass
class EngineResult:

    engine_id: str
    move: chess.Move | None
    score: int | None
    elapsed_time: float

    depth: int | None = None
    nodes: int | None = None
    simulations: int | None = None

    win_probability: float | None = None
    draw_probability: float | None = None
    loss_probability: float | None = None

    pv: list[chess.Move] = field(
        default_factory=list
    )

    pv_san: str = ""
    pv_uci: str = ""

    stop_reason: str = ""
    time_limit: float | None = None

    @property
    def nps(self):

        if self.nodes is None:
            return None

        return int(
            self.nodes
            / max(self.elapsed_time, 0.000001)
        )

    @property
    def simulations_per_second(self):

        if self.simulations is None:
            return None

        return int(
            self.simulations
            / max(self.elapsed_time, 0.000001)
        )

    @property
    def completed(self):

        return self.stop_reason in (
            "max_depth",
            "game_over",
            "mate_found",
            "completed"
        )


class EngineInterface(ABC):

    @property
    @abstractmethod
    def info(self):

        pass

    @abstractmethod
    def search(
        self,
        board,
        time_limit=None,
        max_depth=64,
        cancel_event=None,
        on_iteration=None
    ):

        pass