import math
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont

import pygame
from PIL import Image, ImageSequence, ImageTk


# All runtime resources live next to this file, so the game can be started from
# any working directory and on any operating system.
APP_DIR = Path(__file__).resolve().parent
ASSET_DIR = APP_DIR / "assets"

TITLE_FONT_CANDIDATES = (
    "STXingkai", "华文行楷", "KaiTi", "楷体", "Noto Serif CJK SC",
    "Source Han Serif SC", "Microsoft YaHei", "微软雅黑", "Noto Sans CJK SC",
    "WenQuanYi Zen Hei", "PingFang SC", "Arial Unicode MS", "Segoe UI", "Arial",
)

BODY_FONT_CANDIDATES = (
    "楷体", "KaiTi", "Microsoft YaHei", "微软雅黑", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei", "黑体",
    "Arial Unicode MS", "Segoe UI", "Arial",
)

GAME_FONT_CANDIDATES = (
    "microsoftyahei", "simhei", "notosanscjksc", "notosanssc", "sourcehansanssc",
    "pingfangsc", "pingfangmedium", "wenquanyizenhei", "dengxian", "simsun", "arial",
)


def asset_path(*parts):
    """Return the absolute path of a bundled resource."""
    return str(ASSET_DIR.joinpath(*parts))


def init_audio():
    """Initialise audio when a device exists; otherwise let the game run muted."""
    try:
        if pygame.mixer.get_init() is None:
            pygame.mixer.init()
        return pygame.mixer.get_init() is not None
    except pygame.error as exc:
        print("Audio device unavailable; continuing in silent mode:", exc)
        return False


def load_tk_font(root, candidates, size, weight="normal"):
    """Choose an installed font instead of relying on Windows-only font names."""
    available = {name.casefold(): name for name in tkfont.families(root)}
    for candidate in candidates:
        family = available.get(candidate.casefold())
        if family:
            return tkfont.Font(root=root, family=family, size=size, weight=weight)

    fallback = tkfont.nametofont("TkDefaultFont")
    return tkfont.Font(root=root, family=fallback.actual("family"), size=size, weight=weight)


def load_game_font(size):
    """Load a font with Chinese glyphs when one is installed, with Pygame's default as fallback."""
    for name in GAME_FONT_CANDIDATES:
        try:
            path = pygame.font.match_font(name)
        except (TypeError, pygame.error):
            path = None
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)



