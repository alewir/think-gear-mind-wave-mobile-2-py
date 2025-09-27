# MindWave Mobile 2 Application

A modern Python application for connecting to and visualizing data from NeuroSky MindWave Mobile 2 EEG headsets.

## Features

- **Real-time Brain Wave Visualization**: Live charts showing attention and meditation levels
- **EEG Frequency Band Monitoring**: Visual progress bars for 8 EEG frequency bands (Delta, Theta, Alpha, Beta, Gamma)
- **Modern GUI Interface**: Dark theme dashboard with responsive design
- **Console Mode**: Text-based interface for headless operation
- **Cross-platform Support**: Windows, Linux, and WSL compatibility
- **Automatic Device Detection**: Smart Bluetooth COM port discovery
- **Connection Management**: Robust connection handling with retry logic

## Requirements

- Python 3.7+
- NeuroSky MindWave Mobile 2 EEG headset
- Windows (with Bluetooth), Linux, or WSL environment

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd mindwave-mobile-2
   ```

2. **Install dependencies**:
   ```bash
   pip install pyserial pyyaml matplotlib tkinter
   ```

3. **Pair your MindWave headset**:
   - Windows: Use Bluetooth settings to pair the device
   - Linux: Use `bluetoothctl` to pair and connect

## Usage

### GUI Mode (Recommended)
```bash
python main.py --ui gui
```

### Console Mode
```bash
python main.py --ui console
```

### Specific COM Port
```bash
python main.py --port COM7
```

## Device Setup

### Windows
1. Turn on your MindWave Mobile 2 headset
2. Pair via Windows Bluetooth settings
3. Ensure "Serial Port (SPP)" service is enabled
4. Note the assigned COM port (e.g., COM7)

### Linux
1. Pair the device: `bluetoothctl pair XX:XX:XX:XX:XX:XX`
2. Create serial connection: `sudo rfcomm bind 0 XX:XX:XX:XX:XX:XX`
3. Use device path like `/dev/rfcomm0`

## GUI Interface

The modern dashboard provides:
- **Connection Status**: Real-time connection indicator
- **Metric Cards**: Live attention, meditation, and signal quality displays
- **Real-time Charts**: Scrolling line graphs for brain wave activity
- **EEG Sidebar**: Frequency band visualization with animated progress bars
- **Responsive Controls**: Connect, disconnect, and cancel operations

## Data Output

The application provides:
- **Attention Level**: 0-100% focus measurement
- **Meditation Level**: 0-100% relaxation measurement  
- **Signal Quality**: Connection strength indicator
- **EEG Powers**: 8 frequency bands (Delta, Theta, Low/High Alpha, Low/High Beta, Low/Mid Gamma)
- **Heart Rate**: When available from device

## Configuration

Settings are automatically saved to `config.yaml`:
- Last successful COM port
- Connection preferences
- Device-specific configurations

## Troubleshooting

### Connection Issues
- Ensure headset is ON (blue light blinking)
- Verify Bluetooth pairing is complete
- Try specific port: `python main.py --port COM7`
- On WSL: Run on Windows host OS for hardware access

### Performance
- Close other applications using Bluetooth
- Restart Bluetooth service if connections fail
- Allow longer connection times for Bluetooth negotiation

## Architecture

- **main.py**: Application entry point and argument parsing
- **mindwave_device.py**: High-level device coordination
- **mindwave_connection.py**: Bluetooth/serial connection management
- **mindwave_protocol.py**: ThinkGear protocol parsing
- **mindwave_ui.py**: GUI and console interfaces
- **mindwave_constants.py**: Configuration constants and theming

## License

This project is provided for educational and research purposes.

## Contributing

Issues and improvements welcome. Please ensure all changes maintain cross-platform compatibility.
