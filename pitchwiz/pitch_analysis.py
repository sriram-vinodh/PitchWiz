import numpy as np

def autocorrelation_pitch(
        y,
        sr,
        rms_thresh=0.02,
        min_freq=65.0,
        max_freq=2093.0,
        confidence_thresh=0.5
    ):
    """
    Estimate fundamental frequency in Hz via autocorrelation,
    applying:
      1. RMS-based noise gate (ignore if signal too weak).
      2. Frequency clamping (ignore out-of-range pitches).
      3. Confidence scoring based on peak clarity.
    Returns (freq, confidence) tuple, or (None, 0.0) if no valid pitch.
    """
    if len(y) == 0:
        return None, 0.0

    # 1. RMS noise gate
    rms = np.sqrt(np.mean(y**2))
    if rms < rms_thresh:
        return None, 0.0

    # 2. Autocorrelation pitch detection
    y = y - np.mean(y)
    corr = np.correlate(y, y, mode='full')
    corr = corr[len(corr)//2:]
    
    # Normalize correlation
    corr = corr / np.max(corr)
    
    # Find peaks
    d = np.diff(corr)
    starts = np.where(d > 0)[0]
    if starts.size == 0:
        return None, 0.0
        
    start = starts[0]
    peak_idx = np.argmax(corr[start:]) + start
    
    if peak_idx == 0:
        return None, 0.0
        
    freq = sr / peak_idx

    # 3. Frequency clamp
    if freq < min_freq or freq > max_freq:
        return None, 0.0

    # 4. Calculate confidence score
    # Based on peak clarity and signal-to-noise ratio
    peak_height = corr[peak_idx]
    noise_floor = np.mean(corr[:peak_idx//2])
    snr = (peak_height - noise_floor) / (1.0 - noise_floor)
    
    # Additional confidence based on harmonic content
    harmonic_ratio = 0.0
    for i in range(2, 5):  # Check 2nd, 3rd, and 4th harmonics
        harmonic_idx = int(peak_idx * i)
        if harmonic_idx < len(corr):
            harmonic_ratio += corr[harmonic_idx]
    harmonic_ratio /= 3.0
    
    # Combine confidence metrics
    confidence = 0.7 * snr + 0.3 * harmonic_ratio
    
    if confidence < confidence_thresh:
        return None, confidence
        
    return freq, confidence