class EnhancedStartWindow:
    def __init__(self):
        # 初始化窗口
        self.root = tk.Tk()
        self.root.title("战斗跳棋")
        self.root.geometry("1200x800")
        self.root.configure(bg="#1a1a1a")

        # 初始化关键属性
        self.current_image = 0  # 初始化为整数索引
        self.bg_images = []  # 确保属性存在
        self.animating_gif = False
        self.start_requested = False

        # 初始化音频
        self.audio_enabled = init_audio()
        self.bg_music = None
        if self.audio_enabled:
            try:
                self.bg_music = pygame.mixer.Sound(asset_path("mp3", "wenever.mp3"))
                self.bg_music.play(loops=-1)  # 循环播放背景音乐
            except Exception as e:
                print("Background music failed to load:", e)

        # 加载资源
        self.load_images()
        self.setup_ui()

    def load_images(self):
        """加载所有图片资源"""
        try:
            self._load_main_images()
            self._load_button_image()
            self._load_gif()
        except Exception as e:
            print("Image resources failed to load; using placeholders:", e)
            self._setup_default_images()

    def _load_main_images(self):
        """加载背景图片"""
        self.bg_images = [
            Image.open(asset_path("bg_images", f"bg_{i}.jpg")).resize((1200, 800))
            for i in range(1, 4)
        ]

    def _load_button_image(self):
        """加载按钮图片"""
        btn_img = Image.open(asset_path("icons", "btn.jpg")).resize((200, 60))
        self.btn_image = ImageTk.PhotoImage(btn_img)

    def _load_gif(self):
        """加载GIF动画"""
        self.gif_frames = []
        gif = Image.open(asset_path("animations", "loading.gif"))
        for frame in ImageSequence.Iterator(gif):
            frame = frame.resize((300, 300)).convert("RGBA")
            self.gif_frames.append(ImageTk.PhotoImage(frame))

    def _setup_default_images(self):
        """设置默认图片"""
        default_bg = Image.new("RGB", (1200, 800), color="#1a1a1a")
        self.bg_images = [default_bg]
        # 创建默认按钮图像
        default_btn = Image.new("RGB", (200, 60), color="#333333")
        self.btn_image = ImageTk.PhotoImage(default_btn)
        self.gif_frames = []

    def setup_ui(self):
        """创建界面元素"""
        # 创建画布容器
        self.canvas = tk.Canvas(self.root, width=1200, height=800, highlightthickness=0)
        self.canvas.pack()

        # 背景图片标签 - 先创建空标签
        self.bg_image_label = self.canvas.create_image(0, 0, anchor="nw")

        # 背景图片轮播
        self.rotate_background()

        # 动态GIF显示
        self.gif_label = tk.Label(self.root, bg="black")
        self.gif_label.place(relx=0.5, rely=0.7, anchor="center")

        # 半透明遮罩层
        overlay = Image.new("RGBA", (1200, 800), (0, 0, 0, 128))
        self.overlay_img = ImageTk.PhotoImage(overlay)
        self.canvas.create_image(0, 0, image=self.overlay_img, anchor="nw")

        # 主标题
        title_font = load_tk_font(self.root, TITLE_FONT_CANDIDATES, 48, "bold")
        self.canvas.create_text(
            600, 150,
            text="战斗跳棋",
            font=title_font,
            fill="#ffd700",
            tags=["title"]
        )

        subtitle_font = load_tk_font(self.root, BODY_FONT_CANDIDATES, 24)

        # 创建文字阴影效果（轻微偏移）
        self.canvas.create_text(
            603, 213,  # 阴影位置（轻微偏移）
            text="点击按钮开始游戏",
            font=subtitle_font,
            fill="#000000",  # 黑色阴影
            tags=["subtitle_shadow"]
        )

        # 主文字（淡金色带微光效果）
        self.canvas.create_text(
            600, 210,  # 主位置
            text="点击按钮开始游戏",
            font=subtitle_font,
            fill="#ffec8b",  # 淡金色，比主标题稍浅
            tags=["subtitle"]
        )

        # 开始按钮
        start_btn = tk.Button(
            self.root,
            image=self.btn_image,
            command=self.on_start,
            relief="flat",
            bg="#333333",
            activebackground="#444444",
            cursor="hand2"
        )
        start_btn.place(relx=0.5, rely=0.5, anchor="center")
        self.start_btn = start_btn

        # 按钮悬停动画
        start_btn.bind("<Enter>", lambda e: start_btn.config(bg="#444444"))
        start_btn.bind("<Leave>", lambda e: start_btn.config(bg="#333333"))

        # 加载动态GIF
        self.animate_gif(0)

    def rotate_background(self):
        """背景图片轮播（每10秒切换）"""
        # 确保有可用的背景图片
        if not self.bg_images:
            # 没有图片时使用纯色背景
            self.canvas.configure(bg="#1a1a1a")
            return

        # 确保索引在有效范围内
        if self.current_image >= len(self.bg_images):
            self.current_image = 0

        # 获取并显示当前图片
        img = self.bg_images[self.current_image]
        self.bg_photo = ImageTk.PhotoImage(img)
        self.canvas.itemconfig(self.bg_image_label, image=self.bg_photo)

        # 更新索引
        self.current_image = (self.current_image + 1) % len(self.bg_images)

        # 安排下一次轮播
        self.root.after(3000, self.rotate_background)

    def animate_gif(self, frame_idx):
        """播放加载动画"""
        if not self.gif_frames:
            return

        if self.animating_gif:
            current_frame = frame_idx % len(self.gif_frames)
            self.gif_label.config(image=self.gif_frames[current_frame])
            self.root.after(50, self.animate_gif, frame_idx + 1)
        else:
            self.gif_label.config(image="")

    def on_start(self):
        """开始游戏按钮点击事件"""
        if self.animating_gif:
            return

        # 播放点击音效
        if self.audio_enabled:
            try:
                click_sound = pygame.mixer.Sound(asset_path("sfx", "otto.mp3"))
                click_sound.play()
            except Exception:
                pass

        # 显示加载动画
        self.animating_gif = True
        self.start_btn.config(state=tk.DISABLED)
        self.animate_gif(0)

        # 在主线程安排加载结束回调，避免从工作线程操作 Tk 控件
        self.loading_job = self.root.after(2000, self._finish_loading)

    def _finish_loading(self):
        self.animating_gif = False
        self.start_requested = True
        self.root.destroy()

    def run(self):
        self.root.mainloop()


