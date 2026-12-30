"""Phase-shift modulation laws for two interleaved switching branches."""
import numpy as np

MODULATION_MODES = ('zero', 'fixed', 'adaptive')


def phase_shift_degrees(time, line_frequency, mode, modulation_index=0.8):
    """Return the positive second-branch phase advance in degrees."""
    time = np.asarray(time, dtype=float)
    if mode == 'zero':
        return np.zeros_like(time)
    if mode == 'fixed':
        return np.full_like(time, 180.0)
    if mode == 'adaptive':
        if not np.isfinite(modulation_index) or modulation_index < 0:
            raise ValueError('Modulation index must be finite and nonnegative.')
        return np.minimum(180.0, 180.0 * modulation_index * np.abs(np.sin(2 * np.pi * line_frequency * time)))
    raise ValueError(f'Unknown modulation mode: {mode}')
