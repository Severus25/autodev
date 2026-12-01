import shutil
import subprocess

import pytest

from autodev.sandbox.docker_runner import DockerRunner
from autodev.sandbox.subprocess_runner import SubprocessRunner

ADD = "def add(a, b):\n    return a + b\n"
ADD_TEST = "from solution import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"
LOOP = "def spin():\n    while True:\n        pass\n"
LOOP_TEST = "from solution import spin\n\n\ndef test_spin():\n    spin()\n"
NET = "import urllib.request\n\n\ndef fetch():\n    return urllib.request.urlopen('http://1.1.1.1', timeout=3).read()\n"
NET_TEST = "import pytest\nfrom solution import fetch\n\n\ndef test_blocked():\n    with pytest.raises(Exception):\n        fetch()\n"
WRITE = "def write():\n    with open('/etc/pwned', 'w') as f:\n        f.write('x')\n"
WRITE_TEST = "import pytest\nfrom solution import write\n\n\ndef test_readonly():\n    with pytest.raises(OSError):\n        write()\n"


def docker_ready():
    if shutil.which("docker") is None:
        return False
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=15).returncode == 0
    except Exception:
        return False


needs_docker = pytest.mark.skipif(not docker_ready(), reason="docker unavailable")


def test_subprocess_pass():
    ok, _ = SubprocessRunner(timeout=30).run(ADD, ADD_TEST)
    assert ok is True


def test_subprocess_fail():
    ok, out = SubprocessRunner(timeout=30).run("def add(a, b):\n    return 0\n", ADD_TEST)
    assert ok is False
    assert "assert" in out


def test_subprocess_timeout():
    ok, out = SubprocessRunner(timeout=3).run(LOOP, LOOP_TEST)
    assert ok is False
    assert "TIMEOUT" in out


def test_subprocess_empty_tests():
    ok, _ = SubprocessRunner(timeout=30).run(ADD, "")
    assert ok is False


@needs_docker
def test_docker_pass():
    ok, _ = DockerRunner(timeout=120).run(ADD, ADD_TEST)
    assert ok is True


@needs_docker
def test_docker_blocks_network():
    ok, out = DockerRunner(timeout=120).run(NET, NET_TEST)
    assert ok is True, out


@needs_docker
def test_docker_readonly_fs():
    ok, out = DockerRunner(timeout=120).run(WRITE, WRITE_TEST)
    assert ok is True, out


@needs_docker
def test_docker_timeout():
    ok, out = DockerRunner(timeout=8).run(LOOP, LOOP_TEST)
    assert ok is False
    assert "TIMEOUT" in out