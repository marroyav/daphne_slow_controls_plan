# DAPHNE and PDS Slow Controls Plan

This repository contains LaTeX planning notes and JSON-driven topology tooling for
DUNE slow controls.

## Documents

- `main.tex`: DAPHNE slow-controls and detector-protection planning note.
- `pds_sc_development_plan.tex`: PDS and detector-electronics slow-controls
  development plan covering PDS, DAPHNE, CRP top/bottom, BDE, TDE, DAQ timing,
  GIZMO, PDUs, HVS, facilities inputs, and DPS boundaries.

## Remote Source Register

Planning references should be cited by remote source of record, not by local
downloads or extracted files:

- Common slow-controls interface set: <https://edms.cern.ch/project/CERN-0000266175>
- HWDB interface export package: <https://edms.cern.ch/project/CERN-0000279681>
- PDS to HWDB ICD: <https://edms.cern.ch/document/3357086>
- Top CRP to HWDB ICD: <https://edms.cern.ch/document/3402888>
- CRP HWDB hierarchy/PID draft: <https://edms.cern.ch/document/3416260>
- TDE to HWDB ICD: <https://edms.cern.ch/document/3416255>
- DAQ to HWDB ICD: <https://edms.cern.ch/document/3416252>
- PDS slow-controls ICD draft: <https://edms.cern.ch/document/3309688>
- BDE slow-controls interface: <https://edms.cern.ch/document/3362709>
- HVS slow-controls interface: <https://edms.cern.ch/document/3315615>
- TDE slow-controls interface: <https://edms.cern.ch/document/3297045>
- DAQ slow-controls interface: <https://edms.cern.ch/document/3449868>
- DPS reference: <https://edms.cern.ch/document/2401090>
- WIEC fans/heaters reference: <https://edms.cern.ch/document/3342150>
- VD rack assignments: <https://edms.cern.ch/document/2741879/1>
- HD rack assignments: <https://edms.cern.ch/document/2429058/3>
- DAQ rack build reference: <https://edms.cern.ch/document/2794420/1>
- Major equipment context: <https://edms.cern.ch/document/2314935> and
  <https://edms.cern.ch/document/2589615>
- Candidate detector-electronics PDU profile:
  <https://www.raritan.com/product-selector/pdu-detail/PX3-5170V-E2F5>
- Candidate top-plate PDU profile:
  <https://www.raritan.com/product-selector/pdu-detail/px3-5147r>
- Candidate DAQ/server PDU profile:
  <https://www.raritan.com/product-selector/pdu-detail/PX3-5701U>
- Hardware-database diagram pipeline: <https://github.com/marroyav/hardware-database>
- PDS slow-controls interface repository: <https://github.com/marroyav/sc_interface>
- DAPHNE slow-controls implementation repository: <https://github.com/marroyav/daphne-sc>

## Build

```sh
make
make report
make topology
make topology-site
```

`make topology` renders slow-controls topology DOT, SVG, and PDF views from JSON
records under `topology/systems`.

`make topology-site` publishes an HTML5 diagram atlas under `docs/`, with an
index page, full-page diagram views, SVG/PDF/DOT downloads, and zoom controls.

The topology generator accepts the local slow-controls JSON schema and the
published JSON shape produced by the hardware-database diagram pipeline. The
editable source is JSON; rendered diagrams are generated outputs.
