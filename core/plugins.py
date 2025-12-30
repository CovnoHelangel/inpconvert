"""
Convert the output files of other FE software to ZSoil input files
"""
import re
from typing import Any, Generator
from .parser import InpParser
from .._types import _CollectionsType


__all__ = [
    "AnsysProjectConverter",
    "AnsysSpaceClaimConverter",
    "AnsysLsDynaConverter",
    "AbaqusConverter",
    "AbaqusCAEConverter"
]


class AnsysProjectConverter(InpParser):
    """
    The Ansys WorkBench(Mesh/Mechanical) output file is converted to the ZSoil input file.

    Attributes
    ----------
    regex_node : re.Pattern[str]
        Type: Order | int | X_Node | Y_Node | Z_Node (3D)
    regex_block : re.Pattern[str]
        Type: Material | Class | int * 8 | Order | Node_Order * 4/8 (4/8 Elements)
    regex_beam : re.Pattern[str]
        Type: Material | Class | int * 8 | Order | Node_Order * 2 (2 Elements) | Direction_Node_Order
    """
    __direct_nodes_format = "{nodes} {nodes}"
    regex_node = re.compile(
        r"(?P<order>\d+)"
        r"(?P<coord>(?: +-?\d\.\d+E[+-]\d{2}){3})", re.I
    )
    regex_block = re.compile(
        r"(?P<material>\d+) +\d+"
        r"(?P<id> +\d+){9}"
        r"(?P<nodes>(?:(?: +[1-9]\d*){4}){1,2})"
    )
    regex_beam = re.compile(
        r"(?<=\n) *(?P<material>\d+) +\d+"
        r"(?P<id> +\d+){9} +"
        r"(?P<nodes>\d+ +\d+) +"
        r"(?P<direct>\d+) *(?=\n|$)"
    )

    def convert(self) -> _CollectionsType:
        converted_collections: _CollectionsType = {
            self.ing: (ing_collections := []),
            self.i0g: (i0g_collections := []),
            self.ibg: (ibg_collections := [])
        }
        for match_ in self.regex_node.finditer(self._input_content):
            groups: dict[str, str] = match_.groupdict()
            ing_collections.append(groups | {"layer": "0"})
        for order, match_ in enumerate(
                self.regex_block.finditer(self._input_content), start=1
        ):
            groups: dict[str, str] = match_.groupdict()
            i0g_collections.append(groups | {"order": order})
        nodes_collections: dict[str, str] = {
            nodes["order"]: nodes["coord"] for nodes in ing_collections
        }
        for order, match_ in enumerate(
                self.regex_beam.finditer(self._input_content), start=1
        ):
            groups: dict[str, str] = match_.groupdict()
            direct_nodes = self.__direct_nodes_format.format(
                nodes=nodes_collections.get(groups["direct"])
            )
            ibg_collections.append(
                groups | {"order": order, "direct": direct_nodes}
            )
        return converted_collections


class AnsysSpaceClaimConverter(AnsysProjectConverter):
    """
    The Ansys SpaceClaim output file is converted to the ZSoil input file.

    Attributes
    ----------
    regex_node : re.Pattern[str]
        Type: Order | int | X_Node | Y_Node | Z_Node (3D)
    """
    regex_node = re.compile(
        r"(?P<order>\d+)(?: +\d+){2}"
        r"(?P<coord>(?: *-?\d\.\d+E[+-]\d{2}){3})", re.I
    )
    regex_block = re.compile(
        r"(?:0 +(?P<material>\d+)|"
        r"(?P<class>\d+) +\d+)"
        r"(?P<id> +\d+){9}"
        r"(?P<nodes>(?:(?: +[1-9]\d*){4}){1,2})"
    )
    regex_beam = re.compile(
        r"(?<=\n) *0 +(?P<material>\d+)"
        r"(?P<id> +\d+){9} +"
        r"(?P<nodes>\d+ +\d+) +"
        r"(?P<direct>\d+) *(?=\n|$)"
    )


