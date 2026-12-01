from abc import ABC, abstractmethod
from typing import Tuple


class Runner(ABC):
    @abstractmethod
    def run(self, code: str, tests: str) -> Tuple[bool, str]:
        ...