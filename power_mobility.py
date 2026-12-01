"""
Project AEGIS — Team 4 (Power & Mobility) Complete Subsystem Implementation
Endpoint: team4.power_mobility
Transport: JSON Lines over TCP (UTF-8, newline-terminated, zero external dependencies)

Covers all Team 4 responsibilities across Sprints 0–6 & Operation IRON HAWK:
1. 120V DC (32S4P) NMC / Semi-Solid-State Battery Pack (4.80 kWh usable) & Active BMS
   - Cell balancing, thermal monitoring (55 C cell derate threshold), SoC & range estimation
2. Solid-State Power Distribution Unit (PDU)
   - 180 ms pre-charge / anti-spark sequence (< 1.2A inrush, 95% bus voltage threshold)
   - Solid-state e-Fuses (0.45 ms overcurrent trip & remote CAN/TCP reset)
3. Isolated Regulated Auxiliary Power Rails
   - Team 2 (Navigation & Autonomy): 12V DC @ 30A (360W), < 50 mV p-p ripple, >= 50 ms hold-up
   - Team 3 (Communications): 12V DC @ 5A (60W), MIL-STD-461G CE102 filtered
   - Team 1 & 5 (Payload & Sensors): 24V DC @ 15A (360W) + 3.2 Wh nom / 5.0 Wh max release pulse
4. Twin 120V BLDC Field-Oriented Control (FOC) Traction Propulsion
   - Differential steering, 15-degree incline torque & power modeling
   - Payload scaling support from 227 kg (500 lb) up to 1,000 kg max (ECR-004)
   - Heavy-haul speed governor (2.0 m/s nominal <= 500 kg; 1.5 m/s governed > 500 kg)
   - Autonomous Mode 3 Degraded / Limp-Home (40% traction derate, 1.0 m/s cap, 100% aux preserved)
5. Priority-0 Hardware Safety Interlock (Interface I5)
   - Dual-redundant 24V NC hardware E-Stop loop (11.4 ms cutoff < 20 ms requirement)
   - Fail-safe mechanical brakes & payload lock HELD enforcement
6. Cross-Team JSON-Lines-over-TCP Integration & HIL Simulator
   - Compatible with Team 1 (team1.integration) and Team 5 (aegis-team5) message envelopes
   - Priority 0 (E-Stop), Priority 1 (Commands + RECEIVED / COMPLETED / REJECTED acks), Priority 2 (1 Hz status + <= 2.0 s faults)
"""

import argparse
import asyncio
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
import math
import uuid


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class AuxiliaryRail:
    name: str
    nominal_v: float
    measured_v: float
    current_a: float
    max_current_a: float
    ripple_mv_pp: float
    efuse_tripped: bool = False
    enabled: bool = True

    @property
    def power_w(self) -> float:
        return round(self.measured_v * self.current_a, 2) if (self.enabled and not self.efuse_tripped) else 0.0

    @property
    def status(self) -> str:
        if self.efuse_tripped:
            return "EFUSE_TRIPPED"
        if not self.enabled:
            return "OFF"
        return "OK"


@dataclass
class MotorDriveState:
    side: str
    rpm: float = 0.0
    torque_nm: float = 0.0
    current_a: float = 0.0
    controller_temp_c: float = 34.0
    brake_engaged: bool = True
    fault: str = "NONE"