class AnsysLsDynaConverter(AnsysProjectConverter):
    """
    The Ansys LS-DYNA output file is converted to the ZSoil input file.
    """
    unit_scale: float | int = 1e-3
    regex_node = re.compile(
        r"(?P<order>\d+)"
        r"(?P<coord>(?: +-?\d+\.\d+){3})"
    )
    regex_block = re.compile(
        r"(?P<id>\d+) +"
        r"(?P<material>\d+)\n +"
        r"(?P<nodes>[\d ]+)"
    )

    def convert(self) -> _CollectionsType:
        converted_collections: _CollectionsType = {
            self.ing: (ing_collections := []),
            self.i0g: (i0g_collections := [])
        }
        for match_ in self.regex_node.finditer(self._input_content):
            groups: dict[str, str] = match_.groupdict()
            coord_collections: list[str] = [
                str(node * self.unit_scale)
                for node in map(float, groups["coord"].split())
            ]
            ing_collections.append({
                "order": groups["order"],
                "coord": " ".join(coord_collections),
                "layer": "0"
            })
        for order, match_ in enumerate(
                self.regex_block.finditer(self._input_content), start=1
        ):
            groups: dict[str, str] = match_.groupdict()
            i0g_collections.append(groups | {"order": order})
        return converted_collections


class AbaqusConverter(InpParser):
    """
    The Abaqus Standard output file is converted to the ZSoil input file.
    """
    regex_node = re.compile(
        r"(?:\*NODE.*?\n"
        r"(?P<coords>.*?)|\*ELEMENT.*?(?:ELSET="
        r"(?P<material>.*?))?\n"
        r"(?P<blocks>.*?))(?=\n\*|$)", re.S | re.I
    )

    @staticmethod
    def _long_segment_split(long_text: str) -> (
            Generator[list[str], Any, None]
    ):
        """
        Split long text into nodes group

        Parameters
        ----------
        long_text : str
            Long text for nodes.

        Returns
        -------
        Generator[list[str], Any, None]
            Nodes groups.
        """
        for line in filter(None, long_text.splitlines()):
            yield line.split(",")

    def convert(self) -> _CollectionsType:
        converted_collections: _CollectionsType = {
            self.ing: (ing_collections := []),
            self.i0g: (i0g_collections := [])
        }
        material_dict: dict[str, int] = {}
        element_order: int = 0
        for match_ in self.regex_node.finditer(self._input_content):
            groups: dict[str, str] = match_.groupdict()
            if coords := groups["coords"]:
                for order, *coord in self._long_segment_split(coords):
                    ing_collections.append({
                        "order": order,
                        "coord": " ".join(coord),
                        "layer": "0"
                    })
            elif blocks := groups["blocks"]:
                material: str = groups["material"]
                if material not in material_dict:
                    material_dict |= {material: len(material_dict) + 1}
                for id_, *nodes in self._long_segment_split(blocks):
                    element_order += 1
                    i0g_collections.append({
                        "order": element_order,
                        "id": id_,
                        "nodes": " ".join(nodes),
                        "material": material_dict[material]
                    })
        return converted_collections


class AbaqusCAEConverter(AbaqusConverter):
    """
    The Abaqus CAE output file is converted to the ZSoil input file.
    """
    regex_block = re.compile(
        r"\*Elset.*?elset="
        r"(?P<elset>.*?),.*?\n *"
        r"(?P<start>\d+).*?"
        r"(?P<end>\d+)", re.I
    )

    def convert(self) -> _CollectionsType:
        converted_collections: _CollectionsType = {
            self.ing: (ing_collections := []),
            self.i0g: (i0g_collections := [])
        }
        material_dict: dict[str, int] = {}
        order_list: list[str | None] = [None]
        for match_ in self.regex_block.finditer(self._input_content):
            groups: dict[str, str] = match_.groupdict()
            elset: str = groups["elset"]
            if elset not in material_dict:
                order_list.append(elset)
            elset_order = order_list.index(elset)
            start, end = int(groups["start"]), int(groups["end"]) + 1
            material_dict |= {
                id_: elset_order for id_ in map(str, range(start, end))
            }
        element_order: int = 0
        for match_ in self.regex_node.finditer(self._input_content):
            groups: dict[str, str] = match_.groupdict()
            if coords := groups["coords"]:
                for order, *coord in self._long_segment_split(coords):
                    ing_collections.append({
                        "order": order,
                        "coord": " ".join(coord),
                        "layer": "0"
                    })
            elif blocks := groups["blocks"]:
                for id_, *nodes in self._long_segment_split(blocks):
                    element_order += 1
                    i0g_collections.append({
                        "order": element_order,
                        "id": id_,
                        "nodes": " ".join(nodes),
                        "material": material_dict.get(id_.strip(), "0")
                    })
        return converted_collections
