import numpy as np
import pyaudio
import threading
import queue
import time
from ..utils.note_utils import get_frequency_midi

class AudioProcessor:
    def __init__(self, sample_rate=44100, chunk_size=1024):
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.audio_queue = queue.Queue()
        self.is_running = False
        self.audio_thread = None
        self.p = pyaudio.PyAudio()
        self.stream = None
        self.noise_gate_threshold = 0.02
        self.noise_gate_enabled = True

    def start(self):
        """Start audio processing."""
        if self.is_running:
            return
        
        self.is_running = True
        self.stream = self.p.open(
            format=pyaudio.paFloat32,
            channels=1,
            rate=self.sample_rate,
            input=True,
            frames_per_buffer=self.chunk_size,
            stream_callback=self._audio_callback
        )
        
        self.audio_thread = threading.Thread(target=self._process_audio)
        self.audio_thread.daemon = True
        self.audio_thread.start()

    def stop(self):
        """Stop audio processing."""
        self.is_running = False
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        if self.audio_thread:
            self.audio_thread.join()
        self.p.terminate()

    def _audio_callback(self, in_data, frame_count, time_info, status):
        """Callback for audio input."""
        if status:
            print(f"Audio callback status: {status}")
        
        # Convert bytes to numpy array
        audio_data = np.frombuffer(in_data, dtype=np.float32)
        
        # Apply noise gate if enabled
        if self.noise_gate_enabled and np.max(np.abs(audio_data)) < self.noise_gate_threshold:
            audio_data = np.zeros_like(audio_data)
        
        # Put the processed audio data in the queue
        self.audio_queue.put(audio_data)
        
        return (in_data, pyaudio.paContinue)

    def _process_audio(self):
        """Process audio data in a separate thread."""
        while self.is_running:
            try:
                # Get audio data from queue
                audio_data = self.audio_queue.get(timeout=0.1)
                
                # Calculate pitch
                pitch = self._detect_pitch(audio_data)
                
                # Convert pitch to MIDI note number
                midi = get_frequency_midi(pitch) if pitch else None
                
                # Yield the results
                yield pitch, midi
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing audio: {e}")
                continue

    def _detect_pitch(self, audio_data):
        """Detect pitch using autocorrelation."""
        try:
            # Normalize audio data
            max_abs = np.max(np.abs(audio_data))
            if max_abs > 0:  # Only normalize if we have non-zero data
                audio_data = audio_data / max_abs
            
            # Apply window function
            window = np.hanning(len(audio_data))
            audio_data = audio_data * window
            
            # Compute autocorrelation
            autocorr = np.correlate(audio_data, audio_data, mode='full')
            autocorr = autocorr[len(autocorr)//2:]
            
            # Find peaks in autocorrelation
            peaks = self._find_peaks(autocorr)
            
            if not peaks:
                return None
            
            # Get the fundamental frequency
            fundamental_period = peaks[0]
            if fundamental_period == 0:
                return None
            
            frequency = self.sample_rate / fundamental_period
            
            # Only return frequencies in a reasonable range (20Hz to 4000Hz)
            if 20 <= frequency <= 4000:
                return frequency
            
            return None
            
        except Exception as e:
            print(f"Error detecting pitch: {e}")
            return None

    def _find_peaks(self, data):
        """Find peaks in the autocorrelation data."""
        try:
            # Find all peaks
            peaks = []
            for i in range(1, len(data)-1):
                if data[i] > data[i-1] and data[i] > data[i+1]:
                    peaks.append(i)
            
            # Sort peaks by amplitude
            peaks.sort(key=lambda x: data[x], reverse=True)
            
            # Return the top 5 peaks
            return peaks[:5]
            
        except Exception as e:
            print(f"Error finding peaks: {e}")
            return []

    def set_noise_gate_threshold(self, threshold):
        """Set the noise gate threshold."""
        self.noise_gate_threshold = max(0.0, min(1.0, threshold))

    def set_noise_gate_enabled(self, enabled):
        """Enable or disable the noise gate."""
        self.noise_gate_enabled = enabled 