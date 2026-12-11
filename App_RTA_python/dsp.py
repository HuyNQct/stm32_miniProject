import numpy as np
from config import LOG_FREQS, WIN_SIZE, FFT_SIZE, N_LOG_BINS

WIN_HI_SIZE = 1024
FFT_HI_SIZE = 2048


def compute_a_weighting_db(freqs: np.ndarray) -> np.ndarray:
    f2 = np.maximum(freqs, 1.0) ** 2
    num = (12194.0 ** 2) * (f2 ** 2)
    den = (
        (f2 + 20.6 ** 2)
        * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2))
        * (f2 + 12194.0 ** 2)
    )
    ra = num / np.maximum(den, 1e-30)
    return 20.0 * np.log10(np.maximum(ra, 1e-12)) + 2.0


A_WEIGHT_CURVE_DB = compute_a_weighting_db(LOG_FREQS)
LOG_OCTAVES_FROM_1K = np.log2(LOG_FREQS / 1000.0)


def build_mic_comp_curve_db(freqs: np.ndarray) -> np.ndarray:
    """Đường bù đáp tuyến cho module MAX9814 + capsule electret (nâng Sub-bass < 160 Hz & > 7.5 kHz)."""
    log_f = np.log2(np.maximum(freqs, 1.0))

    t_lo = np.clip((np.log2(160.0) - log_f) / (np.log2(160.0) - np.log2(40.0)), 0.0, 1.0)
    boost_lo = 8.5 * 0.5 * (1.0 - np.cos(np.pi * t_lo))

    # Hãm nhẹ vùng cận DC < 32 Hz để tránh phồng nhiễu va chạm / gió
    t_sub = np.clip((np.log2(32.0) - log_f) / (np.log2(32.0) - np.log2(20.0)), 0.0, 1.0)
    cut_sub = 4.5 * 0.5 * (1.0 - np.cos(np.pi * t_sub))

    t_hi = np.clip((log_f - np.log2(7500.0)) / (np.log2(17500.0) - np.log2(7500.0)), 0.0, 1.0)
    boost_hi = 7.5 * 0.5 * (1.0 - np.cos(np.pi * t_hi))

    return (boost_lo - cut_sub) + boost_hi


MIC_COMP_CURVE_DB = build_mic_comp_curve_db(LOG_FREQS)

_LOG_STEP = (LOG_FREQS[-1] / LOG_FREQS[0]) ** (0.5 / (N_LOG_BINS - 1))
LOG_EDGES_LO = LOG_FREQS / _LOG_STEP
LOG_EDGES_HI = LOG_FREQS * _LOG_STEP

_XOVER_LO = 350.0
_XOVER_HI = 700.0
_T = np.clip((np.log2(LOG_FREQS) - np.log2(_XOVER_LO)) / (np.log2(_XOVER_HI) - np.log2(_XOVER_LO)), 0.0, 1.0)
DUAL_RES_W_HI = 0.5 * (1.0 - np.cos(np.pi * _T))
DUAL_RES_W_LO = 1.0 - DUAL_RES_W_HI


def build_gaussian_kernel(sigma_bins: float) -> np.ndarray:
    if sigma_bins <= 0.1:
        return np.array([1.0], dtype=np.float64)
    radius = max(1, int(np.ceil(3.0 * sigma_bins)))
    x = np.arange(-radius, radius + 1, dtype=np.float64)
    k = np.exp(-0.5 * (x / sigma_bins) ** 2)
    return k / np.sum(k)


class ButterworthHPF2:
    def __init__(self, fc: float = 18.0):
        self.fc = fc
        self.z1 = 0.0
        self.z2 = 0.0
        self.dc_est = 1550.0
        self._cached_fs = -1
        self._coeffs = (1.0, -2.0, 1.0, 0.0, 0.0)

    def reset(self) -> None:
        self.z1 = 0.0
        self.z2 = 0.0

    def _update_coeffs(self, fs: int) -> None:
        if fs == self._cached_fs:
            return
        self._cached_fs = fs
        w0 = 2.0 * np.pi * self.fc / float(max(fs, 1000))
        cos_w0 = np.cos(w0)
        alpha = np.sin(w0) / np.sqrt(2.0)
        a0 = 1.0 + alpha
        b0 = ((1.0 + cos_w0) * 0.5) / a0
        b1 = -(1.0 + cos_w0) / a0
        b2 = ((1.0 + cos_w0) * 0.5) / a0
        a1 = (-2.0 * cos_w0) / a0
        a2 = (1.0 - alpha) / a0
        self._coeffs = (b0, b1, b2, a1, a2)

    def process(self, raw_u16: np.ndarray, fs: int) -> tuple[np.ndarray, float]:
        xs = raw_u16.tolist()
        n = len(xs)
        self.dc_est = 0.92 * self.dc_est + 0.08 * (sum(xs) / n)
        self._update_coeffs(fs)

        b0, b1, b2, a1, a2 = self._coeffs
        z1, z2 = self.z1, self.z2
        out = [0.0] * n
        for i, xi in enumerate(xs):
            yi = b0 * xi + z1
            z1 = b1 * xi - a1 * yi + z2
            z2 = b2 * xi - a2 * yi
            out[i] = yi

        self.z1, self.z2 = z1, z2
        return np.array(out, dtype=np.float64), self.dc_est


class SpectrumProcessor:
    def __init__(self):
        self.win_lo = np.hanning(WIN_SIZE)
        self.inv_scale_lo = 1.0 / ((float(np.sum(self.win_lo)) * 1024.0) ** 2)

        self.win_hi = np.hanning(WIN_HI_SIZE)
        self.inv_scale_hi = 1.0 / ((float(np.sum(self.win_hi)) * 1024.0) ** 2)

        self.gauss_kernel = build_gaussian_kernel(1.8)
        self._bin_cache: dict[tuple[int, int], tuple] = {}

    def set_smoothing(self, sigma: float) -> None:
        self.gauss_kernel = build_gaussian_kernel(sigma)

    def _get_bin_map(self, fft_n: int, fs_hz: int) -> tuple:
        key = (fft_n, fs_hz)
        cached = self._bin_cache.get(key)
        if cached is not None:
            return cached

        df = float(fs_hz) / float(fft_n)
        freqs = np.fft.rfftfreq(fft_n, d=1.0 / float(fs_hz))
        nyquist_mask = LOG_FREQS <= (fs_hz * 0.5)
        max_bin = fft_n // 2

        b_lo = np.clip(np.floor(LOG_EDGES_LO / df).astype(np.int32), 0, max_bin)
        b_hi = np.clip(np.ceil(LOG_EDGES_HI / df).astype(np.int32), 1, max_bin + 1)
        counts = b_hi - b_lo
        idx = np.nonzero(counts >= 2)[0]

        if len(idx) > 0:
            max_w = int(np.max(counts[idx]))
            gather_idx = np.empty((len(idx), max_w), dtype=np.int32)
            for row, k in enumerate(idx):
                lo = int(b_lo[k])
                hi = int(b_hi[k])
                w = hi - lo
                gather_idx[row, :w] = np.arange(lo, hi, dtype=np.int32)
                if w < max_w:
                    gather_idx[row, w:] = lo
        else:
            gather_idx = np.empty((0, 0), dtype=np.int32)

        val = (freqs, nyquist_mask, idx, gather_idx)
        self._bin_cache[key] = val
        return val

    def _fft_to_log_db(self, samples: np.ndarray, win: np.ndarray, inv_scale_sq: float,
                       fft_n: int, fs_hz: int, preamp_db: float, floor_db: float) -> np.ndarray:
        r = np.fft.rfft(samples * win, n=fft_n)
        fft_power = (r.real * r.real + r.imag * r.imag) * inv_scale_sq

        freqs, nyquist_mask, idx, gather_idx = self._get_bin_map(fft_n, fs_hz)
        log_power = np.interp(LOG_FREQS, freqs, fft_power, left=1e-14, right=1e-14)

        if len(idx) > 0:
            # Peak pooling (max trong mỗi log-bin) giống Spectroid để đỉnh dải > 5-10 kHz không bị chia tụt
            log_power[idx] = np.max(fft_power[gather_idx], axis=1)

        log_db = 10.0 * np.log10(np.maximum(log_power, 1e-14)) + preamp_db
        return np.where(nyquist_mask, log_db, floor_db)

    def compute_log_spectrum(
        self,
        samples: np.ndarray,
        fs_hz: int,
        preamp_db: float,
        tilt_db_oct: float,
        use_a_weight: bool,
        floor_db: float,
        use_dual_res: bool = True,
        use_mic_comp: bool = False,
    ) -> np.ndarray:
        db_lo = self._fft_to_log_db(samples, self.win_lo, self.inv_scale_lo, FFT_SIZE, fs_hz, preamp_db, floor_db)

        if use_dual_res:
            db_hi = self._fft_to_log_db(
                samples[-WIN_HI_SIZE:], self.win_hi, self.inv_scale_hi, FFT_HI_SIZE, fs_hz, preamp_db, floor_db
            )
            log_db = DUAL_RES_W_LO * db_lo + DUAL_RES_W_HI * db_hi
        else:
            log_db = db_lo

        if abs(tilt_db_oct) > 0.05:
            log_db = log_db + (tilt_db_oct * LOG_OCTAVES_FROM_1K)

        if use_mic_comp:
            log_db = log_db + MIC_COMP_CURVE_DB

        if use_a_weight:
            log_db = log_db + A_WEIGHT_CURVE_DB

        nyquist_mask = LOG_FREQS <= (fs_hz * 0.5)
        log_db = np.where(nyquist_mask, log_db, floor_db)

        if len(self.gauss_kernel) > 1:
            pad = len(self.gauss_kernel) // 2
            padded = np.pad(log_db, pad, mode='edge')
            log_db = np.convolve(padded, self.gauss_kernel, mode='valid')

        return log_db