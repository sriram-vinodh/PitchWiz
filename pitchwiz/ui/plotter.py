import matplotlib.pyplot as plt
import time
import math
import numpy as np
from matplotlib.widgets import CheckButtons, Slider, Button
from ..utils.note_utils import midi_to_note_name
from ..scale.scale_manager import ScaleManager

class PitchPlotter:
    def __init__(self):
        self._init_figure()
        self._init_data_storage()
        self._init_state_variables()
        self._init_scale_manager()
        self._setup_main_plot()
        self._setup_controls()
        self._setup_pitch_display()
        plt.tight_layout()

    def _init_figure(self):
        """Initialize the figure and subplots."""
        self.fig = plt.figure(figsize=(12, 8))
        gs = self.fig.add_gridspec(5, 1, height_ratios=[6, 1, 1, 1, 0.5])
        
        # Main plot
        self.ax = self.fig.add_subplot(gs[0])
        self.ax_slider = self.fig.add_subplot(gs[1])
        self.ax_zoom = self.fig.add_subplot(gs[2])
        self.ax_scale = self.fig.add_subplot(gs[3])
        self.ax_checkbox = self.fig.add_subplot(gs[4])

    def _init_data_storage(self):
        """Initialize data storage variables."""
        self.xdata, self.ydata = [], []
        self.line, = self.ax.plot([], [], lw=2, color='blue', alpha=0.7, label='Raw')
        self.smooth_line, = self.ax.plot([], [], lw=3, color='red', alpha=0.9, label='Smoothed')
        self.trend_line, = self.ax.plot([], [], lw=4, color='purple', alpha=0.8, label='Trend')
        self.current_note_line = self.ax.axvline(x=0, color='green', alpha=0.3, linestyle='--')

    def _init_state_variables(self):
        """Initialize state variables."""
        self.start_time = None
        self.last_valid_midi = None
        self.signal_quality = 0.0
        self.smoothing_window = 5
        self.trend_window = 20
        self.show_raw = True
        self.show_trend = True
        self.noise_gate_enabled = True
        self.zoom_level = 24
        self.min_zoom = 12
        self.max_zoom = 48
        self.pitch_buffer = []
        self.transition_threshold = 0.5
        self.smoothing_factor = 0.3
        self.last_update_time = None
        self.update_interval = 1/60

    def _init_scale_manager(self):
        """Initialize the scale manager."""
        self.scale_manager = ScaleManager()

    def _setup_main_plot(self):
        """Set up the main plot with grid and labels."""
        self.ax.grid(True, linestyle='--', alpha=0.7)
        self.ax.set_xlabel('Time (s)', fontsize=10)
        self.ax.set_ylabel('Pitch', fontsize=10)
        self.ax.set_title('PitchWiz - Real-time Pitch Detection', fontsize=12)
        self.ax.set_ylim(24, 72)
        self._update_note_labels(24, 72)
        
        # Add status text
        self.status_text = self.ax.text(0.02, 0.98, '', 
                                      transform=self.ax.transAxes,
                                      verticalalignment='top',
                                      bbox=dict(boxstyle='round', 
                                              facecolor='white', 
                                              alpha=0.8,
                                              edgecolor='gray',
                                              pad=0.5))

    def _setup_controls(self):
        """Set up all control elements."""
        self._setup_sliders()
        self._setup_scale_controls()
        self._setup_checkboxes()

    def _setup_sliders(self):
        """Set up the sliders for noise gate and zoom."""
        # Noise gate slider
        self.ax_slider.set_xlabel('Noise Gate Threshold', fontsize=10)
        self.slider = Slider(self.ax_slider, 'Threshold', 0.0, 0.1, 
                            valinit=0.02, valstep=0.001)
        self.slider.on_changed(self._on_slider_change)
        
        # Zoom slider
        self.ax_zoom.set_xlabel('Zoom Level (Number of Semitones)', fontsize=10)
        self.zoom_slider = Slider(self.ax_zoom, 'Zoom', 
                                 self.min_zoom, self.max_zoom,
                                 valinit=self.zoom_level, 
                                 valstep=1)
        self.zoom_slider.on_changed(self._on_zoom_change)

    def _setup_scale_controls(self):
        """Set up the scale configuration controls."""
        self.ax_scale.set_xlabel('Scale Settings', fontsize=10)
        self.scale_button = Button(self.ax_scale, 'Configure Scale')
        self.scale_button.on_clicked(self._on_scale_button_click)

    def _setup_checkboxes(self):
        """Set up the checkboxes for various options."""
        self.checkbox = CheckButtons(
            self.ax_checkbox,
            ['Show Raw Data', 'Show Trend Line', 'Enable Noise Gate', 'Enable Scale Mode'],
            [self.show_raw, self.show_trend, self.noise_gate_enabled, self.scale_manager.scale_enabled],
            label_props={'fontsize': [12]},
            frame_props={'edgecolor': 'gray'},
            check_props={'s': [100]}
        )
        self.checkbox.on_clicked(self._on_checkbox_click)

    def _setup_pitch_display(self):
        """Set up the current pitch display."""
        self.pitch_text = self.ax.text(0.98, 0.98, '', 
                                     transform=self.ax.transAxes,
                                     verticalalignment='top',
                                     horizontalalignment='right',
                                     bbox=dict(boxstyle='round', 
                                             facecolor='white', 
                                             alpha=0.8,
                                             edgecolor='gray',
                                             pad=0.5))

    def _on_checkbox_click(self, label):
        """Handle checkbox clicks."""
        try:
            if label == 'Show Raw Data':
                self.show_raw = not self.show_raw
                self.line.set_visible(self.show_raw)
            elif label == 'Show Trend Line':
                self.show_trend = not self.show_trend
                self.trend_line.set_visible(self.show_trend)
            elif label == 'Enable Noise Gate':
                self.noise_gate_enabled = not self.noise_gate_enabled
                self.slider.set_active(self.noise_gate_enabled)
            elif label == 'Enable Scale Mode':
                self.scale_manager.toggle_scale_mode()
                self._update_note_labels(self.ax.get_ylim()[0], self.ax.get_ylim()[1])
        except Exception as e:
            print(f"Error handling checkbox click: {e}")

    def _on_slider_change(self, val):
        """Handle noise gate slider value changes."""
        pass  # The actual handling is done in main.py

    def _on_zoom_change(self, val):
        """Handle zoom slider value changes."""
        try:
            # Round to nearest integer for smoother zoom
            self.zoom_level = int(round(val))
            # Ensure zoom level is within bounds
            self.zoom_level = max(self.min_zoom, min(self.max_zoom, self.zoom_level))
            # Update the slider to show the actual value
            self.zoom_slider.set_val(self.zoom_level)
            
            # Get current view center
            current_low, current_high = self.ax.get_ylim()
            center = (current_low + current_high) / 2
            
            # Calculate new window bounds
            low_f = center - self.zoom_level/2
            high_f = center + self.zoom_level/2
            
            # Ensure window stays within valid MIDI range
            if low_f < 24:
                low_f = 24
                high_f = low_f + self.zoom_level
            elif high_f > 72:
                high_f = 72
                low_f = high_f - self.zoom_level
            
            # Update plot limits and labels
            self.ax.set_ylim(low_f, high_f)
            self._update_note_labels(low_f, high_f)
            
        except Exception as e:
            print(f"Error handling zoom change: {e}")

    def _on_scale_button_click(self, event):
        """Handle scale configuration button click."""
        try:
            # Create a dialog for scale configuration
            scale_type = input("Enter scale type (major/minor/custom): ").lower()
            
            if scale_type == 'custom':
                try:
                    name = input("Enter scale name: ").strip()
                    if not name:
                        raise ValueError("Scale name cannot be empty")
                        
                    intervals_input = input("Enter intervals (space-separated): ").strip()
                    if not intervals_input:
                        raise ValueError("Intervals cannot be empty")
                        
                    intervals = [int(x) for x in intervals_input.split()]
                    self.scale_manager.add_custom_scale(name, intervals, save=True)
                    scale_type = name
                except ValueError as e:
                    print(f"Error creating custom scale: {e}")
                    return
            else:
                try:
                    key = input("Enter key (e.g., C, G#, etc.): ").strip()
                    if not key:
                        raise ValueError("Key cannot be empty")
                    self.scale_manager.set_scale(scale_type, key, save=True)
                except ValueError as e:
                    print(f"Error setting scale: {e}")
                    return
            
            # Update difficulty
            try:
                difficulty = input("Enter difficulty (easy/medium/hard): ").lower().strip()
                if not difficulty:
                    raise ValueError("Difficulty cannot be empty")
                self.scale_manager.set_difficulty(difficulty)
            except ValueError as e:
                print(f"Error setting difficulty: {e}")
                return
            
            # Update the display
            self._update_note_labels(self.ax.get_ylim()[0], self.ax.get_ylim()[1])
            
        except Exception as e:
            print(f"Error configuring scale: {e}")

    def _update_note_labels(self, low_f, high_f):
        """Update the note labels on the y-axis."""
        try:
            all_notes = []
            all_ticks = []
            
            # Get scale notes if scale mode is enabled
            if self.scale_manager.scale_enabled:
                try:
                    scale_notes = self.scale_manager.get_scale_notes()
                    for midi in range(int(low_f), int(high_f) + 1):
                        if midi in scale_notes:
                            all_notes.append(midi_to_note_name(midi))
                            all_ticks.append(midi)
                except Exception as e:
                    print(f"Error getting scale notes: {e}")
                    # Fallback to showing all notes
                    for midi in range(int(low_f), int(high_f) + 1):
                        all_notes.append(midi_to_note_name(midi))
                        all_ticks.append(midi)
            else:
                # Show all notes
                for midi in range(int(low_f), int(high_f) + 1):
                    all_notes.append(midi_to_note_name(midi))
                    all_ticks.append(midi)
            
            if all_ticks:  # Only update if we have ticks
                self.ax.set_yticks(all_ticks)
                self.ax.set_yticklabels(all_notes)
        except Exception as e:
            print(f"Error updating note labels: {e}")
            # Set default ticks
            self.ax.set_yticks(range(24, 73, 12))
            self.ax.set_yticklabels([midi_to_note_name(n) for n in range(24, 73, 12)])

    def _smooth_data(self, data, window_size):
        """Apply exponential smoothing to the data."""
        try:
            if len(data) < 2:
                return data
            
            # Use exponential smoothing for more responsive transitions
            smoothed = [data[0]]
            for i in range(1, len(data)):
                if not np.isnan(data[i]):
                    smoothed.append(self.smoothing_factor * data[i] + 
                                  (1 - self.smoothing_factor) * smoothed[-1])
                else:
                    smoothed.append(smoothed[-1])
            
            return smoothed
        except Exception as e:
            print(f"Error smoothing data: {e}")
            return data

    def _calculate_trend(self, data, window_size):
        """Calculate a longer-term trend using moving average."""
        try:
            if len(data) < window_size:
                return data
            
            # Use a larger window for trend calculation
            return np.convolve(data, np.ones(window_size)/window_size, mode='valid')
        except Exception as e:
            print(f"Error calculating trend: {e}")
            return data

    def update(self, pitch, midi):
        """Update the plot with new pitch data."""
        try:
            now = time.time()
            if self.start_time is None:
                self.start_time = now
            t = now - self.start_time

            # Check if we need to update based on time interval
            if self.last_update_time is not None and (now - self.last_update_time) < self.update_interval:
                return
            self.last_update_time = now

            # Update data with continuous pitch values
            self.xdata.append(t)
            
            # Handle pitch transitions more smoothly
            if midi is not None:
                # Add to pitch buffer for smoothing
                self.pitch_buffer.append(midi)
                if len(self.pitch_buffer) > 10:  # Keep last 10 values
                    self.pitch_buffer.pop(0)
                
                # Calculate smoothed pitch
                if len(self.pitch_buffer) > 1:
                    # Use exponential smoothing for more responsive transitions
                    smoothed_midi = self._smooth_data(self.pitch_buffer, self.smoothing_window)[-1]
                    self.ydata.append(smoothed_midi)
                else:
                    self.ydata.append(midi)
                
                self.last_valid_midi = midi
                self.signal_quality = 1.0 - min(abs(midi % 12), abs((midi + 5) % 12)) / 6.0
            else:
                # If no pitch detected, use the last valid pitch for continuity
                if self.last_valid_midi is not None:
                    self.ydata.append(self.last_valid_midi)
                else:
                    self.ydata.append(float('nan'))
                self.signal_quality = 0.0

            # Keep last 5 seconds on X (reduced for better performance)
            while self.xdata and (self.xdata[-1] - self.xdata[0] > 5):
                self.xdata.pop(0)
                self.ydata.pop(0)

            # Get current y-axis limits
            current_low, current_high = self.ax.get_ylim()
            
            # Only adjust the window if the current pitch is near the edges
            if midi is not None:
                # Define a buffer zone (20% of the window size)
                buffer = self.zoom_level * 0.2
                
                # Check if we need to adjust the window
                if midi < current_low + buffer or midi > current_high - buffer:
                    # Calculate new center based on current pitch
                    new_center = midi
                    
                    # Calculate new window bounds while maintaining zoom level
                    low_f = new_center - self.zoom_level/2
                    high_f = new_center + self.zoom_level/2

                    # Ensure window stays within valid MIDI range while maintaining zoom level
                    if low_f < 24:
                        low_f = 24
                        high_f = low_f + self.zoom_level
                    elif high_f > 72:
                        high_f = 72
                        low_f = high_f - self.zoom_level

                    # Update plot limits and labels
                    self.ax.set_ylim(low_f, high_f)
                    self._update_note_labels(low_f, high_f)

            # Update raw data line
            if len(self.xdata) > 0 and len(self.ydata) > 0:
                # Only show raw data if explicitly enabled
                if self.show_raw:
                    self.line.set_data(self.xdata, self.ydata)
                    self.line.set_visible(True)
                else:
                    self.line.set_visible(False)

                # Update smoothed data line with color based on scale
                if len(self.ydata) >= self.smoothing_window:
                    smooth_x = self.xdata[self.smoothing_window-1:]
                    smooth_y = self._smooth_data(self.ydata, self.smoothing_window)
                    if len(smooth_x) == len(smooth_y):
                        self.smooth_line.set_data(smooth_x, smooth_y)
                        
                        # Update line color based on scale
                        if midi is not None and self.scale_manager.scale_enabled:
                            try:
                                in_scale, distance = self.scale_manager.is_note_in_scale(midi)
                                if in_scale:
                                    if distance < 0.5:
                                        self.smooth_line.set_color('green')
                                    else:
                                        self.smooth_line.set_color('yellow')
                                else:
                                    self.smooth_line.set_color('red')
                            except Exception as e:
                                print(f"Error checking scale note: {e}")
                                self.smooth_line.set_color('red')
                        else:
                            # Use color based on pitch stability
                            if midi is not None:
                                if len(self.ydata) >= 2:
                                    pitch_diff = abs(self.ydata[-1] - self.ydata[-2])
                                    if pitch_diff < 0.5:  # Very stable
                                        self.smooth_line.set_color('green')
                                    elif pitch_diff < 1.0:  # Moderately stable
                                        self.smooth_line.set_color('yellow')
                                    else:  # Less stable
                                        self.smooth_line.set_color('red')
                                else:
                                    self.smooth_line.set_color('red')
                            else:
                                self.smooth_line.set_color('red')

                # Update trend line
                if len(self.ydata) >= self.trend_window and self.show_trend:
                    trend_x = self.xdata[self.trend_window-1:]
                    trend_y = self._calculate_trend(self.ydata, self.trend_window)
                    if len(trend_x) == len(trend_y):
                        self.trend_line.set_data(trend_x, trend_y)
                        self.trend_line.set_visible(True)
                else:
                    self.trend_line.set_visible(False)

                # Update current note indicator
                if self.xdata:
                    self.current_note_line.set_xdata([self.xdata[-1]])

                # Update x-axis limits
                self.ax.set_xlim(
                    self.xdata[0],
                    self.xdata[-1] if self.xdata else 5
                )

                # Update status text with better formatting
                status = f"Signal Quality: {self.signal_quality:.1%}"
                if midi is not None:
                    status += f"\nCurrent Note: {midi_to_note_name(midi)}"
                    status += f"\nZoom: {self.zoom_level//4} major third{'s' if self.zoom_level > 4 else ''}"
                    if self.scale_manager.scale_enabled:
                        status += f"\nScale Mode: {self.scale_manager.current_difficulty}"
                self.status_text.set_text(status)
                
                # Update current pitch display
                if midi is not None:
                    self.pitch_text.set_text(f"Current Pitch: {midi_to_note_name(midi)}")
                else:
                    self.pitch_text.set_text("Current Pitch: --")

            # Use a shorter pause for better responsiveness
            plt.pause(0.001)

        except Exception as e:
            print(f"Error in plotter update: {e}")
            # Reset to safe state
            self.ax.set_ylim(24, 72)
            self._update_note_labels(24, 72)

    def get_noise_gate_threshold(self):
        """Get the current noise gate threshold."""
        return self.slider.val if self.noise_gate_enabled else 0.0 