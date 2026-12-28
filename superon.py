# SUPERON - פתק משימות שעוזר להתחיל
import json
import os
import random
import re
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

FOLDER = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(FOLDER, "superon_data.json")
OLD_FILE = os.path.join(FOLDER, "tasks.txt")

BG = "light yellow"
WORK_MINUTES = 25
BREAK_MINUTES = 5
DAYS = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת"]
TIPS = {
    "קריאה": ["קרא רק כותרות, וכתוב שאלה אחת", "קרא רק את הפסקה הראשונה"],
    "כתיבה": ["כתוב שלושה משפטים גרועים. אחר כך מתקנים", "כתוב רק ראשי פרקים"],
    "סטודיו": ["שרבט שלוש סקיצות, דקה לכל אחת", "פתח את הקובץ וסדר שכבה אחת"],
    "מחקר": ["מצא דוגמה אחת שמעניינת אותך ושמור אותה", "כתוב מה בדיוק אתה מחפש"],
    "מבחן": ["כתוב מהזיכרון מה אתה כבר יודע", "פתור שאלה אחת בלבד"],
    "אחר": ["מה הדבר הכי קטן שאפשר לעשות עכשיו?", "רק תפתח את מה שצריך"],
}
BREAK_TIPS = ["קום ושתה מים", "תתמתח קצת", "תסתכל רחוק מהמסך"]


# ---------- נתונים ----------

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    data = {"courses": [{"name": "קורס " + str(i), "day": "", "time": ""} for i in range(1, 6)],
            "tasks": []}
    # ייבוא המשימות מהגרסה הקודמת
    if os.path.exists(OLD_FILE):
        with open(OLD_FILE, encoding="utf-8") as f:
            for line in f.read().splitlines():
                if "|" in line:
                    level, name = line.split("|", 1)
                    data["tasks"].append(new_task(name, data["courses"][0]["name"], "אחר", int(level), 4, ""))
    return data


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def new_task(name, course, kind, importance, complexity, due):
    return {"name": name, "course": course, "kind": kind, "importance": importance,
            "complexity": complexity, "due": due, "done": ""}


def fix_time(text):
    parts = re.findall(r"\d+", text)
    if len(parts) == 1 and len(parts[0]) > 2:
        parts = [parts[0][:-2], parts[0][-2:]]
    if not parts:
        return ""
    hour = int(parts[0])
    minute = int(parts[1]) if len(parts) > 1 else 0
    if hour > 23 or minute > 59:
        return text.strip()
    return "%02d:%02d" % (hour, minute)


# ---------- סדר עדיפויות ----------

def parse_date(text):
    try:
        return datetime.strptime(text, "%d/%m/%Y").date()
    except ValueError:
        return None


def next_class(course_name):
    for course in data["courses"]:
        if course["name"] == course_name and course["day"] in DAYS:
            today = (date.today().weekday() + 1) % 7
            ahead = (DAYS.index(course["day"]) - today) % 7
            return date.today() + timedelta(days=ahead or 7)
    return None


def score(item):
    target = parse_date(item["due"]) or next_class(item["course"])
    urgency = 0
    if target:
        urgency = max(0, 14 - (target - date.today()).days)
    return item["importance"] * 2 + item["complexity"] * 0.5 + urgency


def open_tasks(course=None):
    found = [t for t in data["tasks"] if not t["done"] and (course is None or t["course"] == course)]
    return sorted(found, key=score, reverse=True)


# ---------- חלון הוספת משימה ----------

