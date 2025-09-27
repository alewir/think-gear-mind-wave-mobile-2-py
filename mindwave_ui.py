"""
MindWave user interface module.
Provides both console and graphical user interfaces.
"""

import time
import serial
import serial.tools.list_ports
from typing import Dict

from mindwave_constants import *
from mindwave_device import MindWaveDevice

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    from collections import deque
    GUI_AVAILABLE = True
except ImportError as e:
    print(f"GUI import error: {e}")
    GUI_AVAILABLE = False


class ConsoleDisplay:
    """Handles console-based display and callbacks."""
    
    @staticmethod
    def show_title() -> None:
        """Display application title."""
        from mindwave_constants import get_app_title
        title = get_app_title()
        print(title)
        print(APP_SEPARATOR)
    
    @staticmethod
    def show_ports(ports: list) -> None:
        """Display available COM ports."""
        print(f"Available COM ports: {ports}")
    
    @staticmethod
    def show_troubleshooting() -> None:
        """Display troubleshooting information."""
        from mindwave_constants import get_troubleshoot_steps
        print(ERROR_CONNECTION_FAILED)
        print(f"\n{TROUBLESHOOT_HEADER}")
        for step in get_troubleshoot_steps():
            print(step)
    
    @staticmethod
    def attention_callback(value: int) -> None:
        """Callback for attention values."""
        if value > 0:
            bars = "█" * (value // 20) + "░" * (5 - value // 20)
            print(f"🧠 Attention: {value:3d}% {bars}")
    
    @staticmethod
    def meditation_callback(value: int) -> None:
        """Callback for meditation values."""
        if value > 0:
            bars = "█" * (value // 20) + "░" * (5 - value // 20)
            print(f"😌 Meditation: {value:3d}% {bars}")
    
    @staticmethod
    def signal_callback(value: int) -> None:
        """Callback for signal quality values."""
        if value > 0:
            quality = "Good" if value < SIGNAL_GOOD_THRESHOLD else "Fair" if value < SIGNAL_FAIR_THRESHOLD else "Poor"
            print(f"📶 Signal: {value} ({quality})")
    
    @staticmethod
    def eeg_callback(powers: Dict) -> None:
        """Callback for EEG power values."""
        if any(v > 0 for v in powers.values()):
            print(f"🧠 EEG: Delta:{powers['delta']:6d} Theta:{powers['theta']:6d} Alpha-L:{powers['low_alpha']:6d} Alpha-H:{powers['high_alpha']:6d}")
            print(f"     Beta-L:{powers['low_beta']:6d} Beta-H:{powers['high_beta']:6d} Gamma-L:{powers['low_gamma']:6d} Gamma-M:{powers['mid_gamma']:6d}")


class GraphicalUI:
    """Modern graphical user interface for real-time brain wave visualization."""
    
    def __init__(self, device: MindWaveDevice):
        if not GUI_AVAILABLE:
            raise ImportError("GUI dependencies not available")
            
        self.device = device
        self.root = tk.Tk()
        self.root.title("🧠 MindWave Dashboard")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 800)
        
        # Apply modern theme
        self.setup_theme()
        
        # Data storage for plots
        self.time_data = deque(maxlen=100)
        self.attention_data = deque(maxlen=100)
        self.meditation_data = deque(maxlen=100)
        self.eeg_data = {band: deque(maxlen=100) for band in EEG_BANDS}
        
        # Debug logging throttle
        self.last_log_time = 0
        
        # Current values for gauges
        self.current_attention = 0
        self.current_meditation = 0
        self.current_signal_quality = "Poor"
        
        self.create_modern_layout()
        self.setup_callbacks()
        
        # Setup window close handler for immediate exit
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_theme(self):
        """Setup modern dark theme styling."""
        from mindwave_constants import ModernTheme
        
        # Configure root window
        self.root.configure(bg=ModernTheme.BACKGROUND)
        
        # Create custom styles
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Configure modern button style
        self.style.configure('Modern.TButton',
                           background=ModernTheme.PRIMARY,
                           foreground=ModernTheme.TEXT_PRIMARY,
                           borderwidth=0,
                           focuscolor='none',
                           padding=(20, 10))
        
        self.style.map('Modern.TButton',
                      background=[('active', ModernTheme.SECONDARY),
                                ('pressed', ModernTheme.PRIMARY)])
        
        # Configure modern frame style
        self.style.configure('Card.TFrame',
                           background=ModernTheme.SURFACE,
                           relief='flat',
                           borderwidth=1)
        
        # Configure modern label style
        self.style.configure('Heading.TLabel',
                           background=ModernTheme.SURFACE,
                           foreground=ModernTheme.TEXT_PRIMARY,
                           font=('Segoe UI', 14, 'bold'))
        
        self.style.configure('Value.TLabel',
                           background=ModernTheme.SURFACE,
                           foreground=ModernTheme.TEXT_SECONDARY,
                           font=('Segoe UI', 12))
        
    def create_modern_layout(self):
        """Create modern dashboard layout with grid system."""
        from mindwave_constants import ModernTheme
        
        # Configure grid weights for responsive design
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=2)
        self.root.grid_columnconfigure(1, weight=1)
        
        # Header
        self.create_header()
        
        # Main content area
        self.create_metrics_cards()
        
        # Charts and sidebar
        self.create_charts_section()
        
    def create_header(self):
        """Create modern header with title and connection status."""
        from mindwave_constants import ModernTheme
        
        header_frame = tk.Frame(self.root, bg=ModernTheme.SURFACE, height=80)
        header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 5))
        header_frame.grid_propagate(False)
        
        # Title
        title_label = tk.Label(header_frame, 
                              text="🧠 MindWave Dashboard",
                              bg=ModernTheme.SURFACE,
                              fg=ModernTheme.TEXT_PRIMARY,
                              font=('Segoe UI', 20, 'bold'))
        title_label.pack(side=tk.LEFT, padx=20, pady=20)
        
        # Connection controls frame
        controls_frame = tk.Frame(header_frame, bg=ModernTheme.SURFACE)
        controls_frame.pack(side=tk.RIGHT, padx=20, pady=15)
        
        # Connection buttons
        self.connect_btn = ttk.Button(controls_frame, 
                                     text="🔗 Connect", 
                                     style='Modern.TButton',
                                     command=self.connect_device)
        self.connect_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.disconnect_btn = ttk.Button(controls_frame, 
                                        text="⏹ Disconnect", 
                                        style='Modern.TButton',
                                        command=self.disconnect_device, 
                                        state=tk.DISABLED)
        self.disconnect_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.cancel_btn = ttk.Button(controls_frame, 
                                    text="✖ Cancel", 
                                    style='Modern.TButton',
                                    command=self.cancel_connection,
                                    state=tk.DISABLED)
        self.cancel_btn.pack(side=tk.LEFT, padx=(0, 20))
        
        # Status indicator
        self.status_frame = tk.Frame(controls_frame, bg=ModernTheme.SURFACE)
        self.status_frame.pack(side=tk.RIGHT)
        
        self.status_indicator = tk.Label(self.status_frame,
                                        text="●",
                                        bg=ModernTheme.SURFACE,
                                        fg=ModernTheme.DANGER,
                                        font=('Segoe UI', 16))
        self.status_indicator.pack(side=tk.LEFT)
        
        self.status_label = tk.Label(self.status_frame,
                                    text="Disconnected",
                                    bg=ModernTheme.SURFACE,
                                    fg=ModernTheme.TEXT_SECONDARY,
                                    font=('Segoe UI', 12))
        self.status_label.pack(side=tk.LEFT, padx=(5, 0))
    
    def create_metrics_cards(self):
        """Create metric cards for attention, meditation, and signal."""
        from mindwave_constants import ModernTheme
        
        # Metrics container
        metrics_container = tk.Frame(self.root, bg=ModernTheme.BACKGROUND)
        metrics_container.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=5)
        
        # Configure grid for 3 equal columns
        for i in range(3):
            metrics_container.grid_columnconfigure(i, weight=1)
        
        # Attention card
        self.attention_card = self.create_metric_card(metrics_container, 
                                                     "🧠 Attention", 
                                                     "0%", 
                                                     ModernTheme.ATTENTION_COLOR,
                                                     0, 0)
        
        # Meditation card  
        self.meditation_card = self.create_metric_card(metrics_container,
                                                      "🧘 Meditation", 
                                                      "0%", 
                                                      ModernTheme.MEDITATION_COLOR,
                                                      0, 1)
        
        # Signal quality card
        self.signal_card = self.create_metric_card(metrics_container,
                                                  "📶 Signal Quality", 
                                                  "Poor", 
                                                  ModernTheme.SIGNAL_POOR,
                                                  0, 2)
    
    def create_metric_card(self, parent, title, value, color, row, col):
        """Create a modern metric card with gauge-like appearance."""
        from mindwave_constants import ModernTheme
        
        # Card frame
        card = tk.Frame(parent, bg=ModernTheme.SURFACE, relief='flat', bd=0)
        card.grid(row=row, column=col, sticky="ew", padx=5, pady=5)
        
        # Add subtle border effect
        border_frame = tk.Frame(card, bg=color, height=3)
        border_frame.pack(fill=tk.X)
        
        # Card content
        content_frame = tk.Frame(card, bg=ModernTheme.SURFACE)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)
        
        # Title
        title_label = tk.Label(content_frame,
                              text=title,
                              bg=ModernTheme.SURFACE,
                              fg=ModernTheme.TEXT_SECONDARY,
                              font=('Segoe UI', 11))
        title_label.pack(anchor='w')
        
        # Value
        value_label = tk.Label(content_frame,
                              text=value,
                              bg=ModernTheme.SURFACE,
                              fg=color,
                              font=('Segoe UI', 24, 'bold'))
        value_label.pack(anchor='w', pady=(5, 0))
        
        # Trend indicator (placeholder for now)
        trend_label = tk.Label(content_frame,
                              text="○ Live",
                              bg=ModernTheme.SURFACE,
                              fg=ModernTheme.TEXT_MUTED,
                              font=('Segoe UI', 9))
        trend_label.pack(anchor='w', pady=(5, 0))
        
        return {'card': card, 'value': value_label, 'trend': trend_label}
    
    def create_charts_section(self):
        """Create charts area with main plot and EEG sidebar."""
        from mindwave_constants import ModernTheme
        
        # Charts container
        charts_container = tk.Frame(self.root, bg=ModernTheme.BACKGROUND)
        charts_container.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=10, pady=5)
        
        # Configure grid weights
        charts_container.grid_rowconfigure(0, weight=1)
        charts_container.grid_columnconfigure(0, weight=2)
        charts_container.grid_columnconfigure(1, weight=1)
        
        # Main chart area
        self.create_main_charts(charts_container)
        
        # EEG sidebar
        self.create_eeg_sidebar(charts_container)
    
    def create_main_charts(self, parent):
        """Create main matplotlib charts area."""
        from mindwave_constants import ModernTheme
        
        # Chart card
        chart_card = tk.Frame(parent, bg=ModernTheme.SURFACE, relief='flat')
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        
        # Chart title
        title_frame = tk.Frame(chart_card, bg=ModernTheme.SURFACE)
        title_frame.pack(fill=tk.X, padx=20, pady=(15, 0))
        
        tk.Label(title_frame,
                text="📈 Real-time Brainwave Activity",
                bg=ModernTheme.SURFACE,
                fg=ModernTheme.TEXT_PRIMARY,
                font=('Segoe UI', 14, 'bold')).pack(anchor='w')
        
        # Create matplotlib figure with modern styling
        self.fig = Figure(figsize=(10, 6), facecolor=ModernTheme.SURFACE)
        self.fig.patch.set_facecolor(ModernTheme.SURFACE)
        
        # Attention/Meditation plot with modern styling
        self.ax1 = self.fig.add_subplot(111, facecolor=ModernTheme.SURFACE)
        self.ax1.set_title("Attention & Meditation Levels", 
                          color=ModernTheme.TEXT_PRIMARY, 
                          fontsize=12, pad=20)
        self.ax1.set_ylabel("Level (%)", color=ModernTheme.TEXT_SECONDARY)
        self.ax1.set_xlabel("Time", color=ModernTheme.TEXT_SECONDARY)
        
        # Modern line styling
        self.attention_line, = self.ax1.plot([], [], 
                                           color=ModernTheme.ATTENTION_COLOR, 
                                           linewidth=2.5, 
                                           label='Attention',
                                           alpha=0.9)
        self.meditation_line, = self.ax1.plot([], [], 
                                            color=ModernTheme.MEDITATION_COLOR, 
                                            linewidth=2.5, 
                                            label='Meditation',
                                            alpha=0.9)
        
        # Style the plot
        self.ax1.set_facecolor(ModernTheme.SURFACE)
        self.ax1.tick_params(colors=ModernTheme.TEXT_MUTED)
        self.ax1.spines['bottom'].set_color(ModernTheme.TEXT_MUTED)
        self.ax1.spines['top'].set_color(ModernTheme.TEXT_MUTED)
        self.ax1.spines['right'].set_color(ModernTheme.TEXT_MUTED)
        self.ax1.spines['left'].set_color(ModernTheme.TEXT_MUTED)
        self.ax1.legend(facecolor=ModernTheme.SURFACE, 
                       edgecolor=ModernTheme.TEXT_MUTED,
                       labelcolor=ModernTheme.TEXT_SECONDARY)
        self.ax1.set_ylim(0, 100)
        self.ax1.grid(True, alpha=0.2, color=ModernTheme.TEXT_MUTED)
        
        # Add canvas
        self.canvas = FigureCanvasTkAgg(self.fig, chart_card)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
    
    def create_eeg_sidebar(self, parent):
        """Create EEG frequency bands sidebar."""
        from mindwave_constants import ModernTheme
        
        # EEG sidebar card
        eeg_card = tk.Frame(parent, bg=ModernTheme.SURFACE, relief='flat')
        eeg_card.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        
        # EEG title
        title_frame = tk.Frame(eeg_card, bg=ModernTheme.SURFACE)
        title_frame.pack(fill=tk.X, padx=20, pady=(15, 10))
        
        tk.Label(title_frame,
                text="🎯 EEG Frequency Bands",
                bg=ModernTheme.SURFACE,
                fg=ModernTheme.TEXT_PRIMARY,
                font=('Segoe UI', 14, 'bold')).pack(anchor='w')
        
        # EEG bands container
        bands_frame = tk.Frame(eeg_card, bg=ModernTheme.SURFACE)
        bands_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 15))
        
        # Create EEG band displays
        self.eeg_displays = {}
        for i, band in enumerate(EEG_BANDS):
            band_frame = tk.Frame(bands_frame, bg=ModernTheme.SURFACE)
            band_frame.pack(fill=tk.X, pady=5)
            
            # Band name
            name_label = tk.Label(band_frame,
                                 text=band.replace('_', ' ').title(),
                                 bg=ModernTheme.SURFACE,
                                 fg=ModernTheme.TEXT_SECONDARY,
                                 font=('Segoe UI', 10),
                                 width=12,
                                 anchor='w')
            name_label.pack(side=tk.LEFT)
            
            # Progress bar frame
            progress_frame = tk.Frame(band_frame, bg=ModernTheme.SURFACE)
            progress_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 0))
            
            # Progress bar background
            progress_bg = tk.Frame(progress_frame, bg=ModernTheme.BACKGROUND, height=8)
            progress_bg.pack(fill=tk.X, pady=2)
            
            # Progress bar fill
            progress_fill = tk.Frame(progress_bg, bg=EEG_COLORS[i], height=8)
            progress_fill.place(x=0, y=0, relheight=1, relwidth=0)
            
            # Value label
            value_label = tk.Label(band_frame,
                                  text="0",
                                  bg=ModernTheme.SURFACE,
                                  fg=ModernTheme.TEXT_MUTED,
                                  font=('Segoe UI', 9),
                                  width=8,
                                  anchor='e')
            value_label.pack(side=tk.RIGHT, padx=(10, 0))
            
            self.eeg_displays[band] = {
                'progress': progress_fill,
                'value': value_label,
                'color': EEG_COLORS[i]
            }
        
    def setup_callbacks(self):
        """Setup device callbacks for GUI updates."""
        self.device.set_callback('attention', self.update_attention)
        self.device.set_callback('meditation', self.update_meditation)
        self.device.set_callback('poor_signal', self.update_signal)
        self.device.set_callback('eeg_powers', self.update_eeg)
        
    def connect_device(self):
        """Connect to MindWave device with background threading."""
        from mindwave_constants import ModernTheme
        import threading
        
        # Disable connect button and show cancel button
        self.connect_btn.config(state=tk.DISABLED)
        self.cancel_btn.config(state=tk.NORMAL)
        self.status_label.config(text="Connecting...", fg=ModernTheme.WARNING)
        self.status_indicator.config(fg=ModernTheme.WARNING)
        
        # Set up cancellation event
        self.connection_cancelled = threading.Event()
        
        # Start connection in background thread
        self.connection_thread = threading.Thread(target=self._connect_worker, daemon=True)
        self.connection_thread.start()
        
        # Start checking for connection results
        self.root.after(100, self._check_connection_status)
    
    def _connect_worker(self):
        """Background worker for device connection."""
        try:
            print("GUI: Starting background connection attempt...")
            # Pass the cancellation event to the device connection
            result = self.device.connect_with_cancel(self.connection_cancelled, self._update_status)
            self.connection_result = ('success' if result else 'failed', None)
        except Exception as e:
            print(f"GUI: Connection exception: {e}")
            self.connection_result = ('error', str(e))
    
    def _update_status(self, message):
        """Thread-safe status update callback."""
        # Print to console for debugging
        print(f"CONNECTION: {message}")
        # Schedule GUI update on main thread
        self.root.after(0, lambda: self.status_label.config(text=message))
    
    def _check_connection_status(self):
        """Check connection thread status and update UI."""
        from mindwave_constants import ModernTheme
        
        if hasattr(self, 'connection_result'):
            # Connection thread finished
            result, error = self.connection_result
            delattr(self, 'connection_result')
            
            if result == 'success':
                print("GUI: Connection successful")
                self.device.start_reading()
                
                # Update connection UI
                self.disconnect_btn.config(state=tk.NORMAL)
                self.cancel_btn.config(state=tk.DISABLED)
                self.status_label.config(text="Connected", fg=ModernTheme.SUCCESS)
                self.status_indicator.config(fg=ModernTheme.SUCCESS)
                
                # Start native tkinter chart updates
                print("CHART: Starting native tkinter chart updates")
                self.start_chart_updates()
                
            elif result == 'cancelled':
                print("GUI: Connection cancelled")
                self.connect_btn.config(state=tk.NORMAL)
                self.cancel_btn.config(state=tk.DISABLED)
                self.status_label.config(text="Connection Cancelled", fg=ModernTheme.TEXT_SECONDARY)
                self.status_indicator.config(fg=ModernTheme.DANGER)
                
            else:  # failed or error
                print(f"GUI: Connection failed: {error}")
                self.connect_btn.config(state=tk.NORMAL)
                self.cancel_btn.config(state=tk.DISABLED)
                self.status_label.config(text="Connection Failed", fg=ModernTheme.DANGER)
                self.status_indicator.config(fg=ModernTheme.DANGER)
                if error:
                    messagebox.showerror("Connection Error", f"Connection failed: {error}")
        else:
            # Still connecting, check again
            self.root.after(100, self._check_connection_status)
    
    def cancel_connection(self):
        """Cancel ongoing connection attempt."""
        from mindwave_constants import ModernTheme
        
        if hasattr(self, 'connection_cancelled'):
            self.connection_cancelled.set()
            self.connection_result = ('cancelled', None)
            
        self.connect_btn.config(state=tk.NORMAL)
        self.cancel_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Cancelling...", fg=ModernTheme.WARNING)
    
    def disconnect_device(self):
        """Disconnect from MindWave device with UI updates and field clearing."""
        from mindwave_constants import ModernTheme
        
        self.device.disconnect()
        
        # Update connection UI
        self.connect_btn.config(state=tk.NORMAL)
        self.disconnect_btn.config(state=tk.DISABLED)
        self.cancel_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Disconnected", fg=ModernTheme.TEXT_SECONDARY)
        self.status_indicator.config(fg=ModernTheme.DANGER)
        
        # Stop chart updates if running
        if hasattr(self, 'chart_timer'):
            self.root.after_cancel(self.chart_timer)
            delattr(self, 'chart_timer')
        
        # Clear all data fields and reset UI
        self.clear_all_data()
    
    def clear_all_data(self):
        """Clear all data displays and reset to initial state."""
        from mindwave_constants import ModernTheme
        
        # Clear metric cards
        self.attention_card['value'].config(text="0%", fg=ModernTheme.ATTENTION_COLOR)
        self.attention_card['trend'].config(text="○ Live", fg=ModernTheme.TEXT_MUTED)
        
        self.meditation_card['value'].config(text="0%", fg=ModernTheme.MEDITATION_COLOR)
        self.meditation_card['trend'].config(text="○ Live", fg=ModernTheme.TEXT_MUTED)
        
        self.signal_card['value'].config(text="Poor", fg=ModernTheme.SIGNAL_POOR)
        self.signal_card['trend'].config(text="○ Live", fg=ModernTheme.TEXT_MUTED)
        
        # Clear EEG progress bars and values
        for band in EEG_BANDS:
            if band in self.eeg_displays:
                self.eeg_displays[band]['progress'].place(x=0, y=0, relheight=1, relwidth=0)
                self.eeg_displays[band]['value'].config(text="0")
        
        # Clear chart data
        self.time_data.clear()
        self.attention_data.clear()
        self.meditation_data.clear()
        for band in EEG_BANDS:
            self.eeg_data[band].clear()
        
        # Clear chart lines
        self.attention_line.set_data([], [])
        self.meditation_line.set_data([], [])
        
        # Reset axis limits
        self.ax1.set_xlim(0, 1)
        self.ax1.set_ylim(0, 100)
        
        # Refresh canvas
        self.canvas.draw()
        
        # Reset internal state
        if hasattr(self, 'last_attention'):
            delattr(self, 'last_attention')
        if hasattr(self, 'last_meditation'):
            delattr(self, 'last_meditation')
        
        # Clear any connection state
        if hasattr(self, 'connection_cancelled'):
            delattr(self, 'connection_cancelled')
        if hasattr(self, 'connection_result'):
            delattr(self, 'connection_result')
        
    def update_attention(self, value):
        """Update attention display with modern card styling."""
        from mindwave_constants import ModernTheme
        
        import time
        current_time = time.time()
        if current_time - self.last_log_time >= 5.0:
            print(f"CHART: Attention callback: value={value}")
            self.last_log_time = current_time
        
        self.current_attention = value
        self.attention_card['value'].config(text=f"{value}%")
        
        # Update trend indicator
        if hasattr(self, 'last_attention'):
            if value > self.last_attention:
                self.attention_card['trend'].config(text="📈 Rising", fg=ModernTheme.SUCCESS)
            elif value < self.last_attention:
                self.attention_card['trend'].config(text="📉 Falling", fg=ModernTheme.WARNING)
            else:
                self.attention_card['trend'].config(text="➡ Stable", fg=ModernTheme.TEXT_MUTED)
        self.last_attention = value
        
        # Update chart data
        time_index = len(self.time_data)
        self.time_data.append(time_index)
        self.attention_data.append(value)
        
        # Throttled logging - only every 5 seconds
        if current_time - self.last_log_time >= 5.0:
            print(f"CHART: Arrays - time:{len(self.time_data)}, attention:{len(self.attention_data)}, meditation:{len(self.meditation_data)}")
        
        # Trigger immediate chart refresh for responsive updates
        self.canvas.draw_idle()
        
    def update_meditation(self, value):
        """Update meditation display with modern card styling."""
        from mindwave_constants import ModernTheme
        
        # Throttled logging handled in attention callback
        self.current_meditation = value
        self.meditation_card['value'].config(text=f"{value}%")
        
        # Update trend indicator
        if hasattr(self, 'last_meditation'):
            if value > self.last_meditation:
                self.meditation_card['trend'].config(text="📈 Rising", fg=ModernTheme.SUCCESS)
            elif value < self.last_meditation:
                self.meditation_card['trend'].config(text="📉 Falling", fg=ModernTheme.WARNING)
            else:
                self.meditation_card['trend'].config(text="➡ Stable", fg=ModernTheme.TEXT_MUTED)
        self.last_meditation = value
        
        # Update chart data
        self.meditation_data.append(value)
        
        # Trigger immediate chart refresh for responsive updates
        self.canvas.draw_idle()
        
    def update_signal(self, value):
        """Update signal quality display with color-coded indicators."""
        from mindwave_constants import ModernTheme
        
        if value < SIGNAL_GOOD_THRESHOLD:
            quality = "Excellent"
            color = ModernTheme.SUCCESS
        elif value < SIGNAL_FAIR_THRESHOLD:
            quality = "Good"
            color = ModernTheme.WARNING
        else:
            quality = "Poor"
            color = ModernTheme.DANGER
            
        self.current_signal_quality = quality
        self.signal_card['value'].config(text=quality, fg=color)
        self.signal_card['trend'].config(text=f"Signal: {value}", fg=ModernTheme.TEXT_MUTED)
        
    def update_eeg(self, powers):
        """Update EEG powers display with animated progress bars."""
        # EEG logging throttled with other callbacks
        max_power = max(powers.values()) if powers.values() else 1
        
        for band in EEG_BANDS:
            if band in self.eeg_displays:
                power = powers.get(band, 0)
                
                # Update progress bar with relative width animation
                progress_ratio = min(power / max_power, 1.0) if max_power > 0 else 0
                self.eeg_displays[band]['progress'].place(x=0, y=0, relheight=1, relwidth=progress_ratio)
                
                # Update value label with formatted number
                self.eeg_displays[band]['value'].config(text=f"{power:,}")
                
                # Store for chart data
                self.eeg_data[band].append(power)
    
    
    def start_chart_updates(self):
        """Start chart updates using tkinter's native timer system."""
        self.update_chart()
        # Schedule next update in 100ms
        self.chart_timer = self.root.after(100, self.start_chart_updates)
    
    def update_chart(self):
        """Update chart using tkinter integration instead of matplotlib animation."""
        if len(self.time_data) > 0:
            # Update attention/meditation plot with smooth scrolling
            time_data = list(self.time_data)
            attention_data = list(self.attention_data)
            meditation_data = list(self.meditation_data)
            
            # Ensure data arrays are same length
            min_len = min(len(time_data), len(attention_data), len(meditation_data))
            if min_len > 0:
                time_data = time_data[-min_len:]
                attention_data = attention_data[-min_len:]
                meditation_data = meditation_data[-min_len:]
                
                self.attention_line.set_data(time_data, attention_data)
                self.meditation_line.set_data(time_data, meditation_data)
                
                # Dynamic x-axis with smooth scrolling
                if len(time_data) > 50:
                    self.ax1.set_xlim(time_data[-50], time_data[-1] + 1)
                else:
                    self.ax1.set_xlim(0, max(time_data) + 1 if time_data else 1)
                
                # Auto-scale y-axis based on recent data
                recent_data = attention_data[-20:] + meditation_data[-20:]
                if recent_data:
                    y_max = max(max(recent_data), 100)
                    y_min = max(min(recent_data) - 10, 0)
                    self.ax1.set_ylim(y_min, y_max)
                    
                # Force canvas refresh
                self.canvas.draw_idle()
    
    def on_closing(self):
        """Handle window close event with immediate cleanup."""
        print("GUI: Window closing, cleaning up...")
        
        # Cancel any ongoing connection
        if hasattr(self, 'connection_cancelled'):
            self.connection_cancelled.set()
        
        # Stop data reading immediately
        if hasattr(self.device, '_running'):
            self.device._running = False
        
        # Stop chart updates
        if hasattr(self, 'chart_timer'):
            self.root.after_cancel(self.chart_timer)
        
        # Disconnect device
        try:
            self.device.disconnect()
        except:
            pass
        
        # Force close any background threads
        if hasattr(self, 'connection_thread') and self.connection_thread.is_alive():
            # Don't wait for thread to finish naturally
            pass
        
        # Destroy window and exit immediately
        self.root.quit()
        self.root.destroy()
        
        # Force exit the entire application
        import sys
        sys.exit(0)
    
    def start(self):
        """Start the GUI."""
        print("GUI window starting mainloop...")
        self.root.mainloop()
        print("GUI mainloop ended")


