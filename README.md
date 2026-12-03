# Project AEGIS | Power & Mobility

**Team 4 — Power & Mobility Subsystem**

Alabama A&M University | Department of Computer Science

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=flat-square&logo=plotly&logoColor=white)
![Status](https://img.shields.io/badge/Status-Active_Development-success?style=flat-square)
![Environment](https://img.shields.io/badge/Environment-Simulation_Only-blue?style=flat-square)

---

## Overview

Project AEGIS is a multidisciplinary academic software engineering project focused on developing and integrating a simulated autonomous logistics vehicle.

Team 4 is responsible for the Power & Mobility subsystem, which manages simulated vehicle movement, energy consumption, battery health, drivetrain performance, electrical systems, and safety mechanisms.

The subsystem integrates with the broader five-team AEGIS architecture and provides a real-time monitoring dashboard for evaluating vehicle performance, system health, and operational behavior within a controlled simulation environment.

## Key Features

### Power Management

- Real-time battery state-of-charge monitoring
- Battery voltage, current, and temperature visualization
- Energy consumption and remaining range estimation
- Electrical rail monitoring
- Power distribution diagnostics

### Mobility and Drivetrain

- Live vehicle speed monitoring
- Motor performance and rotational speed visualization
- Drivetrain status and operational limits
- Braking system monitoring
- Vehicle movement visualization

### Safety and Diagnostics

- Emergency-stop status monitoring
- Motor and battery fault visualization
- Electrical system health monitoring
- Drive refusal reporting
- Fault and recovery status reporting

### Interactive Monitoring Dashboard

- Modern dark-themed user interface
- Real-time telemetry updates
- Historical performance charts
- Interactive data visualizations
- CSV telemetry export
- Integrated five-team simulation console
- Synthetic aerial-style and schematic map views
- Map zoom and fullscreen functionality

---

## System Architecture

The Power & Mobility subsystem operates as part of the integrated AEGIS simulation architecture.

```text
              Project AEGIS
                    |
     +--------------+--------------+
     |              |              |
   Team 1         Team 2         Team 3
   Mission       Navigation    Communication
     |              |              |
     +--------------+--------------+
                    |
          Team 4: Power & Mobility
                    |
       +------------+------------+
       |            |            |
    Battery      Drivetrain   Diagnostics
    System        System      and Safety
       |            |            |
       +------------+------------+
                    |
            Extended Telemetry API
                    |
            Streamlit Dashboard
                    |
             Live Visualization
```

Team 5 provides payload management and interlock information within the integrated simulation.

The monitoring dashboard consumes telemetry from the integrated simulation. The embedded simulation console provides the existing simulation controls separately from the monitoring interface.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Subsystem logic and simulation integration |
| Streamlit | Interactive monitoring dashboard |
| Pandas | Telemetry processing and analysis |
| Plotly | Interactive performance visualizations |
| HTML, CSS, JavaScript | Integrated simulation console and map interface |
| JSON / HTTP | Telemetry exchange |
| Git and GitHub | Version control and team collaboration |

## Repository Structure

```text
aegis-power-mobility/
│
├── dashboard/
│   ├── app.py
│   ├── telemetry.py
│   ├── vehicle_animation.py
│   └── requirements.txt
│
├── .streamlit/
│   └── config.toml
│
├── power_mobility.py
├── .gitignore
└── README.md
```

| File | Description |
|---|---|
| `dashboard/app.py` | Main dashboard interface |
| `dashboard/telemetry.py` | Live simulation telemetry connection |
| `dashboard/vehicle_animation.py` | Vehicle and mobility visualization |
| `dashboard/requirements.txt` | Dashboard dependencies |
| `.streamlit/config.toml` | Dashboard theme configuration |
| `power_mobility.py` | Power & Mobility subsystem implementation |

## Getting Started

### Prerequisites

- Python 3
- Git
- pip
- Access to the integrated Project-AEGIS repository
- Integrated simulation with the extended Team 4 telemetry API

### 1. Clone the repository

```bash
git clone https://github.com/Mandeep-Khatri/aegis-power-mobility.git
cd aegis-power-mobility
```

During development, switch to the dashboard feature branch:

```bash
git checkout feature/team4-dashboard
```

### 2. Set up the virtual environment

```bash
python3 -m venv .venv
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Fish shell:

```bash
source .venv/bin/activate.fish
```

Windows:

```powershell
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r dashboard/requirements.txt
```

### 4. Start the integrated AEGIS simulation

In a separate terminal, navigate to the Project-AEGIS repository:

```bash
cd ~/Project-AEGIS
```

Use the approved integrated version containing the extended telemetry API. During development, the changes are available on the following feature branch once pushed:

```bash
git checkout feature/team4-extended-telemetry
```

Activate the repository's configured virtual environment and run:

```bash
python run_aegis.py --no-browser
```

The simulation is available at:

```text
http://127.0.0.1:8090
```

### 5. Launch the dashboard

Return to the Power & Mobility repository in another terminal:

```bash
cd ~/aegis-power-mobility
python -m streamlit run dashboard/app.py
```

Open the dashboard in your browser:

```text
http://localhost:8501
```

Both processes must remain running for live telemetry and simulation visualization.

## API Integration

The dashboard communicates with the integrated AEGIS simulation using HTTP and JSON.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/state` | Current simulation state and telemetry |
| GET | `/api/world` | Simulated environment geometry |

Extended Team 4 telemetry is available within the simulation state:

```text
state["team4"]["telemetry"]
```

The dashboard uses this telemetry to display battery performance, motor behavior, electrical diagnostics, and vehicle operating conditions.

## Dashboard Visualizations

The monitoring interface is designed to provide a centralized view of subsystem performance.

| Monitoring Area | Information Displayed |
|---|---|
| Battery | Charge level, voltage, current, temperature |
| Mobility | Vehicle speed and drivetrain status |
| Electrical | Power distribution and rail diagnostics |
| Safety | Faults, braking, emergency-stop status |
| Analytics | Historical telemetry and performance trends |
| Live Simulation | Integrated console and simulated vehicle movement |

The aerial-style map represents a fictional simulation environment. It does not use real-world GPS positioning or actual satellite imagery.

## Testing and Validation

The subsystem has undergone standalone and integrated testing throughout development.

| Test Category | Previously Recorded Results |
|---|---:|
| Offline subsystem tests | 15/15 |
| Live failure scenario tests | 8/8 |
| Five-team integration tests | 1/1 |
| Live console regression tests | 3/3 |
| **Total** | **27/27** |

These results represent previously completed test runs across different development stages.

The latest dashboard and aerial-style map changes require additional regression validation before final integration approval.

## Project Status

- [x] Power & Mobility subsystem implementation
- [x] Five-team simulation integration
- [x] Extended telemetry interface
- [x] Interactive monitoring dashboard
- [x] Historical data visualization
- [x] CSV telemetry export
- [x] Integrated simulation console
- [x] Aerial-style map visualization
- [ ] Final regression validation
- [ ] Integration review and approval
- [ ] Cloud deployment

## Future Enhancements

- Persistent telemetry storage
- Configurable remote simulation API
- Cloud-hosted monitoring dashboard
- Enhanced performance analytics
- Automated dashboard regression testing
- Improved responsive layouts
- Additional visualization and reporting capabilities

## Academic Scope

Project AEGIS is developed as an academic software engineering and systems integration project at Alabama A&M University.

All vehicle behavior, environmental conditions, telemetry, and fault scenarios are simulated. This repository is intended for educational, research, and software validation purposes only.

## Contributors

**Team 4 — Power & Mobility**

Department of Computer Science  
Alabama A&M University

Developed in collaboration with the Project AEGIS integration teams.

---

**Project AEGIS — Power & Mobility**  
Software Engineering · Systems Integration · Real-Time Visualization
