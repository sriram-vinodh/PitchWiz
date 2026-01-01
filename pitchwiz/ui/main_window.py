from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QSlider, QCheckBox, QPushButton, QGroupBox,
    QComboBox, QSpinBox, QDoubleSpinBox, QScrollArea, QGridLayout, QFrame
)
from PyQt6.QtCore import Qt, QTimer
import pyqtgraph as pg
import numpy as np
import time
import logging
from ..utils.note_utils import midi_to_note_name
from ..scale.scale_manager import ScaleManager
from .visualization.manager import VisualizationManager
from ..cache.cache_manager import CacheManager
from .statistics_window import StatisticsWindow
from .plot_manager import PlotManager
from .statistics_manager import StatisticsManager

logger = logging.getLogger('PitchWiz.UI')

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PitchWiz - Real-time Pitch Detection")
        self.setMinimumSize(1200, 800)
        
        # Initialize data storage
        self.xdata = []
        self.ydata = []
        self.start_time = None
        self.last_valid_midi = None
        self.signal_quality = 0.0
        self.smoothing_window = 15
        self.trend_window = 45
        self.pitch_buffer = []
        self.smoothing_factor = 0.15
        self.notation = 'western'
        
        # Pitch transition settings
        self.max_pitch_jump = 2.0
        self.transition_smoothing = 0.1
        self.stability_threshold = 0.3
        
        # Practice mode settings
        self.close_note_sensitivity = 1.0  # Default sensitivity for close notes
        
        # Set default view range
        self.current_range = 24
        self.center_note = 48
        
        # Playback state
        self.is_playing = True
        
        # Initialize components
        self._init_ui()
        self._init_plot()
        self._init_controls()
        self._init_scale_manager()
        self._init_cache_manager()
        
        # Set up update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._update_plot)
        self.update_timer.start(16)  # Start at 60 FPS
        
        # Frame rate control
        self.target_fps = 60
        self.min_fps = 60
        self.max_fps = 120
        self.frame_times = []
        self.frame_time_window = 10  # Number of frames to average
        self.last_frame_time = time.time()
        
        # Precision history tracking
        self.show_precision = False
        
        # Initialize statistics
        self.total_notes = 0
        self.total_correct = 0
        self.total_close = 0
        self.total_wrong = 0
        self.recent_notes = []
        self.recent_total = 0
        self.recent_correct = 0
        self.recent_close = 0
        self.recent_wrong = 0
        
        logger.info("Main window initialized")

    def _init_cache_manager(self):
        """Initialize the cache manager."""
        self.cache_manager = CacheManager(
            max_memory_items=1000,  # Keep last 1000 points in memory
            max_disk_items=10000    # Keep last 10000 points on disk
        )

    def closeEvent(self, event):
        """Handle window close event."""
        logger.info("Closing main window")
        self.update_timer.stop()
        self.cache_manager.shutdown()
        event.accept()

    def _init_ui(self):
        """Initialize the main UI layout."""
        try:
            # Create central widget and main layout
            central_widget = QWidget()
            self.setCentralWidget(central_widget)
            main_layout = QHBoxLayout(central_widget)
            
            # Create left panel for controls
            left_panel = QWidget()
            left_layout = QVBoxLayout(left_panel)
            left_panel.setMaximumWidth(300)
            
            # Create menu button
            menu_button = QPushButton("Menu")
            menu_button.setCheckable(True)
            menu_button.clicked.connect(self._toggle_menu)
            left_layout.addWidget(menu_button)
            
            # Create scrollable menu container
            self.menu_container = QWidget()
            self.menu_layout = QVBoxLayout(self.menu_container)
            self.menu_container.setVisible(False)
            
            # Create scroll area for menu
            scroll_area = QScrollArea()
            scroll_area.setWidget(self.menu_container)
            scroll_area.setWidgetResizable(True)
            scroll_area.setFrameShape(QFrame.Shape.NoFrame)
            left_layout.addWidget(scroll_area)
            
            # Create right panel for plot and statistics
            right_panel = QWidget()
            right_layout = QVBoxLayout(right_panel)
            
            # Create plot widget
            self.plot_widget = pg.PlotWidget()
            self.plot_widget.setBackground('w')
            self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
            self.plot_widget.setLabel('left', 'Note')
            self.plot_widget.setLabel('bottom', 'Time (s)')
            self.plot_widget.setYRange(24, 72)
            right_layout.addWidget(self.plot_widget)
            
            # Add panels to main layout
            main_layout.addWidget(left_panel)
            main_layout.addWidget(right_panel)
            
            # Store layouts for later use
            self.left_layout = left_layout
            self.right_layout = right_layout
            self.menu_layout = self.menu_layout
            
            logger.debug("UI initialized")
        except Exception as e:
            logger.error(f"Error initializing UI: {e}")
            raise

    def _toggle_menu(self, checked):
        """Toggle menu visibility."""
        self.menu_container.setVisible(checked)

    def _init_controls(self):
        """Initialize the control widgets."""
        # Playback controls
        playback_group = QGroupBox("Basic Controls")
        playback_layout = QHBoxLayout()
        
        self.play_button = QPushButton("Pause")
        self.play_button.setCheckable(True)
        self.play_button.setChecked(True)
        self.play_button.clicked.connect(self._toggle_playback)
        
        self.reset_button = QPushButton("Reset")
        self.reset_button.clicked.connect(self._reset_plot)
        
        self.exit_button = QPushButton("Exit")
        self.exit_button.clicked.connect(self._exit_application)
        
        playback_layout.addWidget(self.play_button)
        playback_layout.addWidget(self.reset_button)
        playback_layout.addWidget(self.exit_button)
        playback_group.setLayout(playback_layout)
        
        # Add playback group to menu
        self.menu_layout.addWidget(playback_group)
        
        # Display options
        display_group = QGroupBox("Display Options")
        display_layout = QVBoxLayout()
        
        # Add checkboxes
        self.show_raw_check = QCheckBox("Show Raw Pitch")
        self.show_raw_check.setChecked(True)
        self.show_raw_check.stateChanged.connect(self._toggle_raw)
        
        self.show_trend_check = QCheckBox("Show Trend Line")
        self.show_trend_check.setChecked(True)
        self.show_trend_check.stateChanged.connect(self._toggle_trend)
        
        self.show_current_check = QCheckBox("Show Current Note")
        self.show_current_check.setChecked(True)
        self.show_current_check.stateChanged.connect(self._toggle_current)
        
        self.show_precision_check = QCheckBox("Show Precision History")
        self.show_precision_check.setChecked(False)
        self.show_precision_check.stateChanged.connect(self._toggle_precision)
        
        self.show_guide_check = QCheckBox("Show Guide Line")
        self.show_guide_check.setChecked(False)
        self.show_guide_check.stateChanged.connect(self._toggle_guide)
        
        # Add checkboxes to layout
        display_layout.addWidget(self.show_raw_check)
        display_layout.addWidget(self.show_trend_check)
        display_layout.addWidget(self.show_current_check)
        display_layout.addWidget(self.show_precision_check)
        display_layout.addWidget(self.show_guide_check)
        
        display_group.setLayout(display_layout)
        self.menu_layout.addWidget(display_group)
        
        # Initialize guide line
        self.guide_line = pg.InfiniteLine(
            angle=0,
            pen=pg.mkPen('orange', width=2, alpha=0.5)
        )
        self.plot_widget.addItem(self.guide_line)
        self.guide_line.setVisible(False)
        
        # Processing settings
        processing_group = QGroupBox("Pitch Detection Settings")
        processing_layout = QVBoxLayout()
        
        # Smoothing settings
        smoothing_layout = QHBoxLayout()
        smoothing_layout.addWidget(QLabel("Pitch Stability:"))
        self.smoothing_slider = QSlider(Qt.Orientation.Horizontal)
        self.smoothing_slider.setRange(5, 50)
        self.smoothing_slider.setValue(25)  # Default to 0.25
        self.smoothing_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.smoothing_slider.setTickInterval(5)
        self.smoothing_slider.valueChanged.connect(self._update_smoothing)
        smoothing_layout.addWidget(self.smoothing_slider)
        
        # Add smoothing value label
        self.smoothing_label = QLabel("0.25")
        smoothing_layout.addWidget(self.smoothing_label)
        
        # Add all processing controls
        processing_layout.addLayout(smoothing_layout)
        processing_group.setLayout(processing_layout)
        self.menu_layout.addWidget(processing_group)
        
        # View settings
        view_group = QGroupBox("View Settings")
        view_layout = QVBoxLayout()
        
        # Zoom controls
        zoom_layout = QHBoxLayout()
        zoom_layout.addWidget(QLabel("View Range:"))
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(12, 48)
        self.zoom_slider.setValue(24)
        self.zoom_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.zoom_slider.setTickInterval(12)
        self.zoom_slider.valueChanged.connect(self._on_zoom_change)
        zoom_layout.addWidget(self.zoom_slider)
        
        # Add zoom value label
        self.zoom_label = QLabel("2 octaves")
        zoom_layout.addWidget(self.zoom_label)
        
        view_layout.addLayout(zoom_layout)
        view_group.setLayout(view_layout)
        self.menu_layout.addWidget(view_group)
        
        # Scale settings
        scale_group = QGroupBox("Practice Mode")
        scale_layout = QVBoxLayout()
        
        self.scale_enable_check = QCheckBox("Enable Practice Mode")
        self.scale_enable_check.setChecked(False)
        self.scale_enable_check.stateChanged.connect(self._on_scale_enable)
        
        scale_type_layout = QHBoxLayout()
        scale_type_layout.addWidget(QLabel("Scale Type:"))
        self.scale_type_combo = QComboBox()
        self.scale_type_combo.addItems(['Major Scale', 'Minor Scale', 'Pentatonic Scale', 'Blues Scale'])
        self.scale_type_combo.currentTextChanged.connect(self._on_scale_change)
        scale_type_layout.addWidget(self.scale_type_combo)
        
        key_layout = QHBoxLayout()
        key_layout.addWidget(QLabel("Key:"))
        self.key_combo = QComboBox()
        self.key_combo.addItems(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])
        self.key_combo.currentTextChanged.connect(self._on_scale_change)
        key_layout.addWidget(self.key_combo)
        
        difficulty_layout = QHBoxLayout()
        difficulty_layout.addWidget(QLabel("Difficulty:"))
        self.difficulty_combo = QComboBox()
        self.difficulty_combo.addItems(['Beginner', 'Intermediate', 'Advanced'])
        self.difficulty_combo.currentTextChanged.connect(self._on_difficulty_change)
        difficulty_layout.addWidget(self.difficulty_combo)
        
        # Add sensitivity control
        sensitivity_layout = QHBoxLayout()
        sensitivity_layout.addWidget(QLabel("Note Sensitivity:"))
        self.sensitivity_slider = QSlider(Qt.Orientation.Horizontal)
        self.sensitivity_slider.setRange(5, 20)
        self.sensitivity_slider.setValue(10)  # Default to 1.0
        self.sensitivity_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.sensitivity_slider.setTickInterval(5)
        self.sensitivity_slider.valueChanged.connect(self._update_sensitivity)
        sensitivity_layout.addWidget(self.sensitivity_slider)
        
        # Add sensitivity value label
        self.sensitivity_label = QLabel("1.0 semitones")
        sensitivity_layout.addWidget(self.sensitivity_label)
        
        scale_layout.addWidget(self.scale_enable_check)
        scale_layout.addLayout(scale_type_layout)
        scale_layout.addLayout(key_layout)
        scale_layout.addLayout(difficulty_layout)
        scale_layout.addLayout(sensitivity_layout)
        scale_group.setLayout(scale_layout)
        self.menu_layout.addWidget(scale_group)
        
        # Add stretch to push everything to the top
        self.menu_layout.addStretch()

    def _init_scale_manager(self):
        """Initialize the scale manager."""
        self.scale_manager = ScaleManager()
        
        # Set initial scale and key
        self.scale_manager.set_scale('major', 'C')
        self.scale_manager.set_difficulty('medium')
        
        # Connect scale controls
        self.scale_enable_check.stateChanged.connect(self._on_scale_enable)
        self.scale_type_combo.currentTextChanged.connect(self._on_scale_change)
        self.key_combo.currentTextChanged.connect(self._on_scale_change)
        self.difficulty_combo.currentTextChanged.connect(self._on_difficulty_change)

    def _on_scale_enable(self, state):
        """Handle scale mode toggle."""
        self.scale_manager.scale_enabled = bool(state)
        logger.info(f"Scale mode {'enabled' if state else 'disabled'}")
        self._update_note_labels()
        
        # Update colors immediately when scale mode is toggled
        if self.current_midi is not None:
            pitch_color = self._get_pitch_color(self.current_midi)
            self.current_note_line.setPen(pg.mkPen(pitch_color, width=2, alpha=0.5))
            self.current_note_highlight.setBrush(pg.mkBrush(pitch_color, alpha=0.1))
            self.pitch_text.setColor(pitch_color)

    def _on_scale_change(self):
        """Handle scale type or key change."""
        scale_type = self.scale_type_combo.currentText().lower().replace(' scale', '')
        key = self.key_combo.currentText()
        self.scale_manager.set_scale(scale_type, key)
        logger.info(f"Scale changed to {scale_type} in {key}")
        self._update_note_labels()
        
        # Update colors immediately when scale is changed
        if self.current_midi is not None:
            pitch_color = self._get_pitch_color(self.current_midi)
            self.current_note_line.setPen(pg.mkPen(pitch_color, width=2, alpha=0.5))
            self.current_note_highlight.setBrush(pg.mkBrush(pitch_color, alpha=0.1))
            self.pitch_text.setColor(pitch_color)

    def _on_difficulty_change(self):
        """Handle difficulty change."""
        difficulty_map = {
            'Beginner': 'easy',
            'Intermediate': 'medium',
            'Advanced': 'hard'
        }
        difficulty = difficulty_map[self.difficulty_combo.currentText()]
        self.scale_manager.set_difficulty(difficulty)
        logger.info(f"Difficulty changed to {self.difficulty_combo.currentText()}")
        
        # Update colors immediately when difficulty is changed
        if self.current_midi is not None:
            pitch_color = self._get_pitch_color(self.current_midi)
            self.current_note_line.setPen(pg.mkPen(pitch_color, width=2, alpha=0.5))
            self.current_note_highlight.setBrush(pg.mkBrush(pitch_color, alpha=0.1))
            self.pitch_text.setColor(pitch_color)

    def _on_notation_change(self, notation):
        """Handle notation system change."""
        self.notation = 'western' if 'Western' in notation else 'indian'
        logger.info(f"Notation changed to {self.notation}")
        self._update_note_labels()

    def _on_zoom_change(self, value):
        """Handle zoom level changes."""
        try:
            self.current_range = value
            # Calculate new range
            if self.current_midi is not None:
                self.center_note = self.current_midi
            else:
                self.center_note = 48  # Default to middle C
            
            half_range = value // 2
            min_note = max(24, self.center_note - half_range)
            max_note = min(72, self.center_note + half_range)
            
            # Update plot range
            self.plot_widget.setYRange(min_note, max_note)
            self._update_note_labels()
            
            # Update zoom label
            octaves = value // 12
            self.zoom_label.setText(f"{octaves} octave{'s' if octaves > 1 else ''}")
            
            logger.debug(f"Zoom changed to {value} semitones, range: {min_note}-{max_note}")
        except Exception as e:
            logger.error(f"Error changing zoom: {e}")

    def _update_note_labels(self):
        """Update the note labels on the y-axis."""
        try:
            if self.scale_manager.scale_enabled:
                scale_notes = self.scale_manager.get_scale_notes()
                if scale_notes:
                    # Calculate dynamic spacing based on number of notes
                    min_note = min(scale_notes)
                    max_note = max(scale_notes)
                    padding = (max_note - min_note) * 0.1  # 10% padding
                    self.plot_widget.setYRange(min_note - padding, max_note + padding)
                    
                    # Create ticks with proper spacing
                    ticks = []
                    for note in sorted(scale_notes):
                        ticks.append((note, midi_to_note_name(note, self.notation)))
                    self.plot_widget.getAxis('left').setTicks([ticks])
            else:
                # Show only notes within the current range
                half_range = self.current_range // 2
                min_note = max(24, self.center_note - half_range)
                max_note = min(72, self.center_note + half_range)
                
                # Create ticks with proper spacing
                ticks = []
                for note in range(int(min_note), int(max_note) + 1):
                    ticks.append((note, midi_to_note_name(note, self.notation)))
                self.plot_widget.getAxis('left').setTicks([ticks])
                
                # Update plot range
                self.plot_widget.setYRange(min_note, max_note)
                
                logger.debug(f"Updated note range: {min_note}-{max_note}")
        except Exception as e:
            logger.error(f"Error updating note labels: {e}")

    def _smooth_data(self, data, window_size):
        """Apply exponential smoothing to the data with improved handling of jumps."""
        try:
            if len(data) < 2:
                return data
            
            # Use a larger window for initial smoothing
            smoothed = [data[0]]
            for i in range(1, len(data)):
                if not np.isnan(data[i]):
                    # Calculate pitch difference
                    pitch_diff = abs(data[i] - smoothed[-1])
                    
                    # Handle large jumps
                    if pitch_diff > self.max_pitch_jump:
                        # Use stronger smoothing for jumps
                        smoothed.append(smoothed[-1] + (data[i] - smoothed[-1]) * self.transition_smoothing)
                    else:
                        # Normal smoothing for small changes
                        smoothed.append(self.smoothing_factor * data[i] + 
                                      (1 - self.smoothing_factor) * smoothed[-1])
                else:
                    smoothed.append(smoothed[-1])
            
            return smoothed
        except Exception as e:
            logger.error(f"Error smoothing data: {e}")
            return data

    def _calculate_trend(self, data, window_size):
        """Calculate a longer-term trend using moving average with improved stability."""
        try:
            if len(data) < window_size:
                return data
            
            # Ensure data is numpy array
            data = np.array(data)
            
            # Calculate moving average with larger window for stability
            trend = np.convolve(data, np.ones(window_size)/window_size, mode='valid')
            
            # Pad the beginning to match input length
            padding = np.full(window_size - 1, trend[0])
            return np.concatenate([padding, trend])
        except Exception as e:
            logger.error(f"Error calculating trend: {e}")
            return data

    def _update_display_mode(self, mode):
        """Update display mode and show/hide options accordingly."""
        try:
            self.viz_manager.set_display_mode(mode)
            self.display_options.setVisible(mode == 'Custom')
            logger.debug(f"Display mode changed to {mode}")
        except Exception as e:
            logger.error(f"Error updating display mode: {e}")

    def _update_feature_color(self):
        """Update colors of visualization features."""
        try:
            # Update raw pitch color
            raw_feature = self.viz_manager.get_feature('raw')
            if raw_feature:
                raw_feature.set_color(self.raw_color_combo.currentText())
                raw_feature.set_enabled(self.show_raw_check.isChecked())
            
            # Update transition color
            transition_feature = self.viz_manager.get_feature('transition')
            if transition_feature:
                transition_feature.set_color(self.transition_color_combo.currentText())
                transition_feature.set_enabled(self.show_trend_check.isChecked())
            
            # Update processed pitch color
            processed_feature = self.viz_manager.get_feature('processed')
            if processed_feature:
                processed_feature.set_color(self.processed_color_combo.currentText())
                processed_feature.set_enabled(self.show_current_check.isChecked())
            
            # Update smoothed pitch color
            smooth_feature = self.viz_manager.get_feature('smooth')
            if smooth_feature:
                smooth_feature.set_color(self.smooth_color_combo.currentText())
                smooth_feature.set_enabled(self.show_current_check.isChecked())
            
            # Update smoothened line color
            smoothened_feature = self.viz_manager.get_feature('smoothened')
            if smoothened_feature:
                smoothened_feature.set_color(self.smoothened_color_combo.currentText())
                smoothened_feature.set_enabled(self.show_current_check.isChecked())
            
            # Update trend line color
            trend_feature = self.viz_manager.get_feature('trend')
            if trend_feature:
                trend_feature.set_color(self.trend_color_combo.currentText())
                trend_feature.set_enabled(self.show_trend_check.isChecked())
            
            # Update current note color
            current_color = self.current_color_combo.currentText().lower()
            self.current_note_line.setPen(pg.mkPen(current_color, width=2, alpha=0.5))
            self.current_note_highlight.setBrush(pg.mkBrush(current_color, alpha=0.1))
            self.pitch_text.setColor(current_color)
            
            # Update additional overlay color
            additional_overlay_feature = self.viz_manager.get_feature('additional_overlay')
            if additional_overlay_feature:
                additional_overlay_feature.set_color(self.additional_overlay_color_combo.currentText())
                additional_overlay_feature.set_enabled(self.show_guide_check.isChecked())
            
            logger.debug("Updated feature colors")
        except Exception as e:
            logger.error(f"Error updating feature colors: {e}")

    def _get_pitch_color(self, midi_note):
        """Get the color for the pitch line based on scale accuracy."""
        if not self.scale_manager.scale_enabled or midi_note is None:
            return 'r'  # Default red color
            
        scale_notes = self.scale_manager.get_scale_notes()
        if not scale_notes:
            return 'r'
            
        # Check if the note is in the scale
        if midi_note in scale_notes:
            return 'g'  # Green for correct notes
            
        # Check if the note is close to a scale note based on sensitivity
        for scale_note in scale_notes:
            # Calculate distance to scale note
            distance = abs(midi_note - scale_note)
            
            # If within 0.5 semitones, consider it green (very close)
            if distance <= 0.5:
                return 'g'
            
            # If within sensitivity range, consider it yellow (close)
            if distance <= self.close_note_sensitivity:
                return 'y'
                
        return 'r'  # Red for wrong notes

    def _update_plot(self):
        """Update the plot with new data."""
        try:
            # Calculate frame time and adjust FPS
            current_time = time.time()
            frame_time = current_time - self.last_frame_time
            self.last_frame_time = current_time
            
            # Update frame time history
            self.frame_times.append(frame_time)
            if len(self.frame_times) > self.frame_time_window:
                self.frame_times.pop(0)
            
            # Calculate average frame time
            if len(self.frame_times) > 0:
                avg_frame_time = sum(self.frame_times) / len(self.frame_times)
                current_fps = 1.0 / avg_frame_time
                
                # Adjust target FPS based on performance
                if current_fps < self.target_fps - 5:  # If we're falling behind
                    self.target_fps = max(self.min_fps, self.target_fps - 5)
                elif current_fps > self.target_fps + 5:  # If we have headroom
                    self.target_fps = min(self.max_fps, self.target_fps + 5)
                
                # Update timer interval
                new_interval = int(1000 / self.target_fps)  # Convert to milliseconds
                if new_interval != self.update_timer.interval():
                    self.update_timer.setInterval(new_interval)
            
            # Get current time
            now = time.time()
            if self.start_time is None:
                self.start_time = now
            t = now - self.start_time
            
            # Update data
            if hasattr(self, 'current_midi') and self.current_midi is not None:
                # Only add data if it's within the current range
                half_range = self.current_range // 2
                min_note = max(24, self.center_note - half_range)
                max_note = min(72, self.center_note + half_range)
                
                if min_note <= self.current_midi <= max_note:
                    # Add to pitch buffer for smoothing
                    self.pitch_buffer.append(self.current_midi)
                    if len(self.pitch_buffer) > 10:
                        self.pitch_buffer.pop(0)
                    
                    # Calculate smoothed pitch
                    if len(self.pitch_buffer) > 1:
                        smoothed_midi = self._smooth_data(self.pitch_buffer, 15)[-1]
                        self.ydata.append(smoothed_midi)
                    else:
                        self.ydata.append(self.current_midi)
                    
                    self.last_valid_midi = self.current_midi
                    self.signal_quality = 1.0 - min(abs(self.current_midi % 12), abs((self.current_midi + 5) % 12)) / 6.0
                else:
                    # Update center note if current pitch is outside range
                    self.center_note = self.current_midi
                    self._update_note_labels()
            else:
                if self.last_valid_midi is not None:
                    self.ydata.append(self.last_valid_midi)
                else:
                    self.ydata.append(float('nan'))
                self.signal_quality = 0.0
            
            self.xdata.append(t)
            
            # Keep last 5 seconds
            while self.xdata and (self.xdata[-1] - self.xdata[0] > 5):
                self.xdata.pop(0)
                self.ydata.pop(0)
            
            # Ensure x and y data arrays are the same length
            if len(self.xdata) != len(self.ydata):
                min_len = min(len(self.xdata), len(self.ydata))
                self.xdata = self.xdata[-min_len:]
                self.ydata = self.ydata[-min_len:]
            
            # Only update visualization if we have data
            if len(self.xdata) > 0 and len(self.ydata) > 0:
                # Get color based on scale accuracy for the main line
                if self.current_midi is not None and self.scale_manager.scale_enabled:
                    pitch_color = self._get_pitch_color(self.current_midi)
                    
                    # Update statistics
                    self.stats_manager.update_statistics(pitch_color, t)
                    
                    # Create color segments for the line
                    segments = []
                    current_segment = []
                    current_color = None
                    
                    # Only create new segments when color changes
                    for i in range(len(self.xdata)):
                        if i == 0 or self._get_pitch_color(self.ydata[i]) != current_color:
                            if current_segment:
                                segments.append((current_segment, current_color))
                            current_segment = []
                            current_color = self._get_pitch_color(self.ydata[i])
                        current_segment.append((self.xdata[i], self.ydata[i]))
                    
                    if current_segment:
                        segments.append((current_segment, current_color))
                    
                    # Update the visualization with color segments if precision history is enabled
                    if self.show_precision:
                        self.viz_manager.update_with_segments(segments)
                    else:
                        # Update visualization features normally if precision history is disabled
                        self.viz_manager.update(self.xdata, self.ydata)
                else:
                    # Update visualization features normally if not in practice mode
                    self.viz_manager.update(self.xdata, self.ydata)
                
                # Update current note indicator
                if self.show_current_check.isChecked():
                    if self.current_midi is not None:
                        # Get color based on scale accuracy
                        pitch_color = self._get_pitch_color(self.current_midi)
                        current_note = midi_to_note_name(self.current_midi, self.notation)
                        self.plot_manager.update_current_note(self.xdata[-1], self.current_midi, current_note, pitch_color)
                    else:
                        self.plot_manager.hide_current_note()
                
                # Update guide line if visible
                if self.show_guide_check.isChecked():
                    if self.current_midi is not None:
                        self.plot_manager.update_guide_line(self.current_midi, True)
                    else:
                        self.plot_manager.update_guide_line(None, False)
                
                # Update x-axis limits to show last 5 seconds
                self.plot_manager.set_x_range(
                    self.xdata[-1] - 5,  # Show last 5 seconds
                    self.xdata[-1] + 0.1  # Add small buffer for smooth scrolling
                )
                
                # Update status text
                status = f"Signal Quality: {self.signal_quality:.1%}"
                if self.current_midi is not None:
                    status += f"\nCurrent Note: {midi_to_note_name(self.current_midi, self.notation)}"
                    octaves = self.zoom_slider.value() // 12
                    status += f"\nView Range: {octaves} octave{'s' if octaves > 1 else ''}"
                    if self.scale_manager.scale_enabled:
                        difficulty_map = {
                            'easy': 'Beginner',
                            'medium': 'Intermediate',
                            'hard': 'Advanced'
                        }
                        status += f"\nScale Mode: {difficulty_map[self.scale_manager.current_difficulty]}"
                self.plot_manager.update_status(status, self.xdata[-1] - 5, self.plot_widget.getViewBox().state['viewRange'][1][1])
            
        except Exception as e:
            logger.error(f"Error updating plot: {e}")

    def _reset_plot(self):
        """Reset the plot data."""
        try:
            # Clear data arrays
            self.xdata = []
            self.ydata = []
            self.start_time = None
            self.pitch_buffer = []
            self.last_valid_midi = None
            self.signal_quality = 0.0
            
            # Clear visualization
            self.viz_manager.clear()
            self.plot_manager.clear()
            
            # Reset statistics
            self.stats_manager.reset()
            
            logger.info("Plot data reset")
        except Exception as e:
            logger.error(f"Error resetting plot: {e}")

    def _update_smoothing(self, value):
        """Update smoothing factor."""
        try:
            # Convert slider value (5-50) to smoothing factor (0.05-0.5)
            self.smoothing_factor = value / 100.0
            self.smoothing_label.setText(f"{self.smoothing_factor:.2f}")
            logger.debug(f"Smoothing factor updated to {self.smoothing_factor}")
        except Exception as e:
            logger.error(f"Error updating smoothing factor: {e}")

    def _update_sensitivity(self, value):
        """Update the sensitivity for close note detection."""
        try:
            # Convert slider value (5-20) to sensitivity (0.5-2.0)
            self.close_note_sensitivity = value / 10.0
            self.sensitivity_label.setText(f"{self.close_note_sensitivity:.1f} semitones")
            logger.debug(f"Close note sensitivity updated to {self.close_note_sensitivity} semitones")
        except Exception as e:
            logger.error(f"Error updating sensitivity: {e}")

    def _toggle_precision(self, state):
        """Toggle precision history tracking."""
        self.show_precision = state == Qt.CheckState.Checked.value
        logger.debug(f"Precision history tracking {'enabled' if self.show_precision else 'disabled'}")
        
        # Update visualization immediately
        if hasattr(self, 'current_midi') and self.current_midi is not None:
            # Get historical data for the last 5 seconds
            historical_data = self.cache_manager.get_recent_data(5)
            
            # Create color segments for the line
            segments = []
            current_segment = []
            current_color = None
            
            # Only create new segments when color changes
            for data in historical_data:
                if data['color']['color'] != current_color:
                    if current_segment:
                        segments.append((current_segment, current_color))
                    current_segment = []
                    current_color = data['color']['color']
                current_segment.append((data['timestamp'], data['pitch']['smoothed']))
            
            if current_segment:
                segments.append((current_segment, current_color))
            
            # Update the visualization with color segments if precision history is enabled
            if self.show_precision:
                self.viz_manager.update_with_segments(segments)
            else:
                # Update visualization features normally if precision history is disabled
                self.viz_manager.update(self.xdata, self.ydata)

    def _toggle_raw(self, state):
        """Toggle raw pitch visualization."""
        try:
            raw_feature = self.viz_manager.get_feature('raw')
            if raw_feature:
                raw_feature.set_visible(state == Qt.CheckState.Checked.value)
            logger.debug(f"Raw pitch visualization {'enabled' if state else 'disabled'}")
        except Exception as e:
            logger.error(f"Error toggling raw pitch: {e}")

    def _toggle_trend(self, state):
        """Toggle trend line visualization."""
        try:
            trend_feature = self.viz_manager.get_feature('trend')
            if trend_feature:
                trend_feature.set_visible(state == Qt.CheckState.Checked.value)
            logger.debug(f"Trend line visualization {'enabled' if state else 'disabled'}")
        except Exception as e:
            logger.error(f"Error toggling trend line: {e}")

    def _toggle_current(self, state):
        """Toggle current note visualization."""
        try:
            if state == Qt.CheckState.Checked.value:
                self.current_note_line.setVisible(True)
                self.current_note_highlight.setVisible(True)
                self.pitch_text.setVisible(True)
            else:
                self.current_note_line.setVisible(False)
                self.current_note_highlight.setVisible(False)
                self.pitch_text.setVisible(False)
            logger.debug(f"Current note visualization {'enabled' if state else 'disabled'}")
        except Exception as e:
            logger.error(f"Error toggling current note: {e}")

    def _toggle_guide(self, state):
        """Toggle guide line visibility."""
        try:
            if state == Qt.CheckState.Checked.value:
                self.guide_line.setVisible(True)
            else:
                self.guide_line.setVisible(False)
            logger.debug(f"Guide line {'enabled' if state else 'disabled'}")
        except Exception as e:
            logger.error(f"Error toggling guide line: {e}")

    def _exit_application(self):
        """Clean up and exit the application."""
        try:
            # Stop the update timer
            self.update_timer.stop()
            
            # Stop audio capture if active
            if hasattr(self, 'audio_capture'):
                self.audio_capture.stop()
            
            # Clear visualization
            self.viz_manager.clear()
            
            # Shutdown cache manager
            if hasattr(self, 'cache_manager'):
                self.cache_manager.shutdown()
            
            # Close the window
            self.close()
            
            logger.info("Application exited cleanly")
        except Exception as e:
            logger.error(f"Error during application exit: {e}")
            self.close()

    def _toggle_statistics(self, state):
        """Toggle statistics window visibility."""
        if state == Qt.CheckState.Checked.value:
            self.stats_window.show()
        else:
            self.stats_window.hide()
            
    def _init_statistics(self):
        """Initialize the statistics window."""
        self.stats_window = StatisticsWindow(self)
        self.stats_window.hide()  # Hide by default
        
    def _toggle_guide(self, state):
        """Toggle guide line visibility."""
        if state == Qt.CheckState.Checked.value:
            self.guide_line.setVisible(True)
        else:
            self.guide_line.setVisible(False)

    def _init_plot(self):
        """Initialize the plot widget."""
        try:
            # Create plot manager
            self.plot_manager = PlotManager(self.plot_widget)
            
            # Create visualization manager
            self.viz_manager = VisualizationManager(self.plot_widget)
            
            # Create statistics manager
            self.stats_manager = StatisticsManager(self)
            self.right_layout.addWidget(self.stats_manager.get_panel())
            
            # Initialize current note line
            self.current_note_line = pg.InfiniteLine(
                angle=90,
                pen=pg.mkPen('r', width=2, alpha=0.5)
            )
            self.plot_widget.addItem(self.current_note_line)
            
            # Initialize current note highlight
            self.current_note_highlight = pg.LinearRegionItem(
                brush=pg.mkBrush('r', alpha=0.1)
            )
            self.plot_widget.addItem(self.current_note_highlight)
            
            # Initialize pitch text
            self.pitch_text = pg.TextItem(
                text="",
                color='r',
                anchor=(0, 0)
            )
            self.plot_widget.addItem(self.pitch_text)
            
            # Initialize noise gate controls
            self.noise_gate_check = QCheckBox("Enable Noise Gate")
            self.noise_gate_check.setChecked(True)
            self.noise_gate_check.stateChanged.connect(self._toggle_noise_gate)
            
            self.noise_gate_slider = QDoubleSpinBox()
            self.noise_gate_slider.setRange(0.0, 0.1)
            self.noise_gate_slider.setSingleStep(0.001)
            self.noise_gate_slider.setValue(0.02)
            self.noise_gate_slider.valueChanged.connect(self._update_noise_gate)
            
            # Add noise gate controls to menu
            noise_gate_layout = QHBoxLayout()
            noise_gate_layout.addWidget(self.noise_gate_check)
            noise_gate_layout.addWidget(self.noise_gate_slider)
            self.menu_layout.addLayout(noise_gate_layout)
            
            logger.debug("Plot initialized")
        except Exception as e:
            logger.error(f"Error initializing plot: {e}")
            raise

    def _toggle_noise_gate(self, state):
        """Toggle noise gate."""
        try:
            if hasattr(self, 'audio_processor'):
                self.audio_processor.set_noise_gate_enabled(state == Qt.CheckState.Checked.value)
            logger.debug(f"Noise gate {'enabled' if state else 'disabled'}")
        except Exception as e:
            logger.error(f"Error toggling noise gate: {e}")

    def _update_noise_gate(self, value):
        """Update noise gate threshold."""
        try:
            if hasattr(self, 'audio_processor'):
                self.audio_processor.set_noise_gate_threshold(value)
            logger.debug(f"Noise gate threshold updated to {value}")
        except Exception as e:
            logger.error(f"Error updating noise gate threshold: {e}")

    def get_noise_gate_threshold(self):
        """Get the current noise gate threshold."""
        return self.noise_gate_slider.value() if hasattr(self, 'noise_gate_check') and self.noise_gate_check.isChecked() else 0.0

    def update_pitch(self, pitch, midi):
        """Update the current pitch data."""
        self.current_midi = midi
        if midi is not None:
            logger.debug(f"Pitch updated: {midi_to_note_name(midi)}")

    def _toggle_playback(self):
        """Toggle playback state."""
        self.is_playing = not self.is_playing
        if self.is_playing:
            self.play_button.setText("Pause")
            self.update_timer.start(16)
        else:
            self.play_button.setText("Play")
            self.update_timer.stop()
        logger.info(f"Playback {'started' if self.is_playing else 'paused'}") 