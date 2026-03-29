"""
Templates
"""
from pathlib import Path


__all__ = ["TMPL_ROOT_PATH"]

TMPL_ROOT_PATH: Path = Path(__file__).parent.resolve()
