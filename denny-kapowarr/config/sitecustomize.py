"""Apply to Kapowarr's Python processes, including internal restarts."""
import logging
import os


def omit_secrets(record):
    # These messages include raw configuration values and the new API key.
    return not record.getMessage().startswith(("Settings changed:", "Setting api key regenerated:"))


logging.getLogger("Kapowarr").addFilter(omit_secrets)

if os.environ.get("KAPOWARR_RUN_MAIN") == "1" and os.uname().machine == "aarch64":
    # 1.3.2 checks pointer size, but the bundled Linux RAR executable is x86-64.
    # Use Kapowarr's existing fallback for converters that require this binary.
    from backend.internals.settings import System
    System.runs_64bit = False
