"""글꼴, 줄바꿈, 카드와 버튼. 한글은 시스템 글꼴을 사용한다."""
from functools import lru_cache
from pathlib import Path
import os
import pygame
from .config import COLORS


class UI:
    def __init__(self):
        candidates = [
            Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "malgun.ttf",
            Path("/System/Library/Fonts/AppleSDGothicNeo.ttc"),
            Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        ]
        self.font_path = next((str(p) for p in candidates if p.is_file()), None)
        if not self.font_path:
            self.font_path = pygame.font.match_font("malgungothic,applegothic,notosanscjkkr,nanumgothic")

    @lru_cache(maxsize=48)
    def font(self, size, bold=False):
        font = pygame.font.Font(self.font_path, size)
        font.set_bold(bold)
        return font

    def text(self, surface, text, pos, size=20, color=None, bold=False, anchor="topleft"):
        image = self.font(size, bold).render(str(text), True, color or COLORS["text"])
        rect = image.get_rect()
        setattr(rect, anchor, (round(pos[0]), round(pos[1])))
        surface.blit(image, rect)
        return rect

    def lines(self, text, width, size=20, bold=False):
        result = []
        font = self.font(size, bold)
        for paragraph in text.split("\n"):
            current = ""
            for character in paragraph:
                if current and font.size(current + character)[0] > width:
                    result.append(current.rstrip())
                    current = character.lstrip()
                else:
                    current += character
            result.append(current)
        return result

    def wrap(self, surface, text, pos, width, size=20, color=None, gap=7, bold=False):
        x, y = pos
        for line in self.lines(text, width, size, bold):
            self.text(surface, line, (x, y), size, color, bold)
            y += size + gap
        return y

    def panel(self, surface, rect, fill=None, edge=True, radius=14):
        rect = pygame.Rect(rect)
        pygame.draw.rect(surface, fill or COLORS["panel"], rect, border_radius=radius)
        if edge:
            pygame.draw.rect(surface, COLORS["edge"], rect, 1, border_radius=radius)
        return rect

    def button(self, surface, rect, label, mouse, selected=False, disabled=False, accent=False):
        rect = pygame.Rect(rect)
        hovered = rect.collidepoint(mouse) and not disabled
        fill = (40, 61, 68) if hovered or selected else COLORS["panel"]
        if accent and not disabled:
            fill = COLORS["gold"] if hovered else (210, 166, 85)
        self.panel(surface, rect, fill, radius=10)
        color = COLORS["muted"] if disabled else ((19, 30, 35) if accent else COLORS["text"])
        self.text(surface, label, rect.center, 20, color, True, "center")
        return hovered

    def veil(self, surface, alpha=185):
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((5, 12, 19, alpha))
        surface.blit(overlay, (0, 0))


def clock_text(seconds):
    seconds = int(seconds)
    return f"{seconds // 60:02}:{seconds % 60:02}"
