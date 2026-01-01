from .base import VisualizationFeature
import numpy as np
import logging
import pyqtgraph as pg
import time
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor

logger = logging.getLogger('PitchWiz.UI')

class RawPitchFeature(VisualizationFeature):
    """Raw pitch visualization feature."""
    
    def __init__(self, plot_widget):
        super().__init__(plot_widget, "Raw Pitch")
        self.set_color('blue')
        self.set_width(2)
        self.set_alpha(0.7)
        # Set lowest z-value to ensure this line appears at the bottom
        self.plot_item.setZValue(0)
        self.segments = []  # List of (points, color) tuples
        self.last_update_time = 0
        self.update_interval = 0.016  # ~60 FPS
        
        # Create a separate plot item for precision history
        self.precision_plot = pg.PlotDataItem(
            pen=pg.mkPen('r', width=3, alpha=0.8),
            connect='finite'
        )
        self.plot_widget.addItem(self.precision_plot)
        
        # Create visual feedback items
        self.feedback_items = []
        self.feedback_duration = 0.5  # Duration of feedback in seconds
        self.feedback_times = []
        
        # Pre-allocate numpy arrays for better performance
        self.x_buffer = np.zeros(1000, dtype=np.float64)
        self.y_buffer = np.zeros(1000, dtype=np.float64)
        self.color_buffer = np.zeros(1000, dtype=np.int32)
        self.buffer_size = 0
        
        self.fade_timer = QTimer()
        self.fade_timer.timeout.connect(self._update_fade)
        self.fade_timer.start(16)  # ~60 FPS
        
    def update(self, xdata, ydata):
        """Update raw pitch visualization."""
        if self.enabled and self.visible and len(ydata) > 0:
            # Use numpy arrays for better performance
            if not isinstance(xdata, np.ndarray):
                xdata = np.array(xdata, dtype=np.float64)
            if not isinstance(ydata, np.ndarray):
                ydata = np.array(ydata, dtype=np.float64)
                
            self.plot_item.setData(xdata, ydata)
            
    def update_with_segments(self, segments):
        """Update visualization with colored line segments.
        
        Args:
            segments: List of (x_array, y_array, color) tuples where x_array and y_array are numpy arrays
        """
        if not self.enabled or not self.visible:
            return
            
        try:
            # Check if enough time has passed since last update
            current_time = time.time()
            if current_time - self.last_update_time < self.update_interval:
                return
                
            # Clear existing segments
            for segment in self.segments:
                self.plot_widget.removeItem(segment)
            self.segments = []
            
            # Create a single continuous line for precision history
            all_x = []
            all_y = []
            all_colors = []
            
            for points, color in segments:
                if len(points) > 1:
                    x, y = zip(*points)
                    all_x.extend(x)
                    all_y.extend(y)
                    all_colors.extend([color] * len(x))
            
            if all_x and all_y:
                # Create a gradient pen that changes color based on precision
                pen = pg.mkPen({
                    'color': (255, 0, 0),  # Default red
                    'width': 3,
                    'style': Qt.PenStyle.SolidLine
                })
                
                # Update the precision plot
                self.precision_plot.setData(
                    x=all_x,
                    y=all_y,
                    pen=pen
                )
                
                # Create color segments for the precision line
                current_color = None
                start_idx = 0
                
                for i, color in enumerate(all_colors):
                    if color != current_color:
                        if current_color is not None:
                            # Create a segment for the previous color
                            segment = pg.PlotDataItem(
                                x=all_x[start_idx:i],
                                y=all_y[start_idx:i],
                                pen=pg.mkPen(current_color, width=3, alpha=0.8)
                            )
                            self.plot_widget.addItem(segment)
                            self.segments.append(segment)
                        current_color = color
                        start_idx = i
                
                # Add the last segment
                if current_color is not None:
                    segment = pg.PlotDataItem(
                        x=all_x[start_idx:],
                        y=all_y[start_idx:],
                        pen=pg.mkPen(current_color, width=3, alpha=0.8)
                    )
                    self.plot_widget.addItem(segment)
                    self.segments.append(segment)
                    
                    # Add visual feedback for color changes
                    if len(all_x) > 1:
                        self._add_visual_feedback(all_x[-1], all_y[-1], current_color)
            
            self.last_update_time = current_time
                    
        except Exception as e:
            logger.error(f"Error updating raw pitch segments: {e}")
            
    def _add_visual_feedback(self, x, y, color):
        """Add visual feedback for pitch changes.
        
        Args:
            x: X coordinate
            y: Y coordinate
            color: Color of the feedback
        """
        try:
            current_time = time.time()
            
            # Remove old feedback items
            while self.feedback_times and current_time - self.feedback_times[0] > self.feedback_duration:
                if self.feedback_items:
                    self.plot_widget.removeItem(self.feedback_items.pop(0))
                self.feedback_times.pop(0)
            
            # Create new feedback item
            feedback = pg.ScatterPlotItem(
                x=[x],
                y=[y],
                size=20,
                pen=pg.mkPen(color, width=2),
                brush=pg.mkBrush(color, alpha=0.3)
            )
            self.plot_widget.addItem(feedback)
            self.feedback_items.append(feedback)
            self.feedback_times.append(current_time)
            
        except Exception as e:
            logger.error(f"Error adding visual feedback: {e}")
            
    def _color_to_int(self, color):
        """Convert color string to integer for faster comparison."""
        color_map = {'r': 0, 'g': 1, 'y': 2, 'b': 3}
        return color_map.get(color.lower(), 0)
        
    def _int_to_color(self, color_int):
        """Convert integer back to color string."""
        color_map = {0: 'r', 1: 'g', 2: 'y', 3: 'b'}
        return color_map.get(color_int, 'r')
            
    def clear(self):
        """Clear all visualization data."""
        try:
            # Remove all segment plot items
            for segment in self.segments:
                self.plot_widget.removeItem(segment)
            self.segments = []
            self.plot_item.setData([], [])
            self.precision_plot.setData([], [])
            
            # Clear feedback items
            for item in self.feedback_items:
                self.plot_widget.removeItem(item)
            self.feedback_items = []
            self.feedback_times = []
            
            self.buffer_size = 0
        except Exception as e:
            logger.error(f"Error clearing raw pitch visualization: {e}")

    def _update_fade(self):
        # Fade out visual feedback items
        for item in self.feedback_items[:]:
            item.alpha -= 0.02  # Fade out over ~0.5 seconds
            if item.alpha <= 0:
                self.plot_widget.removeItem(item)
                self.feedback_items.remove(item)

