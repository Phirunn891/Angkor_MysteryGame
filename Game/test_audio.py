import pygame
import math
import array
import sys

# Initialize pygame and mixer
pygame.init()
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=1)
except Exception as e:
    print(f"Failed to initialize audio mixer: {e}")
    sys.exit(1)

# Generate a 440Hz sine wave (A4 note) for 1 second
duration = 1.0  # seconds
sample_rate = 22050
n_samples = int(duration * sample_rate)
data = array.array('h', [0] * n_samples)
for i in range(n_samples):
    t = float(i) / sample_rate
    val = int(16383.0 * math.sin(2.0 * math.pi * 440.0 * t))
    data[i] = val

try:
    sound = pygame.mixer.Sound(buffer=data)
    print("--------------------------------------------------")
    print("Playing a generated test beep sound for 1 second...")
    print("--------------------------------------------------")
    sound.play()
    pygame.time.delay(1000)
    print("Test successful! Your computer's audio and Pygame are working.")
    print("You just need to put real audio files into the Audio/ folder.")
except Exception as e:
    print(f"Error playing test sound: {e}")

pygame.quit()