def add_window(course=None):
    box = tk.Toplevel(window, bg=BG, padx=15, pady=10)
    box.title("משימה חדשה")
    box.attributes("-topmost", True)

    def label(text):
        tk.Label(box, text=text, bg=BG).pack(anchor="e")

    label("מה המשימה?")
    name = tk.Entry(box, width=34, justify="right")
    name.pack()
    name.focus()
    label("קורס")
    names = [c["name"] for c in data["courses"]]
    course_box = ttk.Combobox(box, values=names, state="readonly", justify="right", width=31)
    course_box.set(course or names[0])
    course_box.pack()
    label("סוג")
    kind_box = ttk.Combobox(box, values=list(TIPS), state="readonly", justify="right", width=31)
    kind_box.set("אחר")
    kind_box.pack()
    scales = []
    for title in ("חשיבות", "מורכבות"):
        scale = tk.Scale(box, from_=1, to=7, orient="horizontal", label=title, bg=BG, length=210)
        scale.set(4)
        scale.pack()
        scales.append(scale)
    label("תאריך הגשה, לא חובה (15/01/2027)")
    due = tk.Entry(box, width=14, justify="center")
    due.pack()

    def save():
        if not name.get().strip():
            return
        if due.get().strip() and not parse_date(due.get().strip()):
            messagebox.showwarning("SUPERON", "כתוב תאריך כך: 15/01/2027", parent=box)
            return
        data["tasks"].append(new_task(name.get().strip(), course_box.get(), kind_box.get(),
                                      scales[0].get(), scales[1].get(), due.get().strip()))
        save_data()
        box.destroy()
        refresh()

    tk.Button(box, text="שמור", command=save).pack(pady=8)
    box.bind("<Return>", lambda event: save())


# ---------- עמוד קורס ----------

def course_window(course):
    page = tk.Toplevel(window, bg=BG, padx=15, pady=10)
    page.attributes("-topmost", True)
    pages.append(page)

    top = tk.Frame(page, bg=BG)
    top.pack()
    name = tk.Entry(top, width=18, justify="right")
    name.insert(0, course["name"])
    day = ttk.Combobox(top, values=[""] + DAYS, state="readonly", width=8, justify="right")
    day.set(course["day"])
    hour = tk.Entry(top, width=7, justify="center")
    hour.insert(0, course["time"])
    for widget, title in ((name, "שם"), (day, "יום"), (hour, "שעה")):
        tk.Label(top, text=title, bg=BG).pack(side="right")
        widget.pack(side="right", padx=4)

    def save_course():
        new = name.get().strip()
        taken = [c["name"] for c in data["courses"] if c is not course]
        if not new or new in taken:
            messagebox.showwarning("SUPERON", "צריך שם שלא קיים כבר", parent=page)
            return
        for item in data["tasks"]:
            if item["course"] == course["name"]:
                item["course"] = new
        course["name"], course["day"], course["time"] = new, day.get(), fix_time(hour.get())
        hour.delete(0, "end")
        hour.insert(0, course["time"])
        save_data()
        refresh()

    tk.Button(page, text="שמור פרטי קורס", command=save_course).pack(pady=5)
    tk.Label(page, text="לעשות", bg=BG, font=("Arial", 12, "bold")).pack(anchor="e")
    todo = tk.Listbox(page, width=52, height=7, justify="right", exportselection=False)
    todo.pack()
    tk.Label(page, text="סיימתי", bg=BG, font=("Arial", 12, "bold")).pack(anchor="e")
    done = tk.Listbox(page, width=52, height=7, justify="right", exportselection=False)
    done.pack()

    def fill():
        page.title(course["name"])
        page.todo = open_tasks(course["name"])
        page.done = [t for t in data["tasks"] if t["done"] and t["course"] == course["name"]]
        todo.delete(0, "end")
        done.delete(0, "end")
        for item in page.todo:
            extra = "  (" + item["due"] + ")" if item["due"] else ""
            todo.insert("end", item["name"] + extra)
        for item in page.done:
            done.insert("end", item["name"] + "  ✓ " + item["done"])

    def mark(listbox, items, value):
        if listbox.curselection():
            items[listbox.curselection()[0]]["done"] = value
            save_data()
            refresh()

    def change_date():
        if not todo.curselection():
            return
        item = page.todo[todo.curselection()[0]]
        text = date_entry.get().strip()
        if text and not parse_date(text):
            messagebox.showwarning("SUPERON", "כתוב תאריך כך: 15/01/2027", parent=page)
            return
        item["due"] = text
        save_data()
        refresh()

    row = tk.Frame(page, bg=BG)
    row.pack(pady=8)
    tk.Button(row, text="+ משימה", command=lambda: add_window(course["name"])).pack(side="right", padx=3)
    tk.Button(row, text="סיימתי", command=lambda: mark(todo, page.todo, date.today().strftime("%d/%m/%Y"))).pack(side="right", padx=3)
    tk.Button(row, text="החזר", command=lambda: mark(done, page.done, "")).pack(side="right", padx=3)
    date_entry = tk.Entry(row, width=11, justify="center")
    date_entry.pack(side="right", padx=3)
    tk.Button(row, text="עדכן תאריך", command=change_date).pack(side="right", padx=3)

    page.fill = fill
    fill()


