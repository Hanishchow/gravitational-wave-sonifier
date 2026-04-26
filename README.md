# Gravitational Wave Sonifier

**Hear the cosmos merge.** This project simulates gravitational waves from inspiralling black hole binaries and converts them into audible sound — the characteristic "chirp" of a cosmic merger, now in your speakers.

## The Science

When two black holes orbit each other, they lose energy to **gravitational radiation** — ripples in spacetime that propagate outward at the speed of light. As energy drains, they spiral inward faster and faster until they merge.

The gravitational wave frequency starts low (tens of Hz), **chirps** up to hundreds of Hz at merger, then "rings down" with quasi-normal mode oscillations.

This project implements:
- **Post-Newtonian inspiral** — frequency evolution following `f ∝ (t_c - t)^(-3/8)`
- **Strain amplitude** — `h ∝ M_c^(5/3) f^(2/3) / D`
- **Merger + ringdown** — transition to quasi-normal oscillations

## Quick Start

```python
from gravitational_wave_sonifier import create_chirp

# 30 solar mass binary at 400 Mpc
gw = create_chirp(m1=30, m2=30, distance=400, duration=10.0)

# Generate the signal
times, strains = gw.generate()

# Convert to audio
audio = gw.to_audio()
gw.save_wav("chirp.wav")
```

Or run the demo:

```bash
python -m gravitational_wave_sonifier.demo
```

## Installation

```bash
git clone https://github.com/Hanishchow/gravitational-wave-sonifier.git
cd gravitational-wave-sonifier
pip install -e .
```

## Examples

### Basic Chirp

```python
from gravitational_wave_sonifier import create_chirp

# Create chirp from 30+30 solar mass binary
gw = create_chirp(30, 30, 400, 10.0)
gw.save_wav("gw_chirp.wav")
```

### Custom Binary

```python
from gravitational_wave_sonifier import BinaryParams, GravitationalWaveSignal

# 10 solar mass neutron star binary at 200 Mpc
params = BinaryParams(
    m1=1.4,  # solar masses
    m2=1.4,
    distance=200,
    inclination=0.3  # 17 degrees
)

gw = GravitationalWaveSignal(params)
gw.generate(duration=30.0, dt=0.0001)
gw.save_wav("ns_binary.wav")
```

## Physics

### Chirp Mass

$$M_c = \frac{(m_1 m_2)^{3/5}}{(m_1 + m_2)^{1/5}}$$

### inspiral Frequency

$$f(t) = \frac{1}{\pi} \left(\frac{5}{256}\right)^{3/8} \left(\frac{G M_c}{c^3}\right)^{-5/8} (t_c - t)^{-3/8}$$

### Strain Amplitude

$$h(t) = \frac{4}{5} \frac{G^{5/3} M_c^{5/3}}{c^4 D_L} (\pi f)^{2/3} \cos(\Phi(t))$$

Where:
- $M_c$ = chirp mass
- $D_L$ = luminosity distance
- $f$ = instantaneous frequency

## Audio Output

The strain signal is mapped to audio through several methods:

| Method | Description |
|--------|-------------|
| `direct` | Strain amplitude → audio amplitude |
| `frequency_map` | GW frequency → audible pitch |
| `harmonic` | Base + harmonics synthesis |
| `chirp` | Classic chirp effect (rising then falling frequency) |

## References

- [GW150914: First direct detection](https://arxiv.org/abs/1306.6288)
- [ inspiralpost-Newtonian equations](https://arxiv.org/abs/0908.2090)
- [Ringdown quasi-normal modes](https://arxiv.org/abs/1012.5701)

## License

MIT — see LICENSE file.