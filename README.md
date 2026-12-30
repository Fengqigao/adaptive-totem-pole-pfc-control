# Adaptive Phase-Shift Modulation for Interleaved Totem-Pole PFC Converters

**Switching-current ripple and harmonic analysis in Python**

This project examines the effect of switch-carrier phase shift on the current ripple and high-frequency spectrum of a two-branch interleaved boost totem-pole power factor correction (PFC) converter. It compares conventional fixed interleaving with a voltage-dependent adaptive phase-shift strategy to investigate ripple cancellation and harmonic redistribution.

## Modulation strategies

| Strategy | Phase relationship |
| --- | --- |
| **0° in-phase** | Both switching branches use the same carrier phase |
| **180° interleaved** | The second branch is shifted by half a switching period |
| **Adaptive phase shift** | The second-branch shift varies with the instantaneous AC voltage phase |

![Three interleaving modulation strategies](figures/phase_shift_comparison.png)

The adaptive phase law returns to zero at every AC voltage zero crossing and increases toward the voltage peak:

$$\phi(t)=\min\left(180^\circ,\ 180^\circ m\left|\sin(2\pi f_{\mathrm{line}}t)\right|\right)$$

The modulation index $m$ determines the maximum phase shift. Saturation at 180° permits investigation of both continuous and clipped adaptive modulation.

## Analytical current model

The model calculates the time-varying boost duty cycle from the rectified input voltage:

$$D(t)=1-\frac{|v_{\mathrm{ac}}(t)|}{V_{\mathrm{dc}}}$$

For an ideal continuous-conduction boost branch under a quasi-static duty cycle, the inductor voltage during the charging interval is approximately $|v_{\mathrm{ac}}(t)|$. Integrating $\mathrm{d}i_L/\mathrm{d}t=v_L/L$ over the interval $D(t)/f_{\mathrm{sw}}$ gives the **physical peak-to-peak inductor ripple**:

$$\Delta i_{L,\mathrm{pp}}(t)=\frac{|v_{\mathrm{ac}}(t)|D(t)}{L f_{\mathrm{sw}}}$$

A centered unit sawtooth $s(\psi,D)$ with range $[-1,1]$ therefore represents the physical ripple when multiplied by $\Delta i_{L,\mathrm{pp}}(t)/2$.

The Python comparison deliberately preserves the scaling used in the source analytical scripts, $A(t)=\Delta i_{L,\mathrm{pp}}(t)$, where

$$r_1(t)=A(t)s(2\pi f_{\mathrm{sw}}t,D(t))$$

$$r_2(t)=r_1(t+\Delta t),\qquad \Delta t=\frac{\phi(t)}{360^\circ f_{\mathrm{sw}}}$$

$$r_{\mathrm{total}}(t)=r_1(t)+r_2(t)$$

This convention produces a modeled branch peak-to-peak ripple of $2\Delta i_{L,\mathrm{pp}}$ at a fixed operating point. The reported ripple-only RMS, peak-to-peak values and FFT amplitudes accordingly use twice the ideal centered-sawtooth physical scale; dividing those values by two converts them to the ideal physical scale under the same assumptions. Relative comparisons between modulation strategies are insensitive to this common factor. The imposed fundamental current is independent of this ripple scaling.

```mermaid
flowchart LR
    A[AC voltage and duty cycle] --> B[Branch 1 ripple]
    A --> C[Branch 2 ripple]
    D[Interleaving phase law] --> C
    B --> E[Combined ripple]
    C --> E
    E --> F[FFT and ripple metrics]
```

The analytical waveform model is intended for comparative ripple and frequency-domain evaluation. Circuit-level switching behavior, transient zero-crossing distortion, and EMI compliance require switching-device models and experimental verification.

## Simulation results

### Operating conditions

| Parameter | Value |
| --- | ---: |
| AC input voltage | 120 V RMS |
| DC bus voltage | 400 V |
| Line frequency | 60 Hz |
| Switching frequency | 100 kHz |
| Branch inductance | 260 µH |
| Fundamental current | 20 A peak, +30° |
| Adaptive modulation index | 0.8 |
| Simulation window | 3 line periods (50 ms) |
| Sampling interval | 25 ns |

### Time-domain current analysis

![Current envelopes and detailed switching ripple](figures/current_ripple_comparison.png)

The left panels show the switching-period current envelopes over one line cycle, and the right panels show the detailed combined ripple near the AC voltage peak. Each column uses a shared vertical scale for comparing the three strategies.

| Strategy | Phase range | Modeled ripple RMS (A) | Modeled peak-to-peak ripple (A) |
| --- | ---: | ---: | ---: |
| 0° in-phase | 0° | 3.432 | 15.023 |
| 180° interleaved | 180° | 0.841 | 3.851 |
| Adaptive | 0–144° | 1.817 | 7.917 |

Fixed interleaving produces the lowest modeled ripple RMS for this operating point. Adaptive modulation reduces modeled ripple RMS by 47.1% relative to in-phase operation while maintaining a variable phase relationship synchronized to the grid voltage.

### Switching-frequency spectrum

![Higher-order switching harmonics](figures/ripple_spectrum.png)

All three FFT panels use identical frequency and amplitude scales over 150 kHz to approximately 1 MHz. This range highlights the second through tenth switching harmonics and their sidebands.

![Carrier and harmonic amplitude comparison](figures/switching_harmonics.png)

The 100 kHz carrier and higher orders are displayed on separate scales to retain detail. Fixed 180° interleaving strongly suppresses odd switching orders in the analytical model. Adaptive modulation redistributes peak spectral amplitudes across harmonic orders and sidebands. These spectral observations may inform differential-mode filter studies.

[Download ripple metrics](selected_results/ripple_summary.csv) · [Harmonic amplitudes](selected_results/switching_harmonics.csv) · [Simulation parameters](selected_results/run_manifest.json)

## Getting started

Python 3.12 is recommended. Run the following from the repository root:

```bash
python -m venv .venv
```

Activate the virtual environment on Windows PowerShell using `.\.venv\Scripts\Activate.ps1`, or on macOS/Linux using `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python run_comparison.py
```

The default command compares all three modulation strategies and generates four plots, numerical ripple summaries, switching harmonic amplitudes and a parameter manifest under `results/`.

To investigate clipped adaptive modulation and a lagging current angle:

```bash
python run_comparison.py --modulation-index 1.5 --current-phase -30 --out-dir results/alternative_modulation
```

Parameters such as AC voltage, DC voltage, line and switching frequency, branch inductance, modulation index and sampling resolution are configurable. Run `python run_comparison.py --help` for the complete list.

## Project layout

| File or directory | Description |
| --- | --- |
| `modulation.py` | Fixed and adaptive phase-shift laws |
| `current_ripple_model.py` | Duty cycle, branch ripple and combined current waveform |
| `harmonic_analysis.py` | One-sided FFT, harmonic-band peaks and ripple statistics |
| `run_comparison.py` | Comparison workflow, visualization and result export |
| `figures/` | Representative Python simulation plots |
| `selected_results/` | Numerical metrics and configuration for the displayed case |
| `requirements.txt` | Python dependencies |

All displayed results were generated by the Python analytical model. The repository requires no external datasets or circuit simulation software. New experiment outputs are generated locally in `results/` and are excluded from Git.
