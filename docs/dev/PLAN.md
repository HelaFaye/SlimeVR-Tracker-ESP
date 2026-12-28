# Plan: ESP32-C5 support + remote SPI sensors over RJ45 with ATtiny chip-select nodes

Status: in progress (firmware, simulation and emulation done; hardware bring-up next)
Owner: (you)
Last updated: 2026-12-14

## Goal

Three related pieces of work, in dependency order:

1. **ESP32-C5 board support.** New RISC-V SoC, dual-band Wi-Fi (2.4 + 5 GHz), 29 GPIOs.
   Needs a PlatformIO env, a board id, board defaults, and pin-scan tables.
2. **First-class SPI sensor support.** The tree already has `DirectSPIInterface` and
   `SPIImpl`, but the SPI bus pins are not configurable, the bus object is cached by
   value (a latent dangling-reference bug), and the JSON board-defaults generator
   hard-codes 24 MHz / MODE3 / direct-GPIO chip select.
3. **Remote chip select via ATtiny I2C nodes.** Each remote sensor board carries an
   ATtiny with its own I2C address. The ATtiny owns the sensor's `CS` line so that an
   arbitrary number of SPI sensors can hang off one 8-conductor flat RJ45 cable without
   needing one host GPIO per sensor.

The wiring target is off-the-shelf **flat** RJ45 patch cable (8P8C, straight-through,
untwisted ribbon). Eight conductors is the hard budget that shapes the whole design —
see `HARDWARE-RJ45-SPI-BUS.md`.

## Phases

### Phase 0 — Survey (done)

- [x] Map the sensor abstraction: `SensorInterface` (bus/mux) vs `PinInterface` (a single
      pin) vs `RegisterInterface` (register-level sensor access).
- [x] Map the build-time config path: `board-defaults.json` → `scripts/preprocessor.py`
      → `-D` flags → `SENSOR_DESC_LIST` → `SensorBuilder::buildAllSensors()`.
- [x] Confirm CI builds every `[env:...]` in `platformio.ini` automatically
      (`ci/build-matrix.py` parses the ini), so a new env is auto-covered.
- [x] Confirm `intPin` is optional throughout (`DirectPinInterface` validator rejects
      pin 255 and returns `nullptr`); softfusion drivers poll the FIFO on a timer.
      **This is what frees the 8th conductor for a CS strobe.** See DEC-004.

### Phase 1 — ESP32-C5 board support

- [x] `BOARD_ESP32C5_DEVKITC1` id in `src/consts.h`.
- [x] `[env:BOARD_ESP32C5_DEVKITC1]` in `platformio.ini` on the pioarduino platform.
- [x] `ESP32C5` guard arms in `lib/i2cscan/i2cscan.cpp` (port array + exclusions).
- [x] `board-defaults.json` entry + `board-defaults.schema.json` enum entry.
- [x] Verify a real build. All three C5 envs build (2026-10-13, pioarduino
      `55.03.312-1`); CI builds every env.
- [x] Board ids moved to 29-31 after upstream took 28 (DEC-018; provisional until
      upstream assigns them).
- [ ] Bench-check: LED pin, ADC pin for battery, USB-CDC serial behaviour.
- [x] Band mode must be set explicitly on the C5 (AUTO faults at radio start).
      `WIFI_TRACKER_BAND_MODE` added, defaulting to 2.4 GHz. See DEC-002 amendment.
- [ ] Verify 5 GHz end to end, including UDP server discovery. Still deferred.

### Phase 2 — SPI as a first-class bus

- [x] Give `DirectSPIInterface` explicit `sck` / `miso` / `mosi` pins, with `-1`
      meaning "use the core's default pins for this SoC".
- [x] Fix the interface cache to key on `(busIndex, settings, sck, miso, mosi)` and hold
      the bus as a pointer rather than binding a reference to a by-value cache key.
      (DEC-005)
- [x] `SPI_BUS(...)` descriptor macro alongside the existing `DIRECT_SPI(...)`, which
      stays as a backwards-compatible alias so `BOARD_SLIMEVR_V1_2` is untouched.
