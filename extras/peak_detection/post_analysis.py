import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, find_peaks
from scipy.fft import fft, ifft

# ── Config
CSV_FILE        = "your_log_file.csv" # replace with your actual filename
FS          = 20    # samples/sec (1 / 0.05)
NOISE_LEARN_SEC = 3            # first N seconds used as noise reference
HP_CUTOFF         =3      # Hz — must be < FS/2 = 10
HP_ORDER          =4
GATE_WINDOW_SEC = 2.0
GATE_MULTIPLIER = 2.5
PEAK_MIN_DIST = 10          # min samples between peaks (~500ms)
PEAK_MIN_HEIGHT = 0.15 # fraction of max signal
PEAK_PROMINENCE = 0.08 # fraction of max signal
#

# ── Load data
df = pd.read_csv(CSV_FILE)
t = df['time'].values
raw = df['raw_rms'].values.astype(float)
noise_n = int(NOISE_LEARN_SEC * FS)

print(f"\nLoaded: {CSV_FILE}")
print(f"Duration : {t[-1]:.1f}s | Samples: {len(raw)} | FS: {FS} Hz")
print(f"Noise reference: first {NOISE_LEARN_SEC}s ({noise_n} samples)\n")

#
# METHOD 1 — Bidirectional High-Pass Filter
#
def highpass_filter(signal, cutoff, fs, order=4):
  nyq = fs / 2.0
  b, a = butter(order, cutoff / nyq, btype='high')
  return np.abs(filtfilt(b, a, signal))

hp_signal = highpass_filter(raw, HP_CUTOFF, FS, HP_ORDER)
#
# METHOD 2 — FFT Spectral Subtraction
#
def fft_spectral_subtraction(signal, noise_n, oversubtraction=1.5):
  noise_profile = signal[:noise_n]
  noise_fft = np.abs(fft(noise_profile))
  avg_noise = np.mean(noise_fft)

  win_size = 64
  hop_size = 32
  output = np.zeros(len(signal))
  count = np.zeros(len(signal))
  window = np.hanning(win_size)

  for start in range(0, len(signal) - win_size, hop_size):
     frame      = signal[start:start + win_size] * window
     frame_fft = fft(frame)
     mag        = np.abs(frame_fft)
     phase       = np.angle(frame_fft)
     mag_clean = np.maximum(mag - oversubtraction * avg_noise, 0)
     frame_clean = np.real(ifft(mag_clean * np.exp(1j * phase)))
     output[start:start + win_size] += frame_clean
     count[start:start + win_size] += window

  count[count == 0] = 1
  return np.abs(output / count)

ss_signal = fft_spectral_subtraction(raw, noise_n)

#
# METHOD 3 — Adaptive Noise Gate
#
def adaptive_gate(signal, fs, window_sec=2.0, multiplier=2.5):
  win = int(window_sec * fs)
  result = np.zeros(len(signal))
  for i in range(len(signal)):
     start     = max(0, i - win)
     baseline = np.percentile(signal[start:i+1], 20)
     result[i] = max(0.0, signal[i] - baseline)
  return result

gate_signal = adaptive_gate(raw, FS, GATE_WINDOW_SEC, GATE_MULTIPLIER)

#
# METHOD 4 — Combined (High-Pass + Spectral Sub + Gate)
#
combined = highpass_filter(ss_signal, HP_CUTOFF, FS, HP_ORDER)
combined = adaptive_gate(combined, FS, GATE_WINDOW_SEC, GATE_MULTIPLIER)

#
# Peak Detection
#
def detect_peaks(signal, min_dist, min_height_frac, prominence_frac):
  height = np.max(signal) * min_height_frac
  prominence = np.max(signal) * prominence_frac
  peaks, _ = find_peaks(signal,
                 distance=min_dist,
                 height=height,
                 prominence=prominence)
  return peaks

peaks_hp = detect_peaks(hp_signal, PEAK_MIN_DIST, PEAK_MIN_HEIGHT,
PEAK_PROMINENCE)
peaks_ss = detect_peaks(ss_signal, PEAK_MIN_DIST, PEAK_MIN_HEIGHT,
PEAK_PROMINENCE)
peaks_gate = detect_peaks(gate_signal, PEAK_MIN_DIST, PEAK_MIN_HEIGHT,
PEAK_PROMINENCE)
peaks_comb = detect_peaks(combined, PEAK_MIN_DIST, PEAK_MIN_HEIGHT,
PEAK_PROMINENCE)

#
# Summary
#
print("=" * 60)
print("       POST-ANALYSIS PEAK DETECTION SUMMARY")
print("=" * 60)

results = [
  ("High-Pass Filter", peaks_hp, hp_signal),
  ("FFT Spectral Sub", peaks_ss, ss_signal),
  ("Adaptive Gate",     peaks_gate, gate_signal),
  ("Combined (all three)", peaks_comb, combined),
]

for name, peaks, signal in results:
   print(f"\n── {name} ──")
   print(f" Peaks found: {len(peaks)}")
   for i, p in enumerate(peaks):
      print(f" [{i+1}] t = {t[p]:.2f}s amplitude = {signal[p]:.1f}")

print("\n" + "=" * 60)

#
# Plot
#
fig, axes = plt.subplots(5, 1, figsize=(14, 13), sharex=True)
fig.suptitle(f"Post-Analysis — {CSV_FILE}", fontsize=12)

plot_cfg = [
   ("Raw RMS",          raw,      [],     'steelblue'),
   ("High-Pass Filter", hp_signal, peaks_hp, 'darkorange'),
   ("FFT Spectral Sub", ss_signal, peaks_ss, 'green'),
   ("Adaptive Gate",     gate_signal, peaks_gate, 'purple'),
   ("Combined (best)", combined, peaks_comb, 'crimson'),
]

for ax, (title, signal, peaks, color) in zip(axes, plot_cfg):
   ax.plot(t, signal, color=color, lw=1, label='signal')
   if len(peaks) > 0:
       ax.plot(t[peaks], signal[peaks], 'rv', ms=9,
             label=f'peaks ({len(peaks)})')
   ax.axvspan(0, min(NOISE_LEARN_SEC, t[-1]),
            alpha=0.12, color='gray', label='noise learn zone')
   ax.set_ylabel("Amplitude")
   ax.set_title(title, fontsize=10)
   ax.legend(loc='upper right', fontsize=8)

axes[-1].set_xlabel("Time (s)")
plt.tight_layout()
out_png = CSV_FILE.replace('.csv', '_analysis.png')
plt.savefig(out_png, dpi=150)
print(f"\nPlot saved: {out_png}")
plt.show()
