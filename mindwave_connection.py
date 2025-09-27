"""
MindWave connection management module.
Handles COM port discovery, testing, connection, and configuration.
"""

import serial
import serial.tools.list_ports
import time
import yaml
import os
from typing import Dict, Optional, List

from mindwave_constants import *


def load_config() -> Dict:
    """Load configuration from YAML file."""
    try:
        if os.path.exists(DEFAULT_CONFIG_FILE):
            with open(DEFAULT_CONFIG_FILE, 'r') as f:
                return yaml.safe_load(f) or {}
    except Exception as e:
        print(f"Warning: Could not load config: {e}")
    return {}


def save_config(config: Dict) -> None:
    """Save configuration to YAML file."""
    try:
        with open(DEFAULT_CONFIG_FILE, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
    except Exception as e:
        print(f"Warning: Could not save config: {e}")


def get_last_port() -> Optional[str]:
    """Get the last successful COM port from config."""
    config = load_config()
    return config.get('last_successful_port')


def save_last_port(port: str) -> None:
    """Save successful COM port to config."""
    config = load_config()
    config['last_successful_port'] = port
    save_config(config)


class BluetoothConnection:
    """Handles COM port discovery, testing, and connection management."""
    
    def __init__(self, baudrate: int = DEFAULT_BAUDRATE):
        self.baudrate = baudrate
        self.serial_port = None
        self.current_port = None
    
    def find_ports(self) -> List[str]:
        """Discover available COM/serial ports."""
        try:
            ports = serial.tools.list_ports.comports()
            port_list = list(set([port.device for port in ports]))
            
            # On Linux, also check for common Bluetooth serial ports
            from mindwave_constants import is_linux_native
            if is_linux_native():
                import glob
                # Add common Linux Bluetooth serial device patterns
                bluetooth_ports = glob.glob('/dev/rfcomm*') + glob.glob('/dev/ttyUSB*')
                for bt_port in bluetooth_ports:
                    if bt_port not in port_list:
                        port_list.append(bt_port)
            
            return port_list
        except Exception as e:
            print(f"{ERROR_DISCOVERY}: {e}")
            return []
    
    def test_port(self, port: str, max_retries: int = MAX_RETRIES) -> bool:
        """Test if a COM port has MindWave data."""
        for attempt in range(max_retries):
            test_serial = None
            try:
                if attempt > 0:
                    print(f"    Retry {attempt + 1}/{max_retries} for {port}")
                
                print(f"    OPENING: Attempting to open {port}...")
                # Extended pause for Bluetooth SPP establishment
                if attempt == 0:
                    print(f"    WAITING: Allowing Bluetooth SPP to establish...")
                    time.sleep(2.0)  # Give Windows Bluetooth more time
                elif attempt == 1:
                    print(f"    WAITING: Extended recovery period...")
                    time.sleep(5.0)  # Even longer for second attempt
                
                # Check if port is actually ready for connection
                print(f"    CHECKING: Verifying {port} accessibility...")
                # Create Serial object without opening (avoid constructor hang)
                test_serial = serial.Serial()
                test_serial.port = port
                test_serial.baudrate = self.baudrate
                test_serial.parity = serial.PARITY_NONE
                test_serial.stopbits = serial.STOPBITS_ONE
                test_serial.bytesize = serial.EIGHTBITS
                test_serial.timeout = CONNECTION_TIMEOUT
                
                # Open port explicitly with timeout handling
                test_serial.open()
                print(f"    OPENED: Successfully opened {port}")
                
                print(f"    Connected to {port}, checking for sync...")
                time.sleep(CONNECTION_TIMEOUT)
                test_serial.reset_input_buffer()
                
                start_time = time.time()
                sync_found = False
                bytes_read = 0
                
                # Debug: Check if constants are imported correctly
                print(f"    DEBUG: READ_BUFFER_SIZE={READ_BUFFER_SIZE}, SCAN_TIME_LIMIT={SCAN_TIME_LIMIT}")
                
                while time.time() - start_time < SCAN_TIME_LIMIT and not sync_found:
                    data = test_serial.read(READ_BUFFER_SIZE)
                    if data:
                        bytes_read += len(data)
                        print(f"    DEBUG: Read {len(data)} bytes: {data.hex()}")
                        for i in range(len(data) - 1):
                            if data[i] == SYNC_BYTE and data[i+1] == SYNC_BYTE:
                                sync_found = True
                                break
                    else:
                        print(f"    DEBUG: No data received on read()")
                    time.sleep(SHORT_SLEEP)
                
                print(f"    {port}: Read {bytes_read} bytes, sync found: {sync_found}")
                
                if sync_found:
                    return True
                elif attempt == max_retries - 1:
                    print(f"    {port}: No MindWave sync pattern found")
                    
            except (OSError, serial.SerialException) as e:
                error_msg = str(e).lower()
                print(f"    SERIAL ERROR: {type(e).__name__}: {e}")
                if "semaphore timeout" in error_msg or "timeout" in error_msg:
                    if attempt < max_retries - 1:
                        # Progressive delay for Bluetooth stability
                        delay = BLUETOOTH_RETRY_DELAY * (attempt + 1)
                        print(f"    {port}: Bluetooth timeout on attempt {attempt + 1}, waiting {delay}s before retry...")
                        time.sleep(delay)
                        continue
                    else:
                        print(f"    {port}: Bluetooth timeout after {max_retries} attempts")
                        break
                elif "no process is on the other end" in error_msg:
                    print(f"    {port}: Device not ready")
                    break
                elif "access is denied" in error_msg:
                    print(f"    {port}: Access denied (port in use)")
                    break
                else:
                    if attempt < max_retries - 1:
                        print(f"    {port}: Error on attempt {attempt + 1}: {type(e).__name__}, waiting {BLUETOOTH_RETRY_DELAY}s...")
                        time.sleep(BLUETOOTH_RETRY_DELAY)
                        continue
                    else:
                        print(f"    {port}: Failed after {max_retries} attempts: {e}")
                        break
                        
            except Exception as e:
                print(f"    {port}: Unexpected error: {e}")
                break
            finally:
                if test_serial and test_serial.is_open:
                    try:
                        test_serial.close()
                        time.sleep(BLUETOOTH_RECOVERY_DELAY)  # Proper Bluetooth recovery delay
                    except:
                        pass
                        
        return False
    
    def auto_detect_port(self) -> Optional[str]:
        """Auto-detect MindWave COM port with proper retry strategy."""
        from mindwave_constants import get_platform_info, is_wsl, is_windows, is_linux_native
        
        platform = get_platform_info()
        print(f"{STATUS_SCANNING} (Platform: {platform})")
        
        ports = self.find_ports()
        
        if not ports:
            if is_wsl():
                print("No COM ports found. WSL detected - COM ports not accessible.")
                print("Please run this application on Windows host OS for hardware access.")
            elif is_linux_native():
                print("No serial ports found. On Linux, MindWave devices may appear as /dev/ttyUSB* or /dev/rfcomm*")
                print("Ensure device is paired and connected via Bluetooth.")
            else:  # Windows or other
                print(ERROR_NO_PORTS)
            return None
            
        print(f"Found COM ports: {ports}")
        last_port = get_last_port()
        
        # Run 2 full detection cycles
        for cycle in range(2):
            print(f"Detection cycle {cycle + 1}/2")
            
            if cycle > 0:
                print(f"Waiting {PORT_CYCLE_DELAY}s for Bluetooth recovery before cycle {cycle + 1}...")
                time.sleep(PORT_CYCLE_DELAY)
            
            # Step 1: Try last successful port 3 times
            if last_port and last_port in ports:
                print(f"Trying last successful port {last_port} (3 attempts)...")
                if self.test_port(last_port, max_retries=LAST_PORT_RETRIES):
                    print(f"✓ MindWave detected on {last_port} (cached)")
                    return last_port
            
            # Step 2: Try all other ports 1 time each
            other_ports = [port for port in ports if port != last_port]
            for port in other_ports:
                print(f"Testing {port} (1 attempt)...")
                if self.test_port(port, max_retries=1):
                    print(f"✓ MindWave detected on {port}")
                    return port
        
        print("Could not auto-detect MindWave after 2 full detection cycles.")
        return None
    
    def connect_with_cancel(self, cancel_event, status_callback=None) -> bool:
        """Connect to MindWave headset with cancellation support and progress updates."""
        if status_callback:
            status_callback("Scanning ports...")
        
        # Check for cancellation before starting
        if cancel_event.is_set():
            return False
            
        detected_port = self.auto_detect_port_with_cancel(cancel_event, status_callback)
        if not detected_port or cancel_event.is_set():
            return False
            
        if status_callback:
            status_callback(f"Connecting to {detected_port}...")
            
        # Connect with existing logic but check for cancellation
        return self.connect(detected_port)
    
    def auto_detect_port_with_cancel(self, cancel_event, status_callback=None):
        """Auto-detect with cancellation support and faster timeouts."""
        from mindwave_constants import get_platform_info, is_wsl, is_windows, is_linux_native
        
        platform = get_platform_info()
        print(f"AUTO-DETECT: Starting port detection on {platform}")
        if status_callback:
            status_callback(f"Scanning ports... (Platform: {platform})")
        
        print("AUTO-DETECT: Discovering available ports...")
        ports = self.find_ports()
        print(f"AUTO-DETECT: Found {len(ports)} ports: {ports}")
        
        if not ports:
            if is_wsl():
                if status_callback:
                    status_callback("No COM ports (WSL detected)")
            elif is_linux_native():
                if status_callback:
                    status_callback("No serial ports found")
            return None
            
        if status_callback:
            status_callback(f"Found {len(ports)} ports")
        last_port = get_last_port()
        
        # Fast detection with cancellation checks
        for cycle in range(2):
            if cancel_event.is_set():
                return None
                
            if status_callback:
                status_callback(f"Detection cycle {cycle + 1}/2")
            
            if cycle > 0:
                if status_callback:
                    status_callback("Waiting for Bluetooth recovery...")
                for i in range(20):  # 2 second delay with 0.1s checks
                    if cancel_event.is_set():
                        return None
                    time.sleep(0.1)
            
            # Try last successful port first
            if last_port and last_port in ports:
                if cancel_event.is_set():
                    return None
                print(f"AUTO-DETECT: Testing cached port {last_port} (2 attempts)")
                if status_callback:
                    status_callback(f"Testing cached port {last_port}...")
                if self.test_port_fast(last_port, 2, cancel_event):  # 2 attempts for cached
                    print(f"AUTO-DETECT: ✓ Cached port {last_port} works!")
                    return last_port
                print(f"AUTO-DETECT: ✗ Cached port {last_port} failed")
            
            # Try other ports
            other_ports = [port for port in ports if port != last_port]
            for i, port in enumerate(other_ports):
                if cancel_event.is_set():
                    return None
                print(f"AUTO-DETECT: Testing {port}... ({i+1}/{len(other_ports)})")
                if status_callback:
                    status_callback(f"Testing {port}... ({i+1}/{len(other_ports)})")
                if self.test_port_fast(port, 1, cancel_event):  # 1 attempt for others
                    print(f"AUTO-DETECT: ✓ Port {port} works!")
                    return port
                print(f"AUTO-DETECT: ✗ Port {port} failed")
        
        if status_callback:
            status_callback("Connection failed after all attempts")
        return None
    
    def test_port_fast(self, port: str, max_retries: int, cancel_event) -> bool:
        """Fast port testing with cancellation support."""
        for attempt in range(max_retries):
            if cancel_event.is_set():
                return False
                
            test_serial = None
            try:
                # Create Serial object without opening (avoid constructor hang)
                test_serial = serial.Serial()
                test_serial.port = port
                test_serial.baudrate = self.baudrate
                test_serial.parity = serial.PARITY_NONE
                test_serial.stopbits = serial.STOPBITS_ONE
                test_serial.bytesize = serial.EIGHTBITS
                test_serial.timeout = 0.3  # Faster timeout
                
                # Open port explicitly
                test_serial.open()
                
                # Shorter stabilization time
                time.sleep(0.3)
                test_serial.reset_input_buffer()
                
                start_time = time.time()
                sync_found = False
                bytes_read = 0
                
                # Shorter scan time but check for cancellation
                while time.time() - start_time < 1.0 and not sync_found and not cancel_event.is_set():
                    data = test_serial.read(READ_BUFFER_SIZE)
                    if data:
                        bytes_read += len(data)
                        for i in range(len(data) - 1):
                            if data[i] == SYNC_BYTE and data[i+1] == SYNC_BYTE:
                                sync_found = True
                                break
                    time.sleep(0.02)  # Faster checking
                
                if sync_found:
                    return True
                    
            except (OSError, serial.SerialException) as e:
                error_msg = str(e).lower()
                if "access is denied" in error_msg:
                    break  # Don't retry access denied
                if attempt < max_retries - 1:
                    time.sleep(0.5)  # Shorter retry delay
            except Exception:
                break
            finally:
                if test_serial and test_serial.is_open:
                    try:
                        test_serial.close()
                        time.sleep(0.1)  # Short recovery
                    except:
                        pass
                        
        return False
    
    def connect(self, com_port: str = None) -> bool:
        """Connect to MindWave headset with retry support."""
        if com_port:
            self.current_port = com_port
        else:
            self.current_port = self.auto_detect_port()
            if not self.current_port:
                return False
        
        # Try connecting with retries
        for attempt in range(CONNECTION_RETRIES):
            try:
                if attempt > 0:
                    print(f"Connection attempt {attempt + 1}/{CONNECTION_RETRIES} for {self.current_port}...")
                    time.sleep(BLUETOOTH_RETRY_DELAY * attempt)  # Progressive Bluetooth delay
                
                # Create Serial object without opening (Windows Bluetooth fix)
                self.serial_port = serial.Serial()
                self.serial_port.port = self.current_port
                self.serial_port.baudrate = self.baudrate
                self.serial_port.parity = serial.PARITY_NONE
                self.serial_port.stopbits = serial.STOPBITS_ONE
                self.serial_port.bytesize = serial.EIGHTBITS
                self.serial_port.timeout = SERIAL_TIMEOUT
                
                # Open port explicitly
                self.serial_port.open()
                
                if attempt == 0:
                    print(f"Connecting to {self.current_port}...")
                time.sleep(STABILIZATION_DELAY)
                
                self.serial_port.reset_input_buffer()
                test_data = self.serial_port.read(1)
                
                print(f"✓ Connected to {self.current_port}")
                save_last_port(self.current_port)
                return True
                
            except (OSError, serial.SerialException) as e:
                if "semaphore timeout" in str(e).lower():
                    if attempt < CONNECTION_RETRIES - 1:
                        print(f"  Bluetooth timeout on attempt {attempt + 1}, retrying...")
                    else:
                        print(f"Connection failed: Bluetooth timeout after {CONNECTION_RETRIES} attempts.")
                elif "Access is denied" in str(e):
                    print(f"Connection failed: Port {self.current_port} is in use by another application.")
                    break  # Don't retry access denied
                else:
                    if attempt < CONNECTION_RETRIES - 1:
                        print(f"  Connection error on attempt {attempt + 1}: {e}")
                    else:
                        print(f"Connection failed after {CONNECTION_RETRIES} attempts: {e}")
                        
                # Close failed connection before retry
                if self.serial_port and self.serial_port.is_open:
                    try:
                        self.serial_port.close()
                        time.sleep(BLUETOOTH_RECOVERY_DELAY)  # Allow Bluetooth stack to recover
                    except:
                        pass
                    
            except Exception as e:
                if attempt < CONNECTION_RETRIES - 1:
                    print(f"  Unexpected error on attempt {attempt + 1}: {e}")
                else:
                    print(f"Connection failed after {CONNECTION_RETRIES} attempts: {e}")
                    
                # Close failed connection before retry
                if self.serial_port and self.serial_port.is_open:
                    try:
                        self.serial_port.close()
                        time.sleep(BLUETOOTH_RECOVERY_DELAY)  # Allow Bluetooth stack to recover
                    except:
                        pass
                        
        return False
    
    def read_data(self, size: int = 1) -> bytes:
        """Read data from serial port."""
        if self.serial_port and self.serial_port.is_open:
            return self.serial_port.read(size)
        return b''
    
    def is_connected(self) -> bool:
        """Check if connected to device."""
        return self.serial_port and self.serial_port.is_open
    
    def reset_buffer(self) -> None:
        """Clear input buffer."""
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.reset_input_buffer()
    
    def close(self) -> None:
        """Close serial connection."""
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        print(STATUS_DISCONNECTED)

