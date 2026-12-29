# NEON PONG - פונג לשני שחקנים
# כל שחקן הוא נקודה שזזה כמו ב-Snake, והשובל שמאחוריה הוא המחבט.
# כדור ירוק: מחזירים ומבקיעים. כדור אדום: סכנה, אסור לגעת.
import math
import random
import time
import tkinter as tk

WIDTH, HEIGHT = 1000, 640
TOP = 80                  # הקיר העליון, מתחת לתוצאה
CELL = 20                 # פונים רק על קווי הרשת
WIN_SCORE = 10            # הראשון שמגיע לתוצאה הזו מנצח
TEMPO_STEP = 0.07         # כל נקודה, של כל שחקן, מאיצה את כל המשחק ב-7%
RALLY_SPEED_UP = 1.04     # הכדור הירוק מאיץ גם בכל מסירה
MAX_ANGLE = math.radians(50)
BALL_R = 9
TRAIL_R = 5               # חצי מעובי השובל
HEAD_R = 9                # הנקודה שבראש השובל, קצת יותר גדולה ממנו

LEFT, RIGHT = 0, 1        # תכלת משמאל, כתום מימין
TEAMS = [{"name": "CYAN", "color": "#35d6ff"}, {"name": "ORANGE", "color": "#ff9a1a"}]
# האזור שבו כל שחקן יכול לזוז: x מינימלי, x מקסימלי
ZONES = [(40, 440), (560, 960)]
Y_MIN, Y_MAX = TOP + CELL, HEIGHT - CELL
HOME_X = [100, 900]

GREEN, RED = "#39ff6a", "#ff1f3d"
WHITE, GRAY, DARK = "#eaf6ff", "#6f8699", "#03070c"
FONT = "Bahnschrift"

DIRS = {"Up": (0, -1), "Down": (0, 1), "Left": (-1, 0), "Right": (1, 0)}
# לפי מיקום המקש, כדי ש-WASD יעבוד גם כשהמקלדת בעברית
WASD = {87: "Up", 65: "Left", 83: "Down", 68: "Right"}

# המהירויות בפיקסלים לשנייה, הזמנים בשניות. trail: אורך השובל.
# ai_error: כמה המחשב מפספס בכיוון. dodge: הסיכוי שהוא יתחמק מכדור אדום.
LEVELS = [
    {"name": "EASY", "ball": 270, "max_ball": 440, "speed": 350, "trail": 200, "ai_error": 95,
     "dodge": 0.7, "red_every": (6, 10), "burst_every": (16, 23), "burst": (3, 2)},
    {"name": "MEDIUM", "ball": 330, "max_ball": 540, "speed": 410, "trail": 170, "ai_error": 72,
     "dodge": 0.85, "red_every": (4, 7), "burst_every": (12, 18), "burst": (4, 4)},
    {"name": "HARD", "ball": 390, "max_ball": 650, "speed": 480, "trail": 140, "ai_error": 50,
     "dodge": 0.95, "red_every": (2.5, 5), "burst_every": (9, 14), "burst": (5, 6)},
]


# ---------- לוגיקת המשחק ----------

class Ball:
    def __init__(self, color, speed, direction, delay=0.0):
        angle = random.uniform(-0.6, 0.6)
        self.color = color
        self.x = WIDTH / 2
        self.y = random.uniform(TOP + 80, HEIGHT - 80)
        self.vx = math.cos(angle) * speed * direction
        self.vy = math.sin(angle) * speed
        self.delay = delay                    # כמה זמן הכדור ממתין לפני שהוא זז