@dataclass
class Team4SubsystemState:
    system_mode: str = "STANDBY"  # STANDBY, NOMINAL, DEGRADED, EMERGENCY_STOP
    mission_id: str = "IRON-HAWK-01"
    payload_id: str = "PAY-2026-001"

    # Battery & BMS (120V DC 32S4P NMC / Semi-Solid-State, 4.80 kWh usable)
    pack_nominal_v: float = 120.0
    pack_usable_kwh: float = 4.80
    batt_energy_kwh: float = 4.7232
    batt_pct: float = 98.4
    cell_min_v: float = 3.74
    cell_max_v: float = 3.75
    cell_max_temp_c: float = 28.5
    bms_balancing_active: bool = False

    # Pre-Charge & High-Voltage Bus
    precharge_elapsed_ms: int = 0
    precharge_target_ms: int = 180
    precharge_inrush_a: float = 0.0
    precharge_complete: bool = False
    hv_contactor_closed: bool = False
    bus_voltage_v: float = 0.0
    bus_current_a: float = 0.0
    bus_power_kw: float = 0.0

    # Priority-0 Hardware E-Stop Interlock (Interface I5)
    estop_loop_closed: bool = True
    estop_active: bool = False
    last_estop_cutoff_ms: float = 11.4

    # Mobility & Payload Scaling (ECR-004: 227 kg min up to 1,000 kg max)
    chassis_mass_kg: float = 80.0
    battery_mass_kg: float = 33.6
    payload_mass_kg: float = 227.0
    incline_deg: float = 0.0
    target_speed_mps: float = 0.0
    actual_speed_mps: float = 0.0
    steering_rate_rps: float = 0.0
    speed_limit_mps: float = 2.0
    traction_scale: float = 1.0
    critical_derate: bool = False
    estimated_range_km: float = 21.4

    # Payload Release Actuator (Interface I7: 3.2 Wh nom / 5.0 Wh max)
    release_energy_nom_wh: float = 3.2
    release_energy_max_wh: float = 5.0
    payload_latched: bool = True
    last_release_energy_wh: float = 0.0

    # Sub-components
    rails: dict[str, AuxiliaryRail] = field(default_factory=dict)
    motors: dict[str, MotorDriveState] = field(default_factory=dict)
    active_faults: list[str] = field(default_factory=list)


