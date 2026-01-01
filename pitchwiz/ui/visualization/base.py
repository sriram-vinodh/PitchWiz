from abc import ABC, abstractmethod
import pyqtgraph as pg
import numpy as np
import logging

logger = logging.getLogger('PitchWiz.UI')

class VisualizationFeature(ABC):
    """Base class for visualization features."""
    
    def __init__(self, plot_widget, name):
        self.plot_widget = plot_widget
        self.name = name
        self.enabled = True
        self.visible = True
        self.color = 'blue'
        self.width = 2
        self.alpha = 0.7
        self._init_plot_item()
        
    def _init_plot_item(self):
        """Initialize the plot item."""
        try:
            self.plot_item = pg.PlotDataItem(
                pen=pg.mkPen(self.color, width=self.width, alpha=self.alpha)
            )
            self.plot_widget.addItem(self.plot_item)
            logger.debug(f"Initialized plot item for {self.name}")
        except Exception as e:
            logger.error(f"Error initializing plot item for {self.name}: {e}")
            raise
        
    def update(self, xdata, ydata):
        """Update the visualization with new data."""
        if self.enabled and self.visible and len(ydata) > 0:
            try:
                self.plot_item.setData(xdata, ydata)
            except Exception as e:
                logger.error(f"Error updating {self.name}: {e}")
                
    def set_color(self, color):
        """Set the color of the visualization."""
        try:
            self.color = color
            self.plot_item.setPen(pg.mkPen(color, width=self.width, alpha=self.alpha))
        except Exception as e:
            logger.error(f"Error setting color for {self.name}: {e}")
            
    def set_width(self, width):
        """Set the width of the visualization."""
        try:
            self.width = width
            self.plot_item.setPen(pg.mkPen(self.color, width=width, alpha=self.alpha))
        except Exception as e:
            logger.error(f"Error setting width for {self.name}: {e}")
            
    def set_alpha(self, alpha):
        """Set the alpha of the visualization."""
        try:
            self.alpha = alpha
            self.plot_item.setPen(pg.mkPen(self.color, width=self.width, alpha=alpha))
        except Exception as e:
            logger.error(f"Error setting alpha for {self.name}: {e}")
            
    def set_enabled(self, enabled):
        """Set whether the feature is enabled."""
        self.enabled = enabled
        if not enabled:
            self.plot_item.setData([], [])
            
    def set_visible(self, visible):
        """Set whether the feature is visible."""
        self.visible = visible
        self.plot_item.setVisible(visible)
        
    def is_enabled(self):
        """Check if the feature is enabled."""
        return self.enabled
        
    def is_visible(self):
        """Check if the feature is visible."""
        return self.visible
        
    def clear(self):
        """Clear the visualization data."""
        try:
            self.plot_item.setData([], [])
        except Exception as e:
            logger.error(f"Error clearing {self.name}: {e}")
            
    def get_settings(self):
        """Get the current settings of the feature."""
        return {
            'enabled': self.enabled,
            'visible': self.visible,
            'color': self.color,
            'width': self.width,
            'alpha': self.alpha
        }
        
    def set_settings(self, settings):
        """Set the settings of the feature."""
        if 'enabled' in settings:
            self.set_enabled(settings['enabled'])
        if 'visible' in settings:
            self.set_visible(settings['visible'])
        if 'color' in settings:
            self.set_color(settings['color'])
        if 'width' in settings:
            self.set_width(settings['width'])
        if 'alpha' in settings:
            self.set_alpha(settings['alpha'])
        
    @abstractmethod
    def update(self, xdata, ydata):
        """Update the visualization with new data."""
        pass 