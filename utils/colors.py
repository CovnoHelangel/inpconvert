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
    __CSI: str = "\033[{code}m"

    def __init__(self):
        self._create_ansi_codes()

    def _create_ansi_codes(self):
        """
        Create instance attributes wrapped with the ANSI escape sequence
        """
        for name in dir(self):
            if not name.startswith("_"):
                setattr(
                    self,
                    name,
                    self.__CSI.format(
                        code=getattr(self, name)
                    )
                )


class AnsiFore(AnsiCodes):
    """
    This class generates ANSI character codes to printing colors to terminals.
    """
    BLACK = 30
    RED = 31
    GREY = 90
    GREEN = 32
    YELLOW = 33
    BLUE = 34
    MAGENTA = 35
    CYAN = 36
    WHITE = 37
    RESET = 39


class AnsiStyle(AnsiFore):
    """
    This class generates ANSI character codes to printing colors to terminals.
    """
    BRIGHT = 1
    DIM = 2
    UNDERLINE = 4
    NORMAL = 22
    RESET_ALL = 0


Fore = AnsiFore()
Style = AnsiStyle()