class MusicalSmoothedFeature(VisualizationFeature):
    """Musical interval-aware smoothed line feature."""
    
    def __init__(self, plot_widget, smoothing=0.2):
        super().__init__(plot_widget, "Musical Smoothed")
        self.smoothing = smoothing
        self.set_color('cyan')  # Distinct color for musical smoothing
        self.set_width(3)
        self.set_alpha(0.9)
        # Set higher z-value to ensure this line appears above raw data
        self.plot_item.setZValue(25)
        self.last_stable_note = None
        self.stability_counter = 0
        self.stability_threshold = 3  # Number of consistent readings to consider a note stable
        self.smoothed_value = None
        
    def update(self, xdata, ydata):
        """Update musical smoothed visualization."""
        if self.enabled and self.visible and len(ydata) > 0:
            current_note = ydata[-1]
            
            # Initialize if first run
            if self.smoothed_value is None:
                self.smoothed_value = current_note
                self.last_stable_note = current_note
                return
            
            # Check for note stability
            if abs(current_note - self.last_stable_note) < 0.5:
                self.stability_counter += 1
            else:
                self.stability_counter = 0
                self.last_stable_note = current_note
            
            # Apply musical smoothing
            if self.stability_counter >= self.stability_threshold:
                # Calculate the musical interval
                interval = current_note - self.smoothed_value
                
                # Apply musical smoothing based on interval size
                if abs(interval) > 1.0:  # If interval is more than a semitone
                    # Smooth the transition based on the interval size
                    transition_factor = min(0.3, self.smoothing * (1.0 / abs(interval)))
                    self.smoothed_value += (current_note - self.smoothed_value) * transition_factor
                else:
                    # For small intervals, use normal smoothing
                    self.smoothed_value += (current_note - self.smoothed_value) * self.smoothing
            
            # Create smoothed data
            smoothed_x = xdata
            smoothed_y = [self.smoothed_value] * len(xdata)
            
            self.plot_item.setData(smoothed_x, smoothed_y)
            
    def set_smoothing(self, smoothing):
        """Set the smoothing factor."""
        self.smoothing = max(0.1, min(0.9, smoothing))
        
    def get_settings(self):
        """Get the current settings of the feature."""
        settings = super().get_settings()
        settings.update({
            'smoothing': self.smoothing
        })
        return settings
        
    def set_settings(self, settings):
        """Set the settings of the feature."""
        super().set_settings(settings)
        if 'smoothing' in settings:
            self.set_smoothing(settings['smoothing'])