class Snake:
    def __init__(self, side, level):
        self.side = side
        self.speed, self.length = level["speed"], level["trail"]
        self.x, self.y = HOME_X[side], 340
        self.dir = (0, -1)
        self.queue = []                       # פניות שמחכות לקו הרשת הבא
        self.to_grid = 0.0                    # המרחק עד קו הרשת הבא
        self.corners = [(self.x, self.y + self.length)]   # פינות השובל, מהחדשה לישנה

    def steer(self, new):
        last = self.queue[-1] if self.queue else self.dir
        if new == last or len(self.queue) > 3:
            return
        if new[0] == -last[0] and new[1] == -last[1]:
            # אין היפוך במקום: פרסה של שתי פניות ישרות
            self.queue.append(self.side_step(last))
        self.queue.append(new)

    def side_step(self, direction):
        if direction[0]:
            return (0, 1) if self.y < (Y_MIN + Y_MAX) / 2 else (0, -1)
        toward_center = 1 if self.side == LEFT else -1
        far_from_home = (self.x - HOME_X[self.side]) * toward_center >= CELL
        return (-toward_center if far_from_home else toward_center, 0)

    def blocked(self):
        low, high = ZONES[self.side]
        x, y = self.x + self.dir[0] * CELL, self.y + self.dir[1] * CELL
        return not (low <= x <= high and Y_MIN <= y <= Y_MAX)

    def move(self, distance):
        while distance > 0:
            if self.to_grid <= 1e-6:
                self.x, self.y = round(self.x / CELL) * CELL, round(self.y / CELL) * CELL
                if self.queue:
                    self.dir = self.queue.pop(0)
                    self.corners.insert(0, (self.x, self.y))
                if self.blocked():
                    if self.queue:
                        continue
                    break                     # עוצרים ליד הקיר עד הפנייה הבאה
                self.to_grid = CELL
            step = min(distance, self.to_grid)
            self.x += self.dir[0] * step
            self.y += self.dir[1] * step
            self.to_grid -= step
            distance -= step
        self.trim()

    def trim(self):
        left = self.length
        x, y = self.x, self.y
        for i, (cx, cy) in enumerate(self.corners):
            part = abs(cx - x) + abs(cy - y)
            if part >= left:
                k = left / part
                self.corners[i:] = [(x + (cx - x) * k, y + (cy - y) * k)]
                return
            left -= part
            x, y = cx, cy

    def path(self):
        return [(self.x, self.y)] + self.corners

    def hit(self, x, y):
        """None אם אין מגע. אחרת מ-1- עד 1: באיזה חלק פגעו, וזה קובע את הזווית."""
        if math.hypot(x - self.x, y - self.y) < HEAD_R + BALL_R:
            return (y - self.y) / (HEAD_R + BALL_R)
        pad = TRAIL_R + BALL_R
        points = self.path()
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            if (min(x1, x2) - pad < x < max(x1, x2) + pad
                    and min(y1, y2) - pad < y < max(y1, y2) + pad):
                if abs(y1 - y2) < 1:          # קטע אופקי מעיף את הכדור הצידה ממנו
                    return 0.7 if y > y1 else -0.7
                return (y - (y1 + y2) / 2) / (abs(y1 - y2) / 2 + pad)
        return None


