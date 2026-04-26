"""Audio renderer for gravitational wave signals.

Converts GW strain data to audible sound through multiple methods:
- Direct sonification (strain → amplitude)
- Frequency mapping (GW freq → audio pitch)
- Harmonic synthesis (base + overtones)
- Chirp special effects
"""

import numpy as np
from typing import Optional, Tuple

try:
    import scipy.io.wavfile as wav
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False


class AudioRenderer:
    """Renders gravitational wave data as audible audio."""
    
    def __init__(self, sample_rate: int = 44100):
        self.sample_rate = sample_rate
        self.duration = 0.0
        self._audio = None
        
    def render(self, times: np.ndarray, strains: np.ndarray,
              frequencies: Optional[np.ndarray] = None,
              method: str = "frequency_map") -> np.ndarray:
        """Render strains to audio.
        
        Args:
            times: Time samples
            strains: Strain amplitude
            frequencies: Instantaneous frequencies (optional)
            method: 'direct', 'frequency_map', 'harmonic', 'chirp'
        
        Returns:
            Audio samples in [-1, 1]
        """
        self.duration = times[-1] - times[0]
        
        if method == "direct":
            return self._render_direct(strains)
        elif method == "frequency_map":
            return self._render_frequency_map(times, strains, frequencies)
        elif method == "harmonic":
            return self._render_harmonic(times, strains, frequencies)
        elif method == "chirp":
            return self._render_chirp(strains)
        else:
            raise ValueError(f"Unknown method: {method}")
    
    def _render_direct(self, strains: np.ndarray) -> np.ndarray:
        """Direct strain to audio mapping."""
        # Resample to audio rate
        n = len(strains)
        t_old = np.linspace(0, 1, n)
        t_new = np.linspace(0, 1, int(self.duration * self.sample_rate))
        audio = np.interp(t_new, t_old, strains)
        
        # Normalize
        audio = audio / (np.max(np.abs(audio)) + 1e-10
        return audio
    
    def _render_frequency_map(self, times: np.ndarray, strains: np.ndarray,
                           frequencies: Optional[np.ndarray]) -> np.ndarray:
        """Map GW frequency to audio pitch."""
        # Need frequencies for this method
        if frequencies is None:
            return self._render_direct(strains)
        
        # Resample everything
        n = len(strains)
        t_old = np.linspace(0, 1, n)
        t_new = np.linspace(0, 1, int(self.duration * self.sample_rate))
        
        strains_r = np.interp(t_new, t_old, strains)
        freqs_r = np.interp(t_new, t_old, frequencies)
        
        # Map frequency to phase
        # Audible range: 20 Hz - 20 kHz
        # GW range: ~10 Hz - 500 Hz (typical)
        
        # Shift frequencies into audible band
        base_freq = 80.0  # starting frequency (Hz)
        max_freq = 2000.0   # max frequency (Hz)
        
        # Normalize GW frequency to [0, 1]
        f_norm = (freqs_r - 0) / (np.max(freqs_r) + 1e-10)
        f_norm = np.clip(f_norm, 0, 1)
        
        # Map to audible frequency
        audio_freqs = base_freq + f_norm * (max_freq - base_freq)
        
        # Generate audio from frequency
        phase = np.cumsum(audio_freqs) / self.sample_rate * 2 * np.pi
        audio = np.sin(phase)
        
        # Modulate by strain amplitude
        audio = audio * strains_r / (np.max(np.abs(strains_r)) + 1e-10
        
        self._audio = audio
        return audio
    
    def _render_harmonic(self, times: np.ndarray, strains: np.ndarray,
                       frequencies: Optional[np.ndarray]) -> np.ndarray:
        """Harmonic synthesis with overtones."""
        if frequencies is None:
            frequencies = np.gradient(strains) / np.gradient(times)
        
        # Base frequency from mean frequency
        base = np.mean(frequencies[frequencies > 0])
        base = np.clip(base, 20, 2000)
        
        # Generate harmonics
        audio = np.zeros(int(self.duration * self.sample_rate))
        t = np.arange(len(audio)) / self.sample_rate
        
        # Fundamental + 2nd + 3rd harmonics
        for i, f in enumerate([base, base*2, base*3]):
            amp = 1.0 / (i + 1)  # decreasing amplitude
            audio += amp * np.sin(2 * np.pi * f * t)
        
        # Add strain envelope
        n = len(strains)
        t_old = np.linspace(0, 1, n)
        t_new = np.linspace(0, 1, len(audio))
        envelope = np.interp(t_new, t_old, strains)
        envelope = envelope / (np.max(np.abs(envelope)) + 1e-10)
        
        audio = audio * envelope
        audio = audio / (np.max(np.abs(audio)) + 1e-10
        
        self._audio = audio
        return audio
    
    def _render_chirp(self, strains: np.ndarray) -> np.ndarray:
        """Special chirp effect — the classic GW chirp sound."""
        # Resample
        n = len(strains)
        samples = int(self.duration * self.sample_rate)
        audio = np.zeros(samples)
        
        # Interpolate strain
        t_old = np.linspace(0, 1, n)
        t_new = np.linspace(0, 1, samples)
        strain_env = np.interp(t_new, t_old, strains)
        
        # Create chirp: frequency rises then falls (merger + ringdown)
        # Pre-merger: frequency rises
        # Post-merger: ringdown oscillation
        
        merger_point = int(0.9 * samples)  # merger at 90%
        
        for i in range(samples):
            if i < merger_point:
                # Inspiral: rising frequency
                f = 50 + (i / merger_point) * 500
            else:
                # Ringdown: decaying oscillation
                t = (i - merger_point) / (samples - merger_point)
                f = 400 * np.exp(-t * 3)
            
            audio[i] = np.sin(2 * np.pi * f * i / self.sample_rate)
        
        # Envelope by strain
        audio = audio * strain_env
        
        # Normalize
        audio = audio / (np.max(np.abs(audio)) + 1e-10)
        
        self._audio = audio
        return audio
    
    def apply_fade(self, audio: np.ndarray, 
                  fade_in: float = 0.1, 
                  fade_out: float = 0.3) -> np.ndarray:
        """Apply fade in/out."""
        samples = len(audio)
        fade_in_samples = int(fade_in * self.sample_rate)
        fade_out_samples = int(fade_out * self.sample_rate)
        
        # Fade in
        if fade_in_samples > 0:
            envelope = np.linspace(0, 1, fade_in_samples)
            audio[:fade_in_samples] *= envelope
        
        # Fade out
        if fade_out_samples > 0:
            envelope = np.linspace(1, 0, fade_out_samples)
            audio[-fade_out_samples:] *= envelope[-fade_out_samples:]
        
        return audio
    
    def apply_reverb(self, audio: np.ndarray, 
                     decay: float = 0.5) -> np.ndarray:
        """Simple reverb effect."""
        delay = int(0.05 * self.sample_rate)  # 50ms delay
        reverberant = np.zeros_like(audio)
        
        for i in range(delay, len(audio)):
            reverberant[i] = audio[i] + decay * audio[i - delay]
        
        # Mix dry + wet
        return 0.7 * audio + 0.3 * reverberant
    
    def save_wav(self, filename: str, audio: Optional[np.ndarray] = None):
        """Save audio to WAV file."""
        if audio is None:
            audio = self._audio
        
        if audio is None:
            raise ValueError("No audio to save")
        
        if not HAS_SCIPY:
            raise ImportError("scipy needed for WAV export")
        
        # Convert to 16-bit PCM
        audio_int = (audio * 32767).astype(np.int16)
        wav.write(filename, self.sample_rate, audio_int)
        print(f"Saved: {filename}")
    
    def play(self, audio: Optional[np.ndarray] = None):
        """Play audio (requires simpleaudio or system player)."""
        if audio is None:
            audio = self._audio
        
        # Try simpleaudio first
        try:
            import simpleaudio
            play_obj = simpleaudio.play_buffer(audio.astype(np.float32), 
                                           1, 4, self.sample_rate)
            play_obj.wait_done()
            return
        except ImportError:
            pass
        
        # Fallback: save to temp and play with afplay/aplay
        import tempfile
        import os
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as f:
            self.save_wav(f.name, audio)
            temp_path = f.name
        
        # Play with system player
        try:
            os.system(f"afplay {temp_path}" if os.uname().sysname == "Darwin" 
                    else f"aplay {temp_path}")
        except:
            print(f"Audio saved to: {temp_path}")
        
        # Cleanup
        try:
            os.unlink(temp_path)
        except:
            pass


def create_demo(duration: float = 10.0) -> Tuple[np.ndarray, int]:
    """Create demo gravitational wave audio."""
    # Import wave_signal
    try:
        from .wave_signal import create_chirp
        gw = create_chirp(30, 30, 400, duration)
        times = gw._times
        strains = gw.strain
        freqs = gw.frequency
    except ImportError:
        from wave_signal import create_chirp
        gw = create_chirp(30, 30, 400, duration)
        times = gw._times
        strains = gw.strain
        freqs = gw.frequency
    
    # Render
    renderer = AudioRenderer(sample_rate=44100)
    audio = renderer.render(times, strains, freqs, method="chirp")
    audio = renderer.apply_fade(audio, fade_in=0.1, fade_out=1.0)
    audio = renderer.apply_reverb(audio, decay=0.3)
    
    return audio, renderer.sample_rate


if __name__ == "__main__":
    print("Gravitational Wave Audio Renderer")
    print("=" * 40)
    print("Creating demo chirp audio...")
    
    audio, sr = create_demo(10.0)
    print(f"Generated: {len(audio)} samples at {sr} Hz")
    print(f"Duration: {len(audio)/sr:.1f} seconds")
    
    # Save
    renderer = AudioRenderer(sample_rate=sr)
    renderer.save_wav("gw_chirp_demo.wav", audio)
    print("Done!")