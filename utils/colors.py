"""
This module generates ANSI character codes to printing colors to terminals.
"""
__all__ = [
    "Fore",
    "Style"
]


class AnsiCodes:
    """
    This class generates ANSI character codes to printing colors to terminals.
    """
    _ansi_code_format: str = "\x1b[{code}m"

    def __init__(self):
        self._create_ansi_codes()

    def _create_ansi_codes(self):
        """
        Create instance attributes wrapped with the ANSI escape sequence
        """
        for name in dir(self):
            if name.startswith("ANSI_"):
                setattr(
                    self,
                    name.split("_", 1)[-1],
                    self._ansi_code_format.format(
                        code=getattr(self, name)
                    )
                )


class AnsiFore(AnsiCodes):
    """
    This class generates ANSI character codes to printing colors to terminals.
    """
    ANSI_BLACK = 30
    ANSI_RED = 31
    ANSI_GREY = 90
    ANSI_GREEN = 32
    ANSI_YELLOW = 33
    ANSI_BLUE = 34
    ANSI_MAGENTA = 35
    ANSI_CYAN = 36
    ANSI_WHITE = 37
    ANSI_RESET = 39
    # Color Character
    BLACK: str
    RED: str
    GREY: str
    GREEN: str
    YELLOW: str
    BLUE: str
    MAGENTA: str
    CYAN: str
    WHITE: str
    RESET: str


class AnsiStyle(AnsiFore):
    """
    This class generates ANSI character codes to printing colors to terminals.
    """
    ANSI_BRIGHT = 1
    ANSI_DIM = 2
    ANSI_UNDERLINE = 4
    ANSI_NORMAL = 22
    ANSI_RESET_ALL = 0
    # Color Character
    BRIGHT: str
    DIM: str
    UNDERLINE: str
    NORMAL: str
    RESET_ALL: str


Fore = AnsiFore()
Style = AnsiStyle()
