"""
This module generates ANSI character codes to printing colors to terminals.
"""


class AnsiCodes:
    """
    This class generates ANSI character codes to printing colors to terminals.
    """
    __CSI: str = "\033[{code}m"

    def __init__(self):
        # the subclasses declare class attributes which are numbers.
        # Upon instantiation, we define instance attributes, which are the same
        # as the class attributes but wrapped with the ANSI escape sequence
        for name in dir(self):
            if not name.startswith("_"):
                value = self.__CSI.format(
                    code=getattr(self, name)
                )
                setattr(self, name, value)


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
