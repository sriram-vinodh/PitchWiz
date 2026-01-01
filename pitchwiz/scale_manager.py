import json
import os
from typing import List, Dict, Optional
import numpy as np

class ScaleManager:
    # Standard scale definitions
    MAJOR_SCALE = [0, 2, 4, 5, 7, 9, 11]  # C major scale intervals
    MINOR_SCALE = [0, 2, 3, 5, 7, 8, 10]  # A minor scale intervals
    
    # Note names for reference
    NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    
    # Difficulty levels for note matching
    DIFFICULTY_LEVELS = {
        'easy': 2.0,    # ±2 semitones
        'medium': 1.0,  # ±1 semitone
        'hard': 0.5     # ±0.5 semitones
    }
    
    def __init__(self):
        self.current_scale: List[int] = self.MAJOR_SCALE.copy()  # Use copy to prevent modification
        self.current_key: int = 0  # 0 = C
        self.current_difficulty: str = 'medium'
        self.scale_enabled: bool = False
        self.custom_scales: Dict[str, List[int]] = {}
        self.config_file = os.path.expanduser('~/.pitchwiz_scales.json')
        self._load_config()

    def _load_config(self):
        """Load saved scales and settings from config file."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    # Load custom scales
                    custom_scales = config.get('custom_scales', {})
                    self.custom_scales = {
                        name: list(intervals) for name, intervals in custom_scales.items()
                    }
                    
                    # Load last used scale if available
                    if 'last_scale' in config:
                        self.current_scale = list(config['last_scale'])
                    if 'last_key' in config:
                        self.current_key = int(config['last_key'])
                    if 'last_difficulty' in config:
                        self.current_difficulty = str(config['last_difficulty'])
        except Exception as e:
            print(f"Error loading scale configuration: {e}")
            # Reset to default values
            self.current_scale = self.MAJOR_SCALE.copy()
            self.current_key = 0
            self.current_difficulty = 'medium'
            self.custom_scales = {}

    def _save_config(self):
        """Save current scales and settings to config file."""
        try:
            config = {
                'custom_scales': self.custom_scales,
                'last_scale': self.current_scale,
                'last_key': self.current_key,
                'last_difficulty': self.current_difficulty
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f)
        except Exception as e:
            print(f"Error saving scale configuration: {e}")

    def set_scale(self, scale_type: str, key: str, save: bool = False):
        """Set the current scale and key."""
        try:
            # Convert key name to semitone offset
            key_offset = self.NOTE_NAMES.index(key.upper())
            
            if scale_type.lower() == 'major':
                self.current_scale = self.MAJOR_SCALE.copy()
            elif scale_type.lower() == 'minor':
                self.current_scale = self.MINOR_SCALE.copy()
            elif scale_type.lower() in self.custom_scales:
                self.current_scale = self.custom_scales[scale_type.lower()].copy()
            else:
                raise ValueError(f"Unknown scale type: {scale_type}")
            
            self.current_key = key_offset
            
            if save:
                self._save_config()
                
        except Exception as e:
            print(f"Error setting scale: {e}")
            raise

    def add_custom_scale(self, name: str, intervals: List[int], save: bool = False):
        """Add a custom scale definition."""
        try:
            # Validate intervals
            if not isinstance(intervals, (list, tuple)):
                raise ValueError("Intervals must be a list or tuple")
            if not all(isinstance(i, int) for i in intervals):
                raise ValueError("All intervals must be integers")
            if not all(0 <= i < 12 for i in intervals):
                raise ValueError("Intervals must be between 0 and 11")
            if 0 not in intervals:
                raise ValueError("Scale must start with the root note (0)")
            
            self.custom_scales[name.lower()] = sorted(intervals)
            
            if save:
                self._save_config()
                
        except Exception as e:
            print(f"Error adding custom scale: {e}")
            raise

    def set_difficulty(self, level: str):
        """Set the difficulty level for note matching."""
        if not isinstance(level, str):
            raise ValueError("Difficulty level must be a string")
        if level.lower() in self.DIFFICULTY_LEVELS:
            self.current_difficulty = level.lower()
        else:
            raise ValueError(f"Invalid difficulty level: {level}")

    def is_note_in_scale(self, midi_note: int) -> tuple[bool, float]:
        """
        Check if a note is in the current scale.
        Returns (is_in_scale, distance_to_nearest_scale_note)
        """
        if not self.scale_enabled:
            return True, 0.0
            
        try:
            if not isinstance(midi_note, int):
                return True, 0.0
                
            # Get the note's position in the octave
            note_in_octave = midi_note % 12
            
            # Calculate distance to nearest scale note
            distances = [abs(note_in_octave - ((self.current_key + interval) % 12)) 
                        for interval in self.current_scale]
            min_distance = min(distances)
            
            # Check if the note is within the acceptable range for the current difficulty
            threshold = self.DIFFICULTY_LEVELS[self.current_difficulty]
            return min_distance <= threshold, min_distance
            
        except Exception as e:
            print(f"Error checking scale note: {e}")
            return True, 0.0

    def get_scale_notes(self) -> List[int]:
        """Get all notes in the current scale within the MIDI range."""
        try:
            scale_notes = []
            for octave in range(2, 6):  # C2 to C6
                for interval in self.current_scale:
                    note = (octave * 12) + ((self.current_key + interval) % 12)
                    if 24 <= note <= 72:  # MIDI range
                        scale_notes.append(note)
            return sorted(scale_notes)
        except Exception as e:
            print(f"Error getting scale notes: {e}")
            return []

    def toggle_scale_mode(self):
        """Toggle scale monitoring mode."""
        self.scale_enabled = not self.scale_enabled
        return self.scale_enabled 