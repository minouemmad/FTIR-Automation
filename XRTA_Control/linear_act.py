import serial
import time

# ======== USER SETTINGS ========
SPEED = 100
RUN_TIME = 5.0
IN1_PIN = 3
IN2_PIN = 5
PWM_PIN = 11
# ================================

def _constrain(value, min_val, max_val):
    return max(min_val, min(max_val, value))

def _map_value(value, in_min, in_max, out_min, out_max):
    return int((value - in_min) * (out_max - out_min) / (in_max - in_min) + out_min)

class LinearActuator:
    DOWN = 1
    UP = 0

    def __init__(self, port='COM12', baud=9600, speed=SPEED, run_time=RUN_TIME,
                 in1_pin=IN1_PIN, in2_pin=IN2_PIN, pwm_pin=PWM_PIN):
        self.port = port
        self.baud = baud
        self.speed = speed
        self.run_time = run_time
        self.in1_pin = in1_pin
        self.in2_pin = in2_pin
        self.pwm_pin = pwm_pin
        self.ser = None
        self._connected = False

    def _ensure_connected(self):
        """Ensure we have an open connection, connect if needed"""
        if not self._connected or not self.ser or not self.ser.is_open:
            print("Connecting to actuator...")
            if not self.connect():
                raise Exception("Failed to connect to actuator")
        return True

    def _send_command(self, command):
        """Write a command and read back the Arduino's acknowledgment."""
        self._ensure_connected()
        
        self.ser.reset_input_buffer()
        self.ser.write((command + '\n').encode())
        time.sleep(0.1)
        
        response = ""
        start_time = time.time()
        while time.time() - start_time < 1.0:
            if self.ser.in_waiting > 0:
                response = self.ser.readline().decode(errors='replace').strip()
                break
            time.sleep(0.01)
            
        if response:
            print(f"  → {command} → {response}")
        else:
            print(f"  ⚠ No response to: {command}")
        return response

    def connect(self):
        """Connect to Arduino and verify communication"""
        try:
            if self.ser and self.ser.is_open:
                return True  # Already connected
                
            print(f"Connecting to {self.port}...")
            self.ser = serial.Serial(self.port, self.baud, timeout=2)
            time.sleep(2)
            
            if self.ser.in_waiting > 0:
                banner = self.ser.readline().decode(errors='replace').strip()
                print(f"Boot message: '{banner}'")
            
            response = self._send_command("DIGITAL:13:LOW")
            if "OK" in response:
                print("✅ Arduino is responding correctly!")
                self._connected = True
                return True
            else:
                print("⚠ Arduino not responding to commands")
                return False
                
        except serial.SerialException as e:
            print(f"❌ Serial error: {e}")
            return False

    def move(self, direction: int, run_time_override: float = None):
        """Move the actuator. direction: 1=DOWN, 0=UP"""
        if direction not in (0, 1):
            raise ValueError(f"direction must be 1 (DOWN) or 0 (UP), got {direction}")

        self._ensure_connected()
        
        actual_run_time = self.run_time if run_time_override is None else float(run_time_override)
        if actual_run_time <= 0:
            print(f"run_time={actual_run_time:.3f}s - no motion.")
            return

        label = "DOWN (forward)" if direction == self.UP else "UP (reverse)"
        print(f"\n▶ Moving: {label} for {actual_run_time:.3f}s at speed {self.speed}%")

        try:
            # Stop motor
            print("  Stopping motor...")
            self._send_command(f"ANALOG:{self.pwm_pin}:0")
            self._send_command(f"DIGITAL:{self.in1_pin}:LOW")
            self._send_command(f"DIGITAL:{self.in2_pin}:LOW")
            time.sleep(0.1)

            # Set direction
            print(f"  Setting direction: {label}")
            if direction == self.DOWN:
                self._send_command(f"DIGITAL:{self.in1_pin}:LOW")
                self._send_command(f"DIGITAL:{self.in2_pin}:HIGH")
            else:
                self._send_command(f"DIGITAL:{self.in1_pin}:HIGH")
                self._send_command(f"DIGITAL:{self.in2_pin}:LOW")

            # Set speed
            clamped_speed = _constrain(self.speed, 0, 100)
            pwm_value = _map_value(clamped_speed, 0, 100, 0, 255)
            print(f"  Setting PWM: {pwm_value}")
            self._send_command(f"ANALOG:{self.pwm_pin}:{pwm_value}")

            # Run
            print(f"  Running for {actual_run_time:.3f}s...")
            time.sleep(actual_run_time)

            # Stop
            print("  Stopping...")
            self._send_command(f"ANALOG:{self.pwm_pin}:0")
            self._send_command(f"DIGITAL:{self.in1_pin}:LOW")
            self._send_command(f"DIGITAL:{self.in2_pin}:LOW")
            print("✅ Movement complete")

        except Exception as e:
            print(f"❌ Error: {e}")
            raise

    def close(self):
        """Close serial connection"""
        if self.ser and self.ser.is_open:
            self.ser.close()
            self._connected = False
            print("Connection closed")