class Game:
    def __init__(self, level, computer=False):
        self.level = level
        self.computer = computer              # האם המחשב נוהג בתכלת
        self.score = [0, 0]                   # [תכלת, כתום]
        self.snakes = [Snake(LEFT, level), Snake(RIGHT, level)]
        self.balls = []
        self.sparks = []                      # [x, y, vx, vy, זמן שנותר, צבע]
        self.flash = [0.0, 0.0]               # הבזק של השער שהובקע
        self.winner = None
        self.message, self.message_color, self.message_time = "", WHITE, 0.0
        self.red_timer = random.uniform(*level["red_every"])
        self.burst_timer = random.uniform(*level["burst_every"])
        self.ai_ball, self.ai_offset, self.ai_dodges = None, 0.0, True
        self.add_ball(GREEN, random.choice((-1, 1)), delay=1.2)

    @property
    def tempo(self):
        return 1 + TEMPO_STEP * sum(self.score)

    def add_ball(self, color, direction, delay=0.0):
        speed = self.level["ball"] * (0.8 if color == RED else 1)
        self.balls.append(Ball(color, speed, direction, delay))

    def say(self, text, color=WHITE):
        self.message, self.message_color, self.message_time = text, color, 1.5

    def update(self, dt):
        self.message_time = max(0.0, self.message_time - dt)
        self.flash = [max(0.0, f - dt) for f in self.flash]
        for s in self.sparks:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
        self.sparks = [s for s in self.sparks if s[4] > 0]
        # צעדים קטנים, כדי שכדור מהיר לא ידלג מעל השובל
        steps = max(1, math.ceil(dt * self.tempo * 120))
        dt = dt * self.tempo / steps
        for _ in range(steps):
            if self.winner is None:
                self.step(dt)

    def step(self, dt):
        if self.computer:
            self.drive_computer(LEFT)
        for snake in self.snakes:
            snake.move(snake.speed * dt)
        self.spawn(dt)
        for ball in self.balls[:]:
            self.move_ball(ball, dt)
            if self.winner is not None:
                return
        # תמיד יש לפחות כדור ירוק אחד במשחק
        if not any(b.color == GREEN for b in self.balls):
            self.add_ball(GREEN, random.choice((-1, 1)), delay=0.9)

    def spawn(self, dt):
        self.red_timer -= dt
        if self.red_timer <= 0:
            self.red_timer = random.uniform(*self.level["red_every"])
            self.add_ball(RED, random.choice((-1, 1)), delay=0.5)
        self.burst_timer -= dt
        if self.burst_timer <= 0:
            self.burst_timer = random.uniform(*self.level["burst_every"])
            self.say("MULTIBALL")
            greens, reds = self.level["burst"]
            colors = [GREEN] * greens + [RED] * reds
            random.shuffle(colors)
            side = random.choice((-1, 1))
            for i, color in enumerate(colors):
                # הכדורים יוצאים בזה אחר זה, לסירוגין לכל צד
                self.add_ball(color, side if i % 2 else -side, delay=0.8 + i * 0.45)

    def drive_computer(self, side):
        snake = self.snakes[side]
        if snake.queue:
            return
        sign = -1 if side == LEFT else 1
        half = snake.length / 2
        coming = [b for b in self.balls if b.vx * sign > 0 and b.delay <= 0
                  and (b.x - snake.x) * sign < 0]
        target = (Y_MIN + Y_MAX) / 2
        if coming:
            ball = min(coming, key=lambda b: (snake.x - b.x) / b.vx)
            if (ball, ball.vx) != self.ai_ball:
                self.ai_ball = (ball, ball.vx)
                self.ai_offset = random.uniform(-1, 1) * self.level["ai_error"]
                self.ai_dodges = random.random() < self.level["dodge"]
            y = self.predict_y(ball, snake.x)
            if ball.color == GREEN:
                target = y + self.ai_offset
            elif self.ai_dodges:
                gap = snake.length * 0.75 + 40
                target = y - gap if y > (Y_MIN + Y_MAX) / 2 else y + gap
        dy = snake.dir[1] or 1
        middle = snake.y - dy * half
        # פונים עוד לפני שהאמצע מגיע ליעד, אחרת נפתח חור בשובל בזמן הפרסה
        if (middle - target) * dy > -half / 2:
            snake.steer((0, -dy))

    @staticmethod
    def predict_y(ball, x):
        """הגובה שבו הכדור יגיע ל-x, כולל קפיצות מהקירות."""
        low, high = TOP + BALL_R, HEIGHT - BALL_R
        y = ball.y + ball.vy * (x - ball.x) / ball.vx - low
        y %= 2 * (high - low)
        return low + min(y, 2 * (high - low) - y)

    def move_ball(self, ball, dt):
        if ball.delay > 0:
            ball.delay -= dt
            return
        ball.x += ball.vx * dt
        ball.y += ball.vy * dt
        if ball.y < TOP + BALL_R:
            ball.y, ball.vy = TOP + BALL_R, abs(ball.vy)
        elif ball.y > HEIGHT - BALL_R:
            ball.y, ball.vy = HEIGHT - BALL_R, -abs(ball.vy)

        # רק כדור שטס לעבר השער של השחקן פוגע בשובל שלו
        side = LEFT if ball.vx < 0 else RIGHT
        hit = self.snakes[side].hit(ball.x, ball.y)
        if hit is not None:
            self.add_sparks(ball.x, ball.y, ball.color)
            if ball.color == RED:
                self.balls.remove(ball)
                self.say(TEAMS[side]["name"] + " HIT RED", RED)
                self.point(1 - side)
            else:
                self.bounce(ball, side, hit)
        elif not -BALL_R < ball.x < WIDTH + BALL_R:
            self.balls.remove(ball)
            if ball.color == GREEN:
                self.add_sparks(ball.x, ball.y, TEAMS[1 - side]["color"], 30)
                self.point(1 - side)

    def bounce(self, ball, side, hit):
        # ככל שפוגעים קרוב יותר לקצה השובל, הזווית חדה יותר
        speed = min(math.hypot(ball.vx, ball.vy) * RALLY_SPEED_UP, self.level["max_ball"])
        ball.vx = math.cos(hit * MAX_ANGLE) * speed * (1 if side == LEFT else -1)
        ball.vy = math.sin(hit * MAX_ANGLE) * speed

    def add_sparks(self, x, y, color, count=12):
        for _ in range(count):
            angle, speed = random.uniform(0, math.tau), random.uniform(60, 320)
            self.sparks.append([x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                                random.uniform(0.2, 0.5), color])

    def point(self, side):
        self.score[side] += 1
        self.flash[1 - side] = 0.5
        if self.score[side] >= WIN_SCORE:
            self.winner = side


