# stage_utils.py
import time as t
from Xeryon import *
import math

# Stage specs (used to estimate how long motion can take)
MIN_SPEED = 0.012   # deg/sec
MAX_SPEED = 12      # deg/sec
MIN_MOVE_TIME = 2
MAX_MOVE_TIME = 25


def normalize_angle(angle):
    angle = angle % 360
    if angle > 180:
        angle -= 360
    return angle


def safe_move(axis, target_deg, move_time=None):
    """
    Move the rotation stage to a target angle and actively verify
    that it settles exactly at the commanded position.

    Returns the final measured angle.
    """

    current = normalize_angle(axis.getEPOS())
    target = normalize_angle(target_deg)

    diff = target - current
    if diff > 180: diff -= 360
    if diff < -180: diff += 360

    print(f"Moving to {target_deg}°...")
    print(f"  Current: {current:.2f}°, Shortest path: {diff:.2f}°")

    dist = abs(diff)

    # Estimate how long motion *should* take
    if move_time is None:
        move_time = min(max(dist / MAX_SPEED, MIN_MOVE_TIME), MAX_MOVE_TIME)

    # Command motion in encoder units
    encoder_pos = int(axis.convertUnitsToEncoder(target_deg, Units.deg))
    axis.sendCommand(f"DPOS={encoder_pos}")

    start = t.time()
    last_pos = normalize_angle(axis.getEPOS())

    # --- Main motion loop ---
    while t.time() - start < move_time:
        t.sleep(0.05)
        pos = normalize_angle(axis.getEPOS())
        err = abs(normalize_angle(target_deg) - pos)

        # Print roughly once per second
        if int(t.time() - start) != int(t.time() - start - 0.05):
            print(f"    Time: {t.time()-start:.1f}s, Current: {pos:.2f}°, Error: {err:.2f}°")

        # If motion essentially stopped, stop checking
        if abs(pos - last_pos) < 0.01:
            break

        last_pos = pos

    # --- Fine correction loop ---
    max_corrections = 50
    corrections = 0
    
    # When the stage finishes its main move, we check:
    # final_err = | target_angle − encoder_angle |
    final_err = abs(normalize_angle(target_deg) -
                    normalize_angle(axis.getEPOS()))

    while final_err > 0.001 and corrections < max_corrections:
        print(f"Off by {final_err:.3f}°. Performing fine correction...")
        axis.sendCommand(f"DPOS={encoder_pos}")
        t.sleep(0.5)
        
        final_err = abs(normalize_angle(target_deg) -
                        normalize_angle(axis.getEPOS()))
        corrections += 1

    final = normalize_angle(axis.getEPOS())
    print(f"  Final: {final:.3f}°, Error: {final - target:.3f}°\n")

    return final
