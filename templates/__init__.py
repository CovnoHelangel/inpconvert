"""
Templates
"""
from pathlib import Path


__all__ = ["TMPL_PATH"]

TMPL_PATH: Path = Path(__file__).absolute().parent