# ---------- חלון ותצוגה ----------

def mix(a, b, k):
    """צבע בין a ל-b. k=0 מחזיר את a ו-k=1 את b."""
    pairs = ((int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{round(p + (q - p) * k):02x}" for p, q in pairs)


class App:
    def __init__(self, root):
        self.root = root
        root.title("NEON PONG")
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=DARK, highlightthickness=0)
        self.canvas.pack()
        self.state = "menu"                   # menu / play / pause / over
        self.choice = 1
        self.players = 1                      # 1: מול המחשב, 2: בזוג
        self.game = None
        self.held = set()
        root.bind("<KeyPress>", self.key_down)
        root.bind("<KeyRelease>", self.key_up)
        root.bind("<FocusOut>", self.lost_focus)
        self.canvas.bind("<Button-1>", self.click)
        self.last = time.perf_counter()
        self.tick()

    # --- מקשים ---

    def key_down(self, event):
        first_press = event.keycode not in self.held   # מתעלמים מחזרה אוטומטית
        self.held.add(event.keycode)
        if not first_press:
            return
        wasd = WASD.get(event.keycode)
        key = wasd or event.keysym
        if key == "Escape":
            if self.state == "menu":
                self.root.destroy()
            else:
                self.state = "menu"
        elif self.state == "menu":
            if key in ("Up", "Down"):
                self.choice = (self.choice + DIRS[key][1]) % len(LEVELS)
            elif key in ("Left", "Right"):
                self.players = 3 - self.players
            elif key in ("1", "2", "3"):
                self.start(int(key) - 1)
            elif key in ("space", "Return"):
                self.start(self.choice)
        elif key == "space":
            if self.state == "over":
                self.start(self.choice)
            else:
                self.state = "pause" if self.state == "play" else "play"
        elif self.state == "play" and key in DIRS:
            # מול המחשב, גם WASD נוהג בכתום
            side = LEFT if wasd and self.players == 2 else RIGHT
            self.game.snakes[side].steer(DIRS[key])

    def key_up(self, event):
        self.held.discard(event.keycode)

    def lost_focus(self, event):
        self.held.clear()
        if self.state == "play":
            self.state = "pause"

    def click(self, event):
        if self.state != "menu":
            return
        if abs(event.y - 200) < 22:
            self.players = 1 if event.x < WIDTH / 2 else 2
        for i in range(len(LEVELS)):
            if abs(event.y - self.menu_y(i)) < 22:
                self.start(i)

    def start(self, level_index):
        self.choice = level_index
        self.game = Game(LEVELS[level_index], computer=self.players == 1)
        self.state = "play"

    def tick(self):
        now = time.perf_counter()
        dt = min(now - self.last, 0.04)       # אחרי תקיעה לא קופצים קדימה
        self.last = now
        if self.state == "play":
            self.game.update(dt)
            if self.game.winner is not None:
                self.state = "over"
        self.draw()
        self.root.after(12, self.tick)

    # --- ציור ניאון ---

    def text(self, x, y, text, size, color=WHITE):
        self.canvas.create_text(x, y, text=text, fill=color, font=(FONT, -round(size * 1.3), "bold"))   # מינוס: גודל בפיקסלים

    def glow_text(self, x, y, text, size, color):
        for d, k in ((4, 0.12), (2, 0.3)):
            for dx, dy in ((-d, 0), (d, 0), (0, -d), (0, d)):
                self.text(x + dx, y + dy, text, size, mix(DARK, color, k))
        self.text(x, y, text, size, mix(color, WHITE, 0.35))

    def glow_line(self, points, color, size=1.0):
        # Tk לא תומך בשקיפות, אז ההילה בנויה משכבות שהולכות ומתבהרות
        flat = [v for point in points for v in point]
        for width, k in ((26, 0.10), (17, 0.24), (10, 0.6)):
            self.canvas.create_line(*flat, fill=mix(DARK, color, k), width=width * size,
                                    capstyle="round", joinstyle="round")
        self.canvas.create_line(*flat, fill=mix(color, WHITE, 0.45), width=4 * size,
                                capstyle="round", joinstyle="round")

    def oval(self, x, y, r, fill="", outline="", width=1):
        self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline=outline, width=width)

    def draw_head(self, x, y, color, size=1.0):
        for r, k in ((HEAD_R + 9, 0.14), (HEAD_R + 4, 0.4)):
            self.oval(x, y, r * size, fill=mix(DARK, color, k))
        self.oval(x, y, HEAD_R * size, fill=mix(color, WHITE, 0.45))

    def draw_ball(self, x, y, color):
        pulse = 0
        if color == RED:                      # האדום פועם, כדי שלא יתבלבלו עם הכתום
            pulse = 3 + 3 * math.sin(time.perf_counter() * 12)
        for r, k in ((BALL_R + 9 + pulse, 0.14), (BALL_R + 4 + pulse / 2, 0.35)):
            self.oval(x, y, r, fill=mix(DARK, color, k))
        self.oval(x, y, BALL_R, fill=color)
        if color == RED:
            for d in (-1, 1):
                self.canvas.create_line(x - 4, y - 4 * d, x + 4, y + 4 * d, fill=DARK, width=3)
        else:
            self.oval(x, y, 4, fill=WHITE)

    # --- מסכים ---

    def draw(self):
        self.canvas.delete("all")
        if self.state == "menu":
            self.draw_menu()
            return
        self.draw_game()
        if self.state == "pause":
            self.draw_box("PAUSED", WHITE, "RESUME")
        elif self.state == "over":
            team = TEAMS[self.game.winner]
            self.draw_box(team["name"] + " WINS", team["color"], "PLAY AGAIN")
        elif self.game.message_time > 0:
            self.glow_text(WIDTH / 2, TOP + 40, self.game.message, 26, self.game.message_color)

    def draw_box(self, title, color, space_action):
        mid = WIDTH / 2
        box = [(mid - 250, 260), (mid + 250, 260), (mid + 250, 440), (mid - 250, 440), (mid - 250, 260)]
        self.canvas.create_rectangle(*box[0], *box[2], fill=DARK, outline="")
        self.glow_line(box, color, 0.6)
        self.glow_text(mid, 320, title, 42, color)
        self.key_hint(mid - 100, 385, "SPACE", space_action)
        self.key_hint(mid + 100, 385, "ESC", "MENU")

    def key_hint(self, x, y, key, action, color=WHITE):
        self.text(x, y, key, 16, color)
        self.text(x, y + 25, action, 12, GRAY)

    @staticmethod
    def menu_y(i):
        return 268 + i * 46

    def draw_menu(self):
        mid, horizon = WIDTH / 2, 420
        cyan, orange = TEAMS[LEFT]["color"], TEAMS[RIGHT]["color"]
        line = mix(DARK, cyan, 0.16)
        for i in range(-14, 15):              # רצפת רשת בפרספקטיבה
            self.canvas.create_line(mid + i * 45, horizon, mid + i * 190, HEIGHT, fill=line)
        for i in range(9):
            y = horizon + (HEIGHT - horizon) * (i / 8) ** 2
            self.canvas.create_line(0, y, WIDTH, y, fill=line)

        self.glow_text(mid - 150, 95, "NEON", 68, cyan)
        self.glow_text(mid + 150, 95, "PONG", 68, orange)
        for x, side in ((190, LEFT), (WIDTH - 190, RIGHT)):
            edge, way = (0, 1) if side == LEFT else (WIDTH, -1)
            self.glow_line([(edge, 325), (x, 325)], TEAMS[side]["color"], 1.6)
            self.draw_head(x, 325, TEAMS[side]["color"], 1.6)

        for count, x, label in ((1, mid - 105, "VS COMPUTER"), (2, mid + 105, "2 PLAYERS")):
            self.text(x, 200, label, 18, WHITE if self.players == count else mix(DARK, GRAY, 0.7))
            if self.players == count:
                self.glow_line([(x - 72, 222), (x + 72, 222)], WHITE, 0.4)
        for i, level in enumerate(LEVELS):
            if i == self.choice:
                self.glow_text(mid, self.menu_y(i), level["name"], 26, WHITE)
            else:
                self.text(mid, self.menu_y(i), level["name"], 24, GRAY)

        self.draw_ball(mid - 175, 440, GREEN)
        self.text(mid + 15, 440, "RETURN IT AND SCORE", 16, GREEN)
        self.draw_ball(mid - 175, 478, RED)
        self.text(mid + 15, 478, "DANGER, DO NOT TOUCH", 16, RED)
        self.text(mid, 520, f"FIRST TO {WIN_SCORE} WINS.  EVERY POINT SPEEDS UP THE GAME.", 14)
        solo = self.players == 1
        self.key_hint(130, 580, "COMPUTER" if solo else "W A S D", "CYAN", cyan)
        self.key_hint(mid - 90, 580, "SPACE", "START / PAUSE")
        self.key_hint(mid + 90, 580, "ESC", "QUIT")
        self.key_hint(WIDTH - 130, 580, "ARROWS", "ORANGE", orange)

    def draw_game(self):
        game, mid = self.game, WIDTH / 2
        for side, team in enumerate(TEAMS):   # הרצפה של כל קבוצה בגוון שלה
            line = mix(DARK, team["color"], 0.10)
            start = 0 if side == LEFT else mid
            for x in range(0, WIDTH // 2 + 1, CELL * 2):
                self.canvas.create_line(start + x, TOP, start + x, HEIGHT, fill=line)
            for y in range(TOP, HEIGHT, CELL * 2):
                self.canvas.create_line(start, y, start + mid, y, fill=line)
            goal = 3 if side == LEFT else WIDTH - 3
            self.glow_line([(goal, TOP), (goal, HEIGHT)], team["color"], 0.5 + game.flash[side] * 5)
        self.canvas.create_line(mid, TOP, mid, HEIGHT, fill=GRAY, width=2, dash=(10, 10))

        for snake, team in zip(game.snakes, TEAMS):
            self.glow_line(snake.path(), team["color"])
        for snake, team in zip(game.snakes, TEAMS):
            self.draw_head(snake.x, snake.y, team["color"])
        for ball in game.balls:
            if ball.delay > 0.5:              # הכדור מופיע רק רגע לפני שהוא יוצא
                continue
            if ball.delay <= 0:
                self.canvas.create_line(ball.x - ball.vx * 0.09, ball.y - ball.vy * 0.09, ball.x, ball.y,
                                        fill=mix(DARK, ball.color, 0.4), width=6, capstyle="round")
            self.draw_ball(ball.x, ball.y, ball.color)
        for x, y, vx, vy, left, color in game.sparks:
            self.canvas.create_line(x, y, x - vx * 0.04, y - vy * 0.04,
                                    fill=mix(DARK, color, min(1, left * 3)), width=2)

        # שורת התוצאה מכסה כל מה שגלש מעל הזירה
        self.canvas.create_rectangle(0, 0, WIDTH, TOP - 2, fill=DARK, outline="")
        self.canvas.create_line(0, TOP - 2, WIDTH, TOP - 2, fill=GRAY, width=2)
        for side, x, way in ((LEFT, 0, 1), (RIGHT, WIDTH, -1)):
            team = TEAMS[side]
            name = "COMPUTER" if side == LEFT and game.computer else team["name"]
            self.text(x + 110 * way, 38, name, 20, team["color"])
            self.glow_text(mid - 130 * way, 38, str(game.score[side]), 42, team["color"])
        self.text(mid, 28, "SPEED", 11, GRAY)
        self.text(mid, 50, f"x{game.tempo:.2f}", 18)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
