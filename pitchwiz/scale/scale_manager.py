import json
import os
from pathlib import Path

class ScaleManager:
    def __init__(self):
        self.scale_enabled = False
        self.current_scale = None
        self.current_key = None
        self.current_difficulty = 'medium'
        self.scales = {
            'major': [0, 2, 4, 5, 7, 9, 11],
            'minor': [0, 2, 3, 5, 7, 8, 10],
            'pentatonic': [0, 2, 4, 7, 9],
            'blues': [0, 3, 5, 6, 7, 10]
        }
        self._load_custom_scales()

    def _load_custom_scales(self):
        """Load custom scales from file."""
        try:
            config_dir = Path.home() / '.pitchwiz'
            config_dir.mkdir(exist_ok=True)
            scales_file = config_dir / 'scales.json'
            
            if scales_file.exists():
                with open(scales_file, 'r') as f:
                    custom_scales = json.load(f)
                    self.scales.update(custom_scales)
        except Exception as e:
            print(f"Error loading custom scales: {e}")

    def _save_custom_scales(self):
        """Save custom scales to file."""
        try:
            config_dir = Path.home() / '.pitchwiz'
            config_dir.mkdir(exist_ok=True)
            scales_file = config_dir / 'scales.json'
            
            # Only save custom scales (not built-in ones)
            custom_scales = {k: v for k, v in self.scales.items() 
                           if k not in ['major', 'minor', 'pentatonic', 'blues']}
            
            with open(scales_file, 'w') as f:
                json.dump(custom_scales, f, indent=2)
        except Exception as e:
            print(f"Error saving custom scales: {e}")

    def add_custom_scale(self, name, intervals, save=True):
        """Add a custom scale."""
        if not name or not intervals:
            raise ValueError("Scale name and intervals are required")
        
        self.scales[name.lower()] = intervals
        if save:
            self._save_custom_scales()

    def set_scale(self, scale_type, key, save=True):
        """Set the current scale and key."""
        if scale_type.lower() not in self.scales:
            raise ValueError(f"Unknown scale type: {scale_type}")
        
        self.current_scale = scale_type.lower()
        self.current_key = key.upper()
        self.scale_enabled = True
        
        if save:
            self._save_custom_scales()

    def set_difficulty(self, difficulty):
        """Set the current difficulty level."""
        if difficulty.lower() not in ['easy', 'medium', 'hard']:
            raise ValueError("Difficulty must be 'easy', 'medium', or 'hard'")
        
        self.current_difficulty = difficulty.lower()

    def toggle_scale_mode(self):
        """Toggle scale mode on/off."""
        self.scale_enabled = not self.scale_enabled

    def get_scale_notes(self):
        """Get the MIDI note numbers for the current scale."""
        if not self.scale_enabled or not self.current_scale or not self.current_key:
            return []
        
        # Get the base note for the key
        note_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        try:
            base_note = note_names.index(self.current_key)
        except ValueError:
            return []
        
        # Calculate all notes in the scale
        scale_notes = []
        for octave in range(0, 8):  # Cover 8 octaves
            for interval in self.scales[self.current_scale]:
                note = base_note + interval + (octave * 12)
                if 24 <= note <= 72:  # Only include notes in our display range
                    scale_notes.append(note)
        
        return scale_notes

    def is_note_in_scale(self, midi):
        """Check if a note is in the current scale and return its distance from the scale."""
        if not self.scale_enabled or not self.current_scale or not self.current_key:
            return True, 0.0
        
        scale_notes = self.get_scale_notes()
        if not scale_notes:
            return True, 0.0
        
        # Find the closest note in the scale
        closest_note = min(scale_notes, key=lambda x: abs(x - midi))
        distance = abs(closest_note - midi)
        
        # Consider a note "in scale" if it's within 0.5 semitones
        return distance < 0.5, distance 