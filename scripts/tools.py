"""
Includes tools for making it easier to use or test functions
"""
import re
import inspect
from pathlib import Path
from typing import TypeGuard
from datetime import datetime
from ..libs import *
from ..templates import TMPL_ROOT_PATH
from ..utils.colors import Fore, Style


__all__ = [
    "ContinuumElement",
    "AutoConverter"
]


def istruthy[TruthyType](object_: TruthyType | None, /) -> TypeGuard[TruthyType]:
    """
    A type guard function for determining whether an object evaluates to truthy

    Parameters
    ----------
    object_ : [TruthyType | None]
        The object to be evaluated for truthiness.

    Returns
    -------
    TypeGuard[TruthyType]
        Returns ``True`` if the object is truthy, ``False`` if it is falsy or ``None``.
    """
    return bool(object_)


class _CommonParameters:
    """
    Common Parameters from class ZSoilInpFormat and class ContinuumElement

    Attributes
    ----------
    encoding : str
        Encoding used when reading and writing text files.
    errors : str
        Error handling schemes. Default is ``"replace"``.
    _i0g : str
        The flag of "i0g" in ZSoil's ``.inp`` file.
    _ibg : str
        The flag of "ibg" in ZSoil's ``.inp`` file.
    """
    _core = InpParser
    encoding: str = _core.encoding
    errors: str = _core.errors
    _i0g: str = _core.i0g
    _ibg: str = _core.ibg


class ContinuumElement(_CommonParameters):
    """
    Auxiliary function

    ----------

    Class function:
        - ReDimension: Convert inp files between ``3D`` and ``2D``
          using the conversion method.
        - Standardization: Convert all Finite Element statements
          in the input ``inp`` file into standard statements.

    Attributes
    ----------
    regex_i0g : re.Pattern[str]
        Split the line into params dict. Regex for Standardization.
    _shape_mod : dict[int, dict[int, str]]
        Used to determine the type of element shape
        The structure is: ``dict[dimension, dict[node count, shape type]]``
    _setting_count : dict[int, int]
        Used to determine the count of setting.
        The structure is: ``dict[node count, setting count]``
    """
    _notice_format = (Style.BRIGHT
                      + Fore.WHITE + "=> "
                      + Fore.RED + "[Notice] "
                      + Fore.GREEN + "["
                      + Fore.RED + "{msg}"
                      + Fore.GREEN + "]"
                      + Style.RESET_ALL)
    Dimension = "[AUTO <2D/3D-Mesh> Convert]"
    NextDimension = "[ONLY <2D-Mesh> Convert]"
    regex_2D_block = re.compile(
        r"(?P<order>\d+) +"
        r"(?P<id>\d+) +(?:B8|Q4)"
        r"(?P<nodes>(?: +\d+){4}).*"
        r"(?P<material>\d+)(?: +\d+){5}", re.I
    )
    regex_i0g = re.compile(
        r"(?P<line>(?:\d+ +){2}"
        r"(?P<part>(?:B8|W6|Q4|T3)"
        r"(?P<nodes>(?:(?: +\d+){1,2}?){3,4})"
        r"(?P<setting>(?: +\d+){1,3}))"
        r"(?: +\d+){6}) *(?=\n|$)", re.I
    )
    _shape_mod: dict[int, dict[int, str]] = {
        2: {3: "T3", 4: "Q4"},
        3: {6: "W6", 8: "B8"}
    }
    _setting_count: dict[int, int] = {
        3: 1, 4: 2, 6: 3, 8: 3
    }

    def _message_print(self, msg: str | None = None):
        """
        Class Message Print Function

        Parameters
        ----------
        msg : str | None
            The String of Message.
        """
        if not isinstance(msg, str):
            msg = "Unknown-Message"
        print(self._notice_format.format(msg=msg))

    @classmethod
    def exchange_dimension(cls):
        """
        Convert ZSoil's ``.inp`` files from 3D to 2D ".inp" format.

        After calling, class ``ZSoilInpFormat`` will be converted
        by mode between ``2D(Q4)`` and ``2D/3D(Q4/B8)``.

        Examples
        --------
        >>> ContinuumElement.exchange_dimension()
        "ONLY 2D Mesh Convert"
        >>> ContinuumElement.Dimension
        "ONLY 2D Mesh Convert"
        """
        cls.regex_2D_block, cls._core.regex_block = cls._core.regex_block, cls.regex_2D_block
        cls.Dimension, cls.NextDimension = cls.NextDimension, cls.Dimension

    def standardization(
            self,
            input_path: str | Path | None = None,
            output_path: str | Path | None = None,
            *,
            input_content: str | None = None
    ):
        """
        Standardize all Finite Element elements in the input file

        Based on the number of nodes in each Finite Element's element,
        its element name is normalized.

        Parameters
        ----------
        input_path : str | Path | None
            The Path of the input file.
            This parameter takes effect in order of priority over parameter ``input_content``.
        output_path : str | Path | None
            The Path of the output file.
            When this path is invalid, the path will be ``input_path``.
        input_content : str | None
            The ``.inp`` file's content, only character input is accepted.
            This parameter takes effect when parameter ``input_path`` is invalid.
        """
        formater = InpParser(
            input_path=input_path,
            output_path=output_path,
            input_content=input_content
        )
        _input_content = formater.input_content
        if not _input_content:
            self._message_print("Empty Input Content")
            return
        inp_i0g: str = (
            _input_content
            .rsplit(self._i0g, 1)[-1]
            .split(self._ibg, 1)[0]
        )
        content_list: list[str] = []
        for match_ in self.regex_i0g.finditer(inp_i0g):
            groups = match_.groupdict()
            line = groups["line"]
            if element := self.__convert_element(
                    nodes=groups["nodes"].split(),
                    setting=groups["setting"]
            ):
                line = line.replace(groups["part"], element)
            content_list.append(line)
        formater.inp_content = _input_content.replace(
            inp_i0g.strip(), "\n".join(content_list)
        )
        formater.write()
        self._message_print(
            Fore.YELLOW + "<Standardize>" + Fore.GREEN + " Output"
        )

    def __convert_element(self, nodes: list[str], setting: str) -> str | None:
        """
        Normalize the input

        Parameters
        ----------
        nodes : list[str]
            String containing Finite Element node numbers.
        setting : str
            String containing Finite Element settings.

        Returns
        -------
        __element_convert : str | None
            Output the normalized ``i0g`` statement.
        """
        nodes_set = sorted(set(nodes), key=nodes.index)
        node_count, set_count = map(len, (nodes, nodes_set))
        dimension = 3 if node_count > 4 else 2
        if shape := self._shape_mod[dimension].get(set_count):
            count = self._setting_count.get(set_count, 0)
            return " ".join((shape, *nodes_set, *setting.split()[:count]))
        else:
            return None


