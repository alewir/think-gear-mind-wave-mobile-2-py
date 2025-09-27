#!/usr/bin/env python3
"""
MindWave Mobile 2 Windows Application - Main Entry Point
Provides console and GUI interfaces for NeuroSky MindWave Mobile 2.
"""

import argparse
import sys

from mindwave_device import MindWaveDevice
from mindwave_ui import UIManager


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(
        description="MindWave Mobile 2 Windows Application",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
UI Modes:
  console  - Text-based interface with real-time data display (default)
  gui      - Graphical interface with real-time visualization

Examples:
  python main.py                    # Run in console mode
  python main.py --ui gui          # Run in GUI mode
  python main.py --ui console      # Run in console mode explicitly
        """
    )
    
    parser.add_argument(
        '--ui', 
        choices=['console', 'gui'], 
        default='console',
        help='User interface mode (default: console)'
    )
    
    parser.add_argument(
        '--port',
        help='Specific COM port to connect to (e.g. COM7)'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='MindWave Mobile 2 Application v2.0'
    )
    
    # Parse arguments
    try:
        args = parser.parse_args()
    except SystemExit:
        return
    
    # Create device and UI manager
    device = MindWaveDevice()
    ui_manager = UIManager(device)
    
    # Run in selected mode
    try:
        if args.ui == 'gui':
            ui_manager.run_gui_mode()
        else:
            ui_manager.run_console_mode()
            
    except KeyboardInterrupt:
        print("\nApplication interrupted by user")
    except Exception as e:
        print(f"Application error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()