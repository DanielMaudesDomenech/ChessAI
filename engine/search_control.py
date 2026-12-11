import math

from time import perf_counter
from threading import Event


class SearchInterrupted(Exception):

    def __init__(self, reason):

        self.reason = reason

        super().__init__(reason)


class SearchControl:

    def __init__(
        self,
        time_limit=None,
        cancel_event=None
    ):

        if time_limit is not None:

            if (
                not math.isfinite(time_limit)
                or time_limit <= 0
            ):

                raise ValueError(
                    "Time limit must be finite and positive."
                )

        self.cancel_event = (
            cancel_event
            if cancel_event is not None
            else Event()
        )

        self.start_time = perf_counter()

        self.deadline = (
            self.start_time + time_limit
            if time_limit is not None
            else None
        )

    # Comprobar si debemos detener la busqueda
    def check(self):

        if self.cancel_event.is_set():

            raise SearchInterrupted("cancelled")

        if self.deadline is not None:

            if perf_counter() >= self.deadline:

                raise SearchInterrupted("timeout")

    # Solicitar cancelacion
    def cancel(self):

        self.cancel_event.set()

    @property
    def elapsed_time(self):

        return perf_counter() - self.start_time

    @property
    def remaining_time(self):

        if self.deadline is None:

            return float("inf")

        return max(
            0.0,
            self.deadline - perf_counter()
        )
