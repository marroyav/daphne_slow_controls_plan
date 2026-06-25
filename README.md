# DAPHNE Slow Controls Plan

This LaTeX project drafts a DAPHNE-specific slow-controls and detector-protection
plan using:

- `../../SC Progress June I&I 2026 copy.pdf`
- `../../SC Infrastructure and Installation June I&I 2026.pdf`
- `../../daphne-server/srcs/protobuf/daphneV3_high_level_confs.proto`
- `../../daphne-server/srcs/protobuf/daphneV3_low_level_confs.proto`
- `../../daphne-server/README.md`

Build with:

```sh
make
```

The document treats `daphne-server` as reference material only. At the time this
project was created, that repository had unrelated local modifications, so this
LaTeX project intentionally does not modify server source files.

Open technical decisions called out in the document:

- final DAQ vs slow-controls write ownership for each DAPHNE variable;
- whether SiPM bias/power-line control belongs inside the DAPHNE slow-controls
  scope or a separate power-system scope;
- which DAPHNE conditions become hard PLC/DPS interlock inputs rather than
  Ignition alarms only;
- whether the OPC-UA bridge is implemented with Quasar or a lighter bridge for
  early vertical-slice tests.