class CheckerPiece:
    def __init__(self, center, color):
        self.center = center  # 棋子的中心位置
        self.color = [color, (0, 0, 0)]  # 棋子的颜色
        self.radius = 5  # 棋子的半径点击了
        self.index = 0
        self.clicked = False  # 标记棋子是否被
        self.can_shoot = True  # 新增射击能力标记
        self.hp = 3  # 添加血量属性

    def draw(self, screen):
        # 绘制棋子
        pygame.draw.circle(screen, (0, 0, 0), self.center, self.radius + 2)  # 绘制黑色的边框

        pygame.draw.circle(screen, self.color[self.index], self.center, self.radius)  # 绘制棋子
        # 绘制血条
        if self.hp > 0:
            bar_width = 20
            bar_height = 5
            x = self.center[0] - bar_width // 2
            y = self.center[1] - self.radius - 10
            # 背景条
            pygame.draw.rect(screen, (128, 128, 128), (x, y, bar_width, bar_height))
            # 当前血量
            current_width = (self.hp / 3) * bar_width
            health_color = (0, 255, 0) if self.hp > 1 else (255, 0, 0)
            pygame.draw.rect(screen, health_color, (x, y, current_width, bar_height))

    def is_clicked(self, pos):
        distance = math.sqrt((pos[0] - self.center[0]) ** 2 + (pos[1] - self.center[1]) ** 2)
        # 判断点击位置是否在棋子范围内
        # print(self.center)
        return distance < self.radius


    def handle_click(self):
        # 处理点击事件
        self.clicked = True
        # print(self.center)

class Bullet:
    def __init__(self, position, direction, step_distance, shooter, max_steps):
        self.position = list(position)  # 子弹的当前位置
        self.direction = direction      # 子弹的移动方向（单位向量）
        self.step_distance = step_distance              # 子弹每回合移动距离
        self.active = True              # 子弹是否有效
        self.shooter = shooter          # 发射子弹的棋子
        self.max_steps = max_steps  # 最大移动距离
        self.steps_taken = 0        # 已移动次数
        self.radius = 15 # 子弹半径
        self.color = shooter.color[0]

