"""게임 규칙. 화면을 그리지 않으므로 테스트에서 직접 실행할 수 있다."""
from collections import deque
from dataclasses import dataclass, field
import math

import pygame

from .config import WORLD, PLAYER_SIZE, PLAYER_SPEED, INTERACT_RANGE, RECIPES, ITEM_NAMES
from .content import ZONES, NOTES, RELICS, RUNE_TARGET, SWITCH_ORDER, RADIO_TARGET, WIRE_BASE, WIRE_START, HINTS


@dataclass
class Action:
    kind: str = "toast"
    title: str = ""
    lines: list = field(default_factory=list)
    tone: str = "click"


def message(text, tone="click"):
    return Action(lines=[text], tone=tone)


def rotate_mask(mask, turns):
    for _ in range(turns % 4):
        mask = ((mask << 1) & 15) | (mask >> 3)
    return mask


def powered_cells(rotations):
    """입력에서 양쪽 전선이 서로 연결된 칸만 BFS로 방문한다."""
    masks = [rotate_mask(base, turn) for base, turn in zip(WIRE_BASE, rotations)]
    if not masks[0] & 8:
        return set()
    powered, pending = {0}, deque([0])
    directions = [(-1, 0, 1, 4), (0, 1, 2, 8), (1, 0, 4, 1), (0, -1, 8, 2)]
    while pending:
        index = pending.popleft()
        row, column = divmod(index, 3)
        for dr, dc, outgoing, incoming in directions:
            nr, nc = row + dr, column + dc
            if 0 <= nr < 3 and 0 <= nc < 3:
                neighbor = nr * 3 + nc
                if masks[index] & outgoing and masks[neighbor] & incoming and neighbor not in powered:
                    powered.add(neighbor)
                    pending.append(neighbor)
    return powered


def circuit_complete(rotations):
    return 8 in powered_cells(rotations) and bool(rotate_mask(WIRE_BASE[8], rotations[8]) & 2)


def toggle_lights(lights, index):
    """선택한 등불과 상하좌우 등불을 동시에 반전한다."""
    row, col = divmod(index, 3)
    for dr, dc in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
        nr, nc = row + dr, col + dc
        if 0 <= nr < 3 and 0 <= nc < 3:
            lights[nr * 3 + nc] = not lights[nr * 3 + nc]


def starting_lights():
    # 완성 상태에서 합법적인 조작으로 섞으므로 항상 풀 수 있다.
    lights = [True] * 9
    for index in [0, 1, 4, 8]:
        toggle_lights(lights, index)
    return lights