# ---------- דף ראשי ----------

def main_window():
    global home
    if home and home.winfo_exists():
        home.lift()
        return
    home = tk.Toplevel(window, bg=BG, padx=20, pady=15)
    home.title("SUPERON - השבוע שלי")
    home.attributes("-topmost", True)
    fill_home()


def fill_home():
    for widget in home.winfo_children():
        widget.destroy()
    tk.Label(home, text="המערכת שלי", bg=BG, font=("Arial", 16, "bold")).pack(pady=(0, 8))
    table = tk.Frame(home, bg=BG)
    table.pack()
    # העמודות מסודרות מימין לשמאל
    for column, text in enumerate(["פתוחות", "קורס", "שעה", "יום"]):
        tk.Label(table, text=text, bg=BG, font=("Arial", 11, "bold")).grid(row=0, column=column, padx=8)

    def order(course):
        day = DAYS.index(course["day"]) if course["day"] in DAYS else 7
        return day, fix_time(course["time"])

    for row, course in enumerate(sorted(data["courses"], key=order), start=1):
        tk.Label(table, text=str(len(open_tasks(course["name"]))), bg=BG).grid(row=row, column=0)
        tk.Button(table, text=course["name"], width=28,
                  command=lambda c=course: course_window(c)).grid(row=row, column=1, pady=2)
        tk.Label(table, text=fix_time(course["time"]), bg=BG).grid(row=row, column=2, padx=8)
        tk.Label(table, text=course["day"], bg=BG).grid(row=row, column=3, padx=8)
    tk.Button(home, text="+ משימה", command=add_window).pack(pady=10)


# ---------- הפתק ----------

def current_task():
    found = open_tasks()
    return found[0] if found else None


def show_task():
    global shown
    item = current_task()
    # באמצע סבב לא מחליפים את המשימה
    if running and shown and not shown["done"]:
        item = shown
    if item is not shown:
        shown = item
        if not on_break:
            tip.config(text=random.choice(TIPS[item["kind"]]) if item else "לחץ על + משימה")
    title.config(text=item["name"] if item else "אין משימות פתוחות")
    subtitle.config(text=item["course"] if item else "")


def refresh():
    show_task()
    for page in pages[:]:
        if page.winfo_exists():
            page.fill()
        else:
            pages.remove(page)
    if home and home.winfo_exists():
        fill_home()


def draw_tomato():
    clock.delete("all")
    color = "yellow green" if on_break else "tomato"
    clock.create_oval(10, 24, 130, 134, fill="misty rose", outline="")
    part = seconds_left / total_seconds
    if part >= 0.999:
        clock.create_oval(10, 24, 130, 134, fill=color, outline="")
    elif part > 0:
        clock.create_arc(10, 24, 130, 134, start=90, extent=359.9 * part, fill=color, outline="")
    # עלים וגבעול
    clock.create_polygon(70, 30, 52, 44, 56, 30, 34, 28, 58, 22, 46, 10, 66, 18, 70, 4, 76, 4,
                         75, 18, 96, 10, 83, 23, 106, 28, 84, 31, 90, 44, fill="forest green")
    minutes = (seconds_left + 59) // 60
    clock.create_text(70, 82, text=str(minutes), font=("Arial", 26, "bold"), fill="black")