class SmoothTransitionFeature(VisualizationFeature):
    """Smooth transition between notes visualization feature."""
    
    def __init__(self, plot_widget, transition_speed=0.2):
        super().__init__(plot_widget, "Smooth Transition")
        self.transition_speed = transition_speed
        self.set_color('magenta')  # Distinct color for transitions
        self.set_width(3)
        self.set_alpha(0.9)
        # Set higher z-value to ensure this line appears above raw data
        self.plot_item.setZValue(50)
        self.current_target = None
        self.current_value = None
        self.last_stable_note = None
        self.stability_counter = 0
        self.stability_threshold = 5  # Number of consistent readings to consider a note stable
        
    def update(self, xdata, ydata):
        """Update smooth transition visualization."""
        if self.enabled and self.visible and len(ydata) > 0:
            current_note = ydata[-1]
            
            # Initialize if first run
            if self.current_value is None:
                self.current_value = current_note
                self.current_target = current_note
                self.last_stable_note = current_note
                return
            
            # Check for note stability
            if abs(current_note - self.last_stable_note) < 0.5:
                self.stability_counter += 1
            else:
                self.stability_counter = 0
                self.last_stable_note = current_note
            
            # Only update target if we have a stable note
            if self.stability_counter >= self.stability_threshold:
                # Check if the new note is significantly different
                if abs(current_note - self.current_target) > 0.5:
                    # Calculate the musical interval
                    interval = current_note - self.current_target
                    
                    # Apply musical smoothing
                    if abs(interval) > 1.0:  # If interval is more than a semitone
                        # Smooth the transition based on the interval size
                        transition_factor = min(0.3, self.transition_speed * (1.0 / abs(interval)))
                        self.current_target = current_note
                        self.current_value += (self.current_target - self.current_value) * transition_factor
                    else:
                        # For small intervals, use normal smoothing
                        self.current_target = current_note
                        self.current_value += (self.current_target - self.current_value) * self.transition_speed
            
            # Create smooth transition data
            transition_x = xdata
            transition_y = [self.current_value] * len(xdata)
            
            self.plot_item.setData(transition_x, transition_y)
            
    def set_transition_speed(self, speed):
        """Set the transition speed."""
        self.transition_speed = max(0.1, min(0.9, speed))
        
    def get_settings(self):
        """Get the current settings of the feature."""
        settings = super().get_settings()
        settings.update({
            'transition_speed': self.transition_speed
        })
        return settings
        
    def set_settings(self, settings):
        """Set the settings of the feature."""
        super().set_settings(settings)
        if 'transition_speed' in settings:
            self.set_transition_speed(settings['transition_speed'])

class ProcessedPitchFeature(VisualizationFeature):
    """Processed pitch visualization feature."""
    
    def __init__(self, plot_widget, window_size=15, smoothing=0.15):
        super().__init__(plot_widget, "Processed Pitch")
        self.window_size = window_size
        self.smoothing = smoothing
        self.set_color('red')
        self.set_width(3)
        self.set_alpha(0.9)
        # Set higher z-value to ensure this line appears above raw data
        self.plot_item.setZValue(75)
        
    def update(self, xdata, ydata):
        """Update processed pitch visualization."""
        if self.enabled and self.visible and len(ydata) >= self.window_size:
            processed_x = xdata[self.window_size-1:]
            processed_y = self._process_data(ydata, self.window_size)
            if len(processed_x) == len(processed_y):
                self.plot_item.setData(processed_x, processed_y)
                
    def _process_data(self, data, window_size):
        """Apply processing to the data."""
        try:
            if len(data) < 2:
                return data
            
            processed = [data[0]]
            for i in range(1, len(data)):
                if not np.isnan(data[i]):
                    # Apply smoothing
                    processed.append(self.smoothing * data[i] + (1 - self.smoothing) * processed[-1])
                else:
                    processed.append(processed[-1])
            
            return processed
        except Exception as e:
            logger.error(f"Error processing data: {e}")
            return data
            
    def set_smoothing(self, smoothing):
        """Set the smoothing factor."""
        self.smoothing = max(0.1, min(0.9, smoothing))
        
    def set_window_size(self, window_size):
        """Set the window size."""
        self.window_size = max(10, min(50, window_size))
        
    def get_settings(self):
        """Get the current settings of the feature."""
        settings = super().get_settings()
        settings.update({
            'smoothing': self.smoothing,
            'window_size': self.window_size
        })
        return settings
        
    def set_settings(self, settings):
        """Set the settings of the feature."""
        super().set_settings(settings)
        if 'smoothing' in settings:
            self.set_smoothing(settings['smoothing'])
        if 'window_size' in settings:
            self.set_window_size(settings['window_size'])

