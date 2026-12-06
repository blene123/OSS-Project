"""화면·이동·제작 수치는 이 파일에서 조정한다."""
SCREEN = (1280, 800)
WORLD = (880, 620)
WORLD_OFFSET = (28, 108)
PLAYER_SIZE = 28
PLAYER_SPEED = 190.0  # 초당 픽셀. FPS와 이동 속도를 분리한다.
INTERACT_RANGE = 72
FPS = 60
TITLE = "신호를 보내라 · SIGNAL ISLAND"
RECIPES = {
    "workbench": {"wood": 3},
    "pickaxe": {"stone": 2},
    "bridge": {"wood": 3, "fiber": 2},
    "beacon": {"ore": 2},
}
ITEM_NAMES = {"wood": "나무", "stone": "돌", "fiber": "섬유", "ore": "광석"}
COLORS = {
    "bg": (10, 20, 29), "panel": (19, 34, 44), "edge": (43, 63, 72),
    "text": (231, 235, 222), "muted": (137, 163, 165),
    "gold": (240, 193, 103), "teal": (83, 198, 178),
    "red": (222, 121, 110), "blue": (114, 171, 202),
}
