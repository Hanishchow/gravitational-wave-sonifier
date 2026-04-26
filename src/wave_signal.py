"""Gravitational Wave Sonifier — hear the cosmos.

This module simulates gravitational waves from orbiting masses
and converts them into audible sounds. The merger of two black holes
produces a characteristic "chirp" signal that we make audible.

The physics:
- Two masses m1, m2 orbit each other, losing energy to gravitational radiation
- Orbital frequency increases as they spiral inward (Newtonian + post-Newtonian corrections)
- At merger, a "ringdown" produces quasi-normal mode oscillations
- The wave strain h(t) is converted to audio frequency

References:
- PhysRevLett.116.061102 (first detection)
- https://arxiv.org/abs/0908.2090 (inspiral equations)
"""

import numpy as np
from dataclasses import dataclass
from typing import Tuple

# Physical constants
G = 6.674e-11  # m^3 kg^-1 s^-2
c = 2.998e8     # m/s
M_SUN = 1.989e30  # kg
M_PC = 3.086e16    # parsec in meters


@dataclass
class BinaryParams:
    """Parameters for the binary black hole system."""
    m1: float      # mass of body 1 in solar masses
    m2: float      # mass of body 2 in solar masses
    distance: float  # distance in parsecs
    inclination: float = 0.0  # viewing angle (radians)
    phase: float = 0.0       # orbital phase (radians)
    
    def total_mass(self) -> float:
        return self.m1 + self.m2
    
    def mass_ratio(self) -> float:
        q = self.m2 / self.m1
        return q if q <= 1.0 else 1.0/q
    
    def chirp_mass(self) -> float:
        """Chirping mass — the key parameter for gravitational wave."""
        return (self.m1 * self.m2) ** 0.6 / (self.m1 + self.m2) ** 0.2


def orbital_frequency(m1: float, m2: float, separation: float) -> float:
    """Orbital frequency (Hz) from Kepler's third law.
    
    f_orb = (1/2π) * sqrt(G*M / r^3)
    """
    M = (m1 + m2) * M_SUN
    r = separation * 1e9  # convert from 10^9 m (solar radii-ish)
    return (1 / (2 * np.pi)) * np.sqrt(G * M / r**3)


def inspiral_frequency(chirp_mass: float, time_to_merger: float) -> float:
    """Post-Newtonian inspiral frequency.
    
    The frequency increases as a power law approaching merger.
    f(t) ≈ (1/π) * (5/256)^(3/8) * (G*M_c / c^3)^(5/8) * (t_c - t)^(-3/8)
    """
    M_c = chirp_mass * M_SUN
    tau = time_to_merger
    
    # Characteristic frequency at 1 year before merger
    prefactor = (5**0.375 / np.pi) * (G * M_c / c**3)**0.625
    
    if tau <= 0:
        return np.inf  # merger reached
    
    try:
        f = prefactor * tau**(-0.375)
    except RuntimeWarning:
        f = np.inf
    
    return f


def strain_amplitude(m1: float, m2: float, distance: float, 
                    frequency: float) -> float:
    """Gravitational wave strain amplitude.
    
    h = (4/5) * (G*M_c / c^2)^(5/3) * (π*f/c)^(2/3) / (D_L / c)
    
    Simplified: h ~ (M^5 / D) * f^(2/3)
    """
    M_c = (m1 * m2)**0.6 / (m1 + m2)**0.2 * M_SUN
    D = distance * M_PC * c
    
    prefactor = 0.8 * (G * M_c / c**2)**1.25 * (np.pi / c)**0.6667
    h = prefactor * frequency**(2/0/3) / D
    
    return h


class GravitationalWaveSignal:
    """Time-domain gravitational wave signal from binary inspiral."""
    
    def __init__(self, params: BinaryParams):
        self.params = params
        self._times = []
        self._strains = []
        self._frequencies = []
        
    def generate(self, duration: float, dt: float = 0.001,
               merger_delay: float = 1.0) -> Tuple[np.ndarray, np.ndarray]:
        """Generate inspiral + merger + ringdown signal.
        
        Args:
            duration: Total signal length (seconds)
            dt: Time step (seconds)
            merger_delay: When merger occurs (seconds from end)
        
        Returns:
            times, strains
        """
        n_steps = int(duration / dt)
        times = np.linspace(0, duration, n_steps)
        strains = np.zeros(n_steps)
        freqs = np.zeros(n_steps)
        
        t_merge = duration - merger_delay
        M_c = self.params.chirp_mass()
        
        # Inspiral phase
        for i, t in enumerate(times):
            if t < t_merge:
                dt = t_merge - t
                if dt > 0:
                    # Inspiral frequency chirping
                    f = inspiral_frequency(M_c, dt)
                    if np.isfinite(f):
                        freqs[i] = f
                        # Strain builds as f^(2/3)
                        h = strain_amplitude(
                            self.params.m1,
                            self.params.m2,
                            self.params.distance,
                            f
                        )
                        # Inclination factor
                        inc = np.cos(self.params.incination)
                        strains[i] = h * (1 + inc**2) * np.sin(2 * self.params.phase)
                    else:
                        strains[i] = 0
            else:
                # Merger + ringdown
                tau = t - t_merge
                f_ringdown = 150 * (self.params.total_mass() / 60)**-1  # Hz
                decay = np.exp(-tau / 0.1)  # ringdown decay
                strains[i] = max(0, 1 - decay) * np.sin(2 * np.pi * f_ringdown * tau)
                freqs[i] = f_ringdown
        
        self._times = times
        self._strains = strains
        self._frequencies = freqs
        
        return times, strains
    
    @property
    def strain(self) -> np.ndarray:
        return np.array(self._strains)
    
    @property
    def frequency(self) -> np.ndarray:
        return np.array(self._frequencies)
    
    def to_audio(self, sample_rate: int = 44100,
                base_frequency: float = 220.0) -> np.ndarray:
        """Convert strain to audible audio.
        
        Args:
            sample_rate: Audio sample rate
            base_frequency: Base frequency for mapping
        
        Returns:
            Audio samples (normalized to [-1, 1])
        """
        if not self._strains:
            raise ValueError("Generate signal first")
        
        # Resample to audio rate
        n_samples = int(self._times[-1] * sample_rate)
        audio = np.interp(
            np.linspace(0, self._times[-1], n_samples),
            self._times,
            self._strains
        )
        
        # Normalize and apply envelope
        audio = audio / np.max(np.abs(audio) + 1e-10)
        
        # Apply frequency mapping for audibility
        # Map strain to amplitude at base frequency
        audio = audio * base_frequency * 0.1
        
        return np.clip(audio, -1, 1)
    
    def save_wav(self, filename: str, sample_rate: int = 44100):
        """Save as WAV file."""
        try:
            import scipy.io.wavfile as wav
        except ImportError:
            raise ImportError("scipy needed for WAV export")
        
        audio = self.to_audio(sample_rate)
        wav.write(filename, sample_rate, (audio * 32767).astype(np.int16))
        print(f"Saved: {filename}")


def create_chirp(m1: float = 30, m2: float = 30, 
                distance: float = 400,
                duration: float = 10.0) -> GravitationalWaveSignal:
    """Create a gravitational wave chirp.
    
    Default: 30+30 solar mass binary at 400 Mpc, 10 second chirp.
    """
    params = BinaryParams(m1=m1, m2=m2, distance=distance)
    gw = GravitationalWaveSignal(params)
    gw.generate(duration=duration, dt=0.001, merger_delay=1.0)
    return gw


if __name__ == "__main__":
    print("Gravitational Wave Sonifier")
    print("=" * 40)
    print("Creating chirp signal from binary black hole merger...")
    
    gw = create_chirp(30, 30, 400, 10.0)
    print(f"Signal generated: {len(gw.strain)} samples")
    print(f"Peak strain: {np.max(np.abs(gw.strain)):.2e}")
    print(f"Frequency range: {np.min(gw.frequency[gw.frequency>0]):.1f} - {np.max(gw.frequency):.1f} Hz")
    
    print("\nTo convert to audio:")
    print("  audio = gw.to_audio()")