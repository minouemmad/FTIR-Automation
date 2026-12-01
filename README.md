# FTIR-ATR-Automation

**Closed-loop automation of angle-resolved FTIR-ATR spectroscopy, coupling a Bruker OPUS spectrometer to custom motion hardware.**

Measuring how an infrared spectrum changes with angle of incidence normally means stopping, rotating a stage by hand, re-aligning and re-measuring for every angle. This project removes the human from that loop. A single OPUS macro steps through a list of angles; for each one it rotates the sample stage, confirms the position, and acquires the spectrum, with no operator input.

The interesting part is the glue: three vendor ecosystems that were never designed to talk to each other are made to work as one instrument.

## Architecture

```mermaid
flowchart LR
    A["<b>Bruker OPUS</b><br/>A513List.mtx<br/>(macro language)"] -- "angle_cmd.txt<br/>+ .bat launcher" --> B["<b>Python</b><br/>move_stage.py<br/>pySerial"]
    B -- "serial (Xeryon API)" --> C["<b>XRTA rotation stage</b><br/>Xeryon controller"]
    B -- "serial (9600 baud)" --> D["<b>Arduino</b><br/>H-bridge / PWM<br/>linear actuator"]
    B -- "angle_done.txt<br/>(final angular error)" --> A
    A -- "SendCommand" --> E["<b>FTIR spectrometer</b><br/>Bruker, A513 accessory"]
```

| Layer | Technology | Role |
|---|---|---|
| Experiment control | Bruker OPUS macros (`.mtx`, `.obs`) | Angle list, reference/sample sequencing, spectrometer commands, data naming |
| Bridge | File-based handshake + Windows `.bat` launcher | OPUS macros cannot call Python directly, so they exchange a command and a done-file |
| Motion control | Python, Xeryon XRTA rotation stage | Closed-loop rotation to a target angle; reports residual angular error |
| Auxiliary actuation | Arduino (C++), serial protocol | Drives a linear actuator through an H-bridge with PWM speed control |

## Why it is non-trivial

- **Cross-language orchestration.** OPUS's macro language has no native hardware or Python interface. The bridge is a command/done-file protocol, plus a launcher that works around OPUS passing unquoted paths with spaces to `CreateProcess`.
- **Hardware in the loop.** Each measurement is gated on the stage reporting its final angular error, so a failed move is caught and not silently measured.
- **Reproducible sweeps.** Angles, scan counts, reference handling and file naming are parameterised, so a full angle series runs unattended.

## Repository layout

```
XRTA_Control/        Python stage control + .bat launcher (path is referenced by the macros)
arduino_listener/    Arduino sketch for the serial link (currently a minimal echo listener)
opus_macros/
  measurement/       A513List.mtx (main sequence), XRTA_Rotation.mtx (stage call), polarizer test
  utilities/         File dialogs, string/path helpers, Python launcher
  converters/        OPUS <-> JCAMP / XY / OMNIC conversion scripts
  examples/          Small reusable macro building blocks
docs/                Call-chain notes and original measurement documentation
```

## Running it

Runs on the Windows instrument PC with OPUS 8.x and Python 3 with `pyserial`.

1. Copy the contents of `opus_macros/` into the OPUS `Macro` folder, and `XRTA_Control/` alongside it. OPUS expects this layout and the macros reference it by absolute path.
2. Set the stage and actuator COM ports in `XRTA_Control/move_stage.py`.
3. Edit the angle list (see `opus_macros/measurement/example_angles.txt`), then run `A513List.mtx` from OPUS.

See [`docs/xrta_call_chain.md`](docs/xrta_call_chain.md) for the step-by-step control flow.

## Status

Working on the lab instrument. The Arduino sketch is currently a serial echo listener, and actuator control is driven from the Python side.
