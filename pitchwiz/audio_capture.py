import sounddevice as sd
import numpy as np
from collections import deque
import logging

logger = logging.getLogger('PitchWiz.AudioBuffer')

class AudioBuffer:
    def __init__(self, samplerate=44100, seconds=3):
        logger.info("Initializing AudioBuffer with samplerate=%d, seconds=%d", samplerate, seconds)
        try:
            # maxlen must be int
            buffer_size = int(seconds * samplerate)
            logger.debug("Creating buffer with size %d", buffer_size)
            self.buffer = deque(maxlen=buffer_size)
            self.samplerate = samplerate
            self.stream = None
            
            # Initialize buffer with zeros
            logger.debug("Initializing buffer with zeros")
            zeros = np.zeros(buffer_size, dtype=np.float32)
            self.buffer.extend(zeros)
            logger.info("AudioBuffer initialized successfully")
        except Exception as e:
            logger.error("Error initializing AudioBuffer: %s", str(e))
            raise

    def _callback(self, indata, frames, time, status):
        if status:
            logger.warning("Audio callback status: %s", status)
        try:
            # Mono: take channel 0
            if indata is not None and indata.shape[1] > 0:
                # Ensure data is float32
                data = indata[:, 0].astype(np.float32)
                self.buffer.extend(data)
        except Exception as e:
            logger.error("Error in audio callback: %s", str(e))

    def start(self):
        logger.info("Starting audio stream")
        try:
            logger.debug("Creating InputStream with blocksize=1024")
            self.stream = sd.InputStream(
                callback=self._callback,
                channels=1,
                samplerate=self.samplerate,
                blocksize=1024,
                dtype=np.float32
            )
            logger.debug("Starting stream")
            self.stream.start()
            logger.info("Audio stream started successfully")
        except Exception as e:
            logger.error("Error starting audio stream: %s", str(e))
            raise

    def stop(self):
        logger.info("Stopping audio stream")
        try:
            if self.stream is not None:
                logger.debug("Stopping and closing stream")
                self.stream.stop()
                self.stream.close()
                self.stream = None
                logger.info("Audio stream stopped successfully")
        except Exception as e:
            logger.error("Error stopping audio stream: %s", str(e))

    def read(self, num):
        logger.debug("Reading %d samples from buffer", num)
        try:
            if not self.buffer:
                logger.warning("Buffer is empty, returning zeros")
                return np.zeros(num, dtype=np.float32)
                
            logger.debug("Converting buffer to numpy array")
            data = np.array(list(self.buffer), dtype=np.float32)
            
            if data.size >= num:
                logger.debug("Returning last %d samples", num)
                return data[-num:]
            else:
                logger.debug("Padding data with zeros to reach %d samples", num)
                return np.pad(data, (0, num - data.size), mode='constant')
        except Exception as e:
            logger.error("Error reading audio data: %s", str(e))
            return np.zeros(num, dtype=np.float32)
