"""JSON 자동 저장. 손상된 파일은 실행하지 않고, 이전 저장본을 복구한다."""
import json
import math
import os
from pathlib import Path
import shutil
import tempfile

import pygame

from .config import WORLD, PLAYER_SIZE, ITEM_NAMES
from .content import ZONES, NOTES, RELICS, FLAGS
from .logic import Session

SCHEMA = 1


def default_save_dir():
    override = os.environ.get("SIGNAL_ISLAND_SAVE_DIR")
    if override:
        return Path(override)
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "SignalIsland"
    return Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))) / "signal-island"


def encode(session):
    return {
        "schema": SCHEMA, "game": "signal-island",
        "zone": session.zone, "player": list(session.player.topleft),
        "inventory": session.inventory, "flags": sorted(session.flags),
        "taken": sorted(session.taken), "notes": session.notes,
        "relics": sorted(session.relics), "visited": sorted(session.visited),
        "runes": session.runes, "boxes": [list(b.topleft) for b in session.boxes],
        "switch_progress": session.switch_progress, "wire": session.wire,
        "radio": session.radio, "elapsed": session.elapsed,
        "lights": session.lights, "bonus_hints": session.bonus_hints,
        "hints": session.hints, "resets": session.resets, "distance": session.distance,
    }


def number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("숫자 형식이 아닙니다.")
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError("저장 값의 범위가 올바르지 않습니다.")
    return value


def integer(value, low, high):
    number(value, low, high)
    if not isinstance(value, int):
        raise ValueError("정수 값이 필요합니다.")
    return value


def integer_list(value, length, high):
    if not isinstance(value, list) or len(value) != length:
        raise ValueError("목록 길이가 올바르지 않습니다.")
    return [integer(v, 0, high) for v in value]


def valid_set(value, allowed):
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError("문자열 목록이 필요합니다.")
    if len(value) != len(set(value)) or not set(value) <= set(allowed):
        raise ValueError("알 수 없는 저장 항목이 있습니다.")
    return set(value)


def coordinate(value, size):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("좌표 형식이 올바르지 않습니다.")
    return (number(value[0], 0, WORLD[0] - size), number(value[1], 0, WORLD[1] - size))


def decode(data):
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != SCHEMA or data.get("game") != "signal-island":
        raise ValueError("지원하지 않는 저장 형식입니다.")
    s = Session()
    if data.get("zone") not in ZONES:
        raise ValueError("알 수 없는 지역입니다.")
    s.zone = data["zone"]
    if not isinstance(data.get("inventory"), dict) or set(data["inventory"]) != set(ITEM_NAMES):
        raise ValueError("가방 데이터가 올바르지 않습니다.")
    s.inventory = {k: integer(data["inventory"][k], 0, 1000) for k in ITEM_NAMES}
    s.flags = valid_set(data["flags"], FLAGS)
    resource_ids = {o["id"] for z in ZONES.values() for o in z["objects"] if o["kind"] in ITEM_NAMES}
    s.taken = valid_set(data["taken"], resource_ids)
    valid_set(data["notes"], NOTES)
    s.notes = data["notes"].copy()
    s.relics = valid_set(data["relics"], RELICS)
    s.visited = valid_set(data["visited"], ZONES)
    s.visited.add(s.zone)
    s.runes = integer_list(data["runes"], 4, 3)
    s.wire = integer_list(data["wire"], 9, 3)
    s.radio = integer_list(data["radio"], 3, 9)
    if not isinstance(data["lights"], list) or len(data["lights"]) != 9 or not all(type(v) is bool for v in data["lights"]):
        raise ValueError("등불 데이터가 올바르지 않습니다.")
    s.lights = data["lights"].copy()
    s.bonus_hints = integer(data["bonus_hints"], 0, 3)
    s.switch_progress = integer(data["switch_progress"], 0, 3)
    if not isinstance(data["boxes"], list) or len(data["boxes"]) != 2:
        raise ValueError("상자 데이터가 올바르지 않습니다.")
    s.boxes = [pygame.FRect(*coordinate(v, 36), 36, 36) for v in data["boxes"]]
    if s.boxes[0].colliderect(s.boxes[1]) or any(b.colliderect(w) for b in s.boxes for w in s.walls("mine")):
        raise ValueError("상자가 벽 또는 다른 상자와 겹칩니다.")
    s.elapsed = number(data["elapsed"], 0, 10**8)
    s.resets = integer(data["resets"], 0, 10**6)
    s.distance = number(data["distance"], 0, 10**10)
    if not isinstance(data["hints"], dict) or set(data["hints"]) != set(ZONES):
        raise ValueError("힌트 데이터가 올바르지 않습니다.")
    s.hints = {k: integer(data["hints"][k], 0, 3) for k in ZONES}
    s.player.topleft = s.safe_spawn(s.zone, coordinate(data["player"], PLAYER_SIZE))
    return s


class SaveStore:
    def __init__(self, directory=None):
        self.directory = Path(directory) if directory is not None else default_save_dir()
        self.path = self.directory / "save.json"
        self.backup = self.directory / "save.backup.json"

    def _read(self, path):
        if path.stat().st_size > 65536:
            raise ValueError("저장 파일이 너무 큽니다.")
        return decode(json.loads(path.read_text(encoding="utf-8")))

    def load(self):
        if not self.path.exists() and not self.backup.exists():
            return None, ""
        for path in (self.path, self.backup):
            try:
                session = self._read(path)
                return session, ("이전 자동 저장본을 복구했습니다." if path == self.backup else "")
            except (OSError, ValueError, TypeError, KeyError):
                continue
        return None, "저장 파일을 읽지 못했습니다. 새 여정으로 시작할 수 있습니다."

    def save(self, session):
        temporary = None
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            # 검증된 이전 저장본만 백업한다.
            if self.path.exists():
                try:
                    self._read(self.path)
                    shutil.copyfile(self.path, self.backup)
                except (ValueError, TypeError, KeyError):
                    pass
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.directory,
                                             prefix="save-", suffix=".tmp", delete=False) as f:
                temporary = Path(f.name)
                json.dump(encode(session), f, ensure_ascii=False, indent=2, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporary, self.path)
            return True, ""
        except (OSError, ValueError) as error:
            return False, f"저장하지 못했습니다: {error}"
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
