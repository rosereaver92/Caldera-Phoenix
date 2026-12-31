"""Local reader for finding possible later corrections in a timestamped transcript."""

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from tkinter.scrolledtext import ScrolledText

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import revisit


def load_transcript(path):
    try:
        return revisit.load(path)
    except IndexError as exc:
        # A UTF-8 byte-order mark alone leaves no header in the frozen parser.
        raise ValueError("Missing transcript header") from exc


class Search:
    def __init__(self, root):
        self.root = root
        root.title("Phoenix   ·   Did that change?")
        root.geometry("1040x640")
        root.minsize(780, 510)
        root.configure(bg="#fcf9f0")
        heading = tk.Frame(root, bg="#20392e", padx=20, pady=16)
        heading.pack(fill="x")
        tk.Label(
            heading,
            text="Did that change?",
            font=("Segoe UI", 18, "bold"),
            fg="white",
            bg="#20392e",
        ).pack(side="left")
        ttk.Button(heading, text="Open a transcript…", command=self.choose).pack(
            side="right"
        )
        ttk.Button(heading, text="Try the example", command=self.example).pack(
            side="right", padx=12
        )
        self.status = tk.StringVar(
            value="Choose a Phoenix TSV transcript or try the example. Searches stay on this PC."
        )
        tk.Label(
            root,
            textvariable=self.status,
            font=("Segoe UI", 11),
            anchor="w",
            bg="#fcf9f0",
            padx=20,
            pady=10,
        ).pack(fill="x")
        frame = tk.Frame(root, bg="#fcf9f0", padx=20)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, minsize=300, weight=1)
        frame.columnconfigure(1, weight=2)
        frame.rowconfigure(2, weight=1)
        tk.Label(
            frame,
            text="1    Find a word, speaker or ID",
            font=("Segoe UI", 11, "bold"),
            anchor="w",
            bg="#fcf9f0",
        ).grid(row=0, column=0, sticky="ew")
        tk.Label(
            frame,
            text="2    Check the original and later messages",
            font=("Segoe UI", 11, "bold"),
            anchor="w",
            bg="#fcf9f0",
        ).grid(row=0, column=1, sticky="ew", padx=(14, 0))
        self.search = tk.StringVar()
        self.entry = ttk.Entry(frame, textvariable=self.search, font=("Segoe UI", 12))
        self.entry.grid(row=1, column=0, sticky="ew", pady=7)
        self.items = tk.Listbox(
            frame,
            font=("Segoe UI", 11),
            width=32,
            borderwidth=1,
            activestyle="none",
            selectbackground="#076854",
            exportselection=False,
        )
        self.items.grid(row=2, column=0, sticky="nsew")
        self.items.bind("<<ListboxSelect>>", self.selected)
        self.entry.bind("<Return>", self.find)
        self.output = ScrolledText(
            frame, width=40, wrap="word", font=("Segoe UI", 12), padx=16, pady=12
        )
        self.output.grid(
            row=1, column=1, rowspan=2, sticky="nsew", padx=(14, 0), pady=(7, 0)
        )
        tk.Label(
            root,
            anchor="w",
            text="Read-only   ·   English phrases and reply links can miss a change. Check who said what before relying on it.",
            font=("Segoe UI", 10),
            bg="#fcf9f0",
            padx=20,
            pady=13,
        ).pack(fill="x")
        self.after = None
        self.docs = {}
        self.keys = []
        self.source = None
        self.set_text(
            "Here is where you can check the exact words, who wrote them and when. Nothing gets sent or saved."
        )
        self.search.trace_add("write", self.schedule)

    def schedule(self, *_):
        if self.after:
            self.root.after_cancel(self.after)
        self.after = self.root.after(250, self.find)

    def set_text(self, text):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def example(self):
        self.open(D / "updates.tsv")

    def choose(self):
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Choose a local Phoenix transcript",
            filetypes=[("Phoenix transcript", "*.tsv")],
        )
        if path:
            self.open(path)

    def open(self, path):
        self.items.delete(0, "end")
        self.docs = {}
        self.keys = []
        self.source = None
        if self.after:
            self.root.after_cancel(self.after)
            self.after = None
        try:
            self.docs = load_transcript(path)
        except (OSError, ValueError, OverflowError, revisit.reader.Refusal):
            self.status.set(
                "Could not open the transcript. Use a local UTF-8 TSV file in the example format."
            )
            self.set_text(
                "Check the header, dates, identifiers and message text. Nothing was changed."
            )
            return
        self.source = path
        self.search.set("")
        self.find()

    def find(self, *_):
        if self.after:
            self.root.after_cancel(self.after)
            self.after = None
        if not self.docs:
            return
        words = self.search.get().casefold().split()
        self.items.delete(0, "end")
        self.keys = []
        for k, m in self.docs.items():
            if words:
                label = f"{m.id} {m.speaker} {m.topic} {m.text}".casefold()
                if not all(w in label for w in words):
                    continue
            self.keys.append(k)
            self.items.insert("end", f"{m.id}   {m.speaker}   {m.text[:80]}")
            if len(self.keys) == 120:
                break
        self.status.set(
            f"{len(self.docs):,} messages in this file. Showing up to 120 matches. Pick a message on the left."
        )
        if self.keys:
            self.items.selection_set(0)
            self.selected()
        else:
            self.set_text("No match. Try a shorter phrase.")

    def selected(self, *_):
        pos = self.items.curselection()
        if not pos or self.source is None:
            return
        key = self.keys[pos[0]]
        try:
            original = load_transcript(self.source)
            if original != self.docs:
                raise ValueError("changed")
            answer = revisit.follow(original, key, digest=self.docs[key].digest)
            self.set_text(revisit.display(answer))
        except (OSError, ValueError, OverflowError, revisit.reader.Refusal):
            self.set_text(
                "This source changed or became unavailable. Open it again before checking this message."
            )


def verify(app):
    app.example()
    app.root.update_idletasks()
    assert len(app.docs) == 8 and len(app.keys) == 8
    assert app.output.cget("state") == "disabled"

    def check(term, expected):
        app.search.set(term)
        app.entry.event_generate("<Return>")
        app.find()
        assert expected in app.output.get("1.0", "end")

    check("beach", "The author withdrew")
    check("copper", "replacement")
    check("picnic", "Pause here")
    check("absentxyz", "No match")
    app.open(D / "missing-transcript-file.tsv")
    assert (
        not app.docs
        and not app.keys
        and "Nothing was changed" in app.output.get("1.0", "end")
    )
    app.example()
    assert len(app.keys) == 8
    print(
        "Window passed example, withdrawal, changed value, ambiguity, no match, missing file and recovery. No model invoked."
    )


if __name__ == "__main__":
    win = tk.Tk()
    if sys.argv[1:] == ["--check"]:
        win.withdraw()
        try:
            verify(Search(win))
        finally:
            win.destroy()
    else:
        Search(win)
        win.mainloop()
