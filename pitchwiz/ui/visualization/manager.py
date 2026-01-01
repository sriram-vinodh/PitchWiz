import pyqtgraph as pg
import logging
from .features import (
    RawPitchFeature,
    MusicalSmoothedFeature,
    SmoothTransitionFeature,
    ProcessedPitchFeature,
    SmoothenedLineFeature,
    TrendLineFeature,
    OverlayLineFeature,
    AdditionalOverlayFeature
)

logger = logging.getLogger('PitchWiz.UI')

class VisualizationManager:
    """Manages all visualization features."""
    
    def __init__(self, plot_widget):
        self.plot_widget = plot_widget
        self.features = {}
        self._init_features()
        
    def _init_features(self):
        """Initialize all visualization features."""
        try:
            # Create features
            self.features['raw'] = RawPitchFeature(self.plot_widget)
            self.features['musical'] = MusicalSmoothedFeature(self.plot_widget)
            self.features['transition'] = SmoothTransitionFeature(self.plot_widget)
            self.features['processed'] = ProcessedPitchFeature(self.plot_widget)
            self.features['smoothened'] = SmoothenedLineFeature(self.plot_widget)
            self.features['trend'] = TrendLineFeature(self.plot_widget)
            self.features['overlay'] = OverlayLineFeature(self.plot_widget)
            self.features['additional'] = AdditionalOverlayFeature(self.plot_widget)
            
            # Set initial visibility
            self.features['raw'].set_visible(True)
            self.features['musical'].set_visible(True)
            self.features['transition'].set_visible(True)
            self.features['processed'].set_visible(True)
            self.features['smoothened'].set_visible(True)
            self.features['trend'].set_visible(True)
            self.features['overlay'].set_visible(False)
            self.features['additional'].set_visible(False)
            
            logger.debug("Initialized visualization features")
        except Exception as e:
            logger.error(f"Error initializing visualization features: {e}")
            raise
            
    def get_feature(self, name):
        """Get a feature by name."""
        return self.features.get(name)
        
    def update(self, xdata, ydata):
        """Update all enabled features with new data."""
        try:
            for feature in self.features.values():
                if feature.is_enabled() and feature.is_visible():
                    feature.update(xdata, ydata)
        except Exception as e:
            logger.error(f"Error updating visualization features: {e}")
            
    def update_with_segments(self, segments):
        """Update features with segmented data."""
        try:
            for feature in self.features.values():
                if feature.is_enabled() and feature.is_visible():
                    if hasattr(feature, 'update_with_segments'):
                        feature.update_with_segments(segments)
                    else:
                        feature.update([x for x, _ in segments], [y for _, y in segments])
        except Exception as e:
            logger.error(f"Error updating visualization features with segments: {e}")
            
    def clear(self):
        """Clear all visualization data."""
        try:
            for feature in self.features.values():
                feature.clear()
        except Exception as e:
            logger.error(f"Error clearing visualization features: {e}")
            
    def set_display_mode(self, mode):
        """Set the display mode for all features."""
        try:
            for feature in self.features.values():
                if hasattr(feature, 'set_display_mode'):
                    feature.set_display_mode(mode)
        except Exception as e:
            logger.error(f"Error setting display mode: {e}")
            
    def set_feature_visible(self, name, visible):
        """Set the visibility of a specific feature."""
        try:
            if name in self.features:
                self.features[name].set_visible(visible)
        except Exception as e:
            logger.error(f"Error setting feature visibility: {e}")
            
    def set_feature_enabled(self, name, enabled):
        """Set the enabled state of a specific feature."""
        try:
            if name in self.features:
                self.features[name].set_enabled(enabled)
        except Exception as e:
            logger.error(f"Error setting feature enabled state: {e}")
            
    def set_feature_color(self, name, color):
        """Set the color of a specific feature."""
        try:
            if name in self.features:
                self.features[name].set_color(color)
        except Exception as e:
            logger.error(f"Error setting feature color: {e}")
            
    def set_feature_width(self, name, width):
        """Set the width of a specific feature."""
        try:
            if name in self.features:
                self.features[name].set_width(width)
        except Exception as e:
            logger.error(f"Error setting feature width: {e}")
            
    def set_feature_alpha(self, name, alpha):
        """Set the alpha of a specific feature."""
        try:
            if name in self.features:
                self.features[name].set_alpha(alpha)
        except Exception as e:
            logger.error(f"Error setting feature alpha: {e}")
            
    def get_all_features(self):
        """Get all features."""
        return self.features
        
    def get_feature_settings(self, name):
        """Get settings for a specific feature."""
        feature = self.get_feature(name)
        if feature:
            return feature.get_settings()
        return None
        
    def set_feature_settings(self, name, settings):
        """Set settings for a specific feature."""
        feature = self.get_feature(name)
        if feature:
            feature.set_settings(settings)
            
    def get_all_settings(self):
        """Get settings for all features."""
        return {name: feature.get_settings() for name, feature in self.features.items()}
        
    def set_all_settings(self, settings):
        """Set settings for all features."""
        for name, feature_settings in settings.items():
            self.set_feature_settings(name, feature_settings)
            
    def add_feature(self, name, feature):
        """Add a new visualization feature."""
        self.features[name] = feature
        logger.debug(f"Added new feature: {name}")
        
    def remove_feature(self, name):
        """Remove a visualization feature."""
        if name in self.features:
            del self.features[name]
            logger.debug(f"Removed feature: {name}")
            
    def reset(self):
        """Reset all features to default settings."""
        for feature in self.features.values():
            feature.clear()
            feature.set_enabled(True)
            feature.set_visible(True)
            
    def set_main_line_color(self, color):
        """Set the color of the main pitch line."""
        try:
            # Update the color of the raw pitch line
            raw_feature = self.get_feature('raw')
            if raw_feature:
                raw_feature.set_color(color)
                logger.debug(f"Updated main line color to {color}")
        except Exception as e:
            logger.error(f"Error setting main line color: {e}") 