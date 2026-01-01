import logging
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QGroupBox, QGridLayout

logger = logging.getLogger('PitchWiz.UI')

class StatisticsManager:
    def __init__(self, parent=None):
        self.parent = parent
        self._init_ui()
        self.reset()
        
    def _init_ui(self):
        """Initialize the statistics UI."""
        try:
            # Create statistics panel
            self.stats_panel = QWidget(self.parent)
            stats_layout = QVBoxLayout(self.stats_panel)
            
            # Overall statistics
            overall_group = QGroupBox("Overall Statistics")
            overall_layout = QGridLayout()
            
            # Create labels for overall statistics
            self.total_notes_label = QLabel("Total Notes: 0")
            self.correct_notes_label = QLabel("Correct Notes: 0 (0%)")
            self.close_notes_label = QLabel("Close Notes: 0 (0%)")
            self.wrong_notes_label = QLabel("Wrong Notes: 0 (0%)")
            
            # Add labels to overall layout
            overall_layout.addWidget(self.total_notes_label, 0, 0)
            overall_layout.addWidget(self.correct_notes_label, 1, 0)
            overall_layout.addWidget(self.close_notes_label, 2, 0)
            overall_layout.addWidget(self.wrong_notes_label, 3, 0)
            
            overall_group.setLayout(overall_layout)
            stats_layout.addWidget(overall_group)
            
            # Recent statistics (last 5 seconds)
            recent_group = QGroupBox("Last 5 Seconds")
            recent_layout = QGridLayout()
            
            # Create labels for recent statistics
            self.recent_total_label = QLabel("Total Notes: 0")
            self.recent_correct_label = QLabel("Correct Notes: 0 (0%)")
            self.recent_close_label = QLabel("Close Notes: 0 (0%)")
            self.recent_wrong_label = QLabel("Wrong Notes: 0 (0%)")
            
            # Add labels to recent layout
            recent_layout.addWidget(self.recent_total_label, 0, 0)
            recent_layout.addWidget(self.recent_correct_label, 1, 0)
            recent_layout.addWidget(self.recent_close_label, 2, 0)
            recent_layout.addWidget(self.recent_wrong_label, 3, 0)
            
            recent_group.setLayout(recent_layout)
            stats_layout.addWidget(recent_group)
            
            logger.debug("Statistics UI initialized")
        except Exception as e:
            logger.error(f"Error initializing statistics UI: {e}")
            raise
            
    def update_statistics(self, color, timestamp):
        """Update statistics based on pitch color."""
        try:
            # Update overall statistics
            if color == 'g':
                self.total_correct += 1
            elif color == 'y':
                self.total_close += 1
            elif color == 'r':
                self.total_wrong += 1
                
            self.total_notes = self.total_correct + self.total_close + self.total_wrong
            
            # Update recent statistics (last 5 seconds)
            self.recent_notes.append((color, timestamp))
            
            # Remove notes older than 5 seconds
            self.recent_notes = [(c, t) for c, t in self.recent_notes 
                               if timestamp - t <= 5]
            
            # Calculate recent statistics
            self.recent_correct = sum(1 for c, _ in self.recent_notes if c == 'g')
            self.recent_close = sum(1 for c, _ in self.recent_notes if c == 'y')
            self.recent_wrong = sum(1 for c, _ in self.recent_notes if c == 'r')
            self.recent_total = len(self.recent_notes)
            
            # Update labels
            self._update_labels()
            
        except Exception as e:
            logger.error(f"Error updating statistics: {e}")
            
    def _update_labels(self):
        """Update the displayed statistics labels."""
        try:
            # Update overall statistics
            if self.total_notes > 0:
                correct_percent = (self.total_correct / self.total_notes) * 100
                close_percent = (self.total_close / self.total_notes) * 100
                wrong_percent = (self.total_wrong / self.total_notes) * 100
                
                self.total_notes_label.setText(f"Total Notes: {self.total_notes}")
                self.correct_notes_label.setText(f"Correct Notes: {self.total_correct} ({correct_percent:.1f}%)")
                self.close_notes_label.setText(f"Close Notes: {self.total_close} ({close_percent:.1f}%)")
                self.wrong_notes_label.setText(f"Wrong Notes: {self.total_wrong} ({wrong_percent:.1f}%)")
            
            # Update recent statistics
            if self.recent_total > 0:
                recent_correct_percent = (self.recent_correct / self.recent_total) * 100
                recent_close_percent = (self.recent_close / self.recent_total) * 100
                recent_wrong_percent = (self.recent_wrong / self.recent_total) * 100
                
                self.recent_total_label.setText(f"Total Notes: {self.recent_total}")
                self.recent_correct_label.setText(f"Correct Notes: {self.recent_correct} ({recent_correct_percent:.1f}%)")
                self.recent_close_label.setText(f"Close Notes: {self.recent_close} ({recent_close_percent:.1f}%)")
                self.recent_wrong_label.setText(f"Wrong Notes: {self.recent_wrong} ({recent_wrong_percent:.1f}%)")
                
        except Exception as e:
            logger.error(f"Error updating statistics labels: {e}")
            
    def reset(self):
        """Reset all statistics."""
        try:
            self.total_notes = 0
            self.total_correct = 0
            self.total_close = 0
            self.total_wrong = 0
            
            self.recent_notes = []
            self.recent_total = 0
            self.recent_correct = 0
            self.recent_close = 0
            self.recent_wrong = 0
            
            self._update_labels()
            logger.debug("Statistics reset")
        except Exception as e:
            logger.error(f"Error resetting statistics: {e}")
            
    def get_panel(self):
        """Get the statistics panel widget."""
        return self.stats_panel 