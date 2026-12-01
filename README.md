# Project AEGIS | Team 4 – Power & Mobility

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![TCP](https://img.shields.io/badge/Protocol-TCP-009688?style=for-the-badge)
![JSON](https://img.shields.io/badge/Format-JSON-000000?style=for-the-badge&logo=json)
![Status](https://img.shields.io/badge/Status-In%20Development-orange?style=for-the-badge)

## Project Overview

Project AEGIS is a collaborative engineering project focused on developing an integrated autonomous vehicle system.

Team 4 is responsible for the Power & Mobility subsystem, including battery management, electrical power distribution, mobility simulation, system health monitoring, safety mechanisms, and cross-team communication.

The subsystem is implemented in Python using object-oriented programming, deterministic simulation, and asynchronous TCP communication.

## Key Features

- Battery Management System (BMS)
- Power Distribution Unit (PDU) simulation
- Auxiliary power rail monitoring
- Motor and mobility state simulation
- Battery consumption monitoring
- System health and thermal monitoring
- Emergency-stop simulation
- Fault detection and reporting
- Real-time telemetry
- Cross-team JSON-based communication
- Built-in software self-testing

## System Architecture

The subsystem follows a modular architecture that separates communication, controller logic, state management, and monitoring.

```mermaid
flowchart TD
    A["Cross-Team Integration"]
    B["JSON Lines over TCP"]
    C["Team4TCPGateway"]
    D["PowerAndMobilityController"]
    E["Team4SubsystemState"]

    A <--> B
    B <--> C
    C <--> D
    D <--> E

    E --> F["Battery Management"]
    E --> G["Power Distribution"]
    E --> H["Motor State"]
    E --> I["Safety Monitoring"]

    D --> J["Simulation Engine"]
    D --> K["Health Monitoring"]

    J --> L["State Updates"]
    K --> M["Fault Reports"]

    L --> N["Telemetry"]
    M --> N
    N --> C

    classDef network fill:#2563eb,color:#fff,stroke:#1d4ed8
    classDef controller fill:#7c3aed,color:#fff,stroke:#6d28d9
    classDef state fill:#059669,color:#fff,stroke:#047857
    classDef component fill:#334155,color:#fff,stroke:#475569
    classDef output fill:#d97706,color:#fff,stroke:#b45309

    class A,B,C network
    class D controller
    class E state
    class F,G,H,I,J,K component
    class L,M,N output
```

### Architecture Layers

| Layer | Responsibility |
|---|---|
| Communication | TCP networking and JSON message processing |
| Controller | Subsystem logic and simulation management |
| State Management | Centralized subsystem information |
| Components | Battery, power, motor, and safety models |
| Monitoring | Health evaluation, telemetry, and fault reporting |

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core software implementation |
| Asyncio | Asynchronous networking |
| TCP | Reliable network communication |
| JSON | Structured data exchange |
| Dataclasses | Object-oriented state management |
| Math | Mathematical simulation |
| UUID | Unique message identifiers |
| Argparse | Command-line configuration |
| Datetime | UTC timestamps |

The project uses Python's standard library and does not require external Python packages.

## Core Components

### AuxiliaryRail

Represents auxiliary power supplies and maintains voltage, current, power consumption, availability, and electronic fuse information.

### MotorDriveState

Stores individual motor states, including rotational speed, torque, current, temperature, and brake status.

### Team4SubsystemState

Maintains centralized information about the battery, electrical system, mobility state, safety status, and active faults.

### PowerAndMobilityController

Manages subsystem simulation, state transitions, battery consumption, component monitoring, and health evaluation.

### Team4TCPGateway

Provides asynchronous communication between Team 4 and other subsystems through standardized JSON messages.

## System Operating Modes

| Mode | Description |
|---|---|
| STANDBY | System waiting or inactive |
| NOMINAL | Normal operating condition |
| DEGRADED | Restricted operating condition |
| EMERGENCY_STOP | Emergency shutdown state |

## Communication Protocol

The subsystem uses JSON Lines over TCP for cross-team communication.

The communication framework supports:

- Standardized message envelopes
- Unique message identifiers
- UTC timestamps
- Command acknowledgments
- Correlation identifiers
- Status telemetry
- Fault notifications

## Simulation and Monitoring

| Process | Frequency |
|---|---|
| Internal simulation | 10 Hz |
| Periodic telemetry | Intended 1 Hz |

Asynchronous execution allows the simulation and communication processes to operate concurrently.

## Testing and Validation

The subsystem includes built-in assertion-based software tests covering:

- Electrical initialization
- Normal subsystem behavior
- System state transitions
- Component state validation
- Simulated fault handling
- Emergency shutdown behavior

These tests are designed to validate the software simulation and its expected behavior.

## Design Principles

- **Modularity:** Separation of subsystem responsibilities.
- **Maintainability:** Structured classes and readable implementation.
- **Testability:** Deterministic simulation and automated assertions.
- **Interoperability:** Standardized cross-team communication.
- **Safety Awareness:** Explicit safety states and fault monitoring.

## Current Limitations

- Electrical and mechanical behavior is represented through simplified software models.
- Hardware timing values are modeled rather than experimentally verified.
- Physical hardware integration requires additional development.
- Software testing does not constitute hardware safety certification.

## Future Improvements

- Expanded unit test coverage
- Automated CI/CD workflows
- Improved simulation accuracy
- Structured logging
- Enhanced input validation
- Additional technical documentation
- Independent safety verification

## Team 4 – Power & Mobility

Developed as part of the Project AEGIS collaborative academic engineering project.

## Disclaimer

This project is intended for academic research, educational purposes, and software simulation. It is not a validated production hardware controller.

---

**Project AEGIS | Team 4 – Power & Mobility**
