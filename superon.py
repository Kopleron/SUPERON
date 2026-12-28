import tkinter as tk

window = tk.Tk()
window.title("SUPERON")
window.geometry("360x380")
window.configure(bg="light yellow")
window.attributes("-topmost", True)
task = tk.Label(window, text="לקרוא מאמר לקורס", font=("Arial", 16, "bold"), bg="light yellow")
task.pack(pady=15)
def show_top():
    try:
        with open("tasks.txt", encoding="utf-8") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return
    if lines:
        best = max(lines, key=lambda line: int(line.split("|")[0]))
        task.config(text=best.split("|", 1)[1])

def add_task():
    if entry.get():
        with open("tasks.txt", "a", encoding="utf-8") as f:
            f.write(str(importance.get()) + "|" + entry.get() + "\n")
        entry.delete(0, "end")
        show_top()

show_top()

entry = tk.Entry(window, width=30, justify="right")
entry.pack()
tk.Button(window, text="הוסף משימה", command=add_task).pack(pady=5)
importance = tk.Scale(window, from_=1, to=7, orient="horizontal", label="חשיבות", bg="light yellow")
importance.pack()
clock = tk.Canvas(window, width=120, height=120, bg="light yellow", highlightthickness=0)
clock.pack(side="left", padx=20)
clock.create_oval(10, 20, 110, 112, fill="tomato", outline="")
clock.create_polygon(60, 34, 36, 30, 52, 22, 56, 6, 66, 8, 66, 22, 86, 28, fill="forest green")
number = clock.create_text(60, 68, text="20", font=("Arial", 22, "bold"), fill="white")
minutes = 20

def tick():
    global minutes
    if minutes > 0:
        minutes = minutes - 1
        clock.itemconfig(number, text=str(minutes))
        window.after(60000, tick)

def start():
    button.config(state="disabled")
    window.after(60000, tick)

button = tk.Button(window, text="התחל", command=start)
button.pack(side="bottom", pady=15)
tip = tk.Label(window, text="קרא רק כותרות, וכתוב שאלה אחת", font=("Arial", 12), bg="light yellow", wraplength=150)
tip.pack(side="right", padx=15)

window.mainloop()