def reset_timer():
    global total_seconds, seconds_left
    total_seconds = seconds_left = WORK_MINUTES * 60
    draw_tomato()


def start_stop():
    global running, end_time, seconds_left
    if running:
        seconds_left = max(0, round((end_time - datetime.now()).total_seconds()))
        running = False
    else:
        running = True
        end_time = datetime.now() + timedelta(seconds=seconds_left)
    start_button.config(text="עצור" if running else "המשך")
    draw_tomato()


def tick():
    global seconds_left
    if running:
        seconds_left = max(0, round((end_time - datetime.now()).total_seconds()))
        draw_tomato()
        if seconds_left == 0:
            finish_round()
    window.after(500, tick)


def finish_round():
    global running
    running = False
    window.bell()
    window.deiconify()
    if on_break:
        back_to_work()
        start_button.config(text="ממשיכים")
        return
    reset_timer()
    start_button.config(text="התחל")
    ask_next()


def ask_next():
    global question
    question = tk.Toplevel(window, bg=BG, padx=25, pady=15)
    question.title("SUPERON")
    question.attributes("-topmost", True)
    tk.Label(question, text="כל הכבוד! מה עכשיו?", bg=BG, font=("Arial", 14, "bold")).pack(pady=(0, 10))
    tk.Button(question, text="עוד %d דקות" % WORK_MINUTES, width=18, command=another_round).pack(pady=3)
    tk.Button(question, text="הפסקה של %d דקות" % BREAK_MINUTES, width=18, command=start_break).pack(pady=3)


def close_question():
    global question
    if question and question.winfo_exists():
        question.destroy()
    question = None


def another_round():
    close_question()
    if not running:
        start_stop()


def start_break():
    global on_break, total_seconds, seconds_left
    close_question()
    if running:
        return
    on_break = True
    total_seconds = seconds_left = BREAK_MINUTES * 60
    tip.config(text=random.choice(BREAK_TIPS))
    skip_button.pack(side="right", padx=3)
    start_stop()


def back_to_work():
    global running, on_break, shown
    close_question()
    running = False
    on_break = False
    shown = None
    skip_button.pack_forget()
    start_button.config(text="התחל")
    reset_timer()
    show_task()


def done_task():
    if shown:
        shown["done"] = date.today().strftime("%d/%m/%Y")
        save_data()
        back_to_work()
        refresh()


window = tk.Tk()
window.title("SUPERON")
window.configure(bg=BG, padx=10, pady=5)
window.attributes("-topmost", True)

data = load_data()
save_data()
pages, home, shown = [], None, None
running, on_break, question = False, False, None
total_seconds = seconds_left = WORK_MINUTES * 60
end_time = datetime.now()

title = tk.Label(window, bg=BG, font=("Arial", 16, "bold"), wraplength=320)
title.pack(pady=(8, 0))
subtitle = tk.Label(window, bg=BG, font=("Arial", 10), fg="gray30")
subtitle.pack()

middle = tk.Frame(window, bg=BG)
middle.pack()
clock = tk.Canvas(middle, width=140, height=140, bg=BG, highlightthickness=0)
clock.pack(side="left", padx=10)
tip = tk.Label(middle, bg=BG, font=("Arial", 12), wraplength=150, width=18)
tip.pack(side="right", padx=10)

buttons = tk.Frame(window, bg=BG)
buttons.pack(pady=5)
start_button = tk.Button(buttons, text="התחל", command=start_stop, width=12)
start_button.pack(side="right", padx=3)
tk.Button(buttons, text="סיימתי", command=done_task).pack(side="right", padx=3)
skip_button = tk.Button(buttons, text="דלג על ההפסקה", command=back_to_work)

bottom = tk.Frame(window, bg=BG)
bottom.pack(pady=5)
tk.Button(bottom, text="+ משימה", command=add_window).pack(side="right", padx=3)
tk.Button(bottom, text="כל המשימות", command=main_window).pack(side="right", padx=3)

draw_tomato()
show_task()
tick()
window.mainloop()
