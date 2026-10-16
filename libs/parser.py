"""
Core of Conversion Function
"""
import re
from pathlib import Path
from typing import Callable
from .._types import CollectionsType


__all__ = ["InpParser"]


class InpParser:
    """
    **Base Class** *for* **ZSoil** *converter*

    ----------

    Convert ``.inp`` files from other software to ZSoil's ``.inp`` format.

    The ZSoil used ``.inp`` file  is converted to the unused ``.inp`` file.

    Notes
    -----
    - ``__format`` : Leave two spaces before the statement, using to make sure to
      remove the first space of the statement with the ``re.compile.sub`` function.
    - Finally, the function ``self.__init__`` will start the transformation.
    - Introduction to the Shape of Finite Element Elements:

      + B8: 1 2 3 4 5 6 7 8
      + W6: 1 2 3 1 4 5 6 4
      + Q5: 1 2 3 4 5 5 5 5
      + T4: 1 2 3 3 4 4 4 4
      + Q4: 1 2 3 4
      + T3: 1 2 3 1

    Attributes
    ----------
    encoding : str
        Encoding used when reading and writing text files.
    errors : str
        Error handling schemes. Default is ``"replace"``.
    regex_format : re.Pattern[str]
        Remove unnecessary line breaks and spaces from INP content.
    __initial_content : str
        The default string content for the parameters
        ``self._input_content`` and ``self._inp_content``.
    ing : str
        Nodes (X/Y/Z).
        The flag of "ing" in ZSoil's ``.inp`` file.
    i0g : str
        Elements (Body/Block).
        The flag of "i0g" in ZSoil's ``.inp`` file.
    ibg : str
        Beams.
        The flag of "ibg" in ZSoil's ``.inp`` file.
    ilg : str
        Shells (shell one layer).
        The flag of "ilg" in ZSoil's ``.inp`` file.
    __ing_format : str
        The format string of the information of the nodes.
    __i0g_format : str
        The format string of the information of the body/block.
    __ibg_format : str
        The format string of the information of the beam.
    __ilg_format : str
        The format string of the information of the shells.
    regex_node : re.Pattern[str]
        Type: Order | X_Node | Y_Node | Z_Node | layer
    regex_block : re.Pattern[str]
        Type: Order | ID | B8/W6/Q4/T3 | Node_Order * 8/6/4/3 (B8/W6/Q4/T3)
              | int * 3 | Material | ...
    regex_beam : re.Pattern[str]
        Type: Order | ID | BEL2 | First_Node | Second_Node
              | int * 14 | Material | ...
    regex_shell : re.Pattern[str]
        Type: Order | ID | SXQ4/SXT3 | Node_Order * 4/3 (SXQ4/SXT3)
              | int * 3 | Material | ...

    Parameters
    ----------
    input_path : str | Path | None
        The Path of the input file.
        This parameter takes effect in order of priority over parameter ``input_content``.
    output_path : str | Path | None
        The Path of the output file.
        When this path is invalid, the path will be ``input_path``.
    input_content : str | Path | None
        The ``.inp`` file's content, only character input is accepted.
        This parameter takes effect when parameter ``input_path`` is invalid.
    tmpl_path : str | Path | None
        The Path of the template of the ``.inp`` file.
        This parameter takes effect in order of priority over parameter ``tmpl_content``.
    tmpl_content : str | None
        The template file's content, only character input is accepted.
    """
    encoding: str = "gbk"
    errors: str = "replace"
    regex_format = re.compile(r"(?P<sep>\s) +")
    __initial_content: str = ""
    # element line format
    ing: str = ".ing"   # Nodes
    i0g: str = ".i0g"   # Element
    ibg: str = ".ibg"   # Beam
    ilg: str = ".ilg"   # Shell
    __ing_end: str = ".inl"
    __i0g_end: str = ".ibg"
    __ibg_end: str = ".ijg"
    __ilg_end: str = ".ilt"
    __ing_format: str = "{order} {coord} {layer}"
    __i0g_format: str = "{order} {id} {nodes} 1 {material} 0 0 0 0 0"
    __ibg_format: str = (
        "{order} {id} BEL2 {nodes}\n"
        "0 0 0 0 0 0 0\n"
        "1 {direct}\n"
        "{material} 0 0 0 0 0\n"
        "0"
    )
    __ilg_format: str = "{order} {id} {nodes} 1 1 1 {material} 0 0 0 0 1 0"
    # element regex
    regex_node = re.compile(
        r"(?P<order>\d+) +"
        r"(?P<coord>(?: *-?\d\.\d+E[+-]\d{2}){3}) +"
        r"(?P<layer>\d+) *(?=\n|$)", re.I
    )
    regex_block = re.compile(
        r"(?P<order>\d+) +"
        r"(?P<id>\d+) +(?:B8|W6|Q4|T3)"
        r"(?P<nodes>(?:(?: +\d+){1,2}?){3,4})"
        r"(?P<material> +\d+){2,4}"
        r"(?: +\d+){5} *(?=\n|$)", re.I
    )
    regex_beam = re.compile(
        r"(?P<order>\d+) +"
        r"(?P<id>\d+) +BEL2"
        r"(?P<nodes>(?: +\d+){2}) *\n.+\n *\d+"
        r"(?P<direct>.+)\n *"
        r"(?P<material>\d+)", re.I
    )
    regex_shell = re.compile(
        r"(?P<order>\d+) +"
        r"(?P<id>\d+) +SX(?:Q4|T3)"
        r"(?P<nodes>(?: +\d+){3,4}?)(?: +\d+){3} +"
        r"(?P<material>\d+)(?: +\d+){6} *(?=\n|$)", re.I
    )
    # element type format
    nodes_type_replace: str = "NODES <{nodes}>"
    nodes_type_format: dict[int, str] = {
        3: "T3 {nodes}",
        4: "Q4 {nodes} 1",
        6: "W6 {nodes} 1 1",
        8: "B8 {nodes} 1 1"
    }
    shell_type_replace: str = "SHELL <{nodes}>"
    shell_type_format: dict[int, str] = {
        3: "SXT3 {nodes}",
        4: "SXQ4 {nodes}"
    }

    def __init__(
            self,
            input_path: str | Path | None = None,
            output_path: str | Path | None = None,
            *,
            input_content: str | Path | None = None,
            tmpl_path: str | Path | None = None,
            tmpl_content: str | None = None
    ):
        _primary_path: Path | None = (
            Path(input_path)
            if isinstance(input_path, str | Path)
            else None
        )
        self._output_path: Path | None = _primary_path
        self._input_content: str = self.__initial_content
        self._inp_content: str = self.__initial_content
        # Set Parameters (path or content)
        self.output_path = output_path
        self.input_content = (
            Path(_primary_path)
            if isinstance(_primary_path, str | Path)
            else input_content
        )
        self.inp_content = (
            Path(tmpl_path)
            if isinstance(tmpl_path, str | Path)
            else tmpl_content
        )

    @property
    def output_path(self) -> Path | None:
        """
        Get the output path

        Returns
        -------
        Path | None
            The output path.
        """
        return self._output_path

    @output_path.setter
    def output_path(self, output_path: str | Path | None):
        """
        Set the output path.
        
        Parameters
        ----------
        output_path : str | Path | None
            The output path.
        """
        if isinstance(output_path, str | Path):
            self._output_path = Path(output_path)
        if self._output_path is not None:
            self._output_path.resolve().parent.mkdir(
                parents=True, exist_ok=True
            )

    @property
    def input_content(self) -> str:
        """
        Get the input content of ``INP``

        Returns
        -------
        str
            The input content of ``INP``.
        """
        return self._input_content

    @input_content.setter
    def input_content(
            self,
            content: str | bytes | Path | None
    ):
        """
        Set the input content of ``INP``

        Parameters
        ----------
        content : str | bytes | Path | None
            The input content of ``INP``.
            Or the ``pathlib.Path`` of file.
        """
        _content = self._decode(content=content)
        if isinstance(_content, str):
            self._input_content: str = _content

    @property
    def inp_content(self) -> str:
        """
        Get the converted content of ``INP``

        Returns
        -------
        str
            The converted content of ``INP``.
        """
        return self._inp_content

    @inp_content.setter
    def inp_content(
            self,
            content: str | bytes | Path | None
    ):
        """
        Set the converted content of ``INP``

        Parameters
        ----------
        content : str | bytes | Path | None
            The converted content of ``INP``.
            Or the ``pathlib.Path`` of file.
        """
        decoding_content = self._decode(content=content)
        if isinstance(decoding_content, str):
            self._inp_content: str = decoding_content

    def _decode(
            self,
            content: str | bytes | Path | None
    ) -> str | None:
        """
        Decode input content to string using specified encoding.

        Parameters
        ----------
        content : str | bytes | Path | None
            Input content to be decoded.
              - If `str`: returns directly
              - If `bytes`: decodes using class-defined encoding/error handling

        Returns
        -------
        str | None
            Decoded string representation of input
        """
        match content:
            case str():
                return content
            case bytes():
                return content.decode(
                    encoding=self.encoding, errors=self.errors
                )
            case Path() as _file_path if _file_path.is_file():
                return _file_path.read_text(
                    encoding=self.encoding, errors=self.errors
                )
            case _:
                return None

    def __call__(self):
        """
        Start the script.

        Notes
        -----
        - If the template content is empty, exit;
        - If the input content is empty, exit.
        """
        if not self._inp_content:
            print("<Empty-INP [Template-Content]!>")
        elif not self._input_content:
            print("<Empty-INP [Input-Content]!>")
        else:
            self.activate()

    def __i0g_format_expend(self, *, nodes: str, **kwargs: str) -> str:
        """
        Element line format function.

        Parameters
        ----------
        nodes : str
            A string containing the node number, separated by Spaces.
        **kwargs : str
            Other relevant parameters of the element.

        Returns
        -------
        str
            Element dimensionality formatting line.
        """
        element: str = self.nodes_type_format.get(
            len(nodes.split()), self.nodes_type_replace
        )
        return self.__i0g_format.format(
            nodes=element.format(nodes=nodes), **kwargs
        )

    def __ilg_format_expend(self, *, nodes: str, **kwargs: str) -> str:
        """
        Shell's line format function.

        Parameters
        ----------
        nodes : str
            A string containing the node number, separated by Spaces.
        **kwargs : dict[str, str]
            Other relevant parameters of the element.

        Returns
        -------
        str
            Shell's dimensionality formatting line.
        """
        element: str = self.shell_type_format.get(
            len(nodes.split()), self.shell_type_replace
        )
        kwargs |= {"nodes": element.format(nodes=nodes)}
        return self.__ilg_format.format(**kwargs)

    def __format_inp(
            self,
            keyword: str | None = None
    ) -> Callable[..., str] | None:
        """
        Matching "format function" according to module name.

        Parameters
        ----------
        keyword : str | None
            Module name, output ``None`` if no match is found.

        Returns
        -------
        Callable[..., str] | None
            "format function" by module name.
        """
        match keyword:
            case self.ing:
                return self.__ing_format.format
            case self.i0g:
                return self.__i0g_format_expend
            case self.ibg:
                return self.__ibg_format.format
            case self.ilg:
                return self.__ilg_format_expend
            case _:
                return None

    def _create_elements(self):
        """
        The inp content format and substitution functions
        """
        for keyword, inp_lines in self.convert().items():
            if format_inp := self.__format_inp(keyword=keyword):
                _inp_format_lines: list[str] = [
                    format_inp(**line) for line in inp_lines
                ]
                _inp_format_lines.insert(0, keyword)
                self._inp_content = self._inp_content.replace(
                    keyword, "\n".join(_inp_format_lines)
                )
        self._inp_content: str = (
            self.regex_format.sub(r"\g<sep>", self._inp_content)
        )

    def write(self):
        """
        Write the ``INP`` content to the output path

        Notes
        -----
        - It will not write to the file in the following situations:

          + The path is ``None``;
          + The path is a folder;
          + The parent path of the given path does not exist.
        """
        if self._output_path is None:
            return
        if self._output_path.parent.is_dir():
            if not self._output_path.is_dir():
                self._output_path.write_text(
                    data=self._inp_content,
                    encoding=self.encoding,
                    errors=self.errors
                )

    def convert(self) -> CollectionsType:
        """
        Conversion Function

        To convert the format of the ``.inp`` of other simulation to the format of ZSoil.

        Returns
        -------
        CollectionsType
            ing: [{"order": order, "nodes": "x_node y_node z_node", "layer": layer}, ...]
            i0g: [{"order": order, "id": id, "nodes": nodes, "material": material}, ...]
            ibg: [{"order": order, "id": id, "nodes": nodes, "material": material}, ...]
        """
        converted_collection: CollectionsType = {
            self.ing: (ing_collection := []),
            self.i0g: (i0g_collection := []),
            self.ibg: (ibg_collection := []),
            self.ilg: (ilg_collection := [])
        }
        inp_ing, inp_temp = (
            self._input_content
            .rsplit(self.ing, 1)[-1]
            .split(self.__ing_end, 1)
        )
        inp_i0g, inp_temp = (
            inp_temp
            .rsplit(self.i0g, 1)[-1]
            .split(self.__i0g_end, 1)
        )
        inp_ibg, inp_temp = (
            inp_temp
            .rsplit(self.ibg, 1)[-1]
            .split(self.__ibg_end, 1)
        )
        inp_ilg, inp_temp = (
            inp_temp
            .rsplit(self.ilg, 1)[-1]
            .split(self.__ilg_end, 1)
        )
        for match_ in self.regex_node.finditer(inp_ing):
            ing_collection.append(match_.groupdict())
        for match_ in self.regex_block.finditer(inp_i0g):
            i0g_collection.append(match_.groupdict())
        for match_ in self.regex_beam.finditer(inp_ibg):
            ibg_collection.append(match_.groupdict())
        for match_ in self.regex_shell.finditer(inp_ilg):
            ilg_collection.append(match_.groupdict())
        return converted_collection

    def activate(self):
        """
        Running the elements format and saving result.
        """
        self._create_elements()
        self.write()