- [x] Teach `scripts/preprocessor.py` to emit SPI pins / clock / mode from JSON instead
      of hard-coding them.
- [ ] Measure achievable clock on real hardware over 1 m of flat cable.

### Phase 3 — ATtiny remote chip select

- [x] Protocol spec, now v3 (`docs/I2SPI.md`; DEC-015, DEC-016).
- [x] `ATTinyCSBus` — owns the I2C side, tracks which node is currently selected,
      and skips redundant selects.
- [x] `ATTinyCSPinInterface` — a `PinInterface` that looks like a normal CS pin to
      `SPIImpl` but routes assert/deassert through the bus.
- [x] Wire both into `SensorInterfaceManager` + an `ATTINY_CS(...)` descriptor macro.
- [x] JSON schema + generator support for `"cs": { "type": "attiny", ... }`.
- [x] ATtiny node firmware (`extras/attiny-cs-node/`).
- [ ] Bench bring-up: one node, then three, then a full 6-node chain. (Phase 5.)
- [x] Host simulation (`sim/`, 64 checks) and the firmware against emulated nodes and
      ICM-45686s in QEMU (`qemu/s3.sh`: nine configurations and faults). Found and fixed
      the software-CS bug (`8448d16`).
- [x] Absent-node behaviour: the node's sensors report absent and the rest of the chain
      works (sim and QEMU). Hot-plug after boot is still untested and unsupported:
      nodes are only probed at bring-up.

### Phase 4 — Integration and polish

- [x] Board defaults: `BOARD_ESP32C5_RJ45_HUB` (four chained ICM-45686s) and
      `BOARD_SLIMEVR_C5_CHAIN_HUB` (a local IMU plus two nodes).
- [x] Sensors per tracker up to 255, the protocol's one-byte sensor id; past 16, sensors
      live in PSRAM (2026-12-14). In emulation about 32 keep up at full rate
      (`docs/I2SPI.md` §14.2).
- [ ] Serial `CONFIG` command output for remote nodes (it still prints
      `PIN_IMU_SDA`/`SCL`/`INT` from `-D` flags; flagged FIXME upstream).
- [ ] Server-side: sensor position assignment for many sensors on one tracker. (Phase 7.)

### Phase 5 — Hardware bring-up (next; needs the bench)

Nothing in I2SPI has run on hardware. In order, per `docs/I2SPI.md` §15:
- [ ] One node (ATtiny412, node firmware flashed) and one ICM-45686 on 30 cm of cable,
      software CS (no strobe), then strobe mode.
- [ ] Three nodes, then a full chain; cable length and SPI clock limits (Phase 2's
      open item); pull-up sizing against the hardware repo's `BOARD-SPECS.md`.
- [ ] The ~32-sensor ceiling (an emulation result) on a real ESP32-S3.
- [ ] C5 bench items from Phase 1 (LED, battery ADC, USB-CDC, 5 GHz).

### Phase 6 — Throughput

Each change measured with `S3_CHECKS=scale qemu/s3.sh`, labelled as emulation, and
confirmed on hardware once Phase 5 can.
- [x] More frames per FIFO visit: 32 a visit, 6 a transfer (QEMU 2026-12-15: lossless
      to ~48 sensors instead of ~32, at fewer rotations each; the CPU per fused frame binds,
      not the `ARM`s; I2SPI.md §14.2). Unproven on hardware.
- [ ] Fusion on the second core (now the most promising: the fusion is what binds).
- [ ] An option for a lower output rate (102.4 Hz gyro halves the load).
- [x] Rerun the scale measurements with `-icount ...,sleep=off` (32/48/64 match the
      `sleep=on` table within a frame or two) (qemu_esp32's
      AGENTS.md: with `sleep=on` idle virtual time follows the host clock).

### Phase 7 — Server and cross-repository contracts

- [ ] HelaFaye/slimevr-server: board names for ids 27-31 (its `BoardType` ends at 26).
- [ ] A synthetic-tracker test with many sensors on one tracker (the 255 change).
- [ ] The board-defaults schema feeds the server's firmware flasher; check the 255
      limit and the I2SPI forms there before proposing them upstream.

