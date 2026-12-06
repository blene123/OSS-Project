"""게임 화면과 입력. 게임 규칙은 logic.py, 저장은 persistence.py에 둔다."""
import math
import pygame

from .config import SCREEN, WORLD_OFFSET, FPS, TITLE, COLORS, ITEM_NAMES
from .content import ZONES, NOTES, RELICS, MAIN_FLAGS, WIRE_BASE, WIRE_START
from .logic import Session, Action, message, rotate_mask, powered_cells, starting_lights
from .persistence import SaveStore
from .ui import UI, clock_text
from .art import Art
from .audio import SoundBank


HELP = [
    "방향키 / WASD : 이동 · 상자는 몸으로 밀 수 있습니다.",
    "E : 가까운 물체 조사, 채집, 스위치, 제작, 지역 이동.",
    "C : 해변 작업대 수리 · F : 작업대에서 곡괭이 제작.",
    "R : 폐광 상자 초기화 / 신호탑의 신호기 수리.",
    "J : 발견한 기록과 기억 · M : 섬 지도 · H : 단계별 힌트.",
    "Esc : 일시정지 / 창 닫기 · F5 : 저장 · F10 : 효과음.",
    "맵 이동·중요 행동과 15초 간격으로 자동 저장합니다.",
    "배전반은 방향키 + Space 또는 마우스, 주파수는 방향키로 조작합니다.",
]


