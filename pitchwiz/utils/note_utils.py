import math

# Western notation
WESTERN_NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

# Indian notation (Sargam)
INDIAN_NOTES = ['Sa', 'Re', 'Ga', 'Ma', 'Pa', 'Dha', 'Ni']
INDIAN_SHARPS = ['Re', 'Ga', 'Ma', 'Dha', 'Ni']
INDIAN_FLATS = ['Re', 'Ga', 'Ma', 'Dha', 'Ni']

def midi_to_note_name(midi, notation='western'):
    """Convert MIDI note number to note name."""
    if midi is None:
        return "--"
    
    if notation == 'western':
        octave = (midi // 12) - 1
        note = midi % 12
        return f"{WESTERN_NOTES[note]}{octave}"
    elif notation == 'indian':
        octave = (midi // 12) - 1
        note = midi % 12
        # Map to Indian notation
        indian_note = INDIAN_NOTES[note % 7]
        if note % 12 in [1, 3, 6, 8, 10]:  # Sharp notes
            indian_note += "'"
        return f"{indian_note}{octave}"
    else:
        return str(midi)

def note_name_to_midi(note_name, notation='western'):
    """Convert note name to MIDI note number."""
    if not note_name or note_name == "--":
        return None
    
    if notation == 'western':
        note_names = WESTERN_NOTES
        # Handle different note name formats (e.g., "C4", "C#4")
        if len(note_name) == 2:  # Simple note (e.g., "C4")
            note = note_name[0].upper()
            octave = int(note_name[1])
        elif len(note_name) == 3:  # Note with sharp/flat (e.g., "C#4")
            note = note_name[:2].upper()
            octave = int(note_name[2])
        else:
            return None
        
        try:
            note_index = note_names.index(note)
            return (octave + 1) * 12 + note_index
        except ValueError:
            return None
    elif notation == 'indian':
        # Handle Indian notation (e.g., "Sa4", "Re'4")
        if len(note_name) == 3:  # Simple note (e.g., "Sa4")
            note = note_name[:2]
            octave = int(note_name[2])
        elif len(note_name) == 4:  # Note with sharp (e.g., "Re'4")
            note = note_name[:2]
            octave = int(note_name[3])
        else:
            return None
        
        try:
            note_index = INDIAN_NOTES.index(note)
            if len(note_name) == 4:  # Sharp note
                note_index += 1
            return (octave + 1) * 12 + note_index
        except ValueError:
            return None
    else:
        return None

def get_note_frequency(midi):
    """Convert MIDI note number to frequency in Hz."""
    if midi is None:
        return None
    return 440 * (2 ** ((midi - 69) / 12))

def get_frequency_midi(frequency):
    """Convert frequency in Hz to MIDI note number."""
    if frequency <= 0:
        return None
    return round(69 + 12 * math.log2(frequency / 440)) 