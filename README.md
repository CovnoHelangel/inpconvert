# inpconverter

Converts the `.inp` files exported by other finite-element software into ZSoil's `.inp` format.

---

## Structure

```
inpconverter/
├── __init__.py          # Public API: parsers, converters, AutoConverter
├── _types.py            # CollectionsType — shape of a converted collection
├── libs/
│   ├── __init__.py      # Re-export the parser and the converters
│   ├── parser.py        # InpParser — base converter
│   └── plugins.py       # Per-source converters (Ansys, Abaqus)
├── scripts/
│   └── launchers.py     # AutoConverter & ContinuumElement
├── templates/
│   ├── __init__.py      # TMPL_ROOT_PATH
│   └── tmpl.zsoil.inp   # ZSoil input template
└── utils/
    ├── colors.py        # Fore, Style — ANSI escape codes
    └── guards.py        # istruthy — type guard
```

---

## Modules

| Module                                    | Description                                                                                                                                                          |
|-------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [libs/parser](libs/parser.py)             | `InpParser` — base converter: reads an `.inp` file together with a ZSoil template, parses nodes, blocks, beams, and shells, and writes the converted statements out. |
| [libs/plugins](libs/plugins.py)           | `AnsysProjectConverter`, `AnsysSpaceClaimConverter`, `AnsysLsDynaConverter` for Ansys exports; `AbaqusConverter`, `AbaqusCAEConverter` for Abaqus exports.           |
| [scripts/launchers](scripts/launchers.py) | `AutoConverter` — batch front end that picks a converter from the file suffix; `ContinuumElement` — mesh re-dimensioning and element standardization.                |
| [templates](templates/__init__.py)        | `TMPL_ROOT_PATH` and the bundled ZSoil template `tmpl.zsoil.inp`.                                                                                                    |
| [utils/colors](utils/colors.py)           | `Fore`, `Style` — ANSI codes used by the console output.                                                                                                             |
| [utils/guards](utils/guards.py)           | `istruthy` — type guard narrowing truthy values.                                                                                                                     |
| [_types](_types.py)                       | `CollectionsType` — `dict[str, list[dict[str, str]]]`, the parsed form of one converted file.                                                                        |

---

## Usage

`AutoConverter` scans the folders it is given and picks a converter from the file suffix:

| Source suffix                   | Converter                  |
|---------------------------------|----------------------------|
| `*.mechdat.inp`, `*.proj.inp`   | `AnsysProjectConverter`    |
| `*.scdoc.inp`, `*.scdm.inp`     | `AnsysSpaceClaimConverter` |
| `*.ls-dyna.inp`, `*.ls.inp`     | `AnsysLsDynaConverter`     |
| `*.abaqus.inp`, `*.abq.inp`     | `AbaqusConverter`          |
| `*.abaqus-cae.inp`, `*.cae.inp` | `AbaqusCAEConverter`       |

Common aliases are accepted as well (`*.prj.*`, `*.geo.inp`, `*.aq.inp`, ...), and ZSoil files
(`*.zsoil.inp`, `*.zs.inp`) are passed through `InpParser` for re-standardization.

```python
from inpconverter import AutoConverter

converter = AutoConverter("Folder1", "Folder2", root_path="Desktop")
converter.inp_pattern_format = "*.mechdat.inp"   # optional: narrow the scan
converter()
```

Calling the instance without explicit paths enters the interactive options menu (`Document`,
`Reset-List`, `INP-Dimension`, `Covert-Mode`, `Change-Template`) whenever the template resolves.
A single file can also be converted directly:

```python
from inpconverter import AnsysProjectConverter

AnsysProjectConverter(
    input_path="model.proj.inp",
    output_path="model.zsoil.inp"
)
```

---

## Notes

- `AutoConverter` writes each result as `<name>@<timestamp>.zsoil.inp` below `root_path`, using the
  bundled ZSoil template unless `tmpl_path` overrides it.
- `InpParser` writes to `output_path`, falling back to `input_path` when that argument is invalid.
- `ContinuumElement.exchange_dimension()` switches between 2D-only (`Q4`) and 2D/3D (`Q4`/`B8`) mesh
  conversion, while `standardization()` rewrites element statements into the ZSoil layout.
- Text files are read with `encoding = "gbk"` and `errors = "replace"` by default.
