import pygame
import pyaudio
import threading
import numpy as np
import soundfile as sf
import scipy.signal as signal
import time
import keyboard

def time_stretch_audio(data, rate):
    if rate == 1.0:
        return data
    new_len = int(len(data) / rate)
    return signal.resample(data, new_len)

def pitch_shift_audio(data, factor):
    if factor == 1.0:
        return data
    new_len = int(len(data) / factor)
    return signal.resample(data, new_len)

def beat_visualizer(filename):
    y, sr = sf.read(filename)
    if len(y.shape) > 1:
        y = np.mean(y, axis=1)

    onset_env = np.abs(y)
    b, a = signal.butter(2, 0.01)
    onset_env_smooth = signal.filtfilt(b, a, onset_env)
    peaks, _ = signal.find_peaks(onset_env_smooth,
                                height=np.max(onset_env_smooth)*0.3,
                                distance=sr*0.2)
    beat_times = peaks / sr
    print(f"Detected {len(beat_times)} beats")

    stop_flag = False
    frames_played = 0
    beat_index = 0
    current_pitch = 1.0
    tempo_factor = 1.0

    pygame.init()
    WIDTH, HEIGHT = 800, 500
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Beat Visualizer with Pitch & Tempo")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 26)

    low_btn  = pygame.Rect(50, 380, 130, 40)
    high_btn = pygame.Rect(200, 380, 130, 40)
    none_btn = pygame.Rect(350, 380, 130, 40)

    slider_x, slider_y = 200, 455
    slider_w, slider_h = 400, 10
    knob_pos = slider_x + slider_w // 2
    dragging = False

    circle_radius = 50
    pulse = 0

    def play_audio():
        nonlocal frames_played, beat_index, stop_flag, current_pitch, tempo_factor
        p_audio = pyaudio.PyAudio()
        chunk = 2048
        
        while not stop_flag:
            stream = p_audio.open(
                format=p_audio.get_format_from_width(2),
                channels=1,
                rate=int(sr),
                output=True
            )
            frames_played = 0
            beat_index = 0
            idx = 0
            
            while idx < len(y) and not stop_flag:
                end = min(idx + chunk, len(y))
                chunk_data = y[idx:end]

                # Correct tempo without pitch change
                chunk_data = time_stretch_audio(chunk_data, tempo_factor)

                # Correct pitch without tempo change
                chunk_data = pitch_shift_audio(chunk_data, current_pitch)

                pcm = (chunk_data * 32767).astype(np.int16).tobytes()
                stream.write(pcm)
                frames_played += len(chunk_data)
                idx = end
            
            stream.stop_stream()
            stream.close()
        
        p_audio.terminate()

    def visualize_beats():
        nonlocal pulse, beat_index, frames_played
        while not stop_flag:
            playback_time = frames_played / sr
            if beat_index < len(beat_times) and playback_time >= beat_times[beat_index]:
                pulse = 1.5
                beat_index += 1
            
            screen.fill((0, 0, 0))
            radius = int(circle_radius * (1 + 0.5*pulse))
            color_intensity = min(255, int(255*pulse))
            pygame.draw.circle(screen, (color_intensity, 50, 255-color_intensity), (WIDTH//2, HEIGHT//2), radius)
            pulse *= 0.9

            pygame.draw.rect(screen, (50,150,255), low_btn)
            pygame.draw.rect(screen, (50,255,150), high_btn)
            pygame.draw.rect(screen, (255,200,50), none_btn)
            screen.blit(font.render("Reverb", True, (0,0,0)), (65,395))
            screen.blit(font.render("Reverse echo", True, (0,0,0)), (215,395))
            screen.blit(font.render("None", True, (0,0,0)), (390,395))

            pygame.draw.rect(screen, (200,200,200), (slider_x, slider_y, slider_w, slider_h))
            pygame.draw.circle(screen, (255,255,0), (knob_pos, slider_y+slider_h//2), 10)
            text = font.render(f"Tempo: {tempo_factor:.2f}x", True, (255,255,255))
            screen.blit(text, (slider_x, slider_y - 30))

            pygame.display.flip()
            clock.tick(60)

    def stop_key():
        nonlocal stop_flag
        keyboard.wait('q')
        stop_flag = True

    threading.Thread(target=play_audio).start()
    threading.Thread(target=visualize_beats).start()
    threading.Thread(target=stop_key).start()

    while not stop_flag:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                stop_flag = True
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                if low_btn.collidepoint(mx,my): current_pitch = 0.8
                elif high_btn.collidepoint(mx,my): current_pitch = 1.2
                elif none_btn.collidepoint(mx,my): current_pitch = 1.0
                elif abs(mx - knob_pos) < 10 and slider_y <= my <= slider_y+slider_h:
                    dragging = True
            
            if event.type == pygame.MOUSEBUTTONUP:
                dragging = False
            
            if event.type == pygame.MOUSEMOTION and dragging:
                mx = event.pos[0]
                knob_pos = min(max(mx, slider_x), slider_x+slider_w)
                ratio = (knob_pos - slider_x) / slider_w
                tempo_factor = 0.5 + 1.5*ratio
        
        time.sleep(0.01)

    pygame.quit()
    print("Closed.")
