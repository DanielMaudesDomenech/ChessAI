import os
import shutil

from pathlib import Path

from engine.engine_interface import EngineInfo
from engine.alpha_beta_adapter import AlphaBetaAdapter
from engine.uci_adapter import UCIAdapter


class EngineManager:

    PROJECT_ROOT = Path(
        __file__
    ).resolve().parent.parent

    ENGINES_DIR = (
        PROJECT_ROOT / "engines"
    )

    EXTERNAL_ENGINES = {

        "stockfish": {
            "info": EngineInfo(
                engine_id="stockfish",
                name="Stockfish",
                algorithm="Alpha-Beta NNUE",
                color="#F0B66A",
                external=True
            ),
            "commands": ["stockfish"]
        },

        "lc0": {
            "info": EngineInfo(
                engine_id="lc0",
                name="Leela Chess Zero",
                algorithm="Neural MCTS",
                color="#E879A9",
                external=True
            ),
            "commands": ["lc0"]
        },

        "xiphos": {
            "info": EngineInfo(
                engine_id="xiphos",
                name="Xiphos",
                algorithm="Alpha-Beta",
                color="#D4A574",
                external=True
            ),
            "commands": ["xiphos"]
        },

        "berserk": {
            "info": EngineInfo(
                engine_id="berserk",
                name="Berserk",
                algorithm="Alpha-Beta NNUE",
                color="#DFCE79",
                external=True
            ),
            "commands": ["berserk"]
        }
    }

    @classmethod
    def find_executable(cls, engine_id):

        config = cls.EXTERNAL_ENGINES.get(
            engine_id
        )

        if config is None:
            return None

        for command in config["commands"]:

            local_paths = [

                cls.ENGINES_DIR
                / engine_id
                / command,

                cls.ENGINES_DIR
                / command

            ]

            for path in local_paths:

                if (
                    path.is_file()
                    and os.access(path, os.X_OK)
                ):

                    return str(path)

            executable = shutil.which(command)

            if executable is not None:

                return executable

        return None

    @classmethod
    def find_weights(cls):

        custom_weights = os.environ.get(
            "CHESSAI_LC0_WEIGHTS"
        )

        if custom_weights:
            path = Path(custom_weights).expanduser()

            if path.is_file():
                return str(path.resolve())

        directories = [
            cls.ENGINES_DIR / "lc0",
            Path.home() / ".local/share/chessai/engines/lc0",
            Path("/usr/share/lc0"),
            Path("/usr/local/share/lc0")
        ]

        for directory in directories:

            if not directory.is_dir():
                continue

            for pattern in [
                "*.pb.gz",
                "*.pb",
                "*.nn"
            ]:

                files = sorted(
                    path for path in directory.glob(pattern)
                    if path.is_file()
                )

                if files:
                    return str(files[0].resolve())

        return None

    @classmethod
    def is_available(cls, engine_id):

        if engine_id == "alpha_beta":

            return True

        executable = cls.find_executable(
            engine_id
        )

        if executable is None:

            return False

        if engine_id == "lc0":

            return cls.find_weights() is not None

        return True

    @classmethod
    def get_engines(cls):

        engines = [
            AlphaBetaAdapter.INFO
        ]

        for engine_id, config in (
            cls.EXTERNAL_ENGINES.items()
        ):

            if cls.is_available(engine_id):

                engines.append(
                    config["info"]
                )

        return engines

    @classmethod
    def get_info(cls, engine_id):

        if engine_id == "alpha_beta":

            return AlphaBetaAdapter.INFO

        if engine_id in cls.EXTERNAL_ENGINES:

            return cls.EXTERNAL_ENGINES[
                engine_id
            ]["info"]

        raise ValueError(
            f"Unknown engine: {engine_id}"
        )

    @classmethod
    def create_engine(cls, engine_id):

        if engine_id == "alpha_beta":

            return AlphaBetaAdapter()

        if engine_id not in cls.EXTERNAL_ENGINES:

            raise ValueError(
                f"Unknown engine: {engine_id}"
            )

        if not cls.is_available(engine_id):

            raise RuntimeError(
                f"Engine not installed: {engine_id}"
            )

        executable = cls.find_executable(
            engine_id
        )

        options = {}

        if engine_id == "stockfish":

            options = {
                "Threads": 1,
                "Hash": 128,
                "UCI_ShowWDL": True
            }

        elif engine_id == "lc0":

            options = {
                "WeightsFile": cls.find_weights(),
                "Backend": "cuda-fp16"
         }

        return UCIAdapter(
            info=cls.get_info(engine_id),
            executable=executable,
            options=options
        )