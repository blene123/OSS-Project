"""외부 그림 없이 도형으로 그리는 섬과 물체. 배경은 한 번만 생성해 재사용한다."""
import math
import random
import pygame
from .config import WORLD, COLORS
from .content import ZONES, SWITCH_ORDER


def ellipse(surface, color, rect, width=0):
    pygame.draw.ellipse(surface, color, pygame.Rect(rect), width)


def glow(surface, center, radius, color):
    image = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for r in range(radius, 1, -3):
        alpha = int(20 * (1 - r / radius))
        pygame.draw.circle(image, (*color, alpha), (radius, radius), r)
    surface.blit(image, (center[0] - radius, center[1] - radius))


class Art:
    def __init__(self, ui):
        self.ui = ui
        self.backgrounds = {name: self.background(name) for name in ZONES}

    def background(self, name):
        surface = pygame.Surface(WORLD)
        rng = random.Random(name)
        base = {"beach": (150, 142, 111), "forest": (36, 66, 55), "mine": (40, 45, 55),
                "station": (38, 55, 65), "tower": (26, 43, 60)}[name]
        surface.fill(base)
        for y in range(0, WORLD[1], 40):
            for x in range(0, WORLD[0], 40):
                offset = rng.randrange(-5, 6)
                color = tuple(max(0, v + offset) for v in base)
                pygame.draw.rect(surface, color, (x + 1, y + 1, 38, 38), border_radius=3)
        for _ in range(420):
            x, y = rng.randrange(WORLD[0]), rng.randrange(WORLD[1])
            color = tuple(max(0, value - 15) for value in base)
            pygame.draw.line(surface, color, (x, y), (x + rng.randint(1, 6), y + 1), 1)
        if name == "beach":
            pygame.draw.rect(surface, (36, 83, 94), (0, 0, 60, WORLD[1]))
            pygame.draw.rect(surface, (36, 83, 94), (0, 580, WORLD[0], 40))
            pygame.draw.line(surface, (197, 191, 150), (62, 0), (62, 580), 5)
            pygame.draw.line(surface, (197, 191, 150), (62, 577), (880, 577), 5)
            # 조난선: 충돌 영역 밖의 배경 장식
            pygame.draw.polygon(surface, (71, 63, 55), [(73, 70), (145, 46), (220, 85), (120, 106)])
            for x in range(100, 193, 18):
                pygame.draw.line(surface, (113, 89, 62), (x, 64), (x - 20, 94), 5)
        if name == "forest":
            for _ in range(85):
                x, y = rng.randrange(20, 860), rng.randrange(20, 600)
                pygame.draw.lines(surface, (63, 96, 64), False, [(x - 3, y), (x, y - 7), (x + 1, y), (x + 6, y - 5)], 2)
            pygame.draw.line(surface, (93, 105, 72), (70, 305), (810, 305), 34)
        if name in ("station", "tower"):
            for x in range(80, 880, 160):
                pygame.draw.line(surface, (53, 72, 81), (x, 0), (x, 620), 2)
            for y in range(80, 620, 160):
                pygame.draw.line(surface, (53, 72, 81), (0, y), (880, y), 2)
        return surface

    def wall(self, surface, rect, theme):
        r = pygame.Rect(rect)
        shadow = r.move(5, 8)
        pygame.draw.rect(surface, (15, 28, 32), shadow, border_radius=5)
        if theme == "forest":
            pygame.draw.rect(surface, (73, 66, 43), r, border_radius=8)
            for dx, dy, radius in [(20, 24, 32), (r.w - 20, 25, 37), (r.w // 2, r.h - 20, 36)]:
                pygame.draw.circle(surface, (22, 47, 39), (r.x + dx, r.y + dy), radius)
                pygame.draw.circle(surface, (47, 86, 57), (r.x + dx - 4, r.y + dy - 7), radius - 4)
                pygame.draw.arc(surface, (69, 112, 72), (r.x + dx - 20, r.y + dy - 22, 35, 25), .2, 2.9, 2)
            return
        color = (99, 107, 112) if theme in ("beach", "mine") else (76, 96, 108)
        pygame.draw.rect(surface, color, r, border_radius=4)
        pygame.draw.line(surface, tuple(min(255, c + 22) for c in color), r.topleft, (r.right - 2, r.top), 3)
        for x in range(r.x + 28, r.right, 42):
            pygame.draw.line(surface, (58, 74, 80), (x, r.y + 4), (x, r.bottom - 3), 2)
        for y in range(r.y + 28, r.bottom, 42):
            pygame.draw.line(surface, (58, 74, 80), (r.x + 3, y), (r.right - 3, y), 2)

    def object(self, surface, item, session, time):
        x, y = item["pos"]
        kind = item["kind"]
        ellipse(surface, (18, 32, 34), (x - 22, y + 11, 44, 15))
        if kind == "wood":
            for dy in [-5, 5]:
                pygame.draw.line(surface, (111, 75, 42), (x - 18, y + dy), (x + 18, y + dy - 5), 12)
                pygame.draw.line(surface, (180, 133, 77), (x - 16, y + dy - 3), (x + 15, y + dy - 8), 3)
                pygame.draw.circle(surface, (214, 176, 112), (x + 18, y + dy - 5), 6)
        elif kind in ("stone", "ore"):
            pygame.draw.polygon(surface, (88, 104, 115), [(x-24,y+12),(x-19,y-8),(x-5,y-20),(x+17,y-10),(x+23,y+15)])
            pygame.draw.lines(surface, (145, 158, 161), False, [(x-18,y-7),(x-5,y-16),(x+15,y-8)], 3)
            if kind == "ore":
                glow(surface, (x, y), 35, (112, 181, 223))
                for dx, dy in [(-10, 2), (5, -7), (12, 5)]:
                    pygame.draw.polygon(surface, (124, 202, 218), [(x+dx-5,y+dy+6),(x+dx-3,y+dy-12),(x+dx+3,y+dy-16),(x+dx+7,y+dy+3)])
                    pygame.draw.line(surface, (210, 239, 231), (x+dx-2,y+dy-10),(x+dx,y+dy+1), 2)
        elif kind == "fiber":
            for dx, dy in [(-12,-5), (-4,-17), (8,-14), (15,-2)]:
                pygame.draw.line(surface, (113, 143, 76), (x, y+12), (x+dx,y+dy), 3)
                ellipse(surface, (147, 173, 92), (x+dx-4,y+dy-5,9,17))
        elif kind == "bench":
            built = "workbench" in session.flags
            pygame.draw.rect(surface, (83, 57, 36), (x-31,y-9,62,33), border_radius=3)
            pygame.draw.rect(surface, (170, 126, 76) if built else (113, 99, 80), (x-39,y-20,78,28), border_radius=4)
            for dx in [-28, 22]:
                pygame.draw.rect(surface, (90, 68, 45), (x+dx,y+9,8,20))
            if built:
                pygame.draw.line(surface, (71, 86, 97), (x-8,y-17),(x+11,y-2),5)
                pygame.draw.line(surface, (207, 216, 209),(x+4,y-17),(x+20,y-9),5)
        elif kind in ("note", "relic"):
            if kind == "note":
                read = item["note"] in session.notes
                color = (166, 159, 130) if read else (233, 218, 169)
                pygame.draw.rect(surface, (71, 64, 45), (x-17,y-20,36,43), border_radius=3)
                pygame.draw.rect(surface, color, (x-15,y-23,30,38), border_radius=2)
                for offset in [-12,-5,2]:
                    pygame.draw.line(surface, (110, 110, 85), (x-9,y+offset),(x+9,y+offset),2)
                if not read:
                    self.ui.text(surface, "!", (x,y-36-int(math.sin(time*3)*3)),16,COLORS["gold"],True,"center")
            else:
                glow(surface, (x, y), 38, COLORS["teal"])
                pygame.draw.polygon(surface, COLORS["teal"], [(x,y-20),(x+15,y),(x,y+19),(x-15,y)])
                pygame.draw.polygon(surface, (206,239,209), [(x,y-13),(x+8,y),(x,y+10),(x-8,y)],2)
        elif kind == "rune":
            index = item["index"]
            solved = "forest" in session.flags
            pygame.draw.rect(surface, (84, 103, 86),(x-27,y-25,54,58),border_radius=7)
            pygame.draw.circle(surface, (29, 51, 46),(x,y),22)
            angle = session.runes[index] * math.pi/2 - math.pi/2
            end = (x+int(math.cos(angle)*15), y+int(math.sin(angle)*15))
            color = COLORS["teal"] if solved else COLORS["gold"]
            pygame.draw.line(surface, color, (x,y), end, 4)
            pygame.draw.circle(surface, color,end,4)
            self.ui.text(surface, "NESW"[session.runes[index]], (x,y-42),16,color,True,"center")
            self.ui.text(surface,str(index+1),(x,y+44),14,COLORS["text"],False,"center")
        elif kind == "switch":
            on = item["index"] in SWITCH_ORDER[:session.switch_progress]
            pygame.draw.rect(surface,(70,87,99),(x-24,y-20,48,48),border_radius=6)
            pygame.draw.circle(surface,COLORS["teal"] if on else COLORS["red"],(x,y),14)
            self.ui.text(surface, "ABC"[item["index"]], (x,y+44),18,COLORS["text"],True,"center")
        elif kind in ("circuit","amplifier","lights"):
            active = "vault" in session.flags if kind == "lights" else "relay" in session.flags
            color = COLORS["teal"] if active else COLORS["gold"]
            pygame.draw.rect(surface,(16,31,39),(x-31,y-37,62,74),border_radius=7)
            pygame.draw.rect(surface,(87,112,121),(x-28,y-40,56,68),border_radius=5)
            pygame.draw.rect(surface,(17,35,43),(x-21,y-32,42,30),border_radius=3)
            for i in range(3):
                pygame.draw.line(surface,color,(x-14,y-24+i*8),(x+12-i*4,y-24+i*8),3)
            for dx in [-12,0,12]:
                pygame.draw.circle(surface,color,(x+dx,y+13),3)
            if kind == "lights":
                for dx in [-10, 0, 10]:
                    for dy in [-24, -14, -4]:
                        pygame.draw.circle(surface,color,(x+dx,y+dy),2)
            if kind == "amplifier":
                pygame.draw.arc(surface,color,(x-24,y-65,48,35),.1,3.04,3)
                pygame.draw.line(surface,(166,186,184),(x,y-38),(x,y-59),3)
        elif kind == "beacon":
            active = "repaired" in session.flags
            color = COLORS["teal"] if active else COLORS["gold"]
            glow(surface,(x,y-35),65,color)
            pygame.draw.polygon(surface,(113,141,151),[(x-32,y+37),(x-15,y-40),(x+15,y-40),(x+32,y+37)],4)
            for yy in [-10,14,35]:
                pygame.draw.line(surface,(91,117,130),(x-22, y+yy),(x+22,y+yy),3)
            pygame.draw.line(surface,(173,194,190),(x,y-40),(x,y-79),4)
            pygame.draw.arc(surface,(164,188,185),(x-36,y-84,72,40),math.pi,math.tau,5)
            pygame.draw.circle(surface,color,(x,y-56),7)
            if active:
                radius = 32+int((time % 2)*20)
                pygame.draw.arc(surface,color,(x-radius,y-56-radius,radius*2,radius*2),.25,2.9,2)
        elif kind == "portal":
            color = COLORS["teal"]
            if session.zone == "forest" and item["target"] == "mine" and "bridge" not in session.flags:
                color = COLORS["gold"]
            pygame.draw.rect(surface,(21,39,47),(x-25,y-31,50,62),border_radius=8)
            pygame.draw.rect(surface,color,(x-25,y-31,50,62),2,border_radius=8)
            direction = -1 if x < 100 else 1
            pygame.draw.lines(surface,color,False,[(x-direction*5,y-10),(x+direction*5,y),(x-direction*5,y+10)],3)
            self.ui.text(surface,item["label"],(max(42,min(830,x)),y+47),15,COLORS["text"],False,"center")

    def world(self, session, time):
        surface = self.backgrounds[session.zone].copy()
        theme = ZONES[session.zone]["theme"]
        if theme == "beach":
            for y in range(0,580,36):
                x = 24 + int(math.sin(time + y*.04)*7)
                pygame.draw.line(surface,(88,134,140),(x,y),(x+18,y+4),2)
        for rect in ZONES[session.zone]["walls"]:
            self.wall(surface,rect,theme)
        if session.zone in ("mine","tower") and session.zone not in session.flags:
            gate = pygame.Rect(ZONES[session.zone]["gate"])
            pygame.draw.rect(surface,(98,76,49),gate)
            if gate.h > gate.w:
                for y in range(gate.y,gate.bottom,15):
                    pygame.draw.line(surface,COLORS["gold"],(gate.x,y),(gate.right,y+8),3)
            else:
                for x in range(gate.x,gate.right,15):
                    pygame.draw.line(surface,COLORS["gold"],(x,gate.y),(x+8,gate.bottom),3)
        if session.zone == "mine":
            for i, plate in enumerate(ZONES["mine"]["plates"]):
                r = pygame.Rect(plate)
                active = any(pygame.FRect(r).contains(box) for box in session.boxes)
                color = COLORS["teal"] if active or "mine" in session.flags else COLORS["gold"]
                pygame.draw.rect(surface,(36,53,60),r,border_radius=5)
                pygame.draw.rect(surface,color,r,3,border_radius=5)
                self.ui.text(surface,str(i+1),r.center,18,color,True,"center")
        # 물체를 아래쪽 위치 순으로 그린 뒤 플레이어를 표시한다.
        for item in sorted(session.available_objects(),key=lambda o:o["pos"][1]):
            self.object(surface,item,session,time)
        if session.zone == "mine":
            for box in session.boxes:
                r = pygame.Rect(box)
                pygame.draw.rect(surface,(21,29,34),r.move(3,5),border_radius=3)
                pygame.draw.rect(surface,(141,97,59),r,border_radius=3)
                pygame.draw.rect(surface,(216,170,108),r,3,border_radius=3)
                pygame.draw.line(surface,(216,170,108),r.topleft,(r.right-1,r.bottom-1),3)
                pygame.draw.line(surface,(216,170,108),(r.right-1,r.top),(r.left,r.bottom-1),3)
        x,y = session.player.center
        ellipse(surface,(15,29,33),(x-18,y+9,36,13))
        bob = int(math.sin(session.distance*.15)*1.5)
        pygame.draw.rect(surface,(25,40,47),(x-9,y+5,7,13),border_radius=2)
        pygame.draw.rect(surface,(25,40,47),(x+3,y+5,7,13),border_radius=2)
        pygame.draw.rect(surface,COLORS["gold"],(x-13,y-9+bob,26,24),border_radius=7)
        pygame.draw.rect(surface,(148,98,56),(x-16,y-3+bob,7,16),border_radius=3)
        pygame.draw.circle(surface,(227,206,163),(int(x),int(y-11+bob)),10)
        pygame.draw.arc(surface,(62,64,56),(x-11,y-22+bob,22,20),.1,3.1,5)
        if session.facing != "up":
            pygame.draw.line(surface,(40,55,58),(x-6,y-12+bob),(x+6,y-12+bob),3)
        near = session.nearby()
        if near:
            px,py=near["pos"]
            pygame.draw.circle(surface,COLORS["gold"],(px,py),36,1)
        return surface

    def title_scene(self, surface, time):
        surface.fill((10,24,36))
        rng=random.Random(27)
        for _ in range(80):
            x,y=rng.randrange(1280),rng.randrange(540)
            pygame.draw.circle(surface,(92,124,142),(x,y),1)
        glow(surface,(1020,160),90,(162,199,202))
        pygame.draw.circle(surface,(207,220,204),(1020,160),32)
        pygame.draw.circle(surface,(10,24,36),(1032,151),28)
        for y in range(510,800,24):
            shift=int(math.sin(time*.5+y)*16)
            pygame.draw.line(surface,(25,57,70),(610+shift,y),(1280,y),2)
        pygame.draw.polygon(surface,(23,52,61),[(600,620),(730,430),(840,410),(890,330),(1000,410),(1100,530),(1280,630)])
        pygame.draw.polygon(surface,(35,72,69),[(630,620),(760,470),(850,455),(913,365),(1000,438),(1120,620)])
        pygame.draw.polygon(surface,(91,124,133),[(888,360),(907,215),(929,215),(953,360)])
        for y in range(250,360,33):
            pygame.draw.line(surface,(29,60,70),(897,y),(942,y+24),4)
        pygame.draw.line(surface,(181,200,187),(918,214),(918,165),4)
        pygame.draw.arc(surface,COLORS["teal"],(887,150,62,45),math.pi,math.tau,4)
        glow(surface,(918,184),65,COLORS["teal"])
        pygame.draw.circle(surface,COLORS["teal"],(918,184),6)
        for offset in [0,55,110]:
            r=30+int((time*18+offset)%160)
            pygame.draw.arc(surface,(43,101,111),(918-r,184-r,r*2,r*2),.1,2.8,1)
