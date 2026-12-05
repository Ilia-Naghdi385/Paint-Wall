"""Paint Wall 3.5: a simple Tkinter drawing application.

Run with Python 3.8+; Tkinter is included with most Python installations.
"""

from datetime import datetime
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk


class PaintWallApp:
    COLORS = (
        "black", "white", "red", "green", "blue", "yellow",
        "orange", "purple", "pink", "brown", "gray",
    )
    TOOLS = ("Pen", "Line", "Rectangle", "Oval", "Triangle", "Text")

    def __init__(self, root):
        self.root = root
        self.root.title("Paint Wall 3.5")
        self.root.geometry("1000x700")
        self.root.minsize(720, 480)

        self.color = tk.StringVar(value="black")
        self.background = tk.StringVar(value="white")
        self.pen_size = tk.IntVar(value=4)
        self.tool = tk.StringVar(value="Pen")
        self.fill_shapes = tk.BooleanVar(value=False)
        self.text_value = tk.StringVar()
        self.status = tk.StringVar(value="Choose a tool and draw on the canvas.")

        # Each action stores all of its canvas item IDs so Undo removes the
        # complete stroke or shape, rather than only its last segment.
        self.actions = []
        self.active_action = None
        self.start_x = self.start_y = None
        self.preview_id = None

        self._build_ui()
        self._bind_events()

    def _build_ui(self):
        toolbar = ttk.Frame(self.root, padding=8)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(toolbar, text="Tool:").pack(side=tk.LEFT, padx=(0, 4))
        tool_picker = ttk.Combobox(
            toolbar, textvariable=self.tool, values=self.TOOLS,
            state="readonly", width=12,
        )
        tool_picker.pack(side=tk.LEFT, padx=(0, 12))
        tool_picker.bind("<<ComboboxSelected>>", self._tool_changed)

        ttk.Label(toolbar, text="Pen size:").pack(side=tk.LEFT, padx=(0, 4))
        size_picker = tk.Spinbox(
            toolbar, from_=1, to=40, textvariable=self.pen_size,
            width=4, command=self._update_status,
        )
        size_picker.pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(toolbar, text="Color:").pack(side=tk.LEFT, padx=(0, 4))
        color_picker = ttk.Combobox(
            toolbar, textvariable=self.color, values=self.COLORS,
            state="readonly", width=9,
        )
        color_picker.pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Custom…", command=self.choose_color).pack(
            side=tk.LEFT, padx=(0, 12)
        )

        ttk.Checkbutton(
            toolbar, text="Fill shapes", variable=self.fill_shapes
        ).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(toolbar, text="Text:").pack(side=tk.LEFT, padx=(0, 4))
        ttk.Entry(toolbar, textvariable=self.text_value, width=16).pack(
            side=tk.LEFT, padx=(0, 8)
        )

        actions = ttk.Frame(self.root, padding=(8, 0, 8, 8))
        actions.pack(side=tk.TOP, fill=tk.X)
        ttk.Button(actions, text="Undo", command=self.undo).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(actions, text="Clear canvas", command=self.clear).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(actions, text="Canvas:").pack(side=tk.LEFT, padx=(12, 4))
        for name, value in (("White", "white"), ("Light gray", "#eeeeee"), ("Black", "black")):
            ttk.Button(
                actions, text=name,
                command=lambda selected=value: self.set_background(selected),
            ).pack(side=tk.LEFT, padx=2)
        ttk.Button(actions, text="Custom…", command=self.choose_background).pack(
            side=tk.LEFT, padx=(2, 8)
        )
        ttk.Button(actions, text="Save screenshot…", command=self.save_screenshot).pack(
            side=tk.RIGHT
        )

        self.canvas = tk.Canvas(
            self.root, background=self.background.get(),
            highlightthickness=1, highlightbackground="#999999", cursor="crosshair",
        )
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 4))
        ttk.Label(self.root, textvariable=self.status, anchor=tk.W, padding=(8, 4)).pack(
            side=tk.BOTTOM, fill=tk.X
        )

    def _bind_events(self):
        self.canvas.bind("<Button-1>", self._start_action)
        self.canvas.bind("<B1-Motion>", self._continue_action)
        self.canvas.bind("<ButtonRelease-1>", self._finish_action)
        self.root.bind("<Control-z>", lambda _event: self.undo())
        self.root.bind("<Control-Z>", lambda _event: self.undo())
        self.root.bind("<Escape>", lambda _event: self._cancel_preview())

    def _current_color(self):
        return self.color.get().strip() or "black"

    def _current_width(self):
        try:
            return max(1, min(40, int(self.pen_size.get())))
        except (ValueError, tk.TclError):
            return 4

    def _tool_changed(self, _event=None):
        cursor = "xterm" if self.tool.get() == "Text" else "crosshair"
        self.canvas.configure(cursor=cursor)
        self._update_status()

    def _update_status(self):
        self.status.set(f"Tool: {self.tool.get()}  |  Color: {self._current_color()}  |  Ctrl+Z: undo")

    def choose_color(self):
        selected = colorchooser.askcolor(color=self._current_color(), parent=self.root)[1]
        if selected:
            self.color.set(selected)
            self._update_status()

    def set_background(self, color):
        self.background.set(color)
        self.canvas.configure(background=color)

    def choose_background(self):
        selected = colorchooser.askcolor(color=self.background.get(), parent=self.root)[1]
        if selected:
            self.set_background(selected)

    def _start_action(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        selected_tool = self.tool.get()
        if selected_tool == "Text":
            text = self.text_value.get()
            if not text:
                self.status.set("Type text in the Text field, then click the canvas.")
                return
            item = self.canvas.create_text(
                x, y, text=text, fill=self._current_color(), anchor=tk.NW,
                font=("Arial", max(8, self._current_width() * 4)),
            )
            self.actions.append([item])
            self._update_status()
            return

        self.start_x, self.start_y = x, y
        self.active_action = []
        if selected_tool == "Pen":
            dot = self.canvas.create_oval(
                x, y, x + 1, y + 1, fill=self._current_color(),
                outline=self._current_color(), width=self._current_width(),
            )
            self.active_action.append(dot)

    def _continue_action(self, event):
        if self.active_action is None or self.start_x is None:
            return
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        selected_tool = self.tool.get()
        if selected_tool == "Pen":
            segment = self.canvas.create_line(
                self.start_x, self.start_y, x, y,
                fill=self._current_color(), width=self._current_width(),
                capstyle=tk.ROUND, joinstyle=tk.ROUND, smooth=True,
            )
            self.active_action.append(segment)
            self.start_x, self.start_y = x, y
        elif selected_tool in ("Line", "Rectangle", "Oval", "Triangle"):
            self._draw_preview(x, y)

    def _draw_preview(self, x, y):
        if self.preview_id is not None:
            self.canvas.delete(self.preview_id)
        color, width = self._current_color(), self._current_width()
        x0, y0 = self.start_x, self.start_y
        if self.tool.get() == "Line":
            self.preview_id = self.canvas.create_line(x0, y0, x, y, fill=color, width=width)
        elif self.tool.get() == "Rectangle":
            self.preview_id = self.canvas.create_rectangle(
                x0, y0, x, y, outline=color, width=width,
                fill=color if self.fill_shapes.get() else "",
            )
        elif self.tool.get() == "Oval":
            self.preview_id = self.canvas.create_oval(
                x0, y0, x, y, outline=color, width=width,
                fill=color if self.fill_shapes.get() else "",
            )
        else:
            points = (x0, y, (x0 + x) / 2, y0, x, y)
            self.preview_id = self.canvas.create_polygon(
                *points, outline=color, width=width,
                fill=color if self.fill_shapes.get() else "",
            )

    def _finish_action(self, event):
        if self.active_action is None or self.start_x is None:
            return
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        selected_tool = self.tool.get()
        if selected_tool != "Pen":
            if self.preview_id is not None:
                self.canvas.delete(self.preview_id)
                self.preview_id = None
            self._draw_preview(x, y)
            if self.preview_id is not None:
                self.active_action.append(self.preview_id)
                self.preview_id = None
        if self.active_action:
            self.actions.append(self.active_action)
        self.active_action = None
        self.start_x = self.start_y = None

    def _cancel_preview(self):
        if self.preview_id is not None:
            self.canvas.delete(self.preview_id)
            self.preview_id = None
        self.active_action = None
        self.start_x = self.start_y = None

    def undo(self):
        if self.actions:
            for item in self.actions.pop():
                self.canvas.delete(item)
            self.status.set("Last drawing action undone.")

    def clear(self):
        if not self.canvas.find_all():
            return
        if messagebox.askyesno("Clear canvas", "Remove everything from the canvas?", parent=self.root):
            self.canvas.delete("all")
            self.actions.clear()
            self._cancel_preview()
            self.status.set("Canvas cleared.")

    def save_screenshot(self):
        filename = filedialog.asksaveasfilename(
            parent=self.root,
            initialfile=f"paint_wall_{datetime.now():%Y%m%d_%H%M%S}.png",
            defaultextension=".png",
            filetypes=(("PNG image", "*.png"),),
        )
        if not filename:
            return
        try:
            # Pillow is optional; it provides a dependable canvas-only PNG.
            from PIL import ImageGrab
            self.root.update_idletasks()
            x = self.canvas.winfo_rootx()
            y = self.canvas.winfo_rooty()
            image = ImageGrab.grab((x, y, x + self.canvas.winfo_width(), y + self.canvas.winfo_height()))
            image.save(filename, "PNG")
        except ImportError:
            messagebox.showerror(
                "Screenshot unavailable",
                "Saving PNG screenshots requires Pillow. Install it with: python -m pip install Pillow",
                parent=self.root,
            )
        except Exception as error:
            messagebox.showerror("Could not save screenshot", str(error), parent=self.root)


def main():
    root = tk.Tk()
    PaintWallApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
