"""
MindWave device coordination module.
Main device interface that coordinates connection and protocol parsing.
"""

import threading
import time
from typing import Callable, Dict

from mindwave_constants import *
from mindwave_connection import BluetoothConnection
from mindwave_protocol import ThinkGearParser


class MindWaveDevice:
    """Clean coordinator for MindWave Mobile 2 operations."""
    
    def __init__(self):
        self._connection = BluetoothConnection()
        self._parser = ThinkGearParser()
        self._running = False
        self._parser_thread = None
        
    def connect(self, port: str = None) -> bool:
        """Connect to MindWave headset."""
        print(f"MindWaveDevice: connect() called with port={port}")
        result = self._connection.connect(port)
        print(f"MindWaveDevice: connect() returning {result}")
        return result
    
    def connect_with_cancel(self, cancel_event, status_callback=None) -> bool:
        """Connect to MindWave headset with cancellation support."""
        print("MindWaveDevice: connect_with_cancel() called")
        result = self._connection.connect_with_cancel(cancel_event, status_callback)
        print(f"MindWaveDevice: connect_with_cancel() returning {result}")
        return result
    
    def start_reading(self) -> None:
        """Start data collection from headset."""
        if not self._connection.is_connected():
            print(ERROR_NOT_CONNECTED)
            return False
            
        self._running = True
        self._parser_thread = threading.Thread(target=self._parser_worker)
        self._parser_thread.daemon = True
        self._parser_thread.start()
        
        print(STATUS_DATA_STARTED)
        return True
    
    def _parser_worker(self) -> None:
        """Worker thread for parsing serial data."""
        state = "SYNC"
        payload_length = 0
        payload = b''
        bytes_remaining = 0
        last_data_time = time.time()
        
        while self._running and self._connection.is_connected():
            try:
                data = self._connection.read_data(1)
                if data:
                    last_data_time = time.time()
                    byte = data[0]
                    
                    if state == "SYNC":
                        if byte == SYNC_BYTE:
                            state = "SYNC2"
                        continue
                            
                    elif state == "SYNC2":
                        if byte == SYNC_BYTE:
                            state = "PLENGTH"
                        else:
                            state = "SYNC"
                        continue
                            
                    elif state == "PLENGTH":
                        if byte <= MAX_PAYLOAD_LENGTH:
                            payload_length = byte
                            bytes_remaining = payload_length
                            payload = b''
                            state = "PAYLOAD"
                        else:
                            state = "SYNC"
                        continue
                            
                    elif state == "PAYLOAD":
                        payload += bytes([byte])
                        bytes_remaining -= 1
                        if bytes_remaining == 0:
                            state = "CHKSUM"
                        continue
                            
                    elif state == "CHKSUM":
                        calculated_chksum = self._parser.calculate_checksum(payload)
                        if calculated_chksum == byte:
                            self._parser.parse_packet(payload)
                        state = "SYNC"
                        
                else:
                    if time.time() - last_data_time > NO_DATA_TIMEOUT:
                        print(STATUS_NO_DATA)
                        self._connection.reset_buffer()
                        last_data_time = time.time()
                        
            except Exception as e:
                print(f"Parser error: {e}")
                time.sleep(PARSER_SLEEP)
    
    def stop_reading(self) -> None:
        """Stop data collection."""
        self._running = False
        if self._parser_thread:
            self._parser_thread.join(timeout=THREAD_JOIN_TIMEOUT)
    
    def set_callback(self, data_type: str, callback: Callable) -> None:
        """Set callback for data types."""
        self._parser.set_callback(data_type, callback)
    
    def get_current_data(self) -> Dict:
        """Get current brain data."""
        return self._parser.get_current_data()
    
    def disconnect(self) -> None:
        """Disconnect from headset."""
        self.stop_reading()
        self._connection.close()