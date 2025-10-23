"""
Convert the output files of other FE software to ZSoil input files
"""
import re
from typing import Any, Generator
from .core import InpFormater


__all__ = [
    "AnsysProjectConverter",
    "AnsysSpaceClaimConverter",
    "AnsysLsDynaConverter",
    "AbaqusConverter",
    "AbaqusCAEConverter"
]


class AnsysProjectConverter(InpFormater):
    """
    The Ansys WorkBench(Mesh/Mechanical) output file is converted to the ZSoil input file.

    Attributes
    ----------
    reg_node : re.Pattern[str]
        Type: Order | int | X_Node | Y_Node | Z_Node (3D)
    reg_block : re.Pattern[str]
        Type: Material | Class | int * 8 | Order | Node_Order * 4/8 (4/8 Elements)
    reg_beam : re.Pattern[str]
        Type: Material | Class | int * 8 | Order | Node_Order * 2 (2 Elements) | Direction_Node_Order
    """
    reg_node = re.compile(
        r"(?P<order>\d+)"
        r"(?P<coord>(?: +-?\d\.\d+E[+-]\d{2}){3})", re.I
    )
    reg_block = re.compile(
        r"(?P<material>\d+) +\d+"
        r"(?P<id> +\d+){9}"
        r"(?P<nodes>(?:(?: +[1-9]\d*){4}){1,2})"
    )
    reg_beam = re.compile(
        r"(?<=\n) *(?P<material>\d+) +\d+"
        r"(?P<id> +\d+){9} +"
        r"(?P<nodes>\d+ +\d+) +"
        r"(?P<direct>\d+) *(?=\n|$)"
    )

    def convert(self) -> dict[str, list[dict[str, str]]]:
        converted_group: dict[str, list[dict[str, str]]] = {
            self.ing: (ing_group := []),
            self.i0g: (i0g_group := []),
            self.ibg: (ibg_group := [])
        }
        for match_ in self.reg_node.finditer(self._input_content):
            ing_group.append(match_.groupdict() | {"layer": "0"})
        for order, match_ in enumerate(
                self.reg_block.finditer(self._input_content), start=1
        ):
            i0g_group.append(match_.groupdict() | {"order": order})
        nodes_group = {nodes["order"]: nodes["coord"] for nodes in ing_group}
        for order, match_ in enumerate(
                self.reg_beam.finditer(self._input_content), start=1
        ):
            groups: dict[str, str] = match_.groupdict()
            ibg_group.append(groups | {
                "order": order,
                "direct": "{direct} {direct}".format(
                    direct=nodes_group.get(groups["direct"])
                )
            })
        return converted_group


class AnsysSpaceClaimConverter(AnsysProjectConverter):
    """
    The Ansys SpaceClaim output file is converted to the ZSoil input file.

    Attributes
    ----------
    reg_node : re.Pattern[str]
        Type: Order | int | X_Node | Y_Node | Z_Node (3D)
    """
    reg_node = re.compile(
        r"(?P<order>\d+)(?: +\d+){2}"
        r"(?P<coord>(?: *-?\d\.\d+E[+-]\d{2}){3})", re.I
    )
    reg_block = re.compile(
        r"(?:0 +(?P<material>\d+)|"
        r"(?P<class>\d+) +\d+)"
        r"(?P<id> +\d+){9}"
        r"(?P<nodes>(?:(?: +[1-9]\d*){4}){1,2})"
    )
    reg_beam = re.compile(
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
    reg_node = re.compile(
        r"(?P<order>\d+)"
        r"(?P<coord>(?: +-?\d+\.\d+){3})"
    )
    reg_block = re.compile(
        r"(?P<id>\d+) +"
        r"(?P<material>\d+)\n +"
        r"(?P<nodes>[\d ]+)"
    )

    def convert(self) -> dict[str, list[dict[str, str]]]:
        converted_group: dict[str, list[dict[str, str]]] = {
            self.ing: (ing_group := []),
            self.i0g: (i0g_group := [])
        }
        for match_ in self.reg_node.finditer(self._input_content):
            groups: dict[str, str] = match_.groupdict()
            coord_group = (str(node * self.unit_scale)
                           for node in map(float, groups["coord"].split()))
            ing_group.append({
                "order": groups["order"],
                "coord": " ".join(coord_group),
                "layer": "0"
            })
        for order, match_ in enumerate(
                self.reg_block.finditer(self._input_content), start=1
        ):
            i0g_group.append(match_.groupdict() | {"order": order})
        return converted_group


class AbaqusConverter(InpFormater):
    """
    The Abaqus Standard output file is converted to the ZSoil input file.
    """
    reg_node = re.compile(
        r"(?:\*NODE.*?\n"
        r"(?P<coords>.*?)|\*ELEMENT.*?(?:ELSET="
        r"(?P<material>.*?))?\n"
        r"(?P<blocks>.*?))(?=\n\*|$)", re.S | re.I
    )

    @staticmethod
    def _long_segment(long_text: str) -> Generator[list[str], Any, None]:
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

    def convert(self) -> dict[str, list[dict[str, str]]]:
        converted_group: dict[str, list[dict[str, str]]] = {
            self.ing: (ing_group := []),
            self.i0g: (i0g_group := [])
        }
        material_dict: dict[str, int] = {}
        element_order: int = 0
        for match_ in self.reg_node.finditer(self._input_content):
            groups = match_.groupdict()
            if coords := groups["coords"]:
                for order, *coord in self._long_segment(coords):
                    ing_group.append({
                        "order": order,
                        "coord": " ".join(coord),
                        "layer": "0"
                    })
            elif blocks := groups["blocks"]:
                material = groups["material"]
                if material not in material_dict:
                    material_dict |= {material: len(material_dict) + 1}
                for id_, *nodes in self._long_segment(blocks):
                    element_order += 1
                    i0g_group.append({
                        "order": element_order,
                        "id": id_,
                        "nodes": " ".join(nodes),
                        "material": material_dict[material]
                    })
        return converted_group


class AbaqusCAEConverter(AbaqusConverter):
    """
    The Abaqus CAE output file is converted to the ZSoil input file.
    """
    reg_block = re.compile(
        r"\*Elset.*?elset="
        r"(?P<elset>.*?),.*?\n *"
        r"(?P<start>\d+).*?"
        r"(?P<end>\d+)", re.I
    )

    def convert(self) -> dict[str, list[dict[str, str]]]:
        converted_group: dict[str, list[dict[str, str]]] = {
            self.ing: (ing_group := []),
            self.i0g: (i0g_group := [])
        }
        material_dict: dict[str, int] = {}
        order_list: list[str | None] = [None]
        for match_ in self.reg_block.finditer(self._input_content):
            groups = match_.groupdict()
            elset = groups["elset"]
            if elset not in material_dict:
                order_list.append(elset)
            elset_order = order_list.index(elset)
            start, end = map(int, (groups["start"], groups["end"]))
            material_dict |= {
                str(id_): elset_order
                for id_ in map(str, range(start, end + 1))
            }
        element_order: int = 0
        for match_ in self.reg_node.finditer(self._input_content):
            groups = match_.groupdict()
            if coords := groups["coords"]:
                for order, *coord in self._long_segment(coords):
                    ing_group.append({
                        "order": order,
                        "coord": " ".join(coord),
                        "layer": "0"
                    })
            elif blocks := groups["blocks"]:
                for id_, *nodes in self._long_segment(blocks):
                    element_order += 1
                    i0g_group.append({
                        "order": element_order,
                        "id": id_,
                        "nodes": " ".join(nodes),
                        "material": material_dict.get(id_.strip(), "0")
                    })
        return converted_group
