"""
MindWave constants module.
Contains all protocol constants, timeouts, and configuration values.
"""

# ThinkGear Protocol Constants
SYNC_BYTE = 0xAA
EXCODE_BYTE = 0x55

# Data Type Codes  
POOR_SIGNAL = 0x02
HEART_RATE = 0x03
ATTENTION = 0x04
MEDITATION = 0x05
RAW_WAVE_8BIT = 0x06
RAW_MARKER = 0x07
RAW_WAVE_16BIT = 0x80
EEG_POWERS = 0x83

# Protocol Limits
MAX_PAYLOAD_LENGTH = 169
EEG_BAND_COUNT = 8
BYTES_PER_EEG_BAND = 3
EEG_DATA_SIZE = 24

# EEG Frequency Bands (in order)
EEG_BANDS = ['delta', 'theta', 'low_alpha', 'high_alpha', 
             'low_beta', 'high_beta', 'low_gamma', 'mid_gamma']

# EEG Frequency Ranges (Hz)
EEG_FREQUENCIES = {
    'delta': (0.5, 2.75),
    'theta': (3.5, 6.75), 
    'low_alpha': (7.5, 9.25),
    'high_alpha': (10.0, 11.75),
    'low_beta': (13.0, 16.75),
    'high_beta': (18.0, 29.75),
    'low_gamma': (31.0, 39.75),
    'mid_gamma': (41.0, 49.75)
}

# Connection Constants
DEFAULT_BAUDRATE = 57600
MAX_RETRIES = 2
LAST_PORT_RETRIES = 3
CONNECTION_RETRIES = 3
CONNECTION_TIMEOUT = 0.5
SERIAL_TIMEOUT = 1
SCAN_TIME_LIMIT = 1.5
STABILIZATION_DELAY = 2.0
READ_BUFFER_SIZE = 5
SHORT_SLEEP = 0.05
RETRY_DELAY = 0.3
BLUETOOTH_RETRY_DELAY = 3.0
BLUETOOTH_RECOVERY_DELAY = 2.0
PORT_CYCLE_DELAY = 3.0
NO_DATA_TIMEOUT = 5.0
PARSER_SLEEP = 0.1
THREAD_JOIN_TIMEOUT = 2.0

# Signal Quality Thresholds
SIGNAL_GOOD_THRESHOLD = 50
SIGNAL_FAIR_THRESHOLD = 200

# UI Constants
PROGRESS_BAR_SEGMENTS = 20
SUMMARY_INTERVAL = 5.0
DEFAULT_CONFIG_FILE = "config.yaml"

# Modern UI Theme Colors
class ModernTheme:
    # Main colors
    BACKGROUND = '#1e1e1e'           # Dark charcoal
    SURFACE = '#2b2b2b'              # Card background
    PRIMARY = '#007acc'              # Accent blue
    SECONDARY = '#4a9eff'            # Light blue
    SUCCESS = '#4caf50'              # Green
    WARNING = '#ff9800'              # Orange  
    DANGER = '#f44336'               # Red
    
    # Text colors
    TEXT_PRIMARY = '#ffffff'         # White
    TEXT_SECONDARY = '#b3b3b3'       # Light gray
    TEXT_MUTED = '#808080'           # Gray
    
    # Chart colors
    ATTENTION_COLOR = '#00d4aa'      # Teal
    MEDITATION_COLOR = '#6c5ce7'     # Purple
    SIGNAL_GOOD = '#4caf50'          # Green
    SIGNAL_FAIR = '#ff9800'          # Orange
    SIGNAL_POOR = '#f44336'          # Red
    
    # Gradient colors
    GRADIENT_START = '#667eea'       # Blue gradient start
    GRADIENT_END = '#764ba2'         # Purple gradient end

# EEG Visualization Colors (modern palette)
EEG_COLORS = ['#e74c3c', '#f39c12', '#f1c40f', '#2ecc71', '#3498db', '#9b59b6', '#e91e63', '#fd79a8']

# Typography
class FontConfig:
    FAMILY_PRIMARY = 'Segoe UI, SF Pro Display, Roboto, Arial'
    FAMILY_MONOSPACE = 'Consolas, Monaco, monospace'
    SIZE_HEADER = 16
    SIZE_NORMAL = 12
    SIZE_SMALL = 10
    WEIGHT_BOLD = 'bold'
    WEIGHT_NORMAL = 'normal'

# Platform Detection
import platform
from typing import List

def is_wsl() -> bool:
    """Detect if running under WSL (Windows Subsystem for Linux)."""
    try:
        with open('/proc/version', 'r') as f:
            return 'microsoft' in f.read().lower()
    except:
        return False

def is_windows() -> bool:
    """Detect if running on Windows."""
    return platform.system() == 'Windows'

def is_linux_native() -> bool:
    """Detect if running on native Linux (not WSL)."""
    return platform.system() == 'Linux' and not is_wsl()

def get_platform_info() -> str:
    """Get platform information string."""
    if is_windows():
        return "Windows"
    elif is_wsl():
        return "WSL"
    elif is_linux_native():
        return "Linux"
    else:
        return platform.system()

# Display Messages
def get_app_title() -> str:
    """Get platform-appropriate app title."""
    platform = get_platform_info()
    return f"MindWave Mobile 2 Application ({platform})"

APP_SEPARATOR = "=" * 50

# Error Messages
ERROR_NO_PORTS = "No COM ports found."
ERROR_CONNECTION_FAILED = "Failed to connect to MindWave headset"
ERROR_NOT_CONNECTED = "Not connected to headset"
ERROR_DISCOVERY = "Error discovering ports"

# Success Messages  
SUCCESS_CONNECTED = "✓ Connected to"
SUCCESS_DETECTED = "✓ MindWave detected on"
SUCCESS_DETECTION_CACHED = "✓ MindWave detected on {} (cached)"

# Status Messages
STATUS_SCANNING = "Scanning for MindWave Mobile 2..."
STATUS_CONNECTING = "Connecting to {}..."
STATUS_DATA_STARTED = "Data collection started..."
STATUS_STOPPING = "Stopping application..."
STATUS_DISCONNECTED = "Disconnected"
STATUS_NO_DATA = "No data received - headset may be sleeping"

# Troubleshooting Messages
TROUBLESHOOT_HEADER = "Troubleshooting:"

def get_troubleshoot_steps() -> List[str]:
    """Get platform-specific troubleshooting steps."""
    if is_windows():
        return [
            "1. Ensure headset is ON (blue light blinking)",
            "2. Pair in Windows Bluetooth settings", 
            "3. Enable 'Serial Port (SPP)' service",
            "4. Try specific port: headset.connect('COM5')"
        ]
    elif is_linux_native():
        return [
            "1. Ensure headset is ON (blue light blinking)",
            "2. Pair device: bluetoothctl -> pair XX:XX:XX:XX:XX:XX",
            "3. Create serial connection: sudo rfcomm bind 0 XX:XX:XX:XX:XX:XX",
            "4. Try specific port: headset.connect('/dev/rfcomm0')"
        ]
    else:  # WSL
        return [
            "1. WSL detected - hardware access limited",
            "2. Run application on Windows host OS instead",
            "3. Or use GUI mode for interface testing"
        ]