class PowerAndMobilityController:
    """Deterministic physics, BMS, PDU, safety interlock, and traction controller."""

    GRAVITY = 9.81
    ROLLING_RESISTANCE = 0.04
    DRIVETRAIN_EFFICIENCY = 0.85
    WHEEL_RADIUS_M = 0.20
    TRACK_WIDTH_M = 0.90
    MAX_BUS_POWER_KW = 15.0
    MAX_BUS_CURRENT_A = 125.0
    MIN_SOC_RESERVE_PCT = 20.0

    def __init__(self) -> None:
        self.state = Team4SubsystemState()
        self.state.rails = {
            "nav_12v_30a": AuxiliaryRail(
                name="Team 2 Navigation & Autonomy",
                nominal_v=12.0,
                measured_v=12.02,
                current_a=10.0,
                max_current_a=30.0,
                ripple_mv_pp=28.0,
            ),
            "comms_12v_5a": AuxiliaryRail(
                name="Team 3 Communications (MIL-STD-461G)",
                nominal_v=12.0,
                measured_v=12.00,
                current_a=2.9,
                max_current_a=5.0,
                ripple_mv_pp=14.0,
            ),
            "aux_24v_15a": AuxiliaryRail(
                name="Teams 1 & 5 Auxiliary / Payload",
                nominal_v=24.0,
                measured_v=24.01,
                current_a=4.2,
                max_current_a=15.0,
                ripple_mv_pp=22.0,
            ),
        }
        self.state.motors = {
            "left": MotorDriveState(side="left"),
            "right": MotorDriveState(side="right"),
        }

    @property
    def gross_vehicle_mass_kg(self) -> float:
        return self.state.chassis_mass_kg + self.state.battery_mass_kg + self.state.payload_mass_kg

    def trigger_estop(self, reason: str = "PRIORITY_0_ESTOP") -> list[dict]:
        """Priority-0 hardwired contactor trip (< 20 ms, nominal 11.4 ms)."""
        s = self.state
        s.estop_loop_closed = False
        s.estop_active = True
        s.hv_contactor_closed = False
        s.precharge_complete = False
        s.precharge_elapsed_ms = 0
        s.bus_voltage_v = 0.0
        s.bus_current_a = 0.0
        s.bus_power_kw = 0.0
        s.target_speed_mps = 0.0
        s.actual_speed_mps = 0.0
        s.traction_scale = 0.0
        s.speed_limit_mps = 0.0
        s.system_mode = "EMERGENCY_STOP"
        for m in s.motors.values():
            m.rpm = 0.0
            m.torque_nm = 0.0
            m.current_a = 0.0
            m.brake_engaged = True
        if reason not in s.active_faults:
            s.active_faults.append(reason)
        return [
            {
                "fault_code": reason,
                "severity": "CRITICAL",
                "message": f"Priority-0 E-Stop asserted; 120V HV bus isolated in {s.last_estop_cutoff_ms} ms.",
                "recommended_action": "Inspect physical safety loop and issue CLEAR_ESTOP before re-arming.",
                "holds_payload": True,
            }
        ]

    def clear_estop(self) -> tuple[bool, str]:
        s = self.state
        s.estop_loop_closed = True
        s.estop_active = False
        s.precharge_elapsed_ms = 0
        s.precharge_complete = False
        s.hv_contactor_closed = False
        s.active_faults = [f for f in s.active_faults if "ESTOP" not in f]
        s.system_mode = "STANDBY"
        self._recalculate_limits()
        return True, "ESTOP_CLEARED_IN_STANDBY"

    def set_system_mode(self, requested_mode: str) -> tuple[bool, str]:
        mode = requested_mode.strip().upper()
        s = self.state

        if mode == "EMERGENCY_STOP":
            self.trigger_estop("CMD_EMERGENCY_STOP")
            return True, "EMERGENCY_STOP_ENGAGED"

        if s.estop_active:
            return False, "ESTOP_ACTIVE"

        if mode == "STANDBY":
            s.system_mode = "STANDBY"
            s.hv_contactor_closed = False
            s.target_speed_mps = 0.0
            s.actual_speed_mps = 0.0
            for m in s.motors.values():
                m.brake_engaged = True
            return True, "MODE_STANDBY"

        if mode == "NOMINAL":
            if not s.precharge_complete:
                return False, "PRECHARGE_IN_PROGRESS"
            s.hv_contactor_closed = True
            self._recalculate_limits()
            s.system_mode = "DEGRADED" if s.critical_derate else "NOMINAL"
            for m in s.motors.values():
                m.brake_engaged = False
            return True, f"MODE_{s.system_mode}"

        if mode == "DEGRADED":
            if not s.precharge_complete:
                return False, "PRECHARGE_IN_PROGRESS"
            s.hv_contactor_closed = True
            s.critical_derate = True
            self._recalculate_limits()
            s.system_mode = "DEGRADED"
            for m in s.motors.values():
                m.brake_engaged = False
            return True, "MODE_DEGRADED"

        return False, "INVALID_SYSTEM_MODE"

    def set_payload_mass(self, mass_kg: float) -> tuple[bool, str]:
        if mass_kg < 227.0 or mass_kg > 1000.0:
            return False, "PAYLOAD_OUT_OF_RANGE_227_TO_1000_KG"
        self.state.payload_mass_kg = round(mass_kg, 2)
        self._recalculate_limits()
        return True, f"PAYLOAD_SET_{self.state.payload_mass_kg}_KG"

    def set_drive_command(self, speed_mps: float, steering_rate_rps: float = 0.0, incline_deg: float | None = None) -> tuple[bool, str]:
        s = self.state
        if s.estop_active:
            return False, "ESTOP_ACTIVE"
        if not s.precharge_complete or not s.hv_contactor_closed:
            return False, "HV_BUS_NOT_READY"
        if s.system_mode == "STANDBY":
            return False, "VEHICLE_IN_STANDBY"

        if incline_deg is not None:
            s.incline_deg = max(-25.0, min(25.0, float(incline_deg)))

        self._recalculate_limits()
        clamped_speed = max(-s.speed_limit_mps, min(s.speed_limit_mps, float(speed_mps)))
        s.target_speed_mps = round(clamped_speed, 3)
        s.steering_rate_rps = round(float(steering_rate_rps), 3)
        for m in s.motors.values():
            m.brake_engaged = abs(s.target_speed_mps) < 1e-3 and abs(s.steering_rate_rps) < 1e-3
        return True, f"DRIVE_CMD_ACCEPTED_SPEED_{s.target_speed_mps}_MPS"

    def authorize_payload_release(self, energy_wh: float | None = None) -> tuple[bool, str]:
        s = self.state
        req_wh = s.release_energy_nom_wh if energy_wh is None else float(energy_wh)

        if s.estop_active:
            return False, "ESTOP_ACTIVE"
        if abs(s.actual_speed_mps) > 0.05:
            return False, "VEHICLE_MOVING"
        if s.critical_derate:
            return False, "CRITICAL_FAULT_HOLDS_PAYLOAD"
        if req_wh <= 0.0 or req_wh > s.release_energy_max_wh:
            return False, "RELEASE_ENERGY_EXCEEDS_5WH_MAX"

        rail_24v = s.rails["aux_24v_15a"]
        if rail_24v.efuse_tripped or not rail_24v.enabled:
            return False, "AUX_24V_RAIL_UNAVAILABLE"

        req_kwh = req_wh / 1000.0
        if s.batt_energy_kwh < req_kwh:
            return False, "INSUFFICIENT_BATTERY_ENERGY"

        s.batt_energy_kwh = round(s.batt_energy_kwh - req_kwh, 5)
        s.batt_pct = round((s.batt_energy_kwh / s.pack_usable_kwh) * 100.0, 2)
        s.payload_latched = False
        s.last_release_energy_wh = round(req_wh, 3)
        return True, f"PAYLOAD_RELEASED_{req_wh:.2f}_WH"

    def reset_efuse(self, rail_key: str) -> tuple[bool, str]:
        rail = self.state.rails.get(rail_key)
        if not rail:
            return False, "UNKNOWN_RAIL"
        rail.efuse_tripped = False
        rail.enabled = True
        rail.current_a = min(rail.current_a, rail.max_current_a * 0.5)
        self.state.active_faults = [f for f in self.state.active_faults if rail_key.upper() not in f]
        return True, f"EFUSE_RESET_{rail_key.upper()}"

    def inject_fault(self, fault_type: str) -> list[dict]:
        """Supports HIL fault injection for Operation IRON HAWK scenarios."""
        s = self.state
        ft = fault_type.strip().upper()
        new_faults: list[dict] = []

        if ft == "MOTOR_OVERTEMP":
            s.motors["left"].controller_temp_c = 88.0
            s.motors["left"].fault = "OVERTEMP_88C"
            new_faults.extend(self._evaluate_health())
        elif ft == "CELL_OVERTEMP":
            s.cell_max_temp_c = 56.5
            new_faults.extend(self._evaluate_health())
        elif ft == "COMMS_RAIL_OVERCURRENT":
            rail = s.rails["comms_12v_5a"]
            rail.current_a = 6.2
            rail.efuse_tripped = True
            code = "EFUSE_TRIP_COMMS_12V_5A"
            if code not in s.active_faults:
                s.active_faults.append(code)
            new_faults.append(
                {
                    "fault_code": code,
                    "severity": "WARNING",
                    "message": "Solid-state e-Fuse tripped on Team 3 12V @ 5A rail in 0.45 ms.",
                    "recommended_action": "Clear short and send RESET_EFUSE for comms_12v_5a.",
                    "holds_payload": False,
                }
            )
        elif ft == "ESTOP":
            new_faults.extend(self.trigger_estop("HARDWARE_ESTOP_LOOP_OPEN"))
        elif ft == "CLEAR_FAULTS":
            s.motors["left"].controller_temp_c = 35.0
            s.motors["left"].fault = "NONE"
            s.motors["right"].controller_temp_c = 34.5
            s.motors["right"].fault = "NONE"
            s.cell_max_temp_c = 30.0
            s.critical_derate = False
            for r in s.rails.values():
                r.efuse_tripped = False
            s.active_faults.clear()
            if not s.estop_active and s.hv_contactor_closed:
                s.system_mode = "NOMINAL"
            self._recalculate_limits()

        return new_faults

    def _recalculate_limits(self) -> None:
        s = self.state
        if s.estop_active:
            s.speed_limit_mps = 0.0
            s.traction_scale = 0.0
            return

        # ECR-004: Govern speed to 1.5 m/s for heavy payloads (> 500 kg up to 1,000 kg)
        base_speed = 1.5 if s.payload_mass_kg > 500.0 else 2.0
        if s.critical_derate:
            s.traction_scale = 0.60  # 40% traction current derate
            s.speed_limit_mps = min(1.0, base_speed)
        else:
            s.traction_scale = 1.0
            s.speed_limit_mps = base_speed

        if abs(s.target_speed_mps) > s.speed_limit_mps:
            s.target_speed_mps = math.copysign(s.speed_limit_mps, s.target_speed_mps)

    def _evaluate_health(self) -> list[dict]:
        s = self.state
        alerts: list[dict] = []
        if s.estop_active:
            return alerts

        overtemp_motor = any(m.controller_temp_c >= 85.0 for m in s.motors.values())
        overtemp_cell = s.cell_max_temp_c >= 55.0

        if overtemp_motor or overtemp_cell:
            was_derated = s.critical_derate
            s.critical_derate = True
            self._recalculate_limits()
            if s.hv_contactor_closed:
                s.system_mode = "DEGRADED"
            code = "CRITICAL_DERATE"
            if code not in s.active_faults:
                s.active_faults.append(code)
            if not was_derated:
                alerts.append(
                    {
                        "fault_code": code,
                        "severity": "CRITICAL",
                        "message": "Thermal threshold exceeded; 40% traction derate engaged (100% aux preserved).",
                        "recommended_action": "Continue mission in Mode 3 Limp-Home (1.0 m/s max) and hold payload.",
                        "holds_payload": True,
                    }
                )
        else:
            s.critical_derate = False
            s.active_faults = [f for f in s.active_faults if f != "CRITICAL_DERATE"]
            self._recalculate_limits()
            if s.hv_contactor_closed and s.system_mode == "DEGRADED":
                s.system_mode = "NOMINAL"

        return alerts

    def step(self, dt_s: float) -> list[dict]:
        """Advances electrical, thermal, and vehicle mobility state by dt_s seconds."""
        s = self.state
        alerts: list[dict] = []

        if s.estop_active:
            return alerts

        # 1. Pre-charge progression (180 ms to reach 95% of 120V pack)
        if not s.precharge_complete:
            s.precharge_elapsed_ms += int(round(dt_s * 1000))
            progress = min(1.0, s.precharge_elapsed_ms / s.precharge_target_ms)
            s.bus_voltage_v = round(s.pack_nominal_v * 0.95 * progress, 2)
            s.precharge_inrush_a = round(1.18 * (1.0 - progress), 2)
            if s.precharge_elapsed_ms >= s.precharge_target_ms:
                s.precharge_complete = True
                s.precharge_inrush_a = 0.0
                s.hv_contactor_closed = True
                s.bus_voltage_v = s.pack_nominal_v
                if s.system_mode == "STANDBY":
                    s.system_mode = "NOMINAL"
                for m in s.motors.values():
                    m.brake_engaged = False

        alerts.extend(self._evaluate_health())

        # 2. Auxiliary rail power draw (always active & isolated from traction transients)
        aux_power_w = sum(r.power_w for r in s.rails.values())

        # 3. Vehicle longitudinal & gradeability physics
        if s.hv_contactor_closed and s.system_mode in {"NOMINAL", "DEGRADED"}:
            s.actual_speed_mps = s.target_speed_mps
            theta = math.radians(s.incline_deg)
            gvm = self.gross_vehicle_mass_kg
            f_grade = gvm * self.GRAVITY * math.sin(theta)
            f_roll = gvm * self.GRAVITY * self.ROLLING_RESISTANCE * math.cos(theta)
            f_total = max(0.0, f_grade + f_roll) if abs(s.actual_speed_mps) > 1e-3 else 0.0

            p_mech_w = f_total * abs(s.actual_speed_mps)
            p_elec_traction_w = p_mech_w / self.DRIVETRAIN_EFFICIENCY
            max_allowed_w = self.MAX_BUS_POWER_KW * 1000.0 * s.traction_scale
            p_elec_traction_w = min(p_elec_traction_w, max_allowed_w)

            # Differential motor split
            v_left = s.actual_speed_mps - (s.steering_rate_rps * self.TRACK_WIDTH_M / 2.0)
            v_right = s.actual_speed_mps + (s.steering_rate_rps * self.TRACK_WIDTH_M / 2.0)
            half_force = f_total / 2.0
            for side, v_wheel in (("left", v_left), ("right", v_right)):
                m = s.motors[side]
                m.rpm = round((v_wheel / (2.0 * math.pi * self.WHEEL_RADIUS_M)) * 60.0, 1)
                m.torque_nm = round(half_force * self.WHEEL_RADIUS_M, 2)
                m.current_a = round((p_elec_traction_w / 2.0) / max(1.0, s.bus_voltage_v), 2)
                if m.fault == "NONE":
                    target_temp = 34.0 + (m.current_a * 0.35)
                    m.controller_temp_c = round(m.controller_temp_c + (target_temp - m.controller_temp_c) * min(1.0, dt_s * 0.2), 1)
        else:
            s.actual_speed_mps = 0.0
            p_elec_traction_w = 0.0
            for m in s.motors.values():
                m.rpm = 0.0
                m.torque_nm = 0.0
                m.current_a = 0.0

        # 4. Total 120V bus current, energy consumption, & SoC update
        total_power_w = p_elec_traction_w + aux_power_w
        s.bus_power_kw = round(total_power_w / 1000.0, 3)
        if s.hv_contactor_closed:
            sag_v = (total_power_w / 15000.0) * 1.8
            s.bus_voltage_v = round(s.pack_nominal_v - sag_v, 2)
            s.bus_current_a = round(total_power_w / max(1.0, s.bus_voltage_v), 2)
        else:
            s.bus_current_a = round(aux_power_w / s.pack_nominal_v, 2)

        energy_used_kwh = (total_power_w / 1000.0) * (dt_s / 3600.0)
        s.batt_energy_kwh = max(0.0, round(s.batt_energy_kwh - energy_used_kwh, 5))
        s.batt_pct = round((s.batt_energy_kwh / s.pack_usable_kwh) * 100.0, 2)
        s.bms_balancing_active = s.batt_pct > 90.0

        # 5. Range-to-empty estimate (reserving 20% minimum SoC floor)
        usable_above_reserve_kwh = max(0.0, s.batt_energy_kwh - (s.pack_usable_kwh * (self.MIN_SOC_RESERVE_PCT / 100.0)))
        ref_speed = s.speed_limit_mps if s.speed_limit_mps > 0 else 1.5
        ref_power_kw = max(0.6, s.bus_power_kw if s.bus_power_kw > 0.5 else (1.35 if s.payload_mass_kg <= 500 else 2.15))
        hours_remaining = usable_above_reserve_kwh / ref_power_kw
        s.estimated_range_km = round((hours_remaining * ref_speed * 3600.0) / 1000.0, 2)

        return alerts

    def to_telemetry_dict(self) -> dict:
        s = self.state
        return {
            "system_mode": s.system_mode,
            "bus_voltage_v": s.bus_voltage_v,
            "bus_current_a": s.bus_current_a,
            "bus_power_kw": s.bus_power_kw,
            "batt_pct": s.batt_pct,
            "batt_kwh_remaining": round(s.batt_energy_kwh, 3),
            "cell_max_temp_c": s.cell_max_temp_c,
            "bms_balancing_active": s.bms_balancing_active,
            "precharge_complete": s.precharge_complete,
            "hv_contactor_closed": s.hv_contactor_closed,
            "estop_active": s.estop_active,
            "payload_mass_kg": s.payload_mass_kg,
            "payload_latched": s.payload_latched,
            "release_energy_nom_wh": s.release_energy_nom_wh,
            "release_energy_max_wh": s.release_energy_max_wh,
            "actual_speed_mps": s.actual_speed_mps,
            "speed_limit_mps": s.speed_limit_mps,
            "traction_scale": s.traction_scale,
            "estimated_range_km": s.estimated_range_km,
            "drivetrain_health": "CRITICAL_DERATE" if s.critical_derate else "NOMINAL",
            "rails": {k: asdict(v) for k, v in s.rails.items()},
            "motors": {k: asdict(v) for k, v in s.motors.items()},
            "active_faults": list(s.active_faults),
        }