class UIManager:
    """Manages different UI modes for MindWave application."""
    
    def __init__(self, device: MindWaveDevice):
        self.device = device
        self.console = ConsoleDisplay()
        
    def setup_console_callbacks(self):
        """Setup callbacks for console mode."""
        self.device.set_callback('attention', self.console.attention_callback)
        self.device.set_callback('meditation', self.console.meditation_callback)
        self.device.set_callback('poor_signal', self.console.signal_callback)
        self.device.set_callback('eeg_powers', self.console.eeg_callback)
    
    def run_console_mode(self):
        """Run in console mode only."""
        self.console.show_title()
        
        # Test pyserial installation
        try:
            ports = serial.tools.list_ports.comports()
            self.console.show_ports([p.device for p in ports])
        except Exception as e:
            print(f"Error: {e}")
            print("Please check pyserial installation")
            return
        
        self.setup_console_callbacks()
        
        # Connect to headset
        if self.device.connect():
            print("Headset connected! Starting data collection...")
            print("Press Ctrl+C to stop\n")
            
            try:
                self.device.start_reading()
                
                # Main loop
                last_summary = time.time()
                while True:
                    time.sleep(0.1)
                    
                    # Display summary every 5 seconds
                    if time.time() - last_summary > SUMMARY_INTERVAL:
                        data = self.device.get_current_data()
                        print(f"\n--- Summary [{data['timestamp']}] ---")
                        print(f"Signal: {data['signal_quality']} ({data['poor_signal']})")
                        print(f"Attention: {data['attention']}% | Meditation: {data['meditation']}%")
                        if data['heart_rate'] > 0:
                            print(f"Heart Rate: {data['heart_rate']} BPM")
                        print()
                        last_summary = time.time()
                        
            except KeyboardInterrupt:
                print(f"\n{STATUS_STOPPING}")
            finally:
                self.device.disconnect()
        else:
            self.console.show_troubleshooting()
    
    def run_gui_mode(self):
        """Run in GUI mode only."""
        if not GUI_AVAILABLE:
            print("GUI mode not available. Missing dependencies: tkinter, matplotlib")
            print("Running in console mode instead...")
            self.run_console_mode()
            return
            
        try:
            gui = GraphicalUI(self.device)
            gui.start()
        except Exception as e:
            print(f"GUI error: {e}")
            print("Falling back to console mode...")
            self.run_console_mode()
    
