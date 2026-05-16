from collections.abc import Callable
from textual.containers import Container

class InputHandler(Container):
    def __init__(
        self, callback: Callable[[str], None], history_container: Container
    ) -> None: ...