class SmoothenedLineFeature(VisualizationFeature):
    """Double-smoothed pitch visualization feature."""
    
    def __init__(self, plot_widget, window_size=15):
        super().__init__(plot_widget, "Smoothened Line")
        self.window_size = window_size
        self.set_color('green')
        self.set_width(3)
        self.set_alpha(0.9)
        # Set higher z-value to ensure this line appears above processed data
        self.plot_item.setZValue(75)
        
    def update(self, xdata, ydata):
        """Update smoothened line visualization."""
        if self.enabled and self.visible and len(ydata) >= self.window_size:
            smoothened_x = xdata[self.window_size-1:]
            smoothened_y = self._double_smooth_data(ydata, self.window_size)
            if len(smoothened_x) == len(smoothened_y):
                self.plot_item.setData(smoothened_x, smoothened_y)
                
    def _double_smooth_data(self, data, window_size):
        """Apply double exponential smoothing to the data."""
        try:
            if len(data) < 2:
                return data
            
            # First smoothing pass
            first_smooth = [data[0]]
            for i in range(1, len(data)):
                if not np.isnan(data[i]):
                    first_smooth.append(0.15 * data[i] + 0.85 * first_smooth[-1])
                else:
                    first_smooth.append(first_smooth[-1])
            
            # Second smoothing pass
            second_smooth = [first_smooth[0]]
            for i in range(1, len(first_smooth)):
                if not np.isnan(first_smooth[i]):
                    second_smooth.append(0.15 * first_smooth[i] + 0.85 * second_smooth[-1])
                else:
                    second_smooth.append(second_smooth[-1])
            
            return second_smooth
        except Exception as e:
            logger.error(f"Error double smoothing data: {e}")
            return data

class TrendLineFeature(VisualizationFeature):
    """Trend line visualization feature."""
    
    def __init__(self, plot_widget, window_size=45):
        super().__init__(plot_widget, "Trend Line")
        self.window_size = window_size
        self.set_color('purple')
        self.set_width(4)
        self.set_alpha(0.8)
        # Set higher z-value to ensure this line appears above smoothened data
        self.plot_item.setZValue(100)
        
    def update(self, xdata, ydata):
        """Update trend line visualization."""
        if self.enabled and self.visible and len(ydata) >= self.window_size:
            trend_x = xdata[self.window_size-1:]
            trend_y = self._calculate_trend(ydata, self.window_size)
            if len(trend_x) == len(trend_y):
                self.plot_item.setData(trend_x, trend_y)
                
    def _calculate_trend(self, data, window_size):
        """Calculate a longer-term trend using moving average."""
        try:
            if len(data) < window_size:
                return data
            
            # Ensure data is numpy array
            data = np.array(data)
            
            # Calculate moving average
            trend = np.convolve(data, np.ones(window_size)/window_size, mode='valid')
            
            # Pad the beginning to match input length
            padding = np.full(window_size - 1, trend[0])
            return np.concatenate([padding, trend])
        except Exception as e:
            logger.error(f"Error calculating trend: {e}")
            return data

