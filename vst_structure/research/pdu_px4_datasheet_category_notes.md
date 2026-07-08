# Raritan PX4 PDU Datasheet Category Notes

Status: VST handoff research only. This note does not define an official HWDB
schema and does not fill final instance values. HWDB developers should normalize
these categories using their official datasheet rules and approved examples.

Prototype model named by the VST procurement discussion:

- Raritan PX4-54A7CR-A0 1U metered/switched PDU
- Contact-closure/sensor interface: Raritan DX2-PD2C5

Primary source pages reviewed:

- Raritan PX4 product selector:
  https://www.raritan.com/product-selector/pdu-detail/PX4-54A7CR-A0
- Raritan PX4 datasheet:
  https://www.raritan.com/assets/ram/resources/data_sheets/RAR_PX4_Datasheet_Final.pdf
- Raritan environmental sensors:
  https://www.raritan.com/products/power/rack-management/environmental-sensors
- Raritan SmartSensor datasheet:
  https://www.raritan.com/assets/ram/resources/data_sheets/raritan-smartsensor-datasheet.pdf

## Requested HWDB Categories

Request these categories from HWDB rather than final values in the VST files:

- Product identity: manufacturer, model, product series, firmware/controller
  family if applicable.
- Electrical input profile: input plug, nominal input voltage, maximum input
  current, rated input current, power capacity, phase, and cord length.
- Electrical output profile: output nominal voltage, outlet/receptacle families,
  outlet count, outlet rating, and overload protection.
- Physical installation profile: form factor, dimensions, weights, mounting
  orientation, and rack mounting notes.
- Environmental operating profile: operating temperature, humidity, and
  elevation ranges.
- Metering capabilities: supported scopes and quantities for inlet, branch
  breaker, and outlet metering.
- Power-quality capabilities: supported scopes and power-quality quantities.
- Outlet-switching capabilities: remote switching, sequencing, outlet grouping,
  load shedding, last-known-state behavior, LED indication, and latching-relay
  behavior.
- Environmental sensor capabilities: supported external sensor families,
  contact-closure and dry-contact handling, and sensor-port limits.
- Network-management capabilities: Ethernet ports, optional wireless, supported
  protocols, APIs, logging, authentication, and credential-category handling.
- Local display capabilities: local electrical readings, alarm fields, and
  visible configuration fields.
- Conformance profile: regulatory approvals, warranty, and safety
  certifications.

## Requested Slow-Control Variable Categories

Request these PDU variable categories for the VST registry:

- Inlet metering metrics: voltage, current, active power, apparent power,
  energy, and power factor.
- Branch-breaker metering metrics: same metric family, with branch cardinality
  filled after datasheet review.
- Outlet metering metrics: same metric family, with outlet cardinality and load
  mapping filled after datasheet review.
- Power-quality metrics: voltage/current harmonic distortion, distortion power
  factor, voltage dip/swell, neutral current, current inrush, and crest factor.
- Outlet state and approved outlet-switch commands.
- Rack protection inputs from smoke/contact-closure path.
- Sensor-loop health or EOL supervision state if approved by safety/DPS review.
- Local trip-latched state and facility/DPS dry-contact state if present in the
  approved rack-protection wiring.

## GIZMO Scope Note

The VST GIZMO request is intentionally limited to monitoring:

- Current
- Impedance response
- Temperature

No GIZMO command surface is requested in the VST structure files.