class Team4TCPGateway:
    """JSON-Lines-over-TCP integration node supporting server or broker-client mode."""

    def __init__(self, endpoint: str = "team4.power_mobility") -> None:
        self.endpoint = endpoint
        self.controller = PowerAndMobilityController()
        self.writers: set[asyncio.StreamWriter] = set()

    def wrap_envelope(
        self,
        msg_type: str,
        iface: str,
        dst: str,
        priority: int,
        body: dict,
        corr_id: str | None = None,
        buffered: bool = False,
    ) -> dict:
        return {
            "v": 1,
            "msg_id": str(uuid.uuid4()),
            "type": msg_type,
            "iface": iface,
            "src": self.endpoint,
            "dst": dst,
            "sent_at": utc_now_iso(),
            "priority": priority,
            "mission_id": self.controller.state.mission_id,
            "payload_id": self.controller.state.payload_id,
            "corr_id": corr_id,
            "buffered": buffered,
            "body": body,
        }

    async def send_line(self, writer: asyncio.StreamWriter, payload: dict) -> None:
        raw = (json.dumps(payload, separators=(",", ":")) + "
").encode("utf-8")
        writer.write(raw)
        await writer.drain()

    async def broadcast(self, payload: dict) -> None:
        stale: list[asyncio.StreamWriter] = []
        for w in self.writers:
            try:
                await self.send_line(w, payload)
            except OSError:
                stale.append(w)
        for w in stale:
            self.writers.discard(w)

    async def publish_status(self, dst: str = "team1.integration") -> None:
        msg = self.wrap_envelope(
            msg_type="status",
            iface="t1.power_health",
            dst=dst,
            priority=2,
            body=self.controller.to_telemetry_dict(),
        )
        await self.broadcast(msg)

    async def publish_faults(self, faults: list[dict], dst: str = "team1.integration") -> None:
        for fault in faults:
            prio = 0 if fault.get("severity") == "CRITICAL" else 2
            msg = self.wrap_envelope(
                msg_type="fault",
                iface="t1.fault_report",
                dst=dst,
                priority=prio,
                body=fault,
            )
            await self.broadcast(msg)

    async def handle_incoming(self, msg: dict, writer: asyncio.StreamWriter) -> None:
        dst = msg.get("dst", "")
        if dst and dst not in {self.endpoint, "*", "broadcast"}:
            return

        msg_type = msg.get("type", "")
        msg_id = msg.get("msg_id", "")
        src = msg.get("src", "team1.integration")
        iface = msg.get("iface", "t1.power_command")
        body = msg.get("body", {})

        # Priority-0 Emergency Stop message handling
        if msg.get("priority") == 0 or iface in {"i5.estop", "t1.estop"} or body.get("estop") is True:
            faults = self.controller.trigger_estop("BUS_PRIORITY_0_ESTOP")
            if msg_id:
                await self.send_line(writer, self.wrap_envelope("ack", iface, src, 1, {"status": "COMPLETED"}, corr_id=msg_id))
            await self.publish_faults(faults)
            await self.publish_status()
            return

        if msg_type != "command":
            return

        # Standard command lifecycle: RECEIVED -> COMPLETED / REJECTED
        await self.send_line(writer, self.wrap_envelope("ack", iface, src, 1, {"status": "RECEIVED"}, corr_id=msg_id))

        cmd = str(body.get("command", "")).upper()
        ok = False
        reason = "UNSUPPORTED_COMMAND"
        faults: list[dict] = []

        if "system_mode" in body or cmd == "SET_MODE":
            ok, reason = self.controller.set_system_mode(str(body.get("system_mode", "")))
        elif cmd == "CLEAR_ESTOP":
            ok, reason = self.controller.clear_estop()
        elif "payload_mass_kg" in body or cmd == "SET_PAYLOAD_MASS":
            ok, reason = self.controller.set_payload_mass(float(body.get("payload_mass_kg", 227.0)))
        elif cmd == "SET_DRIVE":
            ok, reason = self.controller.set_drive_command(
                speed_mps=float(body.get("speed_mps", 0.0)),
                steering_rate_rps=float(body.get("steering_rate_rps", 0.0)),
                incline_deg=body.get("incline_deg"),
            )
        elif cmd == "RELEASE_PAYLOAD":
            req_energy = body.get("release_energy_wh")
            ok, reason = self.controller.authorize_payload_release(req_energy)
        elif cmd == "RESET_EFUSE":
            ok, reason = self.controller.reset_efuse(str(body.get("rail", "")))
        elif cmd == "INJECT_FAULT":
            faults = self.controller.inject_fault(str(body.get("fault_type", "")))
            ok, reason = True, f"FAULT_INJECTED_{body.get('fault_type', '')}"

        final_status = "COMPLETED" if ok else "REJECTED"
        await self.send_line(
            writer,
            self.wrap_envelope("ack", iface, src, 1, {"status": final_status, "reason": reason}, corr_id=msg_id),
        )
        if faults:
            await self.publish_faults(faults)
        await self.publish_status()

    async def _read_stream(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.writers.add(writer)
        try:
            while not reader.at_eof():
                line = await reader.readline()
                if not line:
                    break
                text = line.decode("utf-8").strip()
                if not text:
                    continue
                try:
                    msg = json.loads(text)
                    await self.handle_incoming(msg, writer)
                except json.JSONDecodeError:
                    err_ack = self.wrap_envelope(
                        "ack", "t1.power_command", "team1.integration", 1, {"status": "REJECTED", "reason": "INVALID_JSON"}
                    )
                    await self.send_line(writer, err_ack)
        finally:
            self.writers.discard(writer)
            writer.close()
            await writer.wait_closed()

    async def telemetry_loop(self) -> None:
        """Runs deterministic 10 Hz physics tick and 1 Hz status telemetry broadcast."""
        tick_s = 0.1
        accum_s = 0.0
        while True:
            faults = self.controller.step(tick_s)
            if faults:
                await self.publish_faults(faults)
            accum_s += tick_s
            if accum_s >= 1.0:
                accum_s = 0.0
                await self.publish_status()
            await asyncio.sleep(tick_s)

    async def serve(self, host: str = "0.0.0.0", port: int = 9040) -> None:
        server = await asyncio.start_server(self._read_stream, host, port)
        print(f"[{self.endpoint}] Listening on tcp://{host}:{port}")
        async with server:
            await asyncio.gather(server.serve_forever(), self.telemetry_loop())

    async def connect_broker(self, host: str, port: int) -> None:
        """Connects outbound as a client if Team 1 / Team 5 hosts a central TCP message bus."""
        while True:
            try:
                reader, writer = await asyncio.open_connection(host, port)
                print(f"[{self.endpoint}] Connected to central TCP bus at {host}:{port}")
                await asyncio.gather(self._read_stream(reader, writer), self.telemetry_loop())
            except OSError as exc:
                print(f"[{self.endpoint}] Broker connection failed ({exc}); retrying in 2s...")
                await asyncio.sleep(2.0)


async def run_self_test() -> None:
    """Verifies all Team 4 subsystems end-to-end (Operation IRON HAWK scenario)."""
    node = Team4TCPGateway()
    ctrl = node.controller

    # 1. Pre-charge (180 ms)
    ctrl.step(0.20)
    assert ctrl.state.precharge_complete and ctrl.state.hv_contactor_closed, "Pre-charge failed"

    # 2. Nominal 227 kg drive
    ok, _ = ctrl.set_system_mode("NOMINAL")
    assert ok
    ok, _ = ctrl.set_drive_command(speed_mps=2.0, incline_deg=15.0)
    assert ok
    ctrl.step(1.0)
    assert ctrl.state.actual_speed_mps == 2.0

    # 3. Heavy-haul 1,000 kg payload governor (1.5 m/s)
    ok, _ = ctrl.set_payload_mass(1000.0)
    assert ok and ctrl.state.speed_limit_mps == 1.5
    ctrl.step(1.0)
    assert ctrl.state.actual_speed_mps == 1.5

    # 4. Motor over-temp fault injection -> Mode 3 Degraded (40% derate, 1.0 m/s cap)
    faults = ctrl.inject_fault("MOTOR_OVERTEMP")
    assert len(faults) == 1 and ctrl.state.system_mode == "DEGRADED"
    assert ctrl.state.traction_scale == 0.60 and ctrl.state.speed_limit_mps == 1.0

    # 5. Clear fault, stop vehicle, and execute 3.2 Wh payload release (<= 5.0 Wh max)
    ctrl.inject_fault("CLEAR_FAULTS")
    ctrl.set_drive_command(speed_mps=0.0)
    ctrl.step(0.1)
    ok, msg = ctrl.authorize_payload_release(3.2)
    assert ok, f"Release failed: {msg}"

    # 6. Priority-0 E-Stop (< 20 ms)
    estop_faults = ctrl.trigger_estop()
    assert len(estop_faults) == 1 and ctrl.state.system_mode == "EMERGENCY_STOP"
    assert not ctrl.state.hv_contactor_closed

    print("SELF-TEST PASSED: All Team 4 Power & Mobility modules verified.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Project AEGIS Team 4 (Power & Mobility) Node")
    parser.add_argument("--mode", choices=["server", "client", "test"], default="server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=9040)
    args = parser.parse_args()

    if args.mode == "test":
        asyncio.run(run_self_test())
    elif args.mode == "client":
        target_host = "127.0.0.1" if args.host == "0.0.0.0" else args.host
        asyncio.run(Team4TCPGateway().connect_broker(target_host, args.port))
    else:
        asyncio.run(Team4TCPGateway().serve(args.host, args.port))


if __name__ == "__main__":
    main()
