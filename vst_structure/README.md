# FD2-VD VST HWDB Handoff

This folder is a VST-only review package for the HWDB developers. It does not
modify the official HWDB schema.

## Data

- `records/fd2_vd_vst_systems.json`: VST systems and objects.
- `records/fd2_vd_vst_relations.json`: hierarchy, network, power, protection,
  control, publishing, and mapping relations.
- `records/fd2_vd_vst_variables.json`: slow-controls variable categories.
- `records/fd2_vd_vst_hwdb_requests.json`: requested HWDB-facing classes,
  fields, and relations.

## Schemas

- `schemas/vst_systems.schema.json`
- `schemas/vst_relations.schema.json`
- `schemas/vst_variables.schema.json`
- `schemas/vst_hwdb_requests.schema.json`

## Graphs

Open the SVG files in `graphs/`:

- `graphs/fd2_vd_vst_overview.svg`
- `graphs/fd2_vd_vst_hierarchy.svg`
- `graphs/fd2_vd_vst_network.svg`
- `graphs/fd2_vd_vst_control.svg`
- `graphs/fd2_vd_vst_power_protection.svg`
- `graphs/fd2_vd_vst_mapping.svg`
- `graphs/fd2_vd_vst_all.svg`

The matching Graphviz source files are also in `graphs/*.dot`.

## Research Note

- `research/pdu_px4_datasheet_category_notes.md`: PDU datasheet category notes
  used for the PDU HWDB request.

## Rebuild Graphs

From the repository root:

```sh
make vst-structure-graphs
```

This reads `records/fd2_vd_vst_systems.json` and
`records/fd2_vd_vst_relations.json`, then writes `graphs/*.dot` and
`graphs/*.svg`.
