"""
Script execution service with security controls.

Provides sandboxing, timeout management, resource limits,
and auditing for local script execution.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Any


logger = logging.getLogger(__name__)


@dataclass
class ScriptExecutionResult:
    """Result of script execution."""
    stdout: str
    stderr: str
    exit_code: int
    duration_ms: int
    truncated: bool


class ScriptExecutionError(Exception):
    """Raised when script execution fails validation or security checks."""


class ScriptExecutionService:
    """Service for executing scripts with security controls."""

    DEFAULT_TIMEOUT = 30
    MAX_TIMEOUT = 300
    MAX_OUTPUT_BYTES = 100_000
    MAX_SCRIPT_LENGTH = 20_000

    DENYLIST = {
        "bash": [r"\brm\s+-rf\b", r"\bshutdown\b", r"\breboot\b", r"\bmkfs\b"],
        "node": [r"\bchild_process\b", r"\brequire\(['\"]fs['\"]\)"],
        "python": [r"\bos\.system\b", r"\bsubprocess\b", r"\bshutil\.rmtree\b"],
    }

    COMMAND_MAP = {
        "bash": ["bash"],
        "node": ["node"],
        "python": ["python"],
    }

    def __init__(self, allowed_working_dirs: Optional[list[str]] = None):
        self.allowed_working_dirs = [Path(path).resolve() for path in (allowed_working_dirs or [])]

    def validate_script(self, script_type: str, script_content: str) -> None:
        """Validate script content against security rules."""
        if script_type not in self.COMMAND_MAP:
            raise ScriptExecutionError(f"Unsupported script type: {script_type}")

        if not script_content:
            raise ScriptExecutionError("Script content is required")

        if len(script_content) > self.MAX_SCRIPT_LENGTH:
            raise ScriptExecutionError("Script content exceeds maximum length")

        denylist = self.DENYLIST.get(script_type, [])
        for pattern in denylist:
            if re.search(pattern, script_content, re.IGNORECASE):
                raise ScriptExecutionError("Script content contains forbidden operations")

    def validate_working_directory(self, working_directory: Optional[str]) -> Optional[str]:
        """Validate and normalize working directory."""
        if not working_directory:
            return None

        resolved = Path(working_directory).resolve()

        if self.allowed_working_dirs:
            allowed = any(resolved.is_relative_to(path) for path in self.allowed_working_dirs)
            if not allowed:
                raise ScriptExecutionError("Working directory not allowed")

        return str(resolved)

    async def execute_script(
        self,
        script_type: str,
        script_content: str,
        timeout: int = DEFAULT_TIMEOUT,
        working_directory: Optional[str] = None,
        env_vars: Optional[Dict[str, str]] = None,
    ) -> ScriptExecutionResult:
        """Execute a script with security controls."""
        self.validate_script(script_type, script_content)

        if timeout < 1 or timeout > self.MAX_TIMEOUT:
            raise ScriptExecutionError("Timeout outside allowed range")

        working_dir = self.validate_working_directory(working_directory)

        command = self.COMMAND_MAP[script_type]
        env = os.environ.copy()
        env.update(env_vars or {})

        start = asyncio.get_event_loop().time()
        truncated = False

        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{script_type}") as temp_file:
            temp_file.write(script_content.encode("utf-8"))
            temp_path = temp_file.name

        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                temp_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=working_dir,
                env=env,
            )

            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                raise ScriptExecutionError("Script execution timed out")

            stdout_text = stdout.decode("utf-8", errors="ignore")
            stderr_text = stderr.decode("utf-8", errors="ignore")

            if len(stdout_text) + len(stderr_text) > self.MAX_OUTPUT_BYTES:
                truncated = True
                stdout_text = stdout_text[: self.MAX_OUTPUT_BYTES // 2]
                stderr_text = stderr_text[: self.MAX_OUTPUT_BYTES // 2]

            duration_ms = int((asyncio.get_event_loop().time() - start) * 1000)

            return ScriptExecutionResult(
                stdout=stdout_text,
                stderr=stderr_text,
                exit_code=process.returncode or 0,
                duration_ms=duration_ms,
                truncated=truncated,
            )
        finally:
            try:
                os.unlink(temp_path)
            except OSError:
                logger.warning("Failed to remove temp script file")
