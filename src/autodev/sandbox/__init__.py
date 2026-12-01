from autodev.config import settings
from autodev.sandbox.base import Runner
from autodev.sandbox.docker_runner import DockerRunner
from autodev.sandbox.subprocess_runner import SubprocessRunner


def get_runner() -> Runner:
    if settings.sandbox == "docker":
        return DockerRunner(timeout=settings.test_timeout)
    return SubprocessRunner(timeout=settings.test_timeout)