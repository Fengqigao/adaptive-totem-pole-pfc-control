"""Analytical boost inductor ripple model derived from switching waveforms."""
from dataclasses import dataclass
import numpy as np
from scipy.signal import sawtooth
from modulation import phase_shift_degrees


@dataclass(frozen=True)
class ConverterConfig:
    ac_rms: float = 120.0
    dc_voltage: float = 400.0
    line_frequency: float = 60.0
    switching_frequency: float = 100_000.0
    inductance: float = 260e-6
    current_peak: float = 20.0
    current_phase_degrees: float = 30.0
    modulation_index: float = 0.8
    sample_interval: float = 25e-9
    line_cycles: int = 3

    def __post_init__(self):
        positives = (self.ac_rms, self.dc_voltage, self.line_frequency,
                     self.switching_frequency, self.inductance, self.sample_interval)
        if not all(np.isfinite(v) and v > 0 for v in positives):
            raise ValueError('Voltage, frequency, inductance and sample interval must be positive.')
        if np.sqrt(2) * self.ac_rms >= self.dc_voltage:
            raise ValueError('Boost ripple model requires a DC voltage above the AC peak.')
        if self.sample_interval * self.switching_frequency > 0.01:
            raise ValueError('Use at least 100 samples per switching period.')
        if self.line_cycles < 1:
            raise ValueError('At least one line period is required.')
        if not np.isfinite(self.current_peak) or self.current_peak < 0 or not np.isfinite(self.current_phase_degrees):
            raise ValueError('Fundamental current parameters are invalid.')


def ripple_branch(time, config):
    voltage = np.sqrt(2) * config.ac_rms * np.abs(np.sin(2 * np.pi * config.line_frequency * time))
    duty = 1 - voltage / config.dc_voltage
    # Retain the source MATLAB sawtooth scaling, including its amplitude convention.
    magnitude = voltage * duty / (config.inductance * config.switching_frequency)
    return magnitude * sawtooth(2 * np.pi * config.switching_frequency * time, width=duty)


def simulate(config, mode):
    duration = config.line_cycles / config.line_frequency
    count = int(round(duration / config.sample_interval))
    dt = duration / count
    time = np.arange(count) * dt
    phase = phase_shift_degrees(time, config.line_frequency, mode, config.modulation_index)
    shift = phase / (360 * config.switching_frequency)
    branch1 = ripple_branch(time, config)
    branch2 = ripple_branch(time + shift, config)
    ripple = branch1 + branch2
    fundamental = config.current_peak * np.sin(2 * np.pi * config.line_frequency * time + np.deg2rad(config.current_phase_degrees))
    return {'time': time, 'dt': dt, 'phase': phase, 'branch1': branch1, 'branch2': branch2,
            'ripple': ripple, 'fundamental': fundamental, 'line_current': fundamental + ripple}