class App:
    def __init__(self, save_dir=None, headless=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.window = pygame.display.set_mode(SCREEN, pygame.RESIZABLE)
        pygame.display.set_caption(TITLE)
        self.canvas = pygame.Surface(SCREEN)
        self.clock = pygame.time.Clock()
        self.ui = UI()
        self.art = Art(self.ui)
        self.audio = SoundBank()
        self.store = SaveStore(save_dir)
        self.loaded, self.load_warning = self.store.load()
        self.s = self.loaded or Session()
        self.mode = "title"
        self.previous_mode = "play"
        self.dialog = None
        self.running = True
        self.has_run = False
        self.time = 0.0
        self.auto_time = 0.0
        self.selection = 0 if self.loaded else 1
        self.page = 0
        self.wire_selected = 0
        self.radio_selected = 0
        self.buttons = []
        self.mouse = (-100, -100)
        self.viewport = pygame.Rect(0, 0, *SCREEN)
        self.toast = ""
        self.toast_time = 0.0
        self.toast_color = COLORS["text"]
        self.zone_banner = 0.0
        self.saved_label = "자동 저장"
        self.save_error_shown = False
        self.headless = headless

    def notify(self, text, tone="click"):
        self.toast = text
        self.toast_time = 3.5
        self.toast_color = COLORS["red"] if tone == "error" else COLORS["gold"]
        self.audio.play(tone)

    def save(self, announce=False):
        if not self.has_run:
            return
        ok, error = self.store.save(self.s)
        self.saved_label = "저장 완료" if ok else "저장 실패"
        if ok:
            self.loaded = self.s
            self.save_error_shown = False
            if announce:
                self.notify("현재 진행을 저장했습니다.", "pickup")
        elif announce or not self.save_error_shown:
            self.notify(error, "error")
            self.save_error_shown = True
        self.auto_time = 0

    def apply(self, action):
        if action is None:
            return
        if action.kind == "toast":
            self.notify(" ".join(action.lines), action.tone)
        elif action.kind == "transition":
            self.zone_banner = 2.4
            self.audio.play(action.tone)
        elif action.kind == "dialog":
            self.previous_mode = self.mode
            self.mode = "dialog"
            self.dialog = action
            self.audio.play(action.tone)
        elif action.kind in ("circuit", "radio", "lights", "ending"):
            self.mode = action.kind
            self.selection = 0
            self.audio.play(action.tone)
        self.save()

    def new_game(self):
        self.s = Session()
        self.has_run = True
        self.mode = "play"
        self.toast_time = 0
        self.zone_banner = 2.5
        self.apply(Action("dialog", "폭풍이 지난 아침", [
            "정신을 차렸을 때, 배는 해변에 부서져 있었다. 손에 남은 것은 젖은 수첩과 작은 희망뿐.",
            "섬 너머 신호탑에서 구조 신호를 보내자. 해변의 물건을 모으고, 연구원들이 남긴 기록을 따라가면 길이 보일 것이다.",
            "노란 외투가 당신입니다. 방향키로 이동하고, 물체 가까이에서 E를 누르세요. 막히면 H로 힌트를 볼 수 있습니다.",
        ], "travel"))

    def menu_items(self):
        if self.mode == "title":
            return [("계속하기", "continue", self.loaded is None), ("새로운 여정", "new", False),
                    ("조작 방법", "help", False), ("게임 종료", "quit", False)]
        if self.mode == "pause":
            return [("계속 탐험하기", "resume", False), ("저장하기", "save", False),
                    ("조작 방법", "help", False), ("저장하고 제목으로", "title", False)]
        if self.mode == "ending":
            return [("섬을 더 둘러보기", "resume", False), ("제목으로", "title", False),
                    ("새로운 여정", "new", False)]
        return []

    def command(self, command):
        if command == "continue" and self.loaded:
            self.s = self.loaded
            self.has_run = True
            self.mode = "play"
            self.zone_banner = 2.4
            if self.load_warning:
                self.notify(self.load_warning)
            else:
                self.notify("저장한 여정에서 이어갑니다.", "travel")
        elif command == "new":
            if self.loaded or self.has_run:
                self.previous_mode = self.mode
                self.mode = "confirm"
            else:
                self.new_game()
        elif command == "confirm_new":
            self.new_game()
        elif command == "cancel":
            self.mode = self.previous_mode
        elif command == "quit":
            self.save()
            self.running = False
        elif command == "resume":
            self.mode = "play"
        elif command == "title":
            self.save()
            self.mode = "title"
            self.selection = 0
        elif command == "save":
            self.save(True)
        elif command == "help":
            self.previous_mode = self.mode
            self.mode = "help"
        elif command == "close":
            self.close_modal()
        elif command in ("journal","map"):
            self.mode = command
            self.page = 0
        elif command == "hint":
            self.apply(self.s.hint())
        elif command.startswith("entry:"):
            self.page = int(command.split(":")[1])
        elif command.startswith("wire:"):
            self.wire_selected = int(command.split(":")[1])
            self.apply(self.s.rotate_wire(self.wire_selected))
        elif command.startswith("light:"):
            self.wire_selected = int(command.split(":")[1])
            self.apply(self.s.press_light(self.wire_selected))
        elif command == "light_reset":
            if "vault" not in self.s.flags:
                self.s.lights = starting_lights()
                self.save()
                self.notify("등불을 처음 상태로 돌렸습니다.")
        elif command == "wire_reset":
            if "relay" not in self.s.flags:
                self.s.wire = WIRE_START.copy()
                self.save()
                self.notify("배선을 처음 상태로 돌렸습니다.")
        elif command.startswith("digit:"):
            _, index, amount = command.split(":")
            self.radio_selected = int(index)
            self.s.radio[int(index)] = (self.s.radio[int(index)] + int(amount)) % 10
            self.audio.play("click")
        elif command == "transmit":
            self.apply(self.s.transmit())

    def close_modal(self):
        if self.mode in ("dialog", "help", "confirm"):
            self.mode = self.previous_mode
        elif self.mode == "pause":
            self.mode = "play"
        elif self.mode in ("journal","map","circuit","radio","lights"):
            self.mode = "play"
            self.save()
        elif self.mode == "ending":
            self.mode = "play"

    def to_canvas(self, position):
        r = self.viewport
        if not r.collidepoint(position):
            return (-100, -100)
        return ((position[0]-r.x)*SCREEN[0]/r.w, (position[1]-r.y)*SCREEN[1]/r.h)

    def event(self, event):
        if event.type == pygame.QUIT:
            self.save()
            self.running = False
            return
        if event.type == pygame.WINDOWFOCUSLOST and self.mode == "play":
            self.mode = "pause"
            self.selection = 0
            self.save()
        if event.type == pygame.MOUSEMOTION:
            self.mouse = self.to_canvas(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.mouse = self.to_canvas(event.pos)
            for rect, command, disabled, mode in reversed(self.buttons):
                if mode == self.mode and not disabled and rect.collidepoint(self.mouse):
                    self.command(command)
                    break
        if event.type == pygame.MOUSEWHEEL and self.mode == "journal":
            count = len(self.journal_entries())
            self.page = max(0, min(max(0,count-1), self.page-event.y))
        if event.type != pygame.KEYDOWN or getattr(event, "repeat", False):
            return
        key = event.key
        if key == pygame.K_F10:
            self.audio.enabled = not self.audio.enabled
            self.notify("효과음 켜짐" if self.audio.enabled else "효과음 꺼짐")
            return
        if key == pygame.K_F5 and self.has_run:
            self.save(True)
            return
        if key == pygame.K_ESCAPE:
            if self.mode == "play":
                self.mode = "pause"
                self.selection = 0
                self.save()
            elif self.mode == "title":
                return
            else:
                self.close_modal()
            return
        if self.mode in ("title","pause","ending"):
            items=self.menu_items()
            if key in (pygame.K_UP,pygame.K_w):
                self.selection=(self.selection-1)%len(items)
            elif key in (pygame.K_DOWN,pygame.K_s):
                self.selection=(self.selection+1)%len(items)
            elif key in (pygame.K_RETURN,pygame.K_SPACE):
                if not items[self.selection][2]:
                    self.command(items[self.selection][1])
            elif key == pygame.K_n:
                self.command("new")
            return
        if self.mode == "confirm":
            if key == pygame.K_RETURN:
                self.new_game()
            return
        if self.mode in ("dialog","help"):
            if key in (pygame.K_e,pygame.K_RETURN,pygame.K_SPACE):
                self.close_modal()
            return
        if self.mode == "journal":
            count=len(self.journal_entries())
            if key in (pygame.K_LEFT,pygame.K_UP):
                self.page=max(0,self.page-1)
            elif key in (pygame.K_RIGHT,pygame.K_DOWN):
                self.page=min(max(0,count-1),self.page+1)
            elif key == pygame.K_j:
                self.mode="play"
            return
        if self.mode == "map":
            if key == pygame.K_m:
                self.mode="play"
            return
        if self.mode in ("circuit", "lights"):
            row,col=divmod(self.wire_selected,3)
            if key == pygame.K_LEFT: col=max(0,col-1)
            elif key == pygame.K_RIGHT: col=min(2,col+1)
            elif key == pygame.K_UP: row=max(0,row-1)
            elif key == pygame.K_DOWN: row=min(2,row+1)
            elif key in (pygame.K_SPACE,pygame.K_RETURN,pygame.K_e):
                self.apply(self.s.rotate_wire(self.wire_selected) if self.mode=="circuit" else self.s.press_light(self.wire_selected))
            elif key == pygame.K_r: self.command("wire_reset" if self.mode=="circuit" else "light_reset")
            elif key == pygame.K_h: self.apply(self.s.hint() if self.mode=="circuit" else self.s.memory_hint())
            self.wire_selected=row*3+col
            return
        if self.mode == "radio":
            if key == pygame.K_LEFT: self.radio_selected=(self.radio_selected-1)%3
            elif key == pygame.K_RIGHT: self.radio_selected=(self.radio_selected+1)%3
            elif key in (pygame.K_UP,pygame.K_DOWN):
                self.s.radio[self.radio_selected]=(self.s.radio[self.radio_selected]+(1 if key==pygame.K_UP else -1))%10
                self.audio.play("click")
            elif key in (pygame.K_RETURN,pygame.K_SPACE): self.apply(self.s.transmit())
            elif key == pygame.K_h: self.apply(self.s.hint())
            return
        if self.mode == "play":
            if key == pygame.K_e: self.apply(self.s.interact())
            elif key == pygame.K_c: self.apply(self.s.craft("workbench"))
            elif key == pygame.K_f: self.apply(self.s.craft("pickaxe"))
            elif key == pygame.K_r:
                if self.s.zone == "mine":
                    self.apply(self.s.reset_mine())
                elif self.s.zone == "tower":
                    near=self.s.nearby()
                    if near and near["kind"]=="beacon": self.apply(self.s.interact())
                    else: self.notify("신호기 가까이에서 R을 누르세요.")
            elif key == pygame.K_j: self.command("journal")
            elif key == pygame.K_m: self.command("map")
            elif key == pygame.K_h: self.apply(self.s.hint())
            elif key == pygame.K_F1: self.command("help")

    def update(self, dt, keys=None):
        self.time += dt
        self.toast_time = max(0,self.toast_time-dt)
        self.zone_banner = max(0,self.zone_banner-dt)
        if self.mode == "play":
            keys = keys if keys is not None else pygame.key.get_pressed()
            dx = int(bool(keys[pygame.K_RIGHT] or keys[pygame.K_d]))-int(bool(keys[pygame.K_LEFT] or keys[pygame.K_a]))
            dy = int(bool(keys[pygame.K_DOWN] or keys[pygame.K_s]))-int(bool(keys[pygame.K_UP] or keys[pygame.K_w]))
            action=self.s.update(dx,dy,dt)
            if action: self.apply(action)
        elif self.mode in ("dialog","journal","map","circuit","radio","lights") and self.has_run and "won" not in self.s.flags:
            self.s.elapsed += min(dt,.05)
        if self.has_run and self.mode not in ("title","pause","confirm","ending"):
            self.auto_time += dt
            if self.auto_time >= 15:
                self.save()

    def button(self, rect, label, command, disabled=False, selected=False, accent=False):
        self.ui.button(self.canvas,rect,label,self.mouse,selected,disabled,accent)
        self.buttons.append((pygame.Rect(rect),command,disabled,self.mode))

    def world_screen(self):
        c,u,s=self.canvas,self.ui,self.s
        c.fill(COLORS["bg"])
        u.text(c,"SIGNAL ISLAND",(28,22),29,COLORS["text"],True)
        u.text(c,"신호를 보내라",(30,61),17,COLORS["muted"])
        u.text(c,ZONES[s.zone]["en"],(936,22),16,COLORS["gold"],True)
        u.text(c,clock_text(s.elapsed),(1250,64),24,COLORS["text"],False,"topright")
        world=self.art.world(s,self.time)
        c.blit(world,WORLD_OFFSET)
        pygame.draw.rect(c,COLORS["edge"],(*WORLD_OFFSET,880,620),1,border_radius=3)
        if self.zone_banner > 0:
            band=pygame.Surface((600,82),pygame.SRCALPHA)
            band.fill((10,24,32,220))
            c.blit(band,(168,128))
            u.text(c,ZONES[s.zone]["name"],(468,151),28,COLORS["text"],True,"center")
            u.text(c,ZONES[s.zone]["subtitle"],(468,186),16,COLORS["muted"],False,"center")
        near=s.nearby()
        if near:
            label=s.context(near)
            width=min(800,u.font(18).size(label)[0]+38)
            u.panel(c,(468-width//2,680,width,36),(15,31,38),radius=8)
            u.text(c,label,(468,697),18,COLORS["gold"],False,"center")
        u.panel(c,(932,108,320,620))
        u.text(c,"현재 목표",(952,128),15,COLORS["gold"],True)
        title,detail=s.objective()
        end=u.wrap(c,title,(952,158),280,23,bold=True)
        u.wrap(c,detail,(952,end+10),280,17,COLORS["muted"])
        pygame.draw.rect(c,COLORS["edge"],(952,267,280,5),border_radius=2)
        progress=len(s.flags & MAIN_FLAGS)/len(MAIN_FLAGS)
        if progress:
            pygame.draw.rect(c,COLORS["teal"],(952,267,int(280*progress),5),border_radius=2)
        u.text(c,"가방",(952,287),15,COLORS["muted"],True)
        icons={"wood":(180,133,77),"stone":(149,162,167),"fiber":(147,173,92),"ore":(124,202,218)}
        for i,(kind,name) in enumerate(ITEM_NAMES.items()):
            x,y=952+(i%2)*145,317+(i//2)*69
            u.panel(c,(x,y,135,59),(25,43,52),False,9)
            pygame.draw.circle(c,icons[kind],(x+17,y+20),5)
            u.text(c,name,(x+30,y+8),15,COLORS["muted"])
            u.text(c,s.inventory[kind],(x+113,y+28),23,COLORS["text"],True,"center")
        u.text(c,"곡괭이 "+("✓" if "pickaxe" in s.flags else "—"),(952,462),18,COLORS["teal"] if "pickaxe" in s.flags else COLORS["muted"])
        u.text(c,"증폭기 "+("✓" if "amplifier" in s.flags else "—"),(1095,462),18,COLORS["teal"] if "amplifier" in s.flags else COLORS["muted"])
        u.text(c,f"기록 {len(s.notes)}/{len(NOTES)}   기억 {len(s.relics)}/{len(RELICS)}",(952,505),18,COLORS["text"])
        self.button((952,554,280,44),"H  단계별 힌트","hint",disabled=self.mode!="play")
        self.button((952,609,135,44),"J  기록","journal",disabled=self.mode!="play")
        self.button((1097,609,135,44),"M  지도","map",disabled=self.mode!="play")
        u.text(c,"F5 저장  ·  Esc 일시정지",(1092,691),16,COLORS["muted"],False,"center")
        u.text(c,"방향키 / WASD  이동     E  조사·채집     R  상자 초기화 / 수리",(28,755),18,COLORS["muted"])
        u.text(c,self.saved_label,(1250,758),15,COLORS["muted"],False,"topright")

    def title_screen(self):
        c,u=self.canvas,self.ui
        self.art.title_scene(c,self.time)
        u.text(c,"AN ISLAND. LOST MEMORIES. ONE SIGNAL.",(88,94),15,COLORS["gold"],True)
        u.text(c,"SIGNAL",(82,136),78,COLORS["text"],True)
        u.text(c,"ISLAND",(82,218),78,COLORS["text"],True)
        u.text(c,"신호를 보내라",(88,326),28,COLORS["text"])
        u.text(c,"기록을 따라 탐험하고, 끊어진 신호를 되살리세요.",(88,375),19,COLORS["muted"])
        for i,(label,command,disabled) in enumerate(self.menu_items()):
            self.button((88,430+i*62,370,50),label,command,disabled,self.selection==i,i==0 and not disabled)
        if self.loaded:
            u.text(c,f"{ZONES[self.loaded.zone]['name']} · {clock_text(self.loaded.elapsed)} · 기억 {len(self.loaded.relics)}/4",(88,698),16,COLORS["muted"])
        if self.load_warning:
            u.wrap(c,self.load_warning,(88,730),1070,16,COLORS["gold"])
        else:
            u.text(c,"↑↓ 선택  ·  Enter 확인  ·  마우스로도 조작할 수 있습니다.",(88,744),16,COLORS["muted"])
        u.text(c,"01.00",(1190,744),14,COLORS["muted"])

    def journal_entries(self):
        entries=[(NOTES[n]["title"],NOTES[n]["body"]) for n in self.s.notes]
        entries += [("기억 · "+RELICS[r][0],[RELICS[r][1]]) for r in RELICS if r in self.s.relics]
        return entries

    def modal_base(self,title,subtitle=""):
        self.ui.veil(self.canvas)
        self.ui.panel(self.canvas,(170,76,940,650),(17,33,43))
        self.ui.text(self.canvas,title,(210,103),29,COLORS["text"],True)
        if subtitle:
            self.ui.text(self.canvas,subtitle,(210,150),17,COLORS["muted"])

    def render_modal(self):
        c,u,s=self.canvas,self.ui,self.s
        if self.mode in ("dialog","help"):
            title=self.dialog.title if self.mode=="dialog" else "조작 방법"
            lines=self.dialog.lines if self.mode=="dialog" else HELP
            self.modal_base(title)
            y=173
            for paragraph in lines:
                y=u.wrap(c,paragraph,(210,y),850,20,gap=8)+18
            self.button((810,652,260,46),"계속 [E / Enter]","close",accent=True)
        elif self.mode == "pause":
            self.modal_base("잠시 머무르기","게임은 일시정지되어 있습니다.")
            for i,(label,command,disabled) in enumerate(self.menu_items()):
                self.button((430,238+i*76,420,58),label,command,disabled,self.selection==i,i==0)
            u.text(c,"F10 · 효과음 "+("켜짐" if self.audio.enabled else "꺼짐"),(640,625),18,COLORS["muted"],False,"center")
        elif self.mode == "confirm":
            self.modal_base("새로운 여정을 시작할까요?")
            u.wrap(c,"현재 자동 저장 대신 새 여정을 저장합니다. 이전 플레이를 계속하려면 돌아가기를 선택하세요.",(240,240),800,24)
            self.button((260,480,340,64),"돌아가기 [Esc]","cancel")
            self.button((680,480,340,64),"새 여정 [Enter]","confirm_new",accent=True)
        elif self.mode == "journal":
            self.modal_base("발견한 기록","기록과 남겨진 기억을 다시 읽습니다.  ↑↓ / 마우스 휠")
            entries=self.journal_entries()
            if not entries:
                u.wrap(c,"아직 기록을 찾지 못했습니다. 빛나는 종이와 청록색 기억 조각 가까이에서 E를 눌러 보세요.",(300,300),680,24)
            else:
                self.page=min(self.page,len(entries)-1)
                for i,(title,_) in enumerate(entries):
                    self.button((196,192+i*43,282,36),title,"entry:"+str(i),selected=i==self.page)
                title,paragraphs=entries[self.page]
                u.wrap(c,title,(510,200),560,24,COLORS["gold"],bold=True)
                y=260
                for paragraph in paragraphs:
                    y=u.wrap(c,paragraph,(510,y),550,19,gap=8)+20
            self.button((842,660,230,43),"닫기 [Esc / J]","close")
        elif self.mode == "map":
            self.modal_base("섬의 지도","빛이 들어온 곳은 이미 방문한 지역입니다.")
            positions=[(300,300),(600,300),(930,300),(930,505),(600,505)]
            for a,b in zip(positions,positions[1:]):
                pygame.draw.line(c,COLORS["edge"],a,b,4)
            for (name,data),(x,y) in zip(ZONES.items(),positions):
                visited=name in s.visited
                color=COLORS["gold"] if name==s.zone else (COLORS["teal"] if visited else COLORS["muted"])
                u.panel(c,(x-107,y-58,214,116),(27,47,55))
                pygame.draw.circle(c,color,(x,y-27),7)
                u.text(c,data["name"] if visited else "미탐사 지역",(x,y+8),21,color,True,"center")
                u.text(c,("현재 위치" if name==s.zone else ("방문 완료" if visited else data["en"].split("/")[0])),(x,y+40),14,COLORS["muted"],False,"center")
            self.button((842,660,230,43),"닫기 [Esc / M]","close")
        elif self.mode == "circuit":
            self.modal_base("중계소 배전반","방향키로 칸 선택 · Space / E 회전 · 마우스 클릭 · R 초기화 · H 힌트")
            powered=powered_cells(s.wire)
            origin=(480,224)
            for i,base in enumerate(WIRE_BASE):
                row,col=divmod(i,3)
                r=pygame.Rect(origin[0]+col*102,origin[1]+row*102,88,88)
                u.panel(c,r,(28,50,59),radius=8)
                if i==self.wire_selected: pygame.draw.rect(c,COLORS["gold"],r,2,border_radius=8)
                mask=rotate_mask(base,s.wire[i])
                color=COLORS["teal"] if i in powered else (105,131,143)
                cx,cy=r.center
                for bit,dx,dy in [(1,0,-43),(2,43,0),(4,0,43), (8,-43,0)]:
                    if mask & bit: pygame.draw.line(c,color,(cx,cy),(cx+dx,cy+dy),9)
                pygame.draw.circle(c,color,(cx,cy),9)
                self.buttons.append((r,"wire:"+str(i),False,self.mode))
            u.text(c,"입력",(425,268),18,COLORS["teal"],True,"center")
            pygame.draw.line(c,COLORS["teal"],(451,268),(480,268),7)
            u.text(c,"출력",(835,472),18,COLORS["teal"] if "relay" in s.flags else COLORS["muted"],True,"center")
            pygame.draw.line(c,COLORS["teal"] if "relay" in s.flags else COLORS["edge"],(772,472),(805,472),7)
            label="전원 연결 완료! 닫은 뒤 오른쪽 장비에서 증폭기를 가져가세요." if "relay" in s.flags else "초록색 전선을 따라 입력에서 출력까지 연결하세요."
            u.wrap(c,label,(260,550),760,20,COLORS["teal"] if "relay" in s.flags else COLORS["muted"])
            self.button((210,652,255,46),"배선 초기화 [R]","wire_reset",disabled="relay" in s.flags)
            self.button((815,652,255,46),"닫기 [Esc]","close",accent="relay" in s.flags)
        elif self.mode == "lights":
            self.modal_base("기억 보관함 · 아홉 개의 등불","방향키 + Space / 마우스 클릭 · R 초기화 · H 힌트")
            u.wrap(c,"누른 등불과 상하좌우 이웃이 함께 바뀝니다. 아홉 개의 등불을 모두 켜세요.",(240,184),800,19,COLORS["muted"])
            for i,on in enumerate(s.lights):
                row,col=divmod(i,3)
                r=pygame.Rect(480+col*102,256+row*102,88,88)
                u.panel(c,r,(28,50,59),radius=8)
                if i==self.wire_selected: pygame.draw.rect(c,COLORS["gold"],r,2,border_radius=8)
                pygame.draw.circle(c,COLORS["gold"] if on else (55,77,87),r.center,24)
                if on: pygame.draw.circle(c,(251,226,159),(r.centerx-5,r.centery-7),8)
                self.buttons.append((r,"light:"+str(i),False,self.mode))
            label="보관함 개방! 오른쪽 아래의 녹음기를 가져가세요." if "vault" in s.flags else f"켜진 등불  {sum(s.lights)}/9"
            u.text(c,label,(640,590),20,COLORS["teal"] if "vault" in s.flags else COLORS["muted"],False,"center")
            self.button((210,652,255,46),"등불 초기화 [R]","light_reset",disabled="vault" in s.flags)
            self.button((815,652,255,46),"닫기 [Esc]","close",accent="vault" in s.flags)
        elif self.mode == "radio":
            self.modal_base("마지막 주파수","← → 자리 선택 · ↑ ↓ 숫자 변경 · Enter 전송 · H 힌트")
            for i,digit in enumerate(s.radio):
                x=382+i*180
                self.button((x,230,150,42),"+","digit:"+str(i)+":1")
                u.panel(c,(x,284,150,138),(26,48,56))
                if i==self.radio_selected:
                    pygame.draw.rect(c,COLORS["gold"],(x,284,150,138),2,border_radius=14)
                u.text(c,str(digit),(x+75,350),76,COLORS["gold"],True,"center")
                self.button((x,434,150,42),"−","digit:"+str(i)+":-1")
            digits=[str(number) if note in s.notes else "?" for note,number in [("shore",4),("frequency",7),("station",2)]]
            u.text(c,f"기록 속 단서   해변 {digits[0]}   /   숲 {digits[1]}   /   중계소 {digits[2]}",(640,516),20,COLORS["muted"],False,"center")
            self.button((460,560,360,58),"구조 신호 전송 [Enter]","transmit",accent=True)
            self.button((842,660,230,43),"닫기 [Esc]","close")
        elif self.mode == "ending":
            self.modal_base("신호가 닿았다.","바다 건너, 작은 불빛 하나가 대답했다.")
            full=len(s.relics)==len(RELICS)
            u.text(c,"기억을 데리고 돌아오다" if full else "집으로 돌아가는 길",(640,231),38,COLORS["gold"],True,"center")
            ending=("구조선에 오른 당신은 연구원들의 사진과 편지, 배지와 녹음을 꺼냈다. "
                    "섬에 남았던 이야기도 이제 함께 돌아간다.") if full else (
                    "잡음 사이로 목소리가 들렸다. “신호를 확인했습니다. 그 자리에서 기다려 주세요.” "
                    "섬의 고요함이 처음으로 외롭게 느껴지지 않았다.")
            u.wrap(c,ending,(300,300),680,23,gap=12)
            u.text(c,f"탐험 시간  {clock_text(s.elapsed)}     남겨진 기억  {len(s.relics)}/4",(640,426),22,COLORS["teal"],False,"center")
            u.text(c,f"찾은 기록 {len(s.notes)}/{len(NOTES)}  ·  사용한 힌트 {sum(s.hints.values())+s.bonus_hints}단계",(640,467),18,COLORS["muted"],False,"center")
            for i,(label,command,disabled) in enumerate(self.menu_items()):
                self.button((225+i*286,565,265,57),label,command,disabled,self.selection==i,i==0)
            u.text(c,"계속 탐험하면 남은 기억을 모으고 신호기에서 엔딩을 다시 볼 수 있습니다.",(640,666),17,COLORS["muted"],False,"center")

    def draw(self):
        self.buttons=[]
        if self.mode=="title" or (self.mode in ("help","confirm") and self.previous_mode=="title"):
            self.title_screen()
        else:
            self.world_screen()
        if self.mode not in ("title","play"):
            self.render_modal()
        if self.toast_time>0:
            lines=self.ui.lines(self.toast,1040,18)
            height=24*len(lines)+20
            self.ui.panel(self.canvas,(100,SCREEN[1]-height-12,1080,height),(20,37,45),radius=9)
            self.ui.wrap(self.canvas,self.toast,(120,SCREEN[1]-height-3),1040,18,self.toast_color,gap=6)
        return self.canvas

    def present(self):
        width,height=self.window.get_size()
        scale=min(width/SCREEN[0],height/SCREEN[1])
        size=(max(1,int(SCREEN[0]*scale)),max(1,int(SCREEN[1]*scale)))
        self.viewport=pygame.Rect((width-size[0])//2,(height-size[1])//2,*size)
        self.window.fill((5,12,18))
        scaled=pygame.transform.smoothscale(self.canvas,size) if size!=SCREEN else self.canvas
        self.window.blit(scaled,self.viewport)
        pygame.display.flip()

    def run(self):
        while self.running:
            dt=min(self.clock.tick(FPS)/1000,.05)
            for event in pygame.event.get():
                self.event(event)
            if not self.running:
                break
            self.update(dt)
            self.draw()
            self.present()
        pygame.quit()