class CheckersBoard:
    def __init__(self):
        pygame.init()
        self.audio_enabled = pygame.mixer.get_init() is not None or init_audio()
        self.is_clicked = -1
        self.BOARDSIZE = 1000
        self.CEN = self.BOARDSIZE / 2
        self.EDGE = 30
        self.RADIUS = self.CEN - self.EDGE
        self.RATIO = 0.87
        self.HEIGHT = self.RADIUS / 2
        self.SIDE = self.HEIGHT / self.RATIO
        self.EACHHEIGHT = self.RADIUS / 8
        self.EACHWIDTH = self.SIDE / 8
        self.RA = 5
        self.current_turn = "RED"
        self.moves_left = 1  # 移动次数计数器
        self.selected_piece = None  # 选中棋子标记
        self.WHITE = (255, 255, 255)
        self.BLACK = (0, 0, 0)
        self.YELLOW = (255, 255, 0)

        self.BLUE = (0, 0, 255)
        self.RED = (255, 0, 0)

        self.POS1 = [
            (12, 0), (11, 1), (13, 1), (10, 2), (12, 2), (14, 2), (9, 3), (11, 3),
            (13, 3), (15, 3)
        ]
        self.POS2 = [
             (4, 6)
        ]
        self.POS3 = [
             (20, 6)
        ]
        self.POS4 = self.POS1 + self.POS2 + self.POS3 + [(x, y) for y in range(4, 13) for x in
                                                         range(8 - y + 4, 16 + y - 4 + 2, 2)] + [(x, y) for y in
                                                                                                 range(13, 18) for x in
                                                                                                 range(8 + y - 12,
                                                                                                       16 - y + 13, 2)]
        self.last_click_pos = None
        self.MAX_DISTANCE = 80  # 最大允许移动距离
        self.warning_message = ""
        self.warning_time = 0
        # print(self.POS4)
        self.screen = pygame.display.set_mode((self.BOARDSIZE, self.BOARDSIZE))
        pygame.display.set_caption('红方(玩家) vs 蓝方(AI)')
        self.pieces = []

        for row, col in self.POS2:
            center_xy = self.rcToXy((row, col))
            self.pieces.append(CheckerPiece(center_xy, self.RED))
        for row, col in self.POS3:
            center_xy = self.rcToXy((row, col))
            self.pieces.append(CheckerPiece(center_xy, self.BLUE))

        self.current_turn = "RED"  # 当前回合
        self.move_available = True  # 是否可移动
        self.font = load_game_font(36)  # 优先使用带中文的字体

        self.bullets = []  # 存储所有活跃的子弹
        #self.bullet_speed = 1  # 子弹移动速度（可调整）
        #self.bullet_max_distance = 300  # 新增子弹最大移动距离配置（可修改此值调整射程）
        self.bullet_step_distance = 30  # 每回合移动50像素
        self.bullet_max_steps = 20  # 最多移动6次
        self.victory_sound = None
        self.victory_sound_played = False  # 防止重复播放
        if self.audio_enabled:
            try:
                self.victory_sound = pygame.mixer.Sound(asset_path("mp3", "xuan.mp3"))
            except Exception as e:
                print("Victory sound failed to load:", e)
         # AI相关属性
        self.ai_thinking = False  # AI是否正在思考
        self.ai_move_delay = 1.0  # AI行动延迟（秒）
        self.ai_last_action_time = 0  # AI上次行动时间

    def switch_turn(self):
        """切换回合并重置射击能力"""
        self.current_turn = "BLUE" if self.current_turn == "RED" else "RED"
        self.moves_left = 1
        self.move_available = True
        self.selected_piece = None  # 新增：清除选中状态
        for piece in self.pieces:
            piece.can_shoot = True  # 重置所有棋子的射击能力
        for bullet in self.bullets[:]:
            if bullet.active:
                # 更新位置
                bullet.position[0] += bullet.direction[0] * bullet.step_distance
                bullet.position[1] += bullet.direction[1] * bullet.step_distance
                bullet.steps_taken += 1

                # 检查移动次数限制
                if bullet.steps_taken >= bullet.max_steps:
                    bullet.active = False

                # 边界检测
                if not (0 <= bullet.position[0] <= self.BOARDSIZE and
                        0 <= bullet.position[1] <= self.BOARDSIZE):
                    bullet.active = False
                else:
                    # 碰撞检测
                    for piece in self.pieces[:]:
                        if piece in self.pieces and piece != bullet.shooter:
                            distance = math.dist(bullet.position, piece.center)
                            if distance < (piece.radius + bullet.radius):  # 添加子弹半径
                                piece.hp -= 1
                                bullet.active = False
                                if piece.hp <= 0:
                                    self.pieces.remove(piece)
                                break  # 击中后跳出循环

            # 移除失效子弹
        self.bullets = [b for b in self.bullets if b.active]

    def draw_turn_info(self):
        """绘制回合信息"""
        text = self.font.render(
            f"{self.current_turn}'s Turn | Moves Left: {self.moves_left}",
            True, (0, 0, 0))
        self.screen.blit(text, text.get_rect(topright=(self.BOARDSIZE - 20, 20)))

        # 添加玩家/AI标识
        if self.current_turn == "RED":
            player_text = self.font.render("玩家回合", True, (255, 0, 0))
        else:
            player_text = self.font.render("AI回合", True, (0, 0, 255))
        self.screen.blit(player_text, (50, 20))

    def show_warning(self, message):
        self.warning_message = message
        self.warning_time = time.time()

    def draw_warning(self):
        if time.time() - self.warning_time < 2:
            text = self.font.render(self.warning_message, True, (255, 0, 0))
            self.screen.blit(text, (50, 75))
    def is_clicked_empty(self, pos, center):
        # 判断点击位置是否在棋子范围内
        center = self.rcToXy((center[0], center[1]))
        for i in self.pieces:
            if center == i.center:
                return False
        distance = math.sqrt((pos[0] - center[0]) ** 2 + (pos[1] - center[1]) ** 2)
        # print(pos, center)
        return distance < 5

    def check_game_over(self):
        red_exists = any(piece.color[0] == self.RED for piece in self.pieces)
        blue_exists = any(piece.color[0] == self.BLUE for piece in self.pieces)

        winner = None
        if not red_exists:
            winner = "BLUE"
        elif not blue_exists:
            winner = "RED"

        # 触发胜利音效
        if winner and not self.victory_sound_played and self.victory_sound:
            self.victory_sound.play()
            self.victory_sound_played = True

        return winner

    def rcToXy(self, rc):
        xy = [0, 0]
        xy[0] = (rc[0] - 12) * self.EACHWIDTH + self.CEN
        xy[1] = rc[1] * self.EACHHEIGHT + self.EDGE
        return xy

    def drawLine(self, start_rc, end_rc):
        start_xy = self.rcToXy(start_rc)
        end_xy = self.rcToXy(end_rc)
        pygame.draw.aaline(self.screen, self.BLACK, start_xy, end_xy, 1)

    # def drawPiece(self, center, color):
    #     # 在给定的中心点位置绘制一个带边框的棋子，颜色由color参数指定
    #     pygame.draw.circle(self.screen, (0, 0, 0), center, self.RA + 2)  # 绘制黑色的边框
    #     pygame.draw.circle(self.screen, color, center, self.RA)  # 绘制棋子
    #     self.is_clicked = False  # 添加一个属性来标记棋子是否被点击了

    def drawBoard(self):
        self.screen.fill(self.WHITE)

        tan = [
            [(self.CEN - self.SIDE / 2, self.EDGE + self.HEIGHT), (self.CEN + self.SIDE / 2, self.EDGE + self.HEIGHT),
             (self.CEN + self.SIDE, self.CEN),
             (self.CEN + self.SIDE / 2, self.BOARDSIZE - self.EDGE - self.HEIGHT),
             (self.CEN - self.SIDE / 2, self.BOARDSIZE - self.EDGE - self.HEIGHT), (self.CEN - self.SIDE, self.CEN)],
            [(self.CEN, self.EDGE), (self.CEN - self.SIDE / 2, self.EDGE + self.HEIGHT),
             (self.CEN + self.SIDE / 2, self.EDGE + self.HEIGHT)],
            [(self.CEN + self.SIDE * 3 / 2, self.EDGE + self.HEIGHT),
             (self.CEN + self.SIDE / 2, self.EDGE + self.HEIGHT), (self.CEN + self.SIDE, self.CEN)],
            [(self.CEN + self.SIDE * 3 / 2, self.BOARDSIZE - self.EDGE - self.HEIGHT), (self.CEN + self.SIDE, self.CEN),
             (self.CEN + self.SIDE / 2, self.BOARDSIZE - self.EDGE - self.HEIGHT)],
            [(self.CEN, self.BOARDSIZE - self.EDGE),
             (self.CEN + self.SIDE / 2, self.BOARDSIZE - self.EDGE - self.HEIGHT),
             (self.CEN - self.SIDE / 2, self.BOARDSIZE - self.EDGE - self.HEIGHT)],
            [(self.CEN - self.SIDE * 3 / 2, self.BOARDSIZE - self.EDGE - self.HEIGHT),
             (self.CEN - self.SIDE / 2, self.BOARDSIZE - self.EDGE - self.HEIGHT), (self.CEN - self.SIDE, self.CEN)],
            [(self.CEN - self.SIDE * 3 / 2, self.EDGE + self.HEIGHT), (self.CEN - self.SIDE, self.CEN),
             (self.CEN - self.SIDE / 2, self.EDGE + self.HEIGHT)]
        ]

        for i in range(0, 4):
            if i == 0:
                COLOR = self.YELLOW
                pygame.draw.polygon(self.screen, COLOR, tan[i], 0)
            else:

                if i == 2:
                    COLOR = self.BLUE
                elif i == 3:
                    COLOR = self.RED
                pygame.draw.polygon(self.screen, COLOR, tan[i], 0)
                pygame.draw.polygon(self.screen, COLOR, tan[i + 3], 0)

        start_rc = [12, 0]
        end_rc = [12, 0]
        for each in range(0, 4):
            self.drawLine(start_rc, end_rc)
            start_rc[0] -= 1
            start_rc[1] += 1
            end_rc[0] += 1
            end_rc[1] += 1

        start_rc = [0, 4]
        end_rc = [24, 4]
        for each in range(0, 5):
            self.drawLine(start_rc, end_rc)
            start_rc[0] += 1
            start_rc[1] += 1
            end_rc[0] -= 1
            end_rc[1] += 1

        start_rc = [4, 8]
        end_rc = [20, 8]
        for each in range(0, 5):
            self.drawLine(start_rc, end_rc)
            start_rc[0] -= 1
            start_rc[1] += 1
            end_rc[0] += 1
            end_rc[1] += 1

        start_rc = [9, 13]
        end_rc = [15, 13]
        for each in range(0, 4):
            self.drawLine(start_rc, end_rc)
            start_rc[0] += 1
            start_rc[1] += 1
            end_rc[0] -= 1
            end_rc[1] += 1

        start_rc = [24, 4]
        end_rc = [24, 4]
        for each in range(0, 5):
            self.drawLine(start_rc, end_rc)  # 行列变换
        start_rc[0] -= 2
        end_rc[0] -= 1
        end_rc[1] += 1

        start_rc = [12, 0]
        end_rc = [24, 12]
        for each in range(0, 5):
            self.drawLine(start_rc, end_rc)
            start_rc[0] -= 1
            start_rc[1] += 1
            end_rc[0] -= 2

        start_rc = [6, 4]
        end_rc = [15, 13]
        for each in range(0, 4):
            self.drawLine(start_rc, end_rc)
            start_rc[0] -= 2
            end_rc[0] -= 1
            end_rc[1] += 1

        start_rc = [3, 9]
        end_rc = [6, 12]
        for each in range(0, 4):
            self.drawLine(start_rc, end_rc)
            start_rc[0] -= 1
            start_rc[1] += 1
            end_rc[0] -= 2

        start_rc = [0, 4]
        end_rc = [0, 4]
        for each in range(0, 4):
            self.drawLine(start_rc, end_rc)
            start_rc[0] += 2
            end_rc[0] += 1
            end_rc[1] += 1

        start_rc = [0, 12]
        end_rc = [12, 0]
        for each in range(0, 4):
            self.drawLine(start_rc, end_rc)
            start_rc[0] += 2
            end_rc[0] += 1
            end_rc[1] += 1

        start_rc = [21, 7]
        end_rc = [18, 4]
        for each in range(0, 4):
            self.drawLine(start_rc, end_rc)
            start_rc[0] += 1
            start_rc[1] -= 1
            end_rc[0] += 2

        start_rc = [8, 12]
        end_rc = [16, 4]
        for each in range(0, 5):
            self.drawLine(start_rc, end_rc)
            start_rc[0] += 1
            start_rc[1] += 1
            end_rc[0] += 2

        start_rc = [21, 9]
        end_rc = [18, 12]
        for each in range(0, 4):
            self.drawLine(start_rc, end_rc)
            start_rc[0] += 1
            start_rc[1] += 1
            end_rc[0] += 2

        # 画棋子

        for piece in self.pieces:
            piece.draw(self.screen)
        #pygame.display.flip()
        # 绘制子弹
        for bullet in self.bullets:
            if bullet.active:
                pygame.draw.circle(self.screen, bullet.color,
                                   (int(bullet.position[0]), int(bullet.position[1])),
                                   bullet.radius)  # 使用属性值

    def ai_think(self):
        """AI思考决策过程"""

        # 获取所有蓝色棋子（AI控制的）
        blue_pieces = [p for p in self.pieces if p.color[0] == self.BLUE]
        if not blue_pieces:
            return

        # 选择血量最高的棋子
        selected_piece = max(blue_pieces, key=lambda p: p.hp)

        # 找到最近的玩家棋子
        red_pieces = [p for p in self.pieces if p.color[0] == self.RED]
        if red_pieces:
            target_piece = min(red_pieces, key=lambda p: math.dist(selected_piece.center, p.center))
        else:
            # 没有玩家棋子，随机选择位置
            target_piece = None

        # 移动决策：向玩家棋子移动
        if target_piece:
            # 找到离玩家最近的可移动位置
            best_pos = None
            min_distance = float('inf')

            for pos in self.POS4:
                target_xy = self.rcToXy(pos)

                # 检查位置是否被占用
                occupied = any(math.dist(target_xy, p.center) < self.RA * 2 for p in self.pieces)
                if occupied:
                    continue

                # 检查移动距离是否合法（从当前棋子位置到目标位置）
                move_distance = math.dist(selected_piece.center, target_xy)
                if move_distance > self.MAX_DISTANCE:
                    continue  # 跳过超过移动距离的位置

                distance_to_target = math.dist(target_xy, target_piece.center)
                if distance_to_target < min_distance:
                    min_distance = distance_to_target
                    best_pos = target_xy

            # 执行移动
            if best_pos:
                selected_piece.center = best_pos
                self.moves_left = 0
                self.show_warning("The AI moved the chess piece")

        # 射击决策
        if target_piece and selected_piece.can_shoot:
            # 计算射击方向
            dx = target_piece.center[0] - selected_piece.center[0]
            dy = target_piece.center[1] - selected_piece.center[1]
            distance = math.hypot(dx, dy)

            if distance > 0:
                direction = (dx / distance, dy / distance)
                # 调整初始位置到棋子边缘
                start_x = selected_piece.center[0] + direction[0] * selected_piece.radius
                start_y = selected_piece.center[1] + direction[1] * selected_piece.radius
                # 创建子弹
                self.bullets.append(Bullet(
                    (start_x, start_y),
                    direction,
                    self.bullet_step_distance,
                    selected_piece,
                    self.bullet_max_steps
                ))
                selected_piece.can_shoot = False
                self.show_warning("The AI carried out a shooting")

        # 切换回合
        self.switch_turn()

    def ai_play(self):
        """AI执行回合"""
        if not self.ai_thinking:
            self.ai_thinking = True
            # 添加延迟，让玩家看到AI思考
            time.sleep(self.ai_move_delay)
            self.ai_think()
            self.ai_thinking = False

    def main(self):
        running = True
        clock = pygame.time.Clock()

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        pos = pygame.mouse.get_pos()
                        if self.moves_left > 0:  # 检查是否有移动次数
                            if not self.selected_piece:
                                # 选择棋子逻辑
                                for i, piece in enumerate(self.pieces):
                                    if piece.is_clicked(pos):
                                        if (self.current_turn == "RED" and piece.color[0] == self.RED) or \
                                                (self.current_turn == "BLUE" and piece.color[0] == self.BLUE):
                                            self.selected_piece = piece
                                            piece.index = 1  # 高亮选中
                                        else:
                                            self.show_warning("Please select your own chess piece!")
                            else:
                                # 移动棋子逻辑
                                valid_move = False
                                for center in self.POS4:
                                    target_xy = self.rcToXy(center)
                                    if math.dist(pos, target_xy) < self.RA:
                                        # 移动距离检查
                                        if math.dist(self.selected_piece.center, target_xy) <= self.MAX_DISTANCE:
                                            # 检查位置是否被占用
                                            occupied = any(math.dist(target_xy, p.center) < self.RA * 2
                                                           for p in self.pieces if p != self.selected_piece)
                                            if not occupied:
                                                self.selected_piece.center = target_xy
                                                self.moves_left -= 1  # 减少移动次数
                                                valid_move = True
                                                self.selected_piece.index = 0
                                                self.selected_piece = None
                                                break

                                if valid_move:
                                    if self.moves_left == 0:
                                        self.show_warning("Moves exhausted.Press space to end the turn.")
                                else:
                                    self.show_warning("Illegal move!")
                                    self.selected_piece.index = 0
                                    self.selected_piece = None

                    if event.button == 3 and self.selected_piece:  # 右键点击
                        if self.selected_piece.can_shoot:
                            # 计算射击方向
                            mouse_pos = pygame.mouse.get_pos()
                            dx = mouse_pos[0] - self.selected_piece.center[0]
                            dy = mouse_pos[1] - self.selected_piece.center[1]
                            distance = math.hypot(dx, dy)

                            if distance > 0:
                                direction = (dx / distance, dy / distance)
                                # 调整初始位置到棋子边缘
                                start_x = self.selected_piece.center[0] + direction[0] * self.selected_piece.radius
                                start_y = self.selected_piece.center[1] + direction[1] * self.selected_piece.radius
                                # 创建子弹
                                self.bullets.append(Bullet(
                                    (start_x, start_y),
                                    direction,
                                    self.bullet_step_distance,
                                    self.selected_piece,
                                    self.bullet_max_steps  # 传入配置参数
                                ))
                                self.selected_piece.can_shoot = False
                                self.show_warning("Shooting completed!")
                        else:
                            self.show_warning("This chess piece has already fired this round!")





                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        if self.current_turn == "RED" and self.moves_left <= 0:
                            self.switch_turn()
                            self.show_warning(f"Switch to the AI round")
                        elif self.current_turn == "BLUE":
                            self.show_warning("It's now the AI's turn.Please wait.")
            # AI回合逻辑
            if self.current_turn == "BLUE" and not self.ai_thinking:
                # 在新线程中运行AI
                threading.Thread(target=self.ai_play, daemon=True).start()

            # 绘制棋盘和回合信息
            self.drawBoard()
            self.draw_turn_info()
            self.draw_warning()


            # 检查游戏结束
            if winner := self.check_game_over():
                text = self.font.render(f"{winner} 胜利！", True,
                                    (0, 0, 255) if winner == "BLUE" else (255, 0, 0))
                self.screen.blit(text, (self.BOARDSIZE // 2 - 100, self.BOARDSIZE // 2 - 20))
                pygame.display.flip()
                pygame.time.wait(3000)  # 保持胜利显示3秒
                running = False

            pygame.display.flip()
            clock.tick(30)  # 限制帧率

        if self.victory_sound:
            self.victory_sound.stop()
        pygame.quit()


def main():
    """Show the launcher, then start the game only if the player pressed Start."""
    launcher = EnhancedStartWindow()
    launcher.run()

    if not launcher.start_requested:
        pygame.quit()
        return

    game = CheckersBoard()
    game.main()


if __name__ == "__main__":
    main()

