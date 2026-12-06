"""외부 음원 없이 간단한 효과음을 합성한다. 오디오 장치가 없어도 실행된다."""
from array import array
import math
import pygame


class SoundBank:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            rate, _, channels = pygame.mixer.get_init()
            for name, tones in {
                "click": [360], "pickup": [660, 880], "success": [523, 659, 784, 1047],
                "error": [230, 180], "paper": [430, 540], "travel": [392, 523, 659],
            }.items():
                samples = array("h")
                count = int(rate * 0.07)
                for freq in tones:
                    for i in range(count):
                        envelope = math.sin(math.pi * i / count) ** 2
                        sample = int(2400 * envelope * math.sin(2 * math.pi * freq * i / rate))
                        samples.extend([sample] * channels)
                self.sounds[name] = pygame.mixer.Sound(buffer=samples.tobytes())
        except (pygame.error, ValueError):
            self.enabled = False

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()
