import math

def freq_to_midi(freq):
    if freq is None or freq <= 0:
        return None
    return 69 + 12 * math.log2(freq / 440.0)

# Convert MIDI number (integer) to note name, e.g. 60 → "C4"
NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F',
              'F#', 'G', 'G#', 'A', 'A#', 'B']

def midi_to_note_name(midi):
    if midi is None:
        return None
    m = int(round(midi))
    name = NOTE_NAMES[m % 12]
    octave = m // 12 - 1
    return f"{name}{octave}"