class OverlayLineFeature(VisualizationFeature):
    """Configurable overlay line visualization feature."""
    
    def __init__(self, plot_widget, window_size=20, smoothing=0.3):
        super().__init__(plot_widget, "Overlay Line")
        self.window_size = window_size
        self.smoothing = smoothing
        self.set_color('orange')
        self.set_width(4)
        self.set_alpha(0.8)
        # Set highest z-value to ensure this line appears on top
        self.plot_item.setZValue(150)
        
    def update(self, xdata, ydata):
        """Update overlay line visualization."""
        if self.enabled and self.visible and len(ydata) >= self.window_size:
            overlay_x = xdata[self.window_size-1:]
            overlay_y = self._smooth_data(ydata, self.window_size)
            if len(overlay_x) == len(overlay_y):
                self.plot_item.setData(overlay_x, overlay_y)
                
    def _smooth_data(self, data, window_size):
        """Apply configurable smoothing to the data."""
        try:
            if len(data) < 2:
                return data
            
            smoothed = [data[0]]
            for i in range(1, len(data)):
                if not np.isnan(data[i]):
                    smoothed.append(self.smoothing * data[i] + (1 - self.smoothing) * smoothed[-1])
                else:
                    smoothed.append(smoothed[-1])
            
            return smoothed
        except Exception as e:
            logger.error(f"Error smoothing overlay data: {e}")
            return data
            
    def set_smoothing(self, smoothing):
        """Set the smoothing factor."""
        self.smoothing = max(0.1, min(0.9, smoothing))
        
    def set_window_size(self, window_size):
        """Set the window size."""
        self.window_size = max(10, min(50, window_size))
        
    def get_settings(self):
        """Get the current settings of the feature."""
        settings = super().get_settings()
        settings.update({
            'smoothing': self.smoothing,
            'window_size': self.window_size
        })
        return settings
        
    def set_settings(self, settings):
        """Set the settings of the feature."""
        super().set_settings(settings)
        if 'smoothing' in settings:
            self.set_smoothing(settings['smoothing'])
        if 'window_size' in settings:
            self.set_window_size(settings['window_size'])

class AdditionalOverlayFeature(VisualizationFeature):
    """Additional overlay line that renders on top of other lines."""
    
    def __init__(self, plot_widget, window_size=30, smoothing=0.2):
        super().__init__(plot_widget, "Additional Overlay")
        self.window_size = window_size
        self.smoothing = smoothing
        self.set_color('cyan')  # Distinct color
        self.set_width(3)
        self.set_alpha(0.9)
        # Set highest z-value to ensure this line appears on top
        self.plot_item.setZValue(200)
        
    def update(self, xdata, ydata):
        """Update additional overlay visualization."""
        if self.enabled and self.visible and len(ydata) >= self.window_size:
            overlay_x = xdata[self.window_size-1:]
            overlay_y = self._smooth_data(ydata, self.window_size)
            if len(overlay_x) == len(overlay_y):
                self.plot_item.setData(overlay_x, overlay_y)
                
    def _smooth_data(self, data, window_size):
        """Apply stronger smoothing to the data."""
        try:
            if len(data) < 2:
                return data
            
            # First pass - basic smoothing
            first_smooth = [data[0]]
            for i in range(1, len(data)):
                if not np.isnan(data[i]):
                    first_smooth.append(self.smoothing * data[i] + (1 - self.smoothing) * first_smooth[-1])
                else:
                    first_smooth.append(first_smooth[-1])
            
            # Second pass - additional smoothing
            second_smooth = [first_smooth[0]]
            for i in range(1, len(first_smooth)):
                if not np.isnan(first_smooth[i]):
                    second_smooth.append(self.smoothing * first_smooth[i] + (1 - self.smoothing) * second_smooth[-1])
                else:
                    second_smooth.append(second_smooth[-1])
            
            return second_smooth
        except Exception as e:
            logger.error(f"Error smoothing additional overlay data: {e}")
            return data
            
    def set_smoothing(self, smoothing):
        """Set the smoothing factor."""
        self.smoothing = max(0.1, min(0.9, smoothing))
        
    def set_window_size(self, window_size):
        """Set the window size."""
        self.window_size = max(20, min(60, window_size))
        
    def get_settings(self):
        """Get the current settings of the feature."""
        settings = super().get_settings()
        settings.update({
            'smoothing': self.smoothing,
            'window_size': self.window_size
        })
        return settings
        
    def set_settings(self, settings):
        """Set the settings of the feature."""
        super().set_settings(settings)
        if 'smoothing' in settings:
            self.set_smoothing(settings['smoothing'])
        if 'window_size' in settings:
            self.set_window_size(settings['window_size']) 