### Phase 8 — Fan-hub READY node variant (PR #5)

A dedicated `FAN_HUB_SELECTOR` node build: PA3 is a live-sampled local SPI_READY input;
identity status bits 4/5 advertise and report queue readiness; the generic sensor-power
behaviour is left out. Implemented on draft PR #5.
- [x] Bring the draft PR up to date with `main` and resolve its documentation conflicts.
- [x] A firmware-level QEMU check against qemu_esp32's READY model (its patch 0031):
      `fan-hub-node` in `qemu/check_i2spi.py`. The host doesn't read READY; the check is
      that a fan-hub selector on a chain leaves the other nodes and sensors alone.
- [x] Record the identity-status extension in the hardware repo: its node board drives PA3
      as the FET gate, so it isn't a fan-hub selector (HelaFaye/SlimeVR-Tracker-ESP-Hardware
      #3, draft, to land with this PR).
- [ ] Bench: the fan-hub selector and its local READY trace, separately from Phase 5's
      generic nodes.

### Phase 9 — Upstreaming

- [ ] Standalone fixes as small PRs to SlimeVR/SlimeVR-Tracker-ESP (the list in
      `UPSTREAM-FINDINGS.md` and PROGRESS 2026-12-14), each with a QEMU check where one
      can show the bug.
- [ ] ICM-45686 over I2C: a FIFO read of more than 127 bytes overflows `I2Cdev::readBytes()`'s
      `int8_t` count; upstream reads up to 160 (PROGRESS 2026-12-15). Fix: cap the transfer,
      or fix the count in `lib/i2cdev`; check the ICM-42688's 8-frame read too.
- [ ] The drafts in `UPSTREAM-DRAFTS.md` (#465 comment; C5 coordination with
      unlogisch04, including board ids).

## Historical verification gap (initial implementation pass, 2026-09-01)

What is proven, and by what:
- **Builds:** every env in `platformio.ini`, in CI on every push to `main`.
- **Host checks:** `VERIFY.sh`: the I2SPI chain simulation against the real host
  sources, the magnetometer driver, board-config generation, the docs' numbers, and the
  node firmware in every build variant (CI; skipped locally without `avr-gcc`).
- **Emulation:** `qemu/s3.sh` (CI job `qemu-s3`): the S3 build booting, its IMUs, Wi-Fi
  and a stand-in server, and nine I2SPI configurations and faults against emulated nodes.
  The emulated nodes implement the spec independently; they are not the node firmware.

Not proven anywhere: the node firmware running on an ATtiny, anything electrical (cable,
pull-ups, signal integrity, supply), real timing and throughput, the C5 on hardware, and
the real server with many sensors on one tracker. See Phases 5-7.

## Open questions

- ~~How the example build counts to 18 points.~~ **Resolved:** the two wrist extensions
  make it 15 IMU sites and 18 tracked points. They attach as node 2 on the arm chains,
  which needs no firmware or server change.

- ~~What to call the remote chip-select mechanism.~~ **Settled: I2SPI.** See DEC-013.
  Code identifiers unchanged for now; rename is mechanical whenever wanted.
- ~~Whether to move to a single-address protocol.~~ **Done:** v3 uses one address per
  chain (DEC-015).
- **Whether the node needs an MCU at all**, versus a PCF8574 plus the OR gate. Same doc.
- ~~Whether the fan-hub READY indication needs an extra I2SPI cable conductor or an
  integrated S3 selector.~~ **Settled for V1:** a dedicated external ATtiny412 selector
  reads a local S3-to-PA3 READY trace and reports status bits 4/5 in the existing four-byte
  identity block. No RJ45 conductor or frame-length change; see
  [fan-array selector PR #5](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/pull/5)
  and the fan-array project's `docs/I2SPI_INTEGRATION.md`.

## Out of scope for now

- ESP-NOW / any transport change (there is an `espnow` branch upstream; unrelated).
- Powering remote nodes from the cable at more than a few tens of mA (see the
  voltage-drop note in `HARDWARE-RJ45-SPI-BUS.md`).
- Daisy-chained CS shift registers (74HC595) — rejected, DEC-003.
