#! /usr/bin/env python3

from pathlib import Path
import math
import numpy as np
import jack
import pygame
import FadeColors2

fades = FadeColors2.fades.copy()

for fad in fades:
    fad[3] = 200

WIN_DIMS = (1920, 1080)
CENTER = (WIN_DIMS[0] // 2, WIN_DIMS[1] // 2)

cwd = Path(__file__).parent

cfg_file = []

try:
    with open(cwd / "AudioNebula.cfg", "r") as fd:
        cfg_in = fd.read()
        fd.close()

        cfg_file = cfg_in.split(",")

        fade = int(cfg_file[0])
        tadj = float(cfg_file[1])
        radj = float(cfg_file[2])
        radius = [int(cfg_file[3]), int(cfg_file[4])]

except Exception as e:
    print(f"Error: {e}")

    fade = 5
    tadj = 0.2
    radj = 1
    radius = [CENTER[0] // 3, CENTER[1] // 3]

LINE_WIDTH = 2

# 1. Initialize Pygame Mixer with standard settings
pygame.init()

SAMPLE_RATE = 48000
SAMPLE_SIZE = 1024

FPS = 25

pygame.mixer.pre_init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=SAMPLE_SIZE)
pygame.mixer.init()

# Create a Pygame window for visualization/controls
screen = pygame.display.set_mode(WIN_DIMS)
pygame.display.set_caption("Audio Nebula")

# pygame.mouse.set_visible(False)

# pygame.display.set_caption("JACK & Pygame Visualizer")
clock = pygame.time.Clock()

surf = pygame.surface.Surface(WIN_DIMS).convert_alpha()
surf_rect = surf.get_rect()

surf_rect.topleft = (0, 0)

# 2. Setup the JACK Client
client = jack.Client("AudioNebula")

if client.status.server_started:
    print("JACK server was started automatically.")

# Register an input port
input_port_L = client.inports.register("input_L")
input_port_R = client.inports.register("input_R")

try:
    # if len(client.get_ports("USB-BH209A Analog Stereo")) > 0:
    #    client.connect("USB-BH209A Analog Stereo:monitor_FL", "AudioNebula:input_L")
    #    client.connect("USB-BH209A Analog Stereo:monitor_FR", "AudioNebula:input_R")

    #    print("connected to USB-BH209A")

    if len(client.get_ports("Built-in Audio Analog Stereo")) > 0:
        client.connect("Built-in Audio Analog Stereo:monitor_FL", "AudioNebula:input_L")
        client.connect("Built-in Audio Analog Stereo:monitor_FR", "AudioNebula:input_R")

        print("connected to Built-in Audio")

except Exception as e:
    print(e)

# Global variable to safely pass audio data from the JACK thread to the Pygame thread
latest_audio_buffer_L = np.zeros(SAMPLE_SIZE, dtype=np.float32)
latest_audio_buffer_R = np.zeros(SAMPLE_SIZE, dtype=np.float32)


@client.set_process_callback
def process(frames):
    global latest_audio_buffer_L, latest_audio_buffer_R
    # Read raw float32 buffer directly from JACK [-1.0, 1.0]
    buffer_L = input_port_L.get_array()
    buffer_R = input_port_R.get_array()

    # Store a copy for our Pygame loop to read
    latest_audio_buffer_L = buffer_L.copy()
    latest_audio_buffer_R = buffer_R.copy()


with client:
    for port in client.get_ports():
        print(port)

    pygame.key.set_repeat(300, 150)

    min_level = 0

    alf = 220
    alf1 = 100

    prev_xL = 0
    prev_yL = 0
    prev_xR = 0
    prev_yR = 0

    cent_ang = 0
    cent_rad = (WIN_DIMS[0] // 4, WIN_DIMS[1] // 3)

    cent_da = np.pi / 32
    cent_dr = 1

    max_dr = 100
    min_dr = 80

    cent_x = 0
    cent_y = 0

    # Main Pygame Event Loop
    running = True

    elapsed = 0

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.display.toggle_fullscreen()

                    if pygame.display.is_fullscreen():
                        pygame.mouse.set_visible(False)
                    else:
                        pygame.mouse.set_visible(True)

                if event.key == pygame.K_q:
                    running = False

                if event.key == pygame.K_UP:
                    fade -= 1
                    if fade < 0:
                        fade = 0

                if event.key == pygame.K_DOWN:
                    fade += 1
                    if fade > 60:
                        fade = 60

                if event.key == pygame.K_LEFT:
                    tadj -= 0.02
                    if tadj < -10:
                        tadj = 10

                if event.key == pygame.K_RIGHT:
                    tadj += 0.02
                    if tadj > 10:
                        tadj = 10

                if event.key == pygame.K_PAGEUP:
                    radj += 0.1
                    if radj > 15:
                        radj = 15

                if event.key == pygame.K_PAGEDOWN:
                    radj -= 0.1
                    if radj < 0.1:
                        radj = 0.1

                if event.key == pygame.K_HOME:
                    radius[0] += 5
                    if radius[0] > CENTER[0]:
                        radius[0] = CENTER[0]

                    radius[1] += 5
                    if radius[1] > CENTER[1]:
                        radius[1] = CENTER[1]

                if event.key == pygame.K_END:
                    radius[0] -= 5
                    if radius[0] < 20:
                        radius[0] = 20

                    radius[1] -= 5
                    if radius[1] < 20:
                        radius[1] = 20

        # Grab a snapshot of the current audio data
        audio_data_L = latest_audio_buffer_L
        audio_data_R = latest_audio_buffer_R

        # Calculate Peak Volume (or perform FFT for visualizers)
        peak_L = np.max(np.abs(audio_data_L))
        meter_height_L = int(peak_L * WIN_DIMS[1]) // 3  # Map to window height

        peak_R = np.max(np.abs(audio_data_R))
        meter_height_R = int(peak_R * WIN_DIMS[1]) // 3  # Map to window height

        # --Drw Pygame Graphics ---
        surf.fill((0, 0, 0, fade))

        pavg = (peak_L + peak_R) / 2

        cent_ang += tadj + (cent_da * 4 * clock.get_time() / (FPS * (pavg + tadj)))
        if cent_ang > np.pi * 2:
            cent_ang = 0

        cent_x = radius[0] + math.cos(cent_ang) * ((cent_rad[0] - radius[0] ) * pavg)
        cent_y = math.sin(cent_ang) * cent_rad[1] * pavg

        for i in range(SAMPLE_SIZE):

            alf1 = 240
            alf2 = 210

            iad = len(fades) - 1

            iL = int(peak_L * iad)
            if iL > iad - 1:
                iL = iad - 1

            iR = -1 - int(peak_R * iad)
            if iR < -iad - 1:
                iR = -iad - 1

            color_L = fades[iL]
            color_L[3] = alf1

            color2_L = fades[iL]
            color_L[3] = alf2

            color_R = fades[iR]
            color_R[3] = alf1

            color2_R = fades[iR]
            color_R[3] = alf2

            angle = math.pi * 2 * i / SAMPLE_SIZE

            xL = int(CENTER[0] + cent_x + (math.cos(angle) * (radius[0] + (math.fabs(audio_data_L[i]) * radius[0] * radj))))
            if xL < 0:
                xL = 0
            elif xL > WIN_DIMS[0]:
                xL = WIN_DIMS[0]

            yL = int(CENTER[1] + cent_y + (math.sin(angle) * (radius[1] + (math.fabs(audio_data_L[i]) * radius[1] * radj))))
            if yL < 0:
                yL = 0
            elif yL > WIN_DIMS[1]:
                yL = WIN_DIMS[1]

            xR = int(CENTER[0] - cent_x - (math.cos(angle) * (radius[0] + (math.fabs(audio_data_R[i]) * radius[0] * radj))))
            if xR < 0:
                xR = 0
            elif xR > WIN_DIMS[0]:
                xR = WIN_DIMS[0]

            yR = int(CENTER[1] - cent_y - (math.sin(angle) * (radius[1] + (math.fabs(audio_data_R[i]) * radius[1] * radj))))
            if yR < 0:
                yR = 0
            elif yR > WIN_DIMS[1]:
                yR = WIN_DIMS[1]

            pygame.draw.circle(surf, color_L, (xL, yL), LINE_WIDTH)
            pygame.draw.circle(surf, color_R, (xR, yR), LINE_WIDTH)

            if i > 0:
                pygame.draw.line(surf, color2_L, (prev_xL, prev_yL), (xL, yL))
                pygame.draw.line(surf, color2_R, (prev_xR, prev_yR), (xR, yR))

            prev_xL = xL
            prev_yL = yL

            prev_xR = xR
            prev_yR = yR

        screen.blit(surf, surf_rect)

        pygame.display.flip()
        clock.tick(FPS)  # limit to FPS

if not pygame.mouse.get_visible():
    pygame.mouse.set_visible(True)

try:
    with open(cwd / "AudioNebula.cfg", "w") as fd:
        fd.write(f"{fade},{tadj},{radj},{radius[0]},{radius[1]}")
        fd.close()
except Exception as e:
    print(f"Error: {e}")

client.close()
pygame.quit()
