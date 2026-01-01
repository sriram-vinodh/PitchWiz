import pyqtgraph as pg
import logging
from ..utils.note_utils import midi_to_note_name

logger = logging.getLogger('PitchWiz.UI')

class PlotManager:
    def __init__(self, plot_widget):
        self.plot_widget = plot_widget
        self._init_plot()
        
    def _init_plot(self):
        """Initialize the plot widget."""
        try:
            # Create current note indicator with better visibility
            self.current_note_line = pg.InfiniteLine(angle=90, pen=pg.mkPen('r', width=2, alpha=0.5))
            self.plot_widget.addItem(self.current_note_line)
            
            # Add current note highlight
            self.current_note_highlight = pg.LinearRegionItem(
                brush=pg.mkBrush('r', alpha=0.1),
                movable=False
            )
            self.plot_widget.addItem(self.current_note_highlight)
            
            # Add status text with better visibility
            self.status_text = pg.TextItem(
                text="",
                color=(0, 0, 0),
                anchor=(0, 0),
                fill=pg.mkBrush('w', alpha=0.8)
            )
            self.plot_widget.addItem(self.status_text)
            
            # Add current pitch display with better visibility
            self.pitch_text = pg.TextItem(
                text="",
                color=(255, 0, 0),  # Red color for current note
                anchor=(1, 0),
                fill=pg.mkBrush('w', alpha=0.8)
            )
            self.plot_widget.addItem(self.pitch_text)
            
            # Initialize guide line
            self.guide_line = pg.InfiniteLine(
                angle=0,
                pen=pg.mkPen('orange', width=2, alpha=0.5)
            )
            self.plot_widget.addItem(self.guide_line)
            self.guide_line.setVisible(False)
            
            logger.debug("Plot widget initialized")
        except Exception as e:
            logger.error(f"Error initializing plot: {e}")
            raise
            
    def update_current_note(self, x, y, note_name, color):
        """Update the current note indicator."""
        try:
            self.current_note_line.setPos(x)
            self.current_note_line.setVisible(True)
            
            # Update line and highlight colors
            self.current_note_line.setPen(pg.mkPen(color, width=2, alpha=0.5))
            self.current_note_highlight.setBrush(pg.mkBrush(color, alpha=0.1))
            
            # Update current note display
            self.pitch_text.setText(f"Current Note: {note_name}")
            self.pitch_text.setPos(x, y)
            self.pitch_text.setColor(color)
            self.pitch_text.setVisible(True)
        except Exception as e:
            logger.error(f"Error updating current note: {e}")
            
    def hide_current_note(self):
        """Hide the current note indicator."""
        try:
            self.current_note_line.setVisible(False)
            self.current_note_highlight.setVisible(False)
            self.pitch_text.setVisible(False)
        except Exception as e:
            logger.error(f"Error hiding current note: {e}")
            
    def update_guide_line(self, y, visible):
        """Update the guide line position and visibility."""
        try:
            if visible:
                self.guide_line.setPos(y)
                self.guide_line.setVisible(True)
            else:
                self.guide_line.setVisible(False)
        except Exception as e:
            logger.error(f"Error updating guide line: {e}")
            
    def update_status(self, text, x, y):
        """Update the status text."""
        try:
            self.status_text.setText(text)
            self.status_text.setPos(x, y)
        except Exception as e:
            logger.error(f"Error updating status: {e}")
            
    def set_x_range(self, min_x, max_x):
        """Set the x-axis range."""
        try:
            self.plot_widget.setXRange(min_x, max_x)
        except Exception as e:
            logger.error(f"Error setting x range: {e}")
            
    def set_y_range(self, min_y, max_y):
        """Set the y-axis range."""
        try:
            self.plot_widget.setYRange(min_y, max_y)
        except Exception as e:
            logger.error(f"Error setting y range: {e}")
            
    def clear(self):
        """Clear all plot items."""
        try:
            self.plot_widget.clear()
            self._init_plot()
        except Exception as e:
            logger.error(f"Error clearing plot: {e}") 