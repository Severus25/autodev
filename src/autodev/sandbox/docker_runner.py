import os
import subprocess
import tempfile
import uuid

from autodev.sandbox.base import Runner

SANDBOX_DOCKERFILE = """FROM python:3.12-slim
RUN pip install --no-cache-dir pytest
WORKDIR /work
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
"""


class DockerRunner(Runner):
    _image_ready = False

    def __init__(self, image="autodev-sandbox", timeout=60, memory="256m", cpus="0.5"):
        self.image = image
        self.timeout = timeout
        self.memory = memory
        self.cpus = cpus

    def ensure_image(self):
        if DockerRunner._image_ready:
            return
        check = subprocess.run(["docker", "image", "inspect", self.image], capture_output=True)
        if check.returncode != 0:
            build = subprocess.run(
                ["docker", "build", "-t", self.image, "-"],
                input=SANDBOX_DOCKERFILE,
                capture_output=True,
                text=True,
            )
            if build.returncode != 0:
                raise RuntimeError(f"sandbox image build failed: {build.stderr[-1000:]}")
        DockerRunner._image_ready = True

    def run(self, code, tests):
        self.ensure_image()
        name = "autodev-" + uuid.uuid4().hex[:10]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            with open(os.path.join(d, "solution.py"), "w", encoding="utf-8") as f:
                f.write(code)
            with open(os.path.join(d, "test_solution.py"), "w", encoding="utf-8") as f:
                f.write(tests)
            cmd = [
                "docker", "run", "--rm", "--name", name,
                "--network", "none",
                "--memory", self.memory,
                "--memory-swap", self.memory,
                "--cpus", self.cpus,
                "--pids-limit", "64",
                "--read-only",
                "--tmpfs", "/tmp:rw,size=16m",
                "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges",
                "-v", f"{d}:/work:ro",
                "-w", "/work",
                "-e", "PYTHONDONTWRITEBYTECODE=1",
                self.image,
                "python", "-m", "pytest", "-q", "-x", "--tb=short", "-p", "no:cacheprovider",
            ]
            try:
                r = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=self.timeout,
                )
            except subprocess.TimeoutExpired:
                subprocess.run(["docker", "kill", name], capture_output=True)
                return False, f"TIMEOUT: tests exceeded {self.timeout}s"
        return r.returncode == 0, (r.stdout + r.stderr)[-3000:]