class Session:
    """한 번의 플레이에서 유지할 모든 상태. 맵 이동은 이 객체를 재생성하지 않는다."""

    def __init__(self):
        self.zone = "beach"
        self.player = pygame.FRect(*ZONES["beach"]["spawn"], PLAYER_SIZE, PLAYER_SIZE)
        self.inventory = dict.fromkeys(ITEM_NAMES, 0)
        self.flags = set()
        self.taken = set()
        self.notes = []
        self.relics = set()
        self.visited = {"beach"}
        self.runes = [0, 0, 0, 0]
        self.boxes = [pygame.FRect(x, y, 36, 36) for x, y in ZONES["mine"]["box_starts"]]
        self.switch_progress = 0
        self.wire = WIRE_START.copy()
        self.radio = [0, 0, 0]
        self.lights = starting_lights()
        self.bonus_hints = 0
        self.elapsed = 0.0
        self.hints = dict.fromkeys(ZONES, 0)
        self.resets = 0
        self.distance = 0.0
        self.facing = "down"

    def walls(self, zone=None):
        zone = zone or self.zone
        data = ZONES[zone]
        walls = [pygame.FRect(rect) for rect in data["walls"] + data.get("terrain_walls", [])]
        if zone in ("mine", "tower") and zone not in self.flags:
            walls.append(pygame.FRect(data["gate"]))
        return walls

    def safe_spawn(self, zone, preferred):
        bounds = pygame.FRect(0, 0, *WORLD)
        obstacles = self.walls(zone)
        if zone == "mine":
            obstacles += self.boxes
        pending = deque([tuple(preferred)])
        seen = {tuple(preferred)}
        while pending:
            position = pending.popleft()
            rect = pygame.FRect(*position, PLAYER_SIZE, PLAYER_SIZE)
            if bounds.contains(rect) and not any(rect.colliderect(w) for w in obstacles):
                return position
            for dx, dy in [(8, 0), (-8, 0), (0, 8), (0, -8)]:
                nxt = (position[0] + dx, position[1] + dy)
                if nxt not in seen and bounds.contains(pygame.FRect(*nxt, PLAYER_SIZE, PLAYER_SIZE)):
                    seen.add(nxt)
                    pending.append(nxt)
        raise ValueError("입장할 수 있는 위치가 없습니다.")

    def _move_axis(self, amount, axis):
        if not amount:
            return
        walls = self.walls()
        boxes = self.boxes if self.zone == "mine" else []
        bounds = pygame.FRect(0, 0, *WORLD)
        steps = max(1, math.ceil(abs(amount)))
        delta = amount / steps
        dx, dy = (delta, 0) if axis == "x" else (0, delta)
        for _ in range(steps):
            candidate = self.player.move(dx, dy)
            if not bounds.contains(candidate) or any(candidate.colliderect(w) for w in walls):
                break
            touched = [box for box in boxes if candidate.colliderect(box)]
            if len(touched) > 1:
                break
            if touched:
                box = touched[0]
                moved_box = box.move(dx, dy)
                others = [other for other in boxes if other is not box]
                if not bounds.contains(moved_box) or any(moved_box.colliderect(w) for w in walls + others):
                    break
                box.topleft = moved_box.topleft
            self.player.topleft = candidate.topleft

    def update(self, dx, dy, dt):
        # 긴 프레임이 발생해도 한 번에 멀리 이동하지 않게 제한한다.
        dt = max(0.0, min(dt, 0.05))
        if "won" not in self.flags:
            self.elapsed += dt
        vector = pygame.Vector2(dx, dy)
        if vector.length_squared():
            vector = vector.normalize() * PLAYER_SPEED * dt
            self.facing = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")
            before = pygame.Vector2(self.player.topleft)
            self._move_axis(vector.x, "x")
            self._move_axis(vector.y, "y")
            self.distance += before.distance_to(self.player.topleft)
        if self.zone == "mine" and "mine" not in self.flags:
            plates = [pygame.FRect(rect) for rect in ZONES["mine"]["plates"]]
            if all(any(plate.contains(box) for box in self.boxes) for plate in plates):
                self.flags.add("mine")
                return message("두 발판이 작동했습니다. 광석 방의 문이 열립니다!", "success")
        return None

    def available_objects(self):
        for item in ZONES[self.zone]["objects"]:
            if item["id"] in self.taken:
                continue
            if item["kind"] == "relic" and item["relic"] in self.relics:
                continue
            if item["kind"] == "amplifier" and "amplifier" in self.flags:
                continue
            yield item

    def nearby(self):
        choices = []
        center = pygame.Vector2(self.player.center)
        for item in self.available_objects():
            distance = center.distance_to(item["pos"])
            if distance <= INTERACT_RANGE:
                # 벽 너머의 자원을 줍지 않도록 중심을 잇는 선분도 검사한다.
                if not any(wall.clipline(center, item["pos"]) for wall in self.walls()):
                    choices.append((distance, item["id"], item))
        return min(choices, default=(0, "", None))[2]

    def context(self, item=None):
        item = item or self.nearby()
        if not item:
            return "물체 가까이에서 E"
        kind = item["kind"]
        if kind == "portal" and item["target"] == "mine" and self.zone == "forest" and "bridge" not in self.flags:
            return "E  다리 복구 · 나무 3 / 섬유 2"
        if kind == "bench":
            return "E  작업대 수리" if "workbench" not in self.flags else ("E  곡괭이 제작" if "pickaxe" not in self.flags else "작업대 · 제작 완료")
        if kind == "rune":
            return "나침반 정렬 완료" if "forest" in self.flags else "E  나침반 회전"
        if kind == "beacon":
            return "E  주파수 조정" if "repaired" in self.flags else "E / R  신호기 수리"
        return "E  " + item["label"]

    def afford(self, recipe):
        return all(self.inventory[kind] >= count for kind, count in RECIPES[recipe].items())

    def pay(self, recipe):
        for kind, count in RECIPES[recipe].items():
            self.inventory[kind] -= count

    def missing(self, recipe):
        return ", ".join(f"{ITEM_NAMES[k]} {v - self.inventory[k]}개" for k, v in RECIPES[recipe].items() if self.inventory[k] < v)

    def craft(self, recipe):
        if self.zone != "beach":
            return message("해변의 작업대에서 제작할 수 있습니다.", "error")
        if recipe in self.flags:
            return message("이미 제작했습니다.")
        if recipe == "pickaxe" and "workbench" not in self.flags:
            return message("먼저 나무 3개로 작업대를 수리하세요.", "error")
        if recipe == "pickaxe" and pygame.Vector2(self.player.center).distance_to((655, 510)) > INTERACT_RANGE:
            return message("작업대 가까이에서 F 또는 E를 누르세요.", "error")
        if not self.afford(recipe):
            return message("재료가 부족합니다: " + self.missing(recipe), "error")
        self.pay(recipe)
        self.flags.add(recipe)
        return message("작업대 수리 완료! 이제 돌 2개로 곡괭이를 만드세요." if recipe == "workbench" else "곡괭이 제작 완료! 폐광에서 광석을 캘 수 있습니다.", "success")

    def interact(self, item=None):
        # item 인자는 테스트용이다. 실제 게임에서는 항상 가까운 물체를 사용한다.
        item = item or self.nearby()
        if not item:
            return message("물체 가까이에서 E를 누르세요.")
        if item["id"] in self.taken:
            return message("이미 가져간 물건입니다.")
        kind = item["kind"]
        if kind in ITEM_NAMES:
            if kind == "ore" and "pickaxe" not in self.flags:
                return message("광석을 캐려면 해변에서 곡괭이를 만들어야 합니다.", "error")
            self.taken.add(item["id"])
            self.inventory[kind] += 1
            return message(f"{ITEM_NAMES[kind]} +1", "pickup")
        if kind == "note":
            note = item["note"]
            if note not in self.notes:
                self.notes.append(note)
            return Action("dialog", NOTES[note]["title"], NOTES[note]["body"], "paper")
        if kind == "relic":
            relic = item["relic"]
            if relic == "recorder" and "vault" not in self.flags:
                return message("녹음기가 잠겨 있습니다. 중계소 왼쪽 아래 기억 보관함의 등불을 모두 켜세요.", "error")
            self.relics.add(relic)
            title, body = RELICS[relic]
            return Action("dialog", "기억 수집 · " + title, [body, f"남겨진 기억 {len(self.relics)}/{len(RELICS)} · J에서 다시 읽을 수 있습니다."], "success")
        if kind == "bench":
            return self.craft("workbench" if "workbench" not in self.flags else "pickaxe")
        if kind == "portal":
            if self.zone == "forest" and item["target"] == "mine" and "bridge" not in self.flags:
                if "forest" not in self.flags:
                    return message("네 나침반을 맞추면 다리의 잠금장치가 풀립니다.", "error")
                if not self.afford("bridge"):
                    return message("다리 복구 재료가 부족합니다: " + self.missing("bridge"), "error")
                self.pay("bridge")
                self.flags.add("bridge")
            self.zone = item["target"]
            self.player.topleft = self.safe_spawn(self.zone, item["spawn"])
            self.visited.add(self.zone)
            return Action("transition", ZONES[self.zone]["name"], [ZONES[self.zone]["subtitle"]], "travel")
        if kind == "rune":
            if "forest" in self.flags:
                return message("네 나침반이 올바른 방향을 가리킵니다.")
            self.runes[item["index"]] = (self.runes[item["index"]] + 1) % 4
            if self.runes == RUNE_TARGET:
                self.flags.add("forest")
                return message("나침반 정렬 완료! 나무 3개와 섬유 2개로 오른쪽 다리를 복구하세요.", "success")
            return message("나침반을 회전했습니다.")
        if kind == "circuit":
            return Action("circuit", "중계소 배전반")
        if kind == "lights":
            return Action("lights", "기억 보관함")
        if kind == "amplifier":
            if "relay" not in self.flags:
                return message("배전반에 전원을 연결해야 장비를 꺼낼 수 있습니다.", "error")
            self.flags.add("amplifier")
            return message("신호 증폭기 획득! 이제 신호탑으로 가세요.", "success")
        if kind == "switch":
            if "tower" in self.flags:
                return message("신호탑 문은 이미 열려 있습니다.")
            if item["index"] == SWITCH_ORDER[self.switch_progress]:
                self.switch_progress += 1
                if self.switch_progress == len(SWITCH_ORDER):
                    self.flags.add("tower")
                    return message("신호탑 문이 열렸습니다!", "success")
                return message(f"올바른 순서 · {self.switch_progress}/3", "pickup")
            self.switch_progress = 0
            return message("순서가 틀렸습니다. 처음부터 다시 누르세요.", "error")
        if kind == "beacon":
            if "won" in self.flags:
                return Action("ending")
            if "tower" not in self.flags:
                return message("먼저 신호탑의 문을 여세요.", "error")
            if "repaired" not in self.flags:
                if "amplifier" not in self.flags:
                    return message("중계소에서 신호 증폭기를 가져오세요.", "error")
                if not self.afford("beacon"):
                    return message("수리 재료가 부족합니다: " + self.missing("beacon"), "error")
                self.pay("beacon")
                self.flags.add("repaired")
            return Action("radio", "마지막 주파수", tone="success")
        return message("더 조사할 것은 없습니다.")

    def rotate_wire(self, index):
        if "relay" in self.flags:
            return message("전원 연결이 완료되어 있습니다.")
        self.wire[index] = (self.wire[index] + 1) % 4
        if circuit_complete(self.wire):
            self.flags.add("relay")
            return message("전원 연결 완료! 오른쪽 장비에서 증폭기를 가져가세요.", "success")
        return None

    def transmit(self):
        if "repaired" not in self.flags:
            return message("신호기를 먼저 수리하세요.", "error")
        if self.radio != RADIO_TARGET:
            return message("잡음만 들립니다. 세 기록의 숫자를 다시 확인하세요.", "error")
        self.flags.add("won")
        return Action("ending", tone="success")

    def press_light(self, index):
        if "vault" in self.flags:
            return message("보관함은 이미 열려 있습니다.")
        toggle_lights(self.lights, index)
        if all(self.lights):
            self.flags.add("vault")
            return message("기억 보관함이 열렸습니다! 오른쪽 아래에서 녹음기를 가져가세요.", "success")
        return None

    def memory_hint(self):
        self.bonus_hints = min(3, self.bonus_hints + 1)
        hints = [
            "선택한 등불과 상하좌우의 등불이 함께 바뀝니다. 아홉 개가 모두 켜져야 합니다.",
            "같은 칸을 두 번 누르면 원래 상태로 돌아갑니다. R로 초기화한 뒤 네 칸만 누르면 풀 수 있습니다.",
            "초기화한 뒤 왼쪽 위 → 위쪽 가운데 → 정중앙 → 오른쪽 아래를 한 번씩 누르세요.",
        ]
        return Action("dialog", f"기억 보관함 · 힌트 {self.bonus_hints}/3", hints[:self.bonus_hints], "paper")

    def reset_mine(self):
        if self.zone != "mine":
            return message("상자 초기화는 폐광에서 사용할 수 있습니다.")
        self.boxes = [pygame.FRect(x, y, 36, 36) for x, y in ZONES["mine"]["box_starts"]]
        self.flags.discard("mine")
        self.player.topleft = ZONES["mine"]["spawn"]
        self.resets += 1
        return message("상자와 문을 초기화했습니다. 모은 자원은 유지됩니다.")

    def hint(self):
        self.hints[self.zone] = min(3, self.hints[self.zone] + 1)
        level = self.hints[self.zone]
        return Action("dialog", f"{ZONES[self.zone]['name']} · 힌트 {level}/3",
                      HINTS[self.zone][:level], "paper")

    def objective(self):
        checks = [
            ("workbench", "작업대 수리", "해변에서 나무 3개를 모으세요."),
            ("pickaxe", "곡괭이 제작", "돌 2개를 모아 작업대에서 F."),
            ("forest", "네 나침반 정렬", "숲의 길잡이 기록을 찾아 읽으세요."),
            ("bridge", "다리 복구", "나무 3개·섬유 2개로 숲 오른쪽 다리 복구."),
            ("mine", "두 발판 작동", "폐광의 상자 둘을 발판으로 옮기세요."),
        ]
        for flag, title, detail in checks:
            if flag not in self.flags:
                return title, detail
        if self.inventory["ore"] < 2 and "repaired" not in self.flags:
            return "광석 채집", "열린 광석 방에서 광석 2개를 모으세요."
        for flag, title, detail in [
            ("relay", "중계소 전원 복구", "배전반의 전선을 돌려 입력과 출력을 연결."),
            ("amplifier", "증폭기 회수", "중계소 오른쪽의 장비를 가져가세요."),
            ("tower", "신호탑 문 열기", "폐광 메모의 순서로 A·B·C를 누르세요."),
            ("repaired", "송신기 수리", "광석 2개와 증폭기를 가지고 신호기로."),
            ("won", "구조 신호 전송", "세 기록에 흩어진 주파수를 입력하세요."),
        ]:
            if flag not in self.flags:
                return title, detail
        return "구조 신호 전송 완료", "남겨진 기억을 더 찾아볼 수 있습니다."
