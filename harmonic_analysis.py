"""Consistently scaled one-sided FFT and switching-frequency ripple metrics."""
import numpy as np


def amplitude_spectrum(signal, dt):
    signal = np.asarray(signal, dtype=float)
    n = len(signal)
    spectrum = np.abs(np.fft.rfft(signal)) / n
    if n % 2 == 0:
        spectrum[1:-1] *= 2
    else:
        spectrum[1:] *= 2
    return np.fft.rfftfreq(n, dt), spectrum


def switching_harmonics(frequencies, amplitude, switching_frequency, bandwidth, maximum_order=10):
    """Peak spectral amplitude in a symmetric band around each switching harmonic."""
    rows = []
    for order in range(1, maximum_order + 1):
        center = order * switching_frequency
        mask = np.abs(frequencies - center) <= bandwidth
        if not np.any(mask):
            raise ValueError(f'FFT does not resolve switching harmonic {order}.')
        rows.append({'order': order, 'center_hz': center, 'peak_amplitude_a': float(amplitude[mask].max())})
    return rows


def ripple_metrics(ripple):
    return {'ripple_rms_a': float(np.sqrt(np.mean(ripple**2))),
            'ripple_peak_to_peak_a': float(np.ptp(ripple))}
