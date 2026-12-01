# ATtiny chip-select node

Firmware for the little board that sits next to each remote IMU on an RJ45 sensor chain.
Its entire job is to own that IMU's `CS` line.

- Protocol: `../../docs/I2SPI.md`
- Wiring and cable pinout: `../../docs/dev/HARDWARE-RJ45-SPI-BUS.md`
- Why this exists at all: `../../docs/dev/DECISIONS.md`, DEC-003 and DEC-004

## Requirements

- An ATtiny with **CCL** and a **TWI slave** — ATtiny412 is the reference. ATtiny402,
  ATtiny1614 and friends work with a pin-map change. Classic ATtiny85 has no CCL and can
  only run the slow software-CS fallback.
- [megaTinyCore](https://github.com/SpenceKonde/megaTinyCore), which PlatformIO pulls in
  with `platform = atmelmegaavr`.
- A UPDI programmer. A USB-serial adapter with a 4.7 kΩ resistor between TX and RX,
  RX to the UPDI pad, is enough.

## Build and flash

```sh
cd extras/attiny-cs-node
pio run -e node1 -t upload          # generic sensor selector
pio run -e fan_hub_node1 -t upload  # fan-hub selector; change NODE_ID for each hub
```

The node id is baked into the image (`-DNODE_ID=n`). This keeps the node board free of
address jumpers, at the cost of having to know which image went on which board — label
them as you go. The tracker will tell you if you get it wrong: it enumerates the chain at
boot and logs an error when a node answering at one address reports a different id.

## Pin map (ATtiny412)

| Pin | Function |
|---|---|
| PA0 | UPDI (programming) |
| PA1 | SDA — cable pin 7 |
| PA2 | SCL — cable pin 8 |
| PA3 | Generic sensor build: sensor reset / power gate; fan-hub build: SPI_READY input from the ESP32-S3 |
| PA6 | CS_STROBE in — cable pin 6 |
| PA7 | CS out — to the IMU |

PA6/PA7 are not a free choice. On an 8-pin tinyAVR the only usable CCL output is LUT0's
alternate output on PA7, and the LUT's direct pin inputs (PA0–PA2) are UPDI and TWI — so
the strobe reaches the LUT through the event system from PA6.

`SCK`, `MOSI` and `MISO` do not touch the ATtiny. They run from the cable straight to the
IMU. A hung node can fail to select; it cannot corrupt SPI data.

## Fan-hub selector build

`FAN_HUB_SELECTOR` is a separate ATtiny412 build profile for selecting an ESP32-S3 fan
hub as one SPI target. It keeps PA1/PA2 for the I2SPI control plane, PA6 for CS_STROBE,
and PA7 for the hardware-gated chip-select. PA3 becomes a **sampled READY input** from the
fan-hub S3.

Unlike a generic remote-sensor node, this selector has no sensor-power pass FET: the fan
hub and its fan supply are powered and supervised locally. The fan-hub build therefore
does not implement `POWER_ALL`, `SET_SENSOR_POWER` or `SET_SENSOR_RESET`; status bits 2
and 3 remain clear. The fan-hub selector advertises readiness support in status bit 5 and
samples PA3 into status bit 4 each time the host reads its four-byte identity block.

The selector board must provide a hardware pull-down on PA3 so READY is low while the S3
is reset or unpowered. Do not fit the generic sensor-node PA3 pass-FET circuit on this
variant. The S3 must drive READY high only after its next complete 64-byte SPI transaction
has been queued successfully.

This does not change the RJ45 cable. It adds one local board-to-board trace between the
fan-hub S3 and its selector. The exact S3 GPIO is selected only after the actual SuperMini
revision has been identified and its pads continuity-checked.

## How arming works

1. The host writes `ARM <id>` to the shared chain address (`0x13`, from
   `ATTinyCSProtocol.h`). Every node sees it.
2. The node whose id matches enables its CCL LUT, which passes `CS_STROBE` through to
   `CS` combinationally. Every other node disables its LUT and its port holds `CS` high.
3. The host then frames each SPI transaction by toggling one ordinary GPIO.

So I2C traffic scales with how often the host switches sensors, not with how many SPI
transactions it does. That distinction is what makes the whole topology viable — see
DEC-004.

## Untested

None of this has been on hardware yet. Known soft spots:

- The `Event`/`Logic` library API names drift between megaTinyCore versions
  (`gen0::pin_pa6`, `user::ccl0_event_a`). If it doesn't compile, that is the first place
  to look.
- `Wire.begin(addr, broadcast, second_address)` dual-address support and the
  `(addr << 1) | 1` encoding needs confirming against the core version you build with.
- The truth table (`0b00000010`) assumes inputs 1 and 2 are masked to 0.
