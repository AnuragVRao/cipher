import pygame
import pyaudio
import threading
import numpy as np
import soundfile as sf
import scipy.signal as signal
import time
import keyboard

def beat_visualizer(filename):
    # --- Load audio ---
    y, sr = sf.read(filename)
    if len(y.shape) > 1:
        y = np.mean(y, axis=1)

    onset_env = np.abs(y)
    b, a = signal.butter(2, 0.01)
    onset_env_smooth = signal.filtfilt(b, a, onset_env)

    peaks, _ = signal.find_peaks(
        onset_env_smooth,
        height=np.max(onset_env_smooth)*0.3,
        distance=sr*0.2
    )
    beat_times = peaks / sr
    print(f"Detected {len(beat_times)} beats.")

    # --- Shared state ---
    stop_flag = False
    frames_played = 0
    beat_index = 0
    current_pitch = 1.0      # 1.0 = normal, <1 lower pitch, >1 higher pitch
    tempo_factor = 1.0       # 1.0 = normal speed

    pygame.init()
    WIDTH, HEIGHT = 800, 500
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Beat Visualizer with Pitch & Tempo")
    clock = pygame.time.Clock()

    font = pygame.font.SysFont(None, 26)

    # --- UI widgets ---
    low_btn  = pygame.Rect(50, 380, 130, 40)
    high_btn = pygame.Rect(200, 380, 130, 40)
    none_btn = pygame.Rect(350, 380, 130, 40)



    # Tempo Slider
    slider_x = 200
    slider_y = 455
    slider_w = 400
    slider_h = 10

    knob_pos = slider_x + slider_w // 2
    dragging = False

    circle_radius = 50
    pulse = 0

    # --- Audio thread ---
    def play_audio():
        nonlocal frames_played, beat_index, stop_flag, current_pitch, tempo_factor

        p_audio = pyaudio.PyAudio()
        chunk = 2048

        stream = p_audio.open(format=p_audio.get_format_from_width(2),
                              channels=1, rate=int(sr),
                              output=True)

        while not stop_flag:
            frames_played = 0
            beat_index = 0
            idx = 0

            while idx < len(y) and not stop_flag:
                # chunk extraction
                end = min(idx + chunk, len(y))
                audio_chunk = y[idx:end]

                # time stretch (tempo)
                new_len = int(len(audio_chunk) / tempo_factor)
                if new_len > 0:
                    audio_chunk = signal.resample(audio_chunk, new_len)

                # pitch change (simple resample)
                new_len2 = int(len(audio_chunk) / current_pitch)
                if new_len2 > 0:
                    audio_chunk = signal.resample(audio_chunk, new_len2)

                # convert to pcm
                pcm = (audio_chunk * 32767).astype(np.int16).tobytes()
                stream.write(pcm)

                frames_played += len(audio_chunk)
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

            radius = int(circle_radius * (1 + 0.5 * pulse))
            color_intensity = min(255, int(255 * pulse))
            pygame.draw.circle(
                screen,
                (color_intensity, 50, 255 - color_intensity),
                (WIDTH//2, HEIGHT//2),
                radius
            )
            pulse *= 0.9

            # Draw buttons
            pygame.draw.rect(screen, (50, 150, 255), low_btn)
            pygame.draw.rect(screen, (50, 255, 150), high_btn)
            pygame.draw.rect(screen, (255, 200, 50), none_btn)
            
            screen.blit(font.render("Reverb",  True, (0,0,0)), (65, 395))
            screen.blit(font.render("Reverse echo", True, (0,0,0)), (215, 395))
            screen.blit(font.render("None",       True, (0,0,0)), (390, 395))

            # Draw tempo slider
            pygame.draw.rect(screen, (200,200,200), (slider_x, slider_y, slider_w, slider_h))
            pygame.draw.circle(screen, (255,255,0), (knob_pos, slider_y+slider_h//2), 10)
            t = font.render(f"Tempo: {tempo_factor:.2f}x", True, (255,255,255))
            screen.blit(t, (slider_x, slider_y - 30))


            pygame.display.flip()
            clock.tick(60)

    # --- Stop listener thread ---
    def listen_stop():
        nonlocal stop_flag
        keyboard.wait('q')
        stop_flag = True
        print("Stopping...")

    audio_thread = threading.Thread(target=play_audio)
    visual_thread = threading.Thread(target=visualize_beats)
    stop_thread = threading.Thread(target=listen_stop)

    audio_thread.start()
    visual_thread.start()
    stop_thread.start()

    # --- Main UI loop ---
    while not stop_flag:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                stop_flag = True

            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                if low_btn.collidepoint(mx, my):
                    current_pitch = 0.8   # lower pitch
                elif high_btn.collidepoint(mx, my):
                    current_pitch = 1.2   # higher pitch
                elif none_btn.collidepoint(mx, my):
                    current_pitch = 1.0   # back to normal
                elif abs(mx - knob_pos) < 10 and slider_y <= my <= slider_y+slider_h:
                    dragging = True

            if event.type == pygame.MOUSEBUTTONUP:
                dragging = False

            if event.type == pygame.MOUSEMOTION and dragging:
                mx = event.pos[0]
                knob_pos = min(max(mx, slider_x), slider_x+slider_w)
                ratio = (knob_pos - slider_x) / slider_w
                tempo_factor = 0.5 + 1.5 * ratio  # 0.5x to 2.0x

        time.sleep(0.01)

    audio_thread.join()
    visual_thread.join()
    stop_thread.join()
    pygame.quit()
    print("Closed.")
    