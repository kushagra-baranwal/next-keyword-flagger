import serial
import wave
import struct
import time
import os
import winsound # Windows only, no install needed

# ---- CONFIG ----
PORT       = "COM17"
BAUD       = 230400
SAMPLE_RATE = 16000
DURATION = 1.5
SAMPLES = int(SAMPLE_RATE * DURATION)
OUTPUT_DIR = "keyword_data"

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(f"{OUTPUT_DIR}/noise", exist_ok=True)

def beep_start():
  pass # no sound

def beep_done():
  pass # no sound

def flush_serial(ser):
  time.sleep(0.2)
  ser.reset_input_buffer()

def record_samples(ser):
  bytes_needed = SAMPLES * 2
  data = b""
  while len(data) < bytes_needed:
     chunk = ser.read(bytes_needed - len(data))
     data += chunk
  samples = struct.unpack(f"<{SAMPLES}h", data[:bytes_needed])
  return samples

def save_wav(filename, samples):
  with wave.open(filename, "w") as wf:
     wf.setnchannels(1)
     wf.setsampwidth(2)
     wf.setframerate(SAMPLE_RATE)
     wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))

def collect(label, count, ser):
  folder = f"{OUTPUT_DIR}/{label}"
  os.makedirs(folder, exist_ok=True)
  existing = len(os.listdir(folder))
  print(f"\nCollecting {count} samples for label: '{label}'")
  print("Flow: Press Enter → 3..2..1 countdown → BEEP → say word → BEEP done\n")

  for i in range(count):
     input(f" [{i+1}/{count}] Press Enter to start countdown...")

     # Countdown
     print(" 3...", end="", flush=True)
     time.sleep(0.8)
     print("2...", end="", flush=True)
     time.sleep(0.8)
     print("1...", end="", flush=True)
     time.sleep(0.8)

     # Flush any buffered audio right before recording
     flush_serial(ser)

     # GO signal
     beep_start()
     print("SPEAK NOW!", flush=True)

     ser.write(b'r')
     # Record
     samples = record_samples(ser)

     # Done signal
     beep_done()
     print(" Done.", flush=True)

     filename = f"{folder}/{label}_{existing + i + 1:03d}.wav"
     save_wav(filename, samples)
     print(f" Saved → {filename}\n")

# ---- MAIN ----
print("=" * 50)
print(" Edge Impulse WAV Recorder")
print("=" * 50)
print(f"Connecting to {PORT} at {BAUD} baud...")

ser = serial.Serial(PORT, BAUD, timeout=5)
time.sleep(2)
ser.reset_input_buffer()
print("Connected.\n")

keyword = input("Enter your keyword (e.g. next): ").strip().lower()
kw_count = int(input("How many keyword samples? (recommend 60): "))
noise_count = int(input("How many noise samples? (recommend 60): "))

# Keyword samples
collect(keyword, kw_count, ser)

# Noise samples
print("\nNow collecting NOISE samples.")
print("During each recording: talk randomly, make sounds, or stay silent.")
collect("noise", noise_count, ser)

ser.close()
print("\nAll done! Upload the keyword_data/ folder to Edge Impulse.")
print(f" keyword_data/{keyword}/ → label: {keyword}")
print(f" keyword_data/noise/     → label: noise")
