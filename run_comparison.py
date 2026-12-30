"""Compare three modulation laws using a common analytical converter model."""
import argparse
import json
from dataclasses import asdict
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from modulation import MODULATION_MODES
from current_ripple_model import ConverterConfig, simulate
from harmonic_analysis import amplitude_spectrum, switching_harmonics, ripple_metrics

ROOT = Path(__file__).resolve().parent
LABEL = {'zero': '0° in-phase', 'fixed': '180° fixed', 'adaptive': 'Adaptive'}
COLOR = {'zero': '#607387', 'fixed': '#2678b5', 'adaptive': '#d77a27'}


def compare(config, output):
    output.mkdir(parents=True, exist_ok=True)
    phase_fig, phase_ax = plt.subplots(figsize=(9, 3.6), constrained_layout=True)
    current_fig, current_axes = plt.subplots(3, 2, figsize=(12, 8), sharex='col', sharey='col', constrained_layout=True)
    fft_fig, fft_axes = plt.subplots(3, 1, figsize=(10, 7), sharex=True, sharey=True, constrained_layout=True)
    metrics, harmonics = [], []
    line_period = 1 / config.line_frequency
    peak_time = line_period / 4
    start_frequency = 1.5 * config.switching_frequency
    stop_frequency = 10 * config.switching_frequency + 10 * config.line_frequency
    for row, mode in enumerate(MODULATION_MODES):
        result = simulate(config, mode)
        t = result['time']
        freq, spectrum = amplitude_spectrum(result['ripple'], result['dt'])
        stats = ripple_metrics(result['ripple'])
        metrics.append({'mode': mode, 'phase_min_deg': float(result['phase'].min()),
                        'phase_max_deg': float(result['phase'].max()), **stats})
        rows = switching_harmonics(freq, spectrum, config.switching_frequency, 10 * config.line_frequency)
        harmonics.extend({'mode': mode, **r} for r in rows)

        coarse = (t < line_period) & (np.arange(len(t)) % 200 == 0)
        phase_ax.plot(t[coarse] * config.line_frequency * 360, result['phase'][coarse],
                      color=COLOR[mode], label=LABEL[mode], lw=1.7)

        # Reduce the first line period to switching-period min/max envelopes.
        # This preserves peaks without aliasing the dense carrier waveform.
        samples_per_switch = max(1, int(round(1 / (result['dt'] * config.switching_frequency))))
        count = int(np.count_nonzero(t < line_period)) // samples_per_switch * samples_per_switch
        blocks = result['line_current'][:count].reshape(-1, samples_per_switch)
        mid = t[:count].reshape(-1, samples_per_switch).mean(axis=1) * 1000
        ax = current_axes[row, 0]
        ax.fill_between(mid, blocks.min(axis=1), blocks.max(axis=1), color=COLOR[mode], alpha=.32,
                        label='Switching ripple envelope')
        ax.plot(t[coarse] * 1000, result['fundamental'][coarse], color='#253648', lw=1.0,
                label='Fundamental current')
        ax.set_ylabel(LABEL[mode] + '\nCurrent (A)')
        ax.set_title('One line period' if row == 0 else '', loc='left')
        ax.grid(alpha=.15)
        if row == 0:
            ax.legend(loc='upper right', fontsize=8)

        ax = current_axes[row, 1]
        zoom = (t >= peak_time) & (t < peak_time + 6 / config.switching_frequency)
        ax.plot((t[zoom] - peak_time) * 1e6, result['ripple'][zoom], color=COLOR[mode], lw=1.2)
        ax.set_title('Combined ripple near voltage peak' if row == 0 else '', loc='left')
        ax.set_ylabel('Ripple (A)')
        ax.grid(alpha=.15)

        ax = fft_axes[row]
        band = (freq >= start_frequency) & (freq <= stop_frequency)
        ax.plot(freq[band] / 1000, spectrum[band], color=COLOR[mode], lw=.8)
        ax.set_ylabel('Amplitude (A)')
        ax.set_title(LABEL[mode], loc='left', fontweight='bold', fontsize=11)
        ax.grid(alpha=.16)
        ax.set_xlim(start_frequency / 1000, stop_frequency / 1000)
        ax.set_ylim(bottom=0)
    phase_ax.set(xlabel='Grid voltage phase (degrees)', ylabel='Interleaving phase shift (degrees)',
                 title='Three interleaving modulation laws', xlim=(0, 360), ylim=(-5, 195))
    phase_ax.set_xticks(np.arange(0, 361, 45))
    phase_ax.set_yticks([0,45,90,135,180])
    phase_ax.grid(alpha=.2)
    phase_ax.legend(loc='upper center', ncol=3, bbox_to_anchor=(.5,1.02), fontsize=9)
    current_axes[-1,0].set_xlabel('Time (ms)')
    current_axes[-1,1].set_xlabel('Time from voltage peak (µs)')
    fft_axes[-1].set_xlabel('Frequency (kHz)')
    fft_fig.suptitle('Higher-order switching harmonics', fontsize=14)
    phase_fig.savefig(output / 'phase_shift_comparison.png', dpi=180)
    current_fig.savefig(output / 'current_ripple_comparison.png', dpi=180)
    fft_fig.savefig(output / 'ripple_spectrum.png', dpi=180)
    plt.close('all')
    summary = pd.DataFrame(metrics)
    summary.to_csv(output / 'ripple_summary.csv', index=False)
    harmonics = pd.DataFrame(harmonics)
    harmonics.to_csv(output / 'switching_harmonics.csv', index=False)
    pivot = harmonics.pivot(index='order', columns='mode', values='peak_amplitude_a').reindex(columns=MODULATION_MODES)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={'width_ratios': [1, 4]}, constrained_layout=True)
    pivot.iloc[:1].rename(columns=LABEL).plot.bar(ax=axes[0], color=[COLOR[m] for m in MODULATION_MODES], rot=0, legend=False)
    pivot.iloc[1:].rename(columns=LABEL).plot.bar(ax=axes[1], color=[COLOR[m] for m in MODULATION_MODES], rot=0)
    axes[0].set_title('Carrier (1st order)', fontsize=10)
    axes[1].set_title('Higher orders (2nd–10th)', fontsize=10)
    for ax in axes:
        ax.set(xlabel='Switching harmonic order', ylabel='Peak band amplitude (A)')
        ax.grid(axis='y', alpha=.2)
    fig.savefig(output / 'switching_harmonics.png', dpi=180)
    plt.close(fig)
    (output / 'run_manifest.json').write_text(json.dumps(asdict(config), indent=2), encoding='utf-8')
    print(summary.to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ac-rms', type=float, default=120)
    parser.add_argument('--line-frequency', type=float, default=60)
    parser.add_argument('--dc-voltage', type=float, default=400)
    parser.add_argument('--switching-frequency', type=float, default=100000)
    parser.add_argument('--inductance', type=float, default=260e-6)
    parser.add_argument('--current-peak', type=float, default=20)
    parser.add_argument('--current-phase', type=float, default=30)
    parser.add_argument('--modulation-index', type=float, default=0.8)
    parser.add_argument('--sample-interval', type=float, default=25e-9)
    parser.add_argument('--line-cycles', type=int, default=3)
    parser.add_argument('--out-dir', type=Path, default=ROOT / 'results')
    args = parser.parse_args()
    config = ConverterConfig(ac_rms=args.ac_rms, dc_voltage=args.dc_voltage, line_frequency=args.line_frequency,
                             switching_frequency=args.switching_frequency, inductance=args.inductance,
                             current_peak=args.current_peak, current_phase_degrees=args.current_phase,
                             modulation_index=args.modulation_index, sample_interval=args.sample_interval,
                             line_cycles=args.line_cycles)
    compare(config, args.out_dir)


if __name__ == '__main__':
    main()