class AutoConverter(ContinuumElement):
    """
    Class for automatic recognition and conversion of inp files

    Attributes
    ----------
    split_line : str
        Print split line.
    datetime_format : str
        The string of format time specification.
    inp_pattern_format : str
        The string of format INP files path pattern.
    tmpl_pattern_format : str
        The string of format template files path pattern.
    __data_paths : set[Path]
        A set of data-path for storing ``*.inp`` files.
    __table_format : str
        Format for rows that make up a table.
    __options_format : str
        Format for sides that make up a table.
    __setting_dict : dict[str, str]
        Dictionary composed of options for settings.
    __setting_options : str
        String composed of options for settings by ``self.__setting_dict``.
    __history_path_list : list[Path]
        The path of the found file.
    __activated_path_list : list[Path]
        The path of unused files.

    Examples
    --------
    >>> # Only INP files of the "mechdat" are obtained
    >>> api = AutoConverter(
    ...     "Folder1", "Folder2", root_path="Desktop"
    ... )
    >>> api.inp_pattern_format = "*.mechdat.inp"
    >>> api()

    Parameters
    ----------
    data_paths : tuple[str | Path | None, ...]
        Data-path for storing ``*.inp`` files.
    root_path : str | Path | None
        The root Path of the output file.
        If the parameter is empty, use the Path of Current folder.
    tmpl_path : str | Path | None
        The path to the template of the ``.inp`` file or the folder where it is stored.
        If it is ``None``, use the root path of this script as a folder path pass in.
    inp_normalize: bool | None
        When True, enable the standardization function of element nodes.
    """
    split_line: str = "-" * 30
    datetime_format: str = "Time[%Y-%m-%d](%H,%M,%S)"
    inp_pattern_format: str = "*.inp"
    tmpl_pattern_format: str = "*tmpl*.zsoil.inp"
    filename_format: str = "{name}@{flag}.zsoil.inp"
    regex_delete_escape = re.compile(r"\x1b\[[;\d]+m", re.I)
    __initial_root_path: Path = Path().resolve()
    __title_format = (Style.BRIGHT
                      + Fore.RED + "\n<{title}> Script Running ..."
                      + Style.RESET_ALL)
    __table_format = (Style.BRIGHT
                      + Fore.RED + "| "
                      + Fore.GREEN + "{{order:>{order_len}}}:"
                      + Fore.RED + " | "
                      + Fore.MAGENTA + "{{type_:^{type_len}}}"
                      + Fore.RED + " | "
                      + Fore.BLUE + "{{option:<{option_len}}}"
                      + Fore.RED + " |"
                      + Style.RESET_ALL)
    __options_format = (Style.BRIGHT
                        + Fore.YELLOW + "\n<{command}> Options List:"
                        + Fore.RED + "\n{split_line}\n"
                        + Style.RESET_ALL + "{options}"
                        + Style.BRIGHT
                        + Fore.RED + "\n{split_line}\n"
                        + Fore.YELLOW + "Command "
                        + Fore.BLUE + "(NO. 1 ~ {count})"
                        + Fore.CYAN + " >>> "
                        + Style.RESET_ALL)
    __setting_dict: dict[str, str] = {
        "Document": "Script usage instructions document",
        "Reset-List": "Reset the list of <INP> files",
        "INP-Dimension": "Change the Dimension (Q4 or Q4/B8)",
        "Covert-Mode": "Output standardized <INP> files",
        "Change-Template": "Change the <Template-File> Path"
    }

    def __init__(
            self,
            *data_paths: str | Path,
            root_path: str | Path | None = None,
            tmpl_path: str | Path | None = None,
            inp_normalize: bool | None = None
    ):
        self.__data_paths = self.__get_data_path(*data_paths)
        self.__root_path = self.__get_root_path(root_path=root_path)
        self.__tmpl_path = self.__get_tmpl_path(root_path=tmpl_path)
        self.inp_normalize: bool = bool(inp_normalize)
        self.__create_private_parameters()

    def __call__(self, *paths: str | Path | None):
        """
        Automatic selection Function

        Parameters
        ----------
        paths : tuple[str | Path | None, ...]
            If it is empty, use self ``self.__options_command``;
            If ``type`` is ``list``, then pass all the params to ``self.MatchSuffix``
        """
        if paths:
            print(Style.BRIGHT
                  + Fore.YELLOW + "Loading ...\n"
                  + Fore.RED + "<Script> Running >>>"
                  + Style.RESET_ALL)
            self.__split_line_print()
            for path in filter(istruthy, paths):
                self.match_suffix(input_path=path)
        elif self.__tmpl_path.is_file():
            self.__activate_options_command()
        else:
            self._message_print("<Empty Template!>")
        print(Style.BRIGHT
              + Fore.RED + "\nEnding ...\n"
              + Fore.MAGENTA + "<Script> Close!"
              + Style.RESET_ALL)

    def __create_private_parameters(self):
        """
        Create private parameters

        Notes
        -----
        - Some fixed private attributes will be handled here.
        """
        self.__activated_path_list = []
        self.__history_path_list = []
        self.__setting_options = self.__create_table_log(
                command="Setting",
                types=list(self.__setting_dict.keys()),
                options=list(self.__setting_dict.values())
        )
        self.__activate_options_document = inspect.getdoc(
            self.__activate_options_command
        )
        if self.__data_paths:
            self.__update_path()

    def __create_table_log(
            self,
            command: str,
            types: list[str],
            options: list[str]
    ) -> str:
        """
        Create a string for the table.

        Notes
        -----
        - The length of the list used by the function is the shortest
          between "type_list" and "info_list".

        Parameters
        ----------
        command : str
            Name of the table.
        types : list[str]
            Type of table.
        options : list[str]
            Information of table.

        Examples
        --------
        >>> _type_list = ["1", "2", "3"]
        >>> _info_list = ["A_info", "B_info", "C_info"]
        >>>
        >>> # __create_table_log(command="Title",
        >>> #                    type_list=_type_list,
        >>> #                    info_list=_info_list)
        >>> #
        >>> # Output:
        >>> # Print <Title> Options List:
        >>> # +++++++++++++++++++
        >>> # | 1: | 1 | A_info |
        >>> # | 2: | 2 | B_info |
        >>> # | 3: | 3 | C_info |
        >>> # +++++++++++++++++++
        >>> # Command (NO. 1 ~ 3)>>>

        Returns
        -------
        str
            String of table.
        """
        groups_count: int = min(len(types), len(options))
        if not groups_count:
            return Fore.RED + "Empty Option >>> " + Fore.RESET
        formats: str = self.__table_format.format(
            order_len=len(str(groups_count)),
            type_len=max(map(len, types)),
            option_len=max(map(len, options))
        )
        empty_line = formats.format(order="", type_="", option="")
        split_line_length: int = len(
            self.regex_delete_escape.sub("", empty_line)
        )
        options_log: str = "\n".join(
            formats.format(order=order, type_=type_, option=option)
            for order, (type_, option)
            in enumerate(zip(types, options), start=1)
        )
        return self.__options_format.format(
            command=command,
            split_line="+" * split_line_length,
            options=options_log,
            count=groups_count
        )

    @staticmethod
    def __sort_by_make_time(sorting_list: list[Path]):
        """
        Sort Path list by marking time.
        The later the creation, the higher the ranking.

        Parameters
        ----------
        sorting_list : list[Path]
            Path list to be sorted.
        """
        sorting_list.sort(
            key=lambda path: path.stat().st_mtime,
            reverse=True
        )

    @staticmethod
    def __get_data_path(*data_paths: str | Path | None) -> list[Path]:
        """
        Use to obtain the data-path for storing ``*.inp`` files.

        Parameters
        ----------
        data_paths : tuple[str | Path | None, ...]
            Root path for storing ``*.inp`` files.

        Returns
        -------
        list[Path]
            The list of data-path for storing ``*.inp`` files.
        """
        _valid_data_paths: set[Path] = set()
        for path in filter(istruthy, data_paths):
            _path: Path | None = (
                Path(path).resolve()
                if isinstance(path, str | Path)
                else None
            )
            if _path is not None and _path.exists():
                _valid_data_paths.add(
                    _path if _path.is_dir() else _path.parent
                )
        return list(_valid_data_paths)

    def __get_root_path(self, root_path: str | Path | None = None) -> Path:
        """
        Use to obtain the INP saving rootpath

        Parameters
        ----------
        root_path : str | Path | None
            The path that stores the saving ``.inp`` file.
            If the value is ``None``, use the current path.

        Returns
        -------
        Path
            Returns the ``.inp`` file saving path.
        """
        currect_path: Path = (
            Path(root_path)
            if isinstance(root_path, str | Path)
            else self.__initial_root_path
        )
        if currect_path.is_dir():
            return currect_path
        elif currect_path.is_file():
            return currect_path.resolve().parent
        return self.__initial_root_path

    def __get_tmpl_path(self, root_path: str | Path | None = None) -> Path:
        """
        Use to obtain the INP template rootpath when the rootpath
        to the template file parameter does not exist.

        Notes
        -----
        - INP Template File search range All paths whose names match
          ``self.tmpl_format`` in the rootpath of parameter ``root_path``.
        - All searched INP Template Files will be sorted according to
          when they were created, from most recent to earliest.
        - Depending on the number of matching INP Template Files found,
          perform different actions:
            1. If the number is 0, output the current path. Note that not
               a file rootpath, which means that the INP Template rootpath does not exist.
            2. If the number is 1, output this rootpath directly.
            3. If the number is greater than 1, the input function will be used
               to provide options for selecting which INP Template file to use.
                - If the entered value is greater than the number of files,
                  the last INP Template in the order is used;
                - If the entered value is empty, not a number, or less than
                  the number of files, the first INP Template in the order is used.

        Parameters
        ----------
        root_path : str | Path | None
            The path that stores the template of the ``.inp`` file.
            If the value is ``None``, use the parent rootpath of this script.

        Returns
        -------
        Path
            Returns the selected INP template rootpath.
        """
        currect_path: Path = (
            Path(root_path)
            if isinstance(root_path, str | Path)
            else TMPL_ROOT_PATH
        )
        if currect_path.is_file():
            return currect_path
        if not currect_path.is_dir():
            currect_path = TMPL_ROOT_PATH
        path_list: list[Path] = []
        for path in currect_path.rglob(self.tmpl_pattern_format):
            if path.is_file():
                path_list.append(path)
        if (path_list_length := len(path_list)) > 1:
            self.__sort_by_make_time(sorting_list=path_list)
            options = self.__create_table_log(
                command="TEMPLATE",
                types=["TEMPLATE"] * path_list_length,
                options=[path.name for path in path_list]
            )
            print(self.__title_format.format(title="TEMPLATE-SELECT"))
            while input_num := input(options).strip():
                num = int(input_num) if input_num.isdigit() else 0
                if 0 < num <= path_list_length:
                    return path_list[num - 1]
                self._message_print("Invalid " + Fore.MAGENTA + "<Input>")
            self._message_print("Using First " + Fore.MAGENTA + "<Path>")
        return path_list[0] if path_list_length else self.__initial_root_path

    def __split_line_print(self):
        """
        Print split line
        """
        print(Style.BRIGHT
              + Fore.GREEN + self.split_line
              + Style.RESET_ALL)

    def match_suffix(self, input_path: str | Path | None = None):
        """
        Automatically identify which Conversion Class to use based on suffix.

        The matching method is: "mesh file suffix" | "FEM name" | "alias".
        Conversion classes corresponding to each suffix type:

        - "./*.zsoil.inp"       |  "./*.zs.inp"    => ``ZSoilInpFormat``
        - "./*.mechdat.inp"     |  "./*.proj.inp"  => ``AnsysProjectConverter``
        - "./*.scdoc.inp"       |  "./*.scdm.inp"  => ``AnsysSpaceClaimConverter``
        - "./*.ls-dyna.inp"     |  "./*.ls.inp"    => ``AnsysLsDynaConverter``
        - "./*.abaqus.inp"      |  "./*.abq.inp"   => ``AbaqusConverter``
        - "./*.abaqus-cae.inp"  |  "./*.cae.inp"   => ``AbaqusCAEConverter``

        Parameters
        ----------
        input_path : str | Path | None
            The Path of the input file.
        """
        if isinstance(input_path, str | Path):
            _input_path = Path(input_path)
        else:
            self._message_print(
                "Unrecognized Input Path Type!"
            )
            return
        if not _input_path.is_file():
            self._message_print("INP File Not Exist!")
            print(Style.BRIGHT
                  + Fore.RED + "Path: "
                  + Fore.MAGENTA + f"<{_input_path}>"
                  + Style.RESET_ALL)
            return
        datetime_start = datetime.now()
        filename = self.filename_format.format(
            name=_input_path.stem,
            flag=datetime_start.strftime(format=self.datetime_format)
        )
        output_path = self.__root_path / filename
        converter: type[InpParser] | None = None
        match _input_path.name.lower().rsplit(".", 2):
            case _, "zsoil" | "zs" | "geo", "inp":
                if not self.inp_normalize:
                    converter = InpParser
            case _, "mechdat" | "proj" | "prj", "inp" | "dat":
                converter = AnsysProjectConverter
            case _, "scdoc" | "scdm" | "sc", "inp":
                converter = AnsysSpaceClaimConverter
            case _, "ls-dyna" | "ls" | "k", "inp" | "k":
                converter = AnsysLsDynaConverter
            case _, "abaqus" | "abq" | "aq", "inp":
                converter = AbaqusConverter
            case _, "abaqus-cae" | "abq-cae" | "cae", "inp":
                converter = AbaqusCAEConverter
            case _, _class, "inp" | "dat":
                self._message_print("Unrecognized INP Class!")
                print(Style.BRIGHT
                      + Fore.RED + "Class: "
                      + Fore.MAGENTA + f"<{_class}>"
                      + Style.RESET_ALL)
                return
            case _:
                self._message_print("Unrecognized Suffixes!")
                print(Style.BRIGHT
                      + Fore.RED + "Path: "
                      + Fore.MAGENTA + f"<{_input_path}>"
                      + Style.RESET_ALL)
                return
        if converter is not None:
            converter(
                input_path=_input_path,
                output_path=output_path,
                tmpl_path=self.__tmpl_path
            )()
        if self.inp_normalize:
            if converter is None:
                output_path.write_bytes(_input_path.read_bytes())
            self.standardization(input_path=output_path)
        elapsed = datetime.now() - datetime_start
        print(Style.BRIGHT
              + Fore.GREEN + "Consumes Times: "
              + Fore.RED + f"{elapsed.total_seconds():.2f}"
              + Fore.GREEN + " s\nINP FileName: "
              + Fore.MAGENTA + f"<{_input_path}>"
              + Style.RESET_ALL)

    def __update_path(self):
        """
        Generate an update file list by traversing the target path.

        Notes
        -----
        - The updated list will be passed into the ``self.path_list``.
        - Automatically delete non-existent directories from
          the ``self.group_path`` and add history to the is.
        """
        for path in self.__history_path_list:
            if not path.is_file():
                self.__history_path_list.remove(path)
        add_path_list: list[Path] = []
        for root_path in self.__data_paths:
            for path in root_path.glob(self.inp_pattern_format):
                if path in self.__history_path_list:
                    continue
                elif path.is_file():
                    add_path_list.append(path)
        self.__sort_by_make_time(sorting_list=add_path_list)
        self.__activated_path_list: list[Path] = [
            *add_path_list,
            *filter(
                self.__history_path_list.count,
                self.__activated_path_list
            )
        ]
        self.__history_path_list += add_path_list

    def __activate_setting_command(self, *commands: int | str | None):
        """
        About Setting

        Notes
        -----
        - If the Boolean value of the "options" is False, the value is ignored.
        - Each input "options" can contain multiple commands;
        - If no "options" value is available, use the input function to get the value.

        Parameters
        ----------
        commands : tuple[int | str | None, ...]
            - For specific functional descriptions, refer to
              "self.__activate_options_command";
            - Input the number of rows in the table and use the function
              of which row;
            - If the input is other, it will enter the next loop and print log.
        """
        _commands = " ".join(map(str, filter(istruthy, commands)))
        if not _commands:
            print(self.__title_format.format(title="INP-Setting"))
            if _commands := input(self.__setting_options).strip():
                self.__split_line_print()
            else:
                return
        for command in _commands.split():
            match command.upper():
                case "1" | "-H" | "-DOC" | "-HELP":
                    print(Style.BRIGHT
                          + Fore.MAGENTA + "\nHELP-DOCUMENT:"
                          + Fore.YELLOW + f"\n{self.split_line}\n"
                          + Fore.BLUE + str(self.__activate_options_document)
                          + Style.RESET_ALL)
                    input(Fore.BLACK + "<Press To Continue>"
                          + Style.RESET_ALL)
                case "2" | "-R" | "-L" | "-RS" | "-RESET" as inputs:
                    if inputs == "-R":
                        self._message_print(
                            Fore.YELLOW + "<INP-List>"
                            + Fore.MAGENTA + " Refresh ..."
                        )
                    else:
                        self.__history_path_list.clear()
                        self._message_print(
                            Fore.YELLOW + "<INP-List>"
                            + Fore.MAGENTA + " Reset ..."
                        )
                    self.__update_path()
                case "3" | "-D" | "-CD" | "-COV":
                    self.exchange_dimension()
                    self._message_print(
                        Fore.YELLOW + "COV-MOD |> "
                        + Fore.MAGENTA + self.Dimension
                    )
                case "4" | "-S" | "-CM" | "-STD":
                    self.inp_normalize = not self.inp_normalize
                    inp_stat = "Strict" if self.inp_normalize else "Common"
                    self._message_print(
                        Fore.YELLOW + f"<{inp_stat}>"
                        + Fore.MAGENTA + " Mode ..."
                    )
                case "5" | "-T" | "-CT" | "-TMPL":
                    self._message_print(
                        Fore.YELLOW + "Using-Template |> "
                        + Fore.MAGENTA + f"<{self.__tmpl_path.name}>"
                    )
                    self.__tmpl_path = self.__get_tmpl_path(
                        root_path=self.__tmpl_path.parent
                    )
                    self._message_print(
                        Fore.YELLOW + "Now-Template |> "
                        + Fore.MAGENTA + f"<{self.__tmpl_path.name}>"
                    )
                case inputs if inputs:
                    self._message_print(
                        Fore.RED + "Unrecognized-Command |>"
                        + Fore.YELLOW + f"<{inputs}>"
                        + Fore.RED + "!"
                    )

    def __activate_options_command(self):
        """
        Retrieve all ``*.inp`` files from the input data-path.
        The function will provide an option to convert a certain file.

        Notes
        -----
        - When the input value is empty, the input value is calculated as "1".
        - Allows consecutive commands to be entered, separated by Spaces.
        - If the input value is not an integer greater than 0:
            1. If the input is "0", "-Q", "QUIT" and "EXIT", exit the function directly.
            2. If the input is "-H", "-DOC" and "HELP", display the function comment.
            3. If the input is "-L", "-RS" and "RESET", reset the file name list.
               When the input value is "-R", only refresh the file name list.
               + "refresh" means only add new files;
               + "reset" means add all files.
            4. If the input is "-D", "-CD" and "COV", change the solution mode of
               class ``ZSoilInpFormat`` between ``2D(Q4)`` and ``2D/3D(Q4/B8)`` for ``*.inp``.
            5. If the input is "-S", "-CM" and "STD", change the solution mode of
               using ``self.Standardization`` or not to output the normalized ``*.inp``.
            6. If the input is "-T", "-CT" and "TMPL", change the other "Template-Path".
               Search for other "Templates" from the root path of ``self.__tmpl_path``.
               If there is only one "Template", use it and ``input`` will not be activated.
            7. When the input value is "-CMD", it will run the setting command.
            8. If the input is other, it will enter the next loop and print error log.
        - When the input value is an integer greater than 0, calculate based on
          the smallest of the input value and the number of ``*.inp`` files.
          If the input value is greater than the number of files, it will enter the next loop.
        - Every time the inp file is successfully converted, this value will be
          removed from the sequence and entered into the next loop.
        - When the number of 'inp' files reaches zero, a choice is given:
          Reset the sequence or End the script.
        """
        if self.__history_path_list and not self.__activated_path_list:
            if input(Style.BRIGHT
                     + Fore.RED + "[All "
                     + Fore.YELLOW + "<INP>"
                     + Fore.RED + " Files List Has Traversed!]\n"
                     + Fore.YELLOW + "Restart? (Y/[N])>>> "
                     + Style.RESET_ALL).strip().upper() != "Y":
                return
            self.__activate_setting_command("-RESET")
            self.__split_line_print()
        print(self.__title_format.format(title="INP-Convert"))
        if self.__activated_path_list:
            using_order_group, type_list, info_list = set(), [], []
            for path in self.__activated_path_list:
                info, type_, *_ = *path.stem.rsplit(".", 1), None
                type_list.append(type_ or "-")
                info_list.append(info)
            input_commands: str = input(
                self.__create_table_log(
                    command="INP", types=type_list, options=info_list
                )
            )
            self.__split_line_print()
            path_count = len(self.__activated_path_list)
            for command in input_commands.split() or "1":
                match int(command) if command.isdigit() else command.upper():
                    case 0 | "-Q" | "QUIT" | "EXIT":
                        return
                    case str() as inputs if inputs.startswith("-"):
                        self.__activate_setting_command(
                            None if inputs == "-CMD" else inputs
                        )
                    case int() as input_num if input_num <= path_count:
                        using_order_group.add(
                            input_path := max(0, input_num - 1)
                        )
                        self.match_suffix(
                            input_path=self.__activated_path_list[input_path]
                        )
                    case _:
                        self._message_print(
                            "Invalid "
                            + Fore.YELLOW + "<Input>"
                            + Fore.RED + "!"
                        )
                self.__split_line_print()
            for order in sorted(using_order_group, reverse=True):
                self.__activated_path_list.pop(order)
            self.__activate_options_command()
