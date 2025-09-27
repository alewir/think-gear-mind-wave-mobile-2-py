"""
MindWave protocol parsing module.
Handles ThinkGear protocol parsing and data extraction.
"""

import struct
from datetime import datetime
from typing import Dict, Callable

from mindwave_constants import *


class ThinkGearParser:
    """Handles ThinkGear protocol parsing and data extraction."""
    
    def __init__(self):
        self.brain_data = {
            'poor_signal': 0,
            'attention': 0,
            'meditation': 0,
            'raw_wave': 0,
            'heart_rate': 0,
            'eeg_powers': {
                'delta': 0, 'theta': 0, 'low_alpha': 0, 'high_alpha': 0,
                'low_beta': 0, 'high_beta': 0, 'low_gamma': 0, 'mid_gamma': 0
            }
        }
        self.callbacks = {}
    
    def set_callback(self, data_type: str, callback: Callable) -> None:
        """Set callback for specific data types."""
        self.callbacks[data_type] = callback
        
    def _execute_callback(self, data_type: str, value) -> None:
        """Execute callback if set."""
        if data_type in self.callbacks:
            self.callbacks[data_type](value)
    
    def _parse_3byte_int(self, data: bytes) -> int:
        """Parse 3-byte big-endian unsigned integer."""
        return (data[0] << 16) | (data[1] << 8) | data[2]
    
    def _parse_eeg_powers(self, payload: bytes, offset: int) -> int:
        """Parse 8 EEG power bands from 24-byte ASIC format."""
        if offset + EEG_DATA_SIZE <= len(payload):
            bands = ['delta', 'theta', 'low_alpha', 'high_alpha', 
                    'low_beta', 'high_beta', 'low_gamma', 'mid_gamma']
            
            for i, band in enumerate(bands):
                start_idx = offset + (i * BYTES_PER_EEG_BAND)
                value = self._parse_3byte_int(payload[start_idx:start_idx+BYTES_PER_EEG_BAND])
                self.brain_data['eeg_powers'][band] = value
            
            self._execute_callback('eeg_powers', self.brain_data['eeg_powers'])
            return EEG_DATA_SIZE
        return 0
    
    def parse_packet(self, payload: bytes) -> None:
        """Parse ThinkGear protocol payload."""
        i = 0
        while i < len(payload):
            excode = 0
            while i < len(payload) and payload[i] == EXCODE_BYTE:
                excode += 1
                i += 1
                
            if i >= len(payload):
                break
                
            code = payload[i]
            i += 1
            
            if code == POOR_SIGNAL:
                if i < len(payload):
                    self.brain_data['poor_signal'] = payload[i]
                    self._execute_callback('poor_signal', self.brain_data['poor_signal'])
                    i += 1
                    
            elif code == ATTENTION:
                if i < len(payload):
                    self.brain_data['attention'] = payload[i]
                    self._execute_callback('attention', self.brain_data['attention'])
                    i += 1
                    
            elif code == MEDITATION:
                if i < len(payload):
                    self.brain_data['meditation'] = payload[i]
                    self._execute_callback('meditation', self.brain_data['meditation'])
                    i += 1
                    
            elif code == HEART_RATE:
                if i < len(payload):
                    self.brain_data['heart_rate'] = payload[i]
                    self._execute_callback('heart_rate', self.brain_data['heart_rate'])
                    i += 1
                    
            elif code == RAW_WAVE_16BIT:
                if i + 1 < len(payload):
                    self.brain_data['raw_wave'] = struct.unpack('>h', payload[i:i+2])[0]
                    self._execute_callback('raw_wave', self.brain_data['raw_wave'])
                    i += 2
                    
            elif code == EEG_POWERS:
                bytes_consumed = self._parse_eeg_powers(payload, i)
                if bytes_consumed > 0:
                    i += bytes_consumed
                else:
                    break
    
    def calculate_checksum(self, data: bytes) -> int:
        """Calculate checksum for packet validation."""
        return (~sum(data)) & 0xFF
    
    def get_current_data(self) -> Dict:
        """Get current brain data with timestamp and quality info."""
        return {
            'timestamp': datetime.now().strftime("%H:%M:%S"),
            'poor_signal': self.brain_data['poor_signal'],
            'attention': self.brain_data['attention'],
            'meditation': self.brain_data['meditation'],
            'heart_rate': self.brain_data['heart_rate'],
            'eeg_powers': self.brain_data['eeg_powers'].copy(),
            'signal_quality': 'Good' if self.brain_data['poor_signal'] < SIGNAL_GOOD_THRESHOLD else 'Fair' if self.brain_data['poor_signal'] < SIGNAL_FAIR_THRESHOLD else 'Poor'
        }