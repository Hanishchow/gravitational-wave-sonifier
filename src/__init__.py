"""Gravitational Wave Sonifier — hear black holes merge.

Main entry point for the package. Provides easy access to:
- BinaryParams: Configure the binary system
- GravitationalWaveSignal: Generate GW signals
- create_chirp: Quick demo chirp

Usage:
    from gravitational_wave_sonifier import create_chirp
    
    gw = create_chirp(m1=30, m2=30, distance=400)
    gw.save_wav("chirp.wav")
"""

from .wave_signal import (
    BinaryParams,
    GravitationalWaveSignal,
    create_chirp,
)
from .audio_renderer import AudioRenderer

__version__ = "0.1.0"
__author__ = "Hanishchow"

__all__ = [
    "BinaryParams",
    "GravitationalWaveSignal", 
    "create_chirp",
    "AudioRenderer",
]