# move_stage.py
import time
import os
import sys
import subprocess
from datetime import datetime
from Xeryon import *
from stage_utils import safe_move, normalize_angle
from linear_act import LinearActuator

# Use absolute paths relative to this script's location
SCRIPT_DIR    = os.path.dirname(os.path.abspath(__file__))
COM_PORT      = "COM3"
BAUD_RATE     = 115200
COMMAND_FILE  = os.path.join(SCRIPT_DIR, "angle_cmd.txt")
DONE_FILE     = os.path.join(SCRIPT_DIR, "angle_done.txt")
LOG_FILE      = os.path.join(SCRIPT_DIR, "xrta_log.txt")
KILL_FILE     = os.path.join(SCRIPT_DIR, "kill_switch.txt")   # create this file to stop
HEIGHT_FILE   = os.path.join(SCRIPT_DIR, "actuator_height.txt")  # 0.0–1.0 fraction of UP travel

# Actuator instance (COM12, defaults from linear_act.py)
actuator = LinearActuator(port='COM7')


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def log_message(message: str):
    """Write message to log file with timestamp."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"{timestamp} - {message}\n"
    with open(LOG_FILE, "a") as f:
        f.write(log_entry)
    print(log_entry.strip())


def check_kill_switch() -> bool:
    """Return True if kill_switch.txt is present in the control directory."""
    return os.path.exists(KILL_FILE)


def run_recalibrate():
    """
    Run recalibrate.py in a fresh subprocess to perform a proper index search
    (findIndex) on the rotation stage.  This must be called BEFORE any move so
    that the encoder reference is valid.  The inline encoder check that was
    previously inside move_to_angle has been removed because it used the wrong
    command sequence and produced incorrect positioning.
    """
    log_message("Running recalibrate.py for stage index search…")
    recal_script = os.path.join(SCRIPT_DIR, "recalibrate.py")
    result = subprocess.run(
        [sys.executable, recal_script],
        capture_output=True,
        text=True,
        timeout=90
    )
    if result.stdout.strip():
        log_message(f"recalibrate stdout: {result.stdout.strip()}")
    if result.stderr.strip():
        log_message(f"recalibrate stderr: {result.stderr.strip()}")
    if result.returncode != 0:
        raise RuntimeError(
            f"recalibrate.py failed with exit code {result.returncode}"
        )
    log_message("Recalibration complete.")


def read_actuator_height() -> float:
    """
    Read the partial retraction fraction from actuator_height.txt.

    The file should contain a single floating-point value in the range 0.0–1.0:
      1.0  → actuator travels fully UP after rotation  (default, file absent)
      0.5  → actuator travels halfway UP  (half of RUN_TIME seconds)
      0.0  → actuator stays DOWN after rotation  (measure in contact)

    This allows the user to specify an air-gap height by positioning the
    actuator at an intermediate retraction level.

    Returns 1.0 if the file is absent, unreadable, or out of range.
    """
    if not os.path.exists(HEIGHT_FILE):
        return 1.0
    try:
        with open(HEIGHT_FILE, "r") as f:
            # Ignore comment lines starting with '#'
            raw = next(
                (ln.strip() for ln in f if ln.strip() and not ln.startswith("#")),
                None
            )
        if raw is None:
            return 1.0
        val = float(raw)
        val = max(0.0, min(1.0, val))
        log_message(f"Actuator height fraction loaded: {val:.3f}  (from {HEIGHT_FILE})")
        return val
    except Exception as e:
        log_message(f"Warning: Could not read actuator_height.txt ({e}). Defaulting to 1.0.")
        return 1.0


# ──────────────────────────────────────────────────────────────────────────────
# Core motion sequence
# ──────────────────────────────────────────────────────────────────────────────

def move_to_angle(target_angle: float, height_fraction: float = 1.0) -> float:
    """
    Full sequence for one target angle:
      1. Check kill switch (abort before any motion if active)
      2. Push actuator DOWN fully
      3. Check kill switch (abort before rotation if triggered after step 2)
      4. Rotate XRTA stage to target_angle  (recalibration already done in main)
      5. Check kill switch (keep actuator DOWN if triggered after rotation)
      6. Pull actuator UP by height_fraction of full travel
         height_fraction=1.0 → fully up; 0.5 → halfway; 0.0 → stay down
    Returns the positioning error in degrees.
    """
    try:
        # ── Kill switch guard ──────────────────────────────────────────────
        if check_kill_switch():
            raise RuntimeError("Kill switch active - aborting before move")

        # ── Step 1: Actuator down ──────────────────────────────────────────
        log_message("Pushing actuator DOWN before rotation")
        actuator.move(LinearActuator.DOWN)
        log_message("Actuator fully down")

        # ── Kill switch guard after down ───────────────────────────────────
        if check_kill_switch():
            log_message("Kill switch active - keeping actuator DOWN, aborting rotation")
            raise RuntimeError("Kill switch active after actuator down")

        # ── Step 2: Rotate stage ───────────────────────────────────────────
        log_message(f"Starting rotation to {target_angle}°")

        controller = Xeryon(COM_PORT, BAUD_RATE)
        axisX = controller.addAxis(Stage.XRTA, "X")
        controller.start()
        time.sleep(1)

        axisX.setUnits(Units.deg)

        current_pos = axisX.getDPOS()
        log_message(f"Current position: {current_pos}°")

        final = safe_move(axisX, target_angle)

        err = abs(normalize_angle(final) - normalize_angle(target_angle))
        log_message(f"Rotation completed. Final: {final}°, Error: {err:.4f}°")

        controller.stop()

        # ── Kill switch guard after rotation ───────────────────────────────
        if check_kill_switch():
            log_message("Kill switch active - keeping actuator DOWN after rotation")
            raise RuntimeError("Kill switch active after rotation")

        # ── Step 3: Actuator up (partial or full) ─────────────────────────
        if height_fraction <= 0.0:
            log_message("Height fraction = 0 - actuator remains DOWN (contact/no air-gap mode)")
        else:
            log_message(
                f"Pulling actuator UP (fraction={height_fraction:.3f} ->"
                f" {actuator.run_time * height_fraction:.2f}s of {actuator.run_time:.2f}s full travel)"
            )
            actuator.move(LinearActuator.UP, run_time_override=actuator.run_time * height_fraction)
            log_message("Actuator UP move complete")

        return err

    except Exception as e:
        log_message(f"Error during move_to_angle: {str(e)}")
        # On any failure drive actuator DOWN (safe/parked)
        try:
            log_message("Emergency: driving actuator DOWN")
            actuator.move(LinearActuator.DOWN)
        except Exception as act_err:
            log_message(f"Emergency DOWN failed: {str(act_err)}")
        raise


# ──────────────────────────────────────────────────────────────────────────────
# Entry point called by xrta_run.py / run_xrta.bat / OPUS
# ──────────────────────────────────────────────────────────────────────────────

def main():
    """File-based entry point for OPUS macros."""
    try:
        if not os.path.exists(COMMAND_FILE):
            raise FileNotFoundError(f"{COMMAND_FILE} not found")

        with open(COMMAND_FILE, "r") as f:
            targets = [float(line.strip()) for line in f if line.strip()]

        log_message(f"Command file read. Targets: {targets}")

        # ── Clear any stale kill switch from a previous aborted run ───────
        if check_kill_switch():
            log_message("WARNING: stale kill_switch.txt found at startup - removing it")
            os.remove(KILL_FILE)

        # ── Read partial height setting once for the whole run ─────────────
        height_fraction = read_actuator_height()

        # ── Actuator DOWN before calibration ──────────────────────────────
        # The stage must be pressed down during the index search so the
        # prism is in contact and the rotation axis is loaded correctly.
        log_message("Pushing actuator DOWN before recalibration")
        actuator.move(LinearActuator.DOWN)
        log_message("Actuator down - starting recalibration")

        # ── Recalibrate BEFORE any motion ──────────────────────────────────
        # recalibrate.py performs the correct findIndex() sequence.
        # The faulty inline encoder check (INDX=0 + sleep) has been removed.
        run_recalibrate()

        last_err = None

        for target in targets:
            # Per-angle kill switch check (between angles)
            if check_kill_switch():
                log_message("Kill switch detected - stopping measurement sequence")
                try:
                    actuator.move(LinearActuator.DOWN)
                    log_message("Actuator driven DOWN due to kill switch")
                except Exception:
                    pass
                # Write numeric sentinel >100 so XRTA_Rotation.mtx aborts cleanly
                # (a text string would convert to 0 in OPUS and look like success)
                with open(DONE_FILE, "w") as f:
                    f.write("999.0000")
                log_message("Done file written with kill-switch sentinel (999)")
                return

            last_err = move_to_angle(target, height_fraction)

        with open(DONE_FILE, "w") as f:
            f.write(f"{last_err:.4f}")

        log_message(f"Done file written with error: {last_err:.4f}°")

    except Exception as e:
        log_message(f"Fatal error: {str(e)}")
        # Write numeric sentinel >100 so XRTA_Rotation.mtx aborts cleanly.
        # (A text string converts to 0 in OPUS numeric context = false success)
        with open(DONE_FILE, "w") as f:
            f.write("999.0000")
        sys.exit(1)


if __name__ == "__main__":
    main()