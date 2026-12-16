import simplepyble
import struct
import threading
import time
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import csv
from datetime import datetime

DEVICE_NAME = "Nano33Sense"
MIC_UUID = "19b10001-e8f2-537e-4f6c-d104768a1214"
SERVICE_UUID = "19b10000-e8f2-537e-4f6c-d104768a1214"

# ── Tunable parameters
SAMPLE_INTERVAL = 0.05
WINDOW_SIZE       = 200
NOISE_LEARN_SEC = 3
HIGHPASS_CUTOFF = 300
GATE_MULTIPLIER = 2.5 # raised from 1.8
SPEC_MARGIN       = 2.0 # raised from 1.5
PEAK_MIN_SAMPLES = 3       # peak must last ~150ms to be valid
#

lock = threading.Lock()

raw_buf = deque(maxlen=WINDOW_SIZE)
times_buf = deque(maxlen=WINDOW_SIZE)
hp_buf = deque(maxlen=WINDOW_SIZE)
ss_buf = deque(maxlen=WINDOW_SIZE)
gate_buf = deque(maxlen=WINDOW_SIZE)
peak_hp = deque(maxlen=WINDOW_SIZE)
peak_ss = deque(maxlen=WINDOW_SIZE)
peak_gate = deque(maxlen=WINDOW_SIZE)

noise_samples = []
noise_floor = None
noise_learning = True
gate_history = deque(maxlen=40)

peak_hold_counter = {'hp': 0, 'ss': 0, 'gate': 0}
hp_alpha = 0.85
hp_prev_x = 0.0
hp_prev_y = 0.0

csv_filename = f"mic_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
csv_file = open(csv_filename, 'w', newline='')
csv_writer = csv.writer(csv_file)
csv_writer.writerow(['time', 'raw_rms', 'hp_filtered', 'ss_filtered',
             'gate_signal', 'peak_hp', 'peak_ss', 'peak_gate',
             'noise_floor'])

t_global = 0.0

def highpass_online(x):
  global hp_prev_x, hp_prev_y
  y = hp_alpha * (hp_prev_y + x - hp_prev_x)
  hp_prev_x = x
  hp_prev_y = y
  return abs(y)

def mic_callback(data):
  global t_global, noise_floor, noise_learning

  rms = abs(struct.unpack('<h', bytes(data))[0])
  t = t_global
  t_global += SAMPLE_INTERVAL

  # Method 2: High-pass filter
  hp_val = highpass_online(float(rms))

  # Noise learning
  if noise_learning:
      noise_samples.append(rms)
      if len(noise_samples) >= int(NOISE_LEARN_SEC / SAMPLE_INTERVAL):
          noise_floor = np.mean(noise_samples) * SPEC_MARGIN
          noise_learning = False
          print(f"[INFO] Noise floor learned: {noise_floor:.1f}")

  # Method 3: Spectral subtraction proxy
  if noise_floor is not None:
      ss_val = max(0.0, rms - (noise_floor / SPEC_MARGIN))
  else:
      ss_val = 0.0

  # Method 4: Adaptive noise gate
  gate_history.append(rms)
  baseline = np.percentile(list(gate_history), 20)
  gate_val = max(0.0, rms - baseline)
  # Peak detection with minimum duration check
  if hp_val > np.mean(list(hp_buf) or [0]) * GATE_MULTIPLIER + 200:
      peak_hold_counter['hp'] += 1
  else:
      peak_hold_counter['hp'] = 0
  p_hp = 1 if peak_hold_counter['hp'] >= PEAK_MIN_SAMPLES else 0

  if noise_floor and ss_val > noise_floor * 0.5:
      peak_hold_counter['ss'] += 1
  else:
      peak_hold_counter['ss'] = 0
  p_ss = 1 if peak_hold_counter['ss'] >= PEAK_MIN_SAMPLES else 0

  if gate_val > baseline * (GATE_MULTIPLIER - 1) + 300:
      peak_hold_counter['gate'] += 1
  else:
      peak_hold_counter['gate'] = 0
  p_gate = 1 if peak_hold_counter['gate'] >= PEAK_MIN_SAMPLES else 0

  with lock:
     raw_buf.append(rms)
     times_buf.append(t)
     hp_buf.append(hp_val)
     ss_buf.append(ss_val)
     gate_buf.append(gate_val)
     peak_hp.append(rms if p_hp else np.nan)
     peak_ss.append(rms if p_ss else np.nan)
     peak_gate.append(rms if p_gate else np.nan)

  csv_writer.writerow([
     round(t, 3), rms, round(hp_val, 2), round(ss_val, 2),
     round(gate_val, 2), p_hp, p_ss, p_gate,
     round(noise_floor, 2) if noise_floor else ''
  ])
  csv_file.flush()

def connect_ble():
  adapters = simplepyble.Adapter.get_adapters()
  if not adapters:
      print("No Bluetooth adapter found!")
      return
  adapter = adapters[0]
  print("Scanning for device...")
  adapter.scan_for(5000)
  peripherals = adapter.scan_get_results()

  target = None
  for p in peripherals:
     if p.identifier() == DEVICE_NAME:
         target = p
         break

  if not target:
      print("Device not found!")
      return

  print(f"Connected to: {target.identifier()}")
  target.connect()
  target.notify(SERVICE_UUID, MIC_UUID, mic_callback)
  print(f"Logging to: {csv_filename}")
  print(f"Keep quiet for {NOISE_LEARN_SEC}s — learning fan noise floor...")

  while True:
    time.sleep(1)

# ── Plot
fig, axes = plt.subplots(4, 1, figsize=(12, 9), sharex=True)
fig.suptitle("Mic Peak Detection — 3 Methods vs Raw", fontsize=13)

titles = ["Raw RMS", "High-Pass Filtered", "Spectral Subtraction", "Adaptive Noise Gate"]
colors = ['steelblue', 'darkorange', 'green', 'purple']
lines_sig = []
lines_peak = []

for ax, title, color in zip(axes, titles, colors):
   l_sig, = ax.plot([], [], color=color, lw=1, label='signal')
   l_peak, = ax.plot([], [], 'rv', ms=8, label='peak detected')
   ax.set_ylabel("Amplitude")
   ax.set_title(title, fontsize=10)
   ax.legend(loc='upper left', fontsize=8)
   ax.set_ylim(0, 32767)
   lines_sig.append(l_sig)
   lines_peak.append(l_peak)

axes[-1].set_xlabel("Time (s)")

def update_plot(frame):
  with lock:
     if len(times_buf) < 2:
         return lines_sig + lines_peak
     t_list = list(times_buf)
     raw       = list(raw_buf)
     hp       = list(hp_buf)
     ss       = list(ss_buf)
     gate = list(gate_buf)
     pk_hp = list(peak_hp)
     pk_ss = list(peak_ss)
     pk_gate = list(peak_gate)

  signals = [raw, hp, ss, gate]
  peaks = [pk_hp, pk_ss, pk_gate]

  for i, (l, sig) in enumerate(zip(lines_sig, signals)):
     l.set_data(t_list, sig)

  lines_peak[0].set_data(t_list, pk_gate)
  for i, (l, pk) in enumerate(zip(lines_peak[1:], peaks), start=1):
     l.set_data(t_list, pk)

  for ax in axes:
     ax.set_xlim(max(0, t_list[-1] - 10), t_list[-1] + 0.5)

  return lines_sig + lines_peak

ble_thread = threading.Thread(target=connect_ble, daemon=True)
ble_thread.start()

ani = animation.FuncAnimation(fig, update_plot, interval=100, blit=True)
plt.tight_layout()
plt.show()
csv_file.close()
