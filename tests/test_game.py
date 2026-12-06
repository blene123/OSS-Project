"""실제 이동 경로, 실패 조건, 저장 복원을 검사한다. 외부 테스트 라이브러리는 불필요하다."""
import copy
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from collections import deque

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame
from signal_island.config import WORLD, PLAYER_SIZE, PLAYER_SPEED
from signal_island.content import ZONES, NOTES, FLAGS, WIRE_BASE, RUNE_TARGET
from signal_island.logic import Session, circuit_complete, powered_cells, rotate_mask, starting_lights, toggle_lights
from signal_island.persistence import SaveStore, encode, decode


def item(session, identifier):
    return next(o for o in ZONES[session.zone]["objects"] if o["id"] == identifier)


def push(session, dx, dy, pixels):
    while pixels > .001:
        step = min(4, pixels)
        session.update(dx, dy, step / PLAYER_SPEED)
        pixels -= step


def path_to(session, goal):
    start = tuple(session.player.topleft)
    obstacles = session.walls() + (session.boxes if session.zone == "mine" else [])
    bounds = pygame.FRect(0, 0, *WORLD)
    pending = deque([start])
    previous = {start: None}
    if goal(start):
        return []
    while pending:
        pos = pending.popleft()
        for dx, dy in [(4, 0), (-4, 0), (0, 4), (0, -4)]:
            nxt = (pos[0] + dx, pos[1] + dy)
            if nxt in previous:
                continue
            rect = pygame.FRect(*nxt, PLAYER_SIZE, PLAYER_SIZE)
            if not bounds.contains(rect) or any(rect.colliderect(w) for w in obstacles):
                continue
            previous[nxt] = (pos, (dx // 4, dy // 4))
            if goal(nxt):
                result = []
                while previous[nxt] is not None:
                    parent, direction = previous[nxt]
                    result.append(direction)
                    nxt = parent
                return result[::-1]
            pending.append(nxt)
    return None


def walk(session, goal):
    route = path_to(session, goal)
    if route is None:
        raise AssertionError(f"No route in {session.zone}: {session.player}")
    for dx, dy in route:
        push(session, dx, dy, 4)
        assert not any(session.player.colliderect(w) for w in session.walls())
        if session.zone == "mine":
            assert not any(session.player.colliderect(b) for b in session.boxes)


def walk_point(session, target):
    walk(session, lambda p: abs(p[0]-target[0]) < 4 and abs(p[1]-target[1]) < 4)
    for axis in [0, 1]:
        diff = target[axis] - session.player.topleft[axis]
        if abs(diff) > .001:
            dx = (1 if diff > 0 else -1) if axis == 0 else 0
            dy = (1 if diff > 0 else -1) if axis == 1 else 0
            push(session, dx, dy, abs(diff))
    assert pygame.Vector2(session.player.topleft).distance_to(target) < .1, (session.player,target)


def approach(session, identifier):
    target = item(session, identifier)
    def goal(pos):
        center = (pos[0] + PLAYER_SIZE/2, pos[1] + PLAYER_SIZE/2)
        return pygame.Vector2(center).distance_to(target["pos"]) < 24 and not any(
            wall.clipline(center, target["pos"]) for wall in session.walls())
    walk(session, goal)
    assert session.nearby()["id"] == identifier, (session.nearby(), identifier)


def use(session, identifier):
    approach(session, identifier)
    return session.interact()


def solve_boxes(session):
    walk_point(session, (204, 376))
    push(session, 0, -1, 160)
    walk_point(session, (172, 180))
    push(session, 1, 0, 240)
    assert pygame.FRect(ZONES["mine"]["plates"][0]).contains(session.boxes[0])
    walk_point(session, (332, 434))
    push(session, 1, 0, 80)
    walk_point(session, (444, 466))
    push(session, 0, -1, 90)
    assert "mine" in session.flags


def playthrough(checkpoint=None):
    """목표를 순간이동으로 건너뛰지 않고 실제 이동량으로 모든 구간을 진행한다."""
    s = Session()
    use(s, "shore_log")
    use(s, "shore_relic")
    for resource in ["b_w1","b_w2","b_w3","b_w4","b_s1","b_s2","b_s3"]:
        use(s, resource)
    use(s, "workbench")
    use(s, "workbench")
    assert "pickaxe" in s.flags
    use(s, "b_to_f")
    for identifier in ["forest_log","forest_frequency","forest_relic","f_w1","f_w2","f_w3","f_f1","f_f2","f_f3"]:
        use(s, identifier)
    if checkpoint: checkpoint("forest", s)
    for i, turns in enumerate(RUNE_TARGET):
        for _ in range(turns):
            use(s, "rune" + str(i))
    assert "forest" in s.flags
    use(s, "f_to_m")
    assert "bridge" in s.flags
    use(s, "mine_log")
    solve_boxes(s)
    if checkpoint: checkpoint("mine_solved", s)
    for identifier in ["m_o1","m_o2","mine_relic"]:
        use(s, identifier)
    use(s, "m_to_s")
    use(s, "station_log")
    assert use(s, "memory_panel").kind == "lights"
    if checkpoint: checkpoint("lights", s)
    for index in [0, 1, 4, 8]:
        s.press_light(index)
    assert "vault" in s.flags
    use(s, "station_relic")
    assert use(s, "relay").kind == "circuit"
    for index in range(9):
        while rotate_mask(WIRE_BASE[index], s.wire[index]) != WIRE_BASE[index] and "relay" not in s.flags:
            s.rotate_wire(index)
    assert "relay" in s.flags and circuit_complete(s.wire)
    if checkpoint: checkpoint("circuit_solved", s)
    use(s, "amplifier")
    use(s, "s_to_t")
    use(s, "tower_log")
    use(s, "switch0")
    assert s.switch_progress == 0
    use(s, "switch1")
    use(s, "switch0")
    use(s, "switch2")
    assert "tower" in s.flags
    assert use(s, "beacon").kind == "radio"
    s.radio[:] = [4, 7, 2]
    assert s.transmit().kind == "ending"
    assert "won" in s.flags
    if checkpoint: checkpoint("ending", s)
    return s


class LogicTests(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def test_complete_on_foot(self):
        s = playthrough()
        self.assertEqual(s.flags, FLAGS)
        self.assertEqual(len(s.notes), len(NOTES))
        self.assertEqual(len(s.relics), 4)
        self.assertEqual(s.inventory["ore"], 0)
        self.assertTrue(all(v >= 0 for v in s.inventory.values()))

    def test_resource_cannot_duplicate(self):
        resource=item(self.s,"b_w1")
        self.s.interact(resource); self.s.interact(resource)
        self.assertEqual(self.s.inventory["wood"],1)

    def test_crafting_insufficient_materials(self):
        before=encode(self.s)
        self.s.craft("workbench")
        self.assertEqual(encode(self.s),before)

    def test_crafting_charged_once(self):
        self.s.inventory["wood"]=3
        self.s.craft("workbench");self.s.craft("workbench")
        self.assertEqual(self.s.inventory["wood"],0)

    def test_mining_requires_pickaxe(self):
        self.s.zone="mine"
        self.s.interact(item(self.s,"m_o1"))
        self.assertEqual(self.s.inventory["ore"],0)
        self.assertNotIn("m_o1",self.s.taken)

    def test_closed_room_cannot_be_reached(self):
        self.s.zone="mine"; self.s.player.topleft=(90,300)
        self.assertIsNone(path_to(self.s,lambda p: 630<p[0]<790 and 140<p[1]<440))

    def test_no_interaction_through_wall(self):
        self.s.zone="mine";self.s.flags.add("pickaxe")
        self.s.player.topleft=(574,177)
        self.assertFalse(self.s.nearby() and self.s.nearby()["id"]=="m_o1")

    def test_bridge_requires_both_puzzle_and_materials(self):
        self.s.zone="forest"
        portal=item(self.s,"f_to_m")
        self.s.interact(portal)
        self.assertEqual(self.s.zone,"forest")
        self.s.flags.add("forest")
        self.s.interact(portal)
        self.assertEqual(self.s.zone,"forest")
        self.s.inventory.update(wood=3,fiber=2)
        self.s.interact(portal)
        self.assertEqual(self.s.zone,"mine")
        self.assertEqual(self.s.inventory["wood"],0)

    def test_partial_runes_preserved_on_travel(self):
        self.s.zone="forest"
        self.s.interact(item(self.s,"rune0"))
        self.s.interact(item(self.s,"f_to_b"))
        self.s.interact(item(self.s,"b_to_f"))
        self.assertEqual(self.s.runes,[1,0,0,0])

    def test_partial_switches_and_wrong_order(self):
        self.s.zone="tower"
        self.s.interact(item(self.s,"switch1"))
        self.s.interact(item(self.s,"t_to_s"))
        self.s.interact(item(self.s,"s_to_t"))
        self.assertEqual(self.s.switch_progress,1)
        self.s.interact(item(self.s,"switch2"))
        self.assertEqual(self.s.switch_progress,0)

    def test_box_reset_keeps_collected_resources(self):
        self.s.zone="mine"
        self.s.flags.update(["mine","pickaxe"])
        self.s.player.topleft=(680,200)
        self.s.inventory["ore"]=1; self.s.taken.add("m_o1")
        self.s.reset_mine()
        self.assertNotIn("mine",self.s.flags)
        self.assertEqual(self.s.inventory["ore"],1)
        self.assertIn("m_o1",self.s.taken)
        self.assertEqual(self.s.player.topleft,ZONES["mine"]["spawn"])

    def test_both_plates_required(self):
        self.s.zone="mine"
        self.s.boxes[0].topleft=(440,180)
        self.s.update(0,0,.01)
        self.assertNotIn("mine",self.s.flags)
        self.s.boxes[1].topleft=(440,340)
        self.s.update(0,0,.01)
        self.assertIn("mine",self.s.flags)
        self.s.boxes[0].x=490
        self.s.update(0,0,.01)
        self.assertIn("mine",self.s.flags)

    def test_boxes_do_not_push_through_each_other(self):
        self.s.zone="mine"
        self.s.boxes[0].topleft=(200,200);self.s.boxes[1].topleft=(236,200)
        self.s.player.topleft=(172,202)
        push(self.s,1,0,40)
        self.assertEqual(self.s.boxes[0].x,200)
        self.assertFalse(self.s.player.colliderect(self.s.boxes[0]))

    def test_box_stops_at_world_boundary(self):
        self.s.zone="mine";self.s.boxes[0].topleft=(844,540)
        self.s.player.topleft=(816,544)
        push(self.s,1,0,40)
        self.assertEqual(self.s.boxes[0].right,880)

    def test_blocked_spawn_is_safe(self):
        self.s.zone="mine";self.s.boxes[0].topleft=(90,300)
        position=self.s.safe_spawn("mine",(90,300))
        self.assertFalse(pygame.FRect(*position,28,28).colliderect(self.s.boxes[0]))

    def test_diagonal_speed_is_normalized(self):
        a,b=Session(),Session()
        a.player.topleft=(400,300);b.player.topleft=(400,300)
        a.update(1,0,.02);b.update(1,1,.02)
        self.assertAlmostEqual(a.distance,b.distance,places=3)

    def test_elapsed_time_freezes_after_win(self):
        self.s.flags.add("won")
        self.s.update(0,0,.04)
        self.assertEqual(self.s.elapsed,0)

    def test_circuit_start_unsolved(self):
        self.assertFalse(circuit_complete(self.s.wire))

    def test_circuit_complete_connected_snake(self):
        self.assertTrue(circuit_complete([0]*9))
        self.assertEqual(powered_cells([0]*9),set(range(9)))

    def test_circuit_broken_middle_fails(self):
        turns=[0]*9;turns[4]=1
        self.assertFalse(circuit_complete(turns))

    def test_amplifier_requires_power(self):
        self.s.zone="station"
        self.s.interact(item(self.s,"amplifier"))
        self.assertNotIn("amplifier",self.s.flags)

    def test_beacon_repair_consumes_material_once(self):
        self.s.zone="tower";self.s.flags.update(["tower","amplifier"])
        self.s.inventory["ore"]=2
        self.s.interact(item(self.s,"beacon")); self.s.interact(item(self.s,"beacon"))
        self.assertEqual(self.s.inventory["ore"],0)
        self.assertIn("repaired",self.s.flags)
        self.assertNotIn("won",self.s.flags)

    def test_wrong_radio_does_not_win(self):
        self.s.flags.add("repaired")
        self.s.transmit()
        self.assertNotIn("won",self.s.flags)

    def test_hints_capped_at_three(self):
        for _ in range(10): self.s.hint()
        self.assertEqual(self.s.hints["beach"],3)

    def test_memory_lights_are_solvable(self):
        lights=starting_lights()
        self.assertFalse(all(lights))
        for index in [0,1,4,8]: toggle_lights(lights,index)
        self.assertTrue(all(lights))

    def test_light_toggle_is_reversible(self):
        lights=starting_lights();before=lights.copy()
        toggle_lights(lights,4);toggle_lights(lights,4)
        self.assertEqual(lights,before)

    def test_recorder_requires_optional_puzzle(self):
        self.s.zone="station"
        self.s.interact(item(self.s,"station_relic"))
        self.assertNotIn("recorder",self.s.relics)
        for index in [0,1,4,8]: self.s.press_light(index)
        self.s.interact(item(self.s,"station_relic"))
        self.assertIn("recorder",self.s.relics)


class PersistenceTests(unittest.TestCase):
    def test_round_trip_includes_partial_puzzles(self):
        s=Session();s.runes=[1,2,0,0];s.wire[3]=2;s.radio=[4,0,0]
        s.notes=["shore"];s.elapsed=456.8;s.boxes[0].topleft=(224,304)
        self.assertEqual(encode(s),encode(decode(encode(s))))

    def test_backup_recovers_corrupt_primary(self):
        with tempfile.TemporaryDirectory() as d:
            store=SaveStore(d);s=Session()
            self.assertTrue(store.save(s)[0])
            s.inventory["wood"]=1;store.save(s)
            store.path.write_text("{broken",encoding="utf-8")
            loaded,warning=store.load()
            self.assertIsNotNone(loaded);self.assertTrue(warning)
            self.assertEqual(loaded.inventory["wood"],0)

    def test_missing_save_is_normal(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(SaveStore(d).load(),(None,""))

    def test_invalid_fields_rejected(self):
        for key,value in [("schema",2),("player",[float("nan"),2]),("wire",[0]),
                          ("flags",["alien"]),("radio",[0,0,10]),("elapsed",-1),
                          ("boxes",[[1,1],[1,1]]),("inventory",{"wood":True})]:
            with self.subTest(key=key):
                data=encode(Session());data[key]=value
                with self.assertRaises((ValueError,TypeError,KeyError)):
                    decode(data)

    def test_inaccessible_save_directory_reports_failure(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"not_a_directory";path.write_text("x")
            ok,error=SaveStore(path).save(Session())
            self.assertFalse(ok);self.assertTrue(error)

    def test_corruption_does_not_crash_load(self):
        with tempfile.TemporaryDirectory() as d:
            store=SaveStore(d);store.path.write_text('{"game": "signal-island"}')
            session,warning=store.load()
            self.assertIsNone(session);self.assertTrue(warning)


class ScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from signal_island.app import App
        cls.directory=tempfile.TemporaryDirectory()
        cls.app=App(cls.directory.name,True)

    @classmethod
    def tearDownClass(cls):
        pygame.quit();cls.directory.cleanup()

    def setUp(self):
        self.app.s=Session()
        self.app.has_run=False
        self.app.loaded=None
        self.app.mode="title"
        self.app.selection=1

    def test_title_enter_starts_new_game(self):
        a=self.app;a.mode="title";a.loaded=None;a.selection=1
        a.event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN))
        self.assertEqual(a.mode,"dialog")

    def test_pause_does_not_advance_play_time(self):
        a=self.app;a.mode="pause";before=a.s.elapsed;a.update(.05)
        self.assertEqual(a.s.elapsed,before)

    def test_overlay_does_not_activate_hidden_sidebar(self):
        a=self.app;a.mode="journal";a.draw()
        a.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(1000,580)))
        self.assertEqual(a.mode,"journal")

    def test_render_all_scenes_and_resize(self):
        a=self.app;a.s=Session();a.has_run=True
        for zone in ZONES:
            a.s.zone=zone;a.s.player.topleft=ZONES[zone]["spawn"];a.mode="play"
            self.assertEqual(a.draw().get_size(),(1280,800))
        a.s.notes=list(NOTES)
        for mode in ["title","pause","journal","map","circuit","radio","lights","help","ending","confirm"]:
            a.mode=mode;a.previous_mode="play"
            a.draw()
        a.window=pygame.display.set_mode((960,700),pygame.RESIZABLE)
        a.present()
        center=a.to_canvas(a.viewport.center)
        self.assertAlmostEqual(center[0],640,delta=1)
        self.assertAlmostEqual(center[1],400,delta=1)


if __name__=="__main__":
    unittest.main()
