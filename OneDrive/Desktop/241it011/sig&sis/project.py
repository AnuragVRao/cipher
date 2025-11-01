import numpy as np
import matplotlib.pyplot as plt
import math
import librosa
import sounddevice as sd
from scipy.io.wavfile import write

fs = 44100  # Sample rate (Hz)
seconds = 3  # Duration of recording

print("Recording...")
myrecording = sd.rec(int(seconds * fs), samplerate=fs, channels=1)
sd.wait()  # Wait until recording is finished
write('output.wav', fs, myrecording)  # Save as WAV file
print("Recording saved as output.wav")

# Load audio file (mono)
y, sr = librosa.load('output.wav', sr=None)  # sr=None preserves original sample rate


# Compute FFT
N = len(y)
Y = np.fft.fft(y)
Y = np.abs(Y) / N  # Normalize amplitude


# Only keep positive frequencies
freqs = np.fft.fftfreq(N, 1/sr)
idx = np.where(freqs >= 0)


peak_index = np.argmax(Y)
peak_frequency = freqs[peak_index]
print("Peak Frequency of the sound is", round(peak_frequency))

pitch = round ( 69 + ( 12 * math.log2(peak_frequency/440.0) ) )
print(f"The pitch of the sound is {round(pitch)}")

def get_note(pitch):
    notes = [
        'C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'
    ]
    note = notes[pitch % 12]
    print(f'The note of the sound is {note}')

get_note(round(pitch))