"""Desktop interface. Clipboard capture is manual by default."""
import queue
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from .history import History, MAX_TEXT
from .voice import Recorder, LANGUAGES, local_model, transcribe, write_wav

BG = "#f1f3ef"
INK = "#24382e"
MUTED = "#52675b"
ACCENT = "#2a6346"

class Window:
    def __init__(self, root, db):
        self.root, self.history = root, History(db)
        self.rec = Recorder()
        self.results = queue.Queue()
        self.id = None
        self.last_clip = None
        self.busy = False
        self.closing = False
        self.root.title("Knot Local • Your words, yours")
        self.root.geometry("1060x700")
        self.root.minsize(820, 580)
        self.root.configure(bg=BG)
        style=ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=INK, font=("TkDefaultFont", 11))
        style.configure("TButton", padding=(10,7))
        style.configure("Accent.TButton", background=ACCENT, foreground="white")
        style.map("Accent.TButton", background=[("active","#367c58"),("disabled","#a3b4aa")])
        style.configure("Treeview", rowheight=36, background="white", fieldbackground="white", foreground=INK)
        style.configure("Treeview.Heading", font=("TkDefaultFont",10,"bold"))
        style.map("Treeview", background=[("selected","#d1e5d8")], foreground=[("selected",INK)])
        outer=ttk.Frame(root,padding=18);outer.pack(fill="both",expand=True)
        hdr=ttk.Frame(outer);hdr.pack(fill="x")
        ttk.Label(hdr,text="KNOT  /  LOCAL",foreground=ACCENT,font=("TkDefaultFont",20,"bold")).pack(side="left")
        ttk.Label(hdr,text="PRIVATE BY DEFAULT",foreground=MUTED).pack(side="right")
        ttk.Label(outer,text="Speak, capture, edit. Keep the original.",font=("TkDefaultFont",11)).pack(anchor="w",pady=(0,14))
        tools=ttk.Frame(outer);tools.pack(fill="x",pady=(0,10))
        self.record_button=ttk.Button(tools,text="Record voice",style="Accent.TButton",command=self.record);self.record_button.pack(side="left")
        self.import_button=ttk.Button(tools,text="Import audio",command=self.import_audio);self.import_button.pack(side="left",padx=6)
        ttk.Button(tools,text="Capture clipboard",command=self.capture).pack(side="left")
        ttk.Button(tools,text="New note",command=self.note).pack(side="left",padx=6)
        self.watch=tk.BooleanVar(value=False)
        ttk.Checkbutton(tools,text="Watch clipboard (opt-in)",variable=self.watch,command=self.set_watch).pack(side="left")
        setup=ttk.Frame(outer);setup.pack(fill="x",pady=(0,14))
        self.model=tk.StringVar(value="")
        ttk.Label(setup,text="Local speech model").pack(side="left")
        ttk.Entry(setup,textvariable=self.model).pack(side="left",fill="x",expand=True,padx=8)
        ttk.Button(setup,text="Choose folder",command=self.choose_model).pack(side="left")
        self.language=tk.StringVar(value="Auto")
        ttk.Combobox(setup,textvariable=self.language,values=list(LANGUAGES),state="readonly",width=10).pack(side="left",padx=(8,0))
        panel=ttk.Panedwindow(outer,orient="horizontal");panel.pack(fill="both",expand=True)
        left=ttk.Frame(panel,padding=(0,0,12,0));right=ttk.Frame(panel,padding=(12,0,0,0));panel.add(left,weight=1);panel.add(right,weight=2)
        self.query=tk.StringVar()
        self.query.trace_add("write",lambda *_: self.refresh())
        ttk.Label(left,text="HISTORY",foreground=MUTED,font=("TkDefaultFont",10,"bold")).pack(anchor="w")
        ttk.Entry(left,textvariable=self.query).pack(fill="x",pady=6)
        self.kind=tk.StringVar(value="All")
        kinds=ttk.Combobox(left,textvariable=self.kind,values=["All","Voice","Clipboard","Note"],state="readonly")
        kinds.pack(fill="x",pady=(0,6));kinds.bind("<<ComboboxSelected>>",lambda _:self.refresh())
        self.list=ttk.Treeview(left,columns=("kind","text"),show="headings",selectmode="browse")
        self.list.heading("kind",text="Type");self.list.heading("text",text="Latest text")
        self.list.column("kind",width=68,stretch=False);self.list.column("text",width=210)
        self.list.pack(fill="both",expand=True);self.list.bind("<<TreeviewSelect>>",self.select)
        ttk.Label(right,text="ORIGINAL • never overwritten",foreground=MUTED,font=("TkDefaultFont",10,"bold")).pack(anchor="w")
        self.raw=tk.Text(right,wrap="word",height=6,relief="flat",padx=12,pady=10,bg="#e6ebe5",fg=INK,font=("TkDefaultFont",12),state="disabled")
        self.raw.pack(fill="both",expand=True,pady=(6,14))
        ttk.Label(right,text="EDITED • copy this version",foreground=ACCENT,font=("TkDefaultFont",10,"bold")).pack(anchor="w")
        self.edited=tk.Text(right,wrap="word",height=7,relief="flat",padx=12,pady=10,bg="white",fg=INK,font=("TkDefaultFont",12))
        self.edited.pack(fill="both",expand=True,pady=6)
        actions=ttk.Frame(right);actions.pack(fill="x")
        ttk.Button(actions,text="Save edit",style="Accent.TButton",command=self.save).pack(side="left")
        ttk.Button(actions,text="Copy edited",command=lambda:self.copy(False)).pack(side="left",padx=6)
        ttk.Button(actions,text="Copy original",command=lambda:self.copy(True)).pack(side="left")
        ttk.Button(actions,text="Delete",command=self.delete).pack(side="right")
        foot=ttk.Frame(outer);foot.pack(fill="x",pady=(14,0))
        self.status=tk.StringVar(value="Clipboard watch is OFF. No account or cloud.")
        ttk.Label(foot,textvariable=self.status,foreground=MUTED).pack(side="left",fill="x",expand=True)
        ttk.Button(foot,text="Export JSON",command=self.export).pack(side="right")
        ttk.Button(foot,text="Clear history",command=self.clear).pack(side="right",padx=6)
        self.refresh()
        root.after(450,self.poll)
        root.protocol("WM_DELETE_WINDOW",self.close)

    def choose_model(self):
        selected=filedialog.askdirectory()
        if selected:
            try: self.model.set(local_model(selected))
            except ValueError as e: messagebox.showerror("Model folder",str(e))

    def refresh(self, select_id=None):
        remembered=select_id if select_id is not None else self.id
        self.list.delete(*self.list.get_children())
        kind=self.kind.get().lower()
        for row in self.history.search(self.query.get(),None if kind=="all" else kind):
            self.list.insert("", "end",iid=str(row["id"]),values=(row["kind"].title()," ".join(row["edited"].split())[:160]))
        if remembered is not None and self.list.exists(str(remembered)):
            self.list.selection_set(str(remembered));self.list.see(str(remembered))
        elif select_id is not None:
            self.show(select_id)

    def show(self,idx):
        row=self.history.get(idx);self.id=idx
        self.raw.configure(state="normal");self.raw.delete("1.0","end");self.raw.insert("1.0",row["raw"]);self.raw.configure(state="disabled")
        self.edited.delete("1.0","end");self.edited.insert("1.0",row["edited"])

    def select(self,_event=None):
        ids=self.list.selection()
        if ids and self.id!=int(ids[0]): self.show(int(ids[0]))

    def add(self,kind,raw,focus=True):
        idx=self.history.add(kind,raw)
        if focus:
            self.kind.set("All");self.query.set("");self.refresh(idx);self.show(idx)
        else: self.refresh()
        return idx

    def note(self):
        dialog=tk.Toplevel(self.root);dialog.title("New note");dialog.geometry("600x300");dialog.transient(self.root)
        editor=tk.Text(dialog,wrap="word",padx=12,pady=12);editor.pack(fill="both",expand=True,padx=12,pady=12)
        def save():
            try: self.add("note",editor.get("1.0","end-1c"));dialog.destroy()
            except ValueError as e: messagebox.showerror("Cannot save",str(e),parent=dialog)
        ttk.Button(dialog,text="Save note",command=save).pack(pady=6);editor.focus_set()

    def save(self):
        if self.id is None: return
        try:
            self.history.edit(self.id,self.edited.get("1.0","end-1c"));self.refresh(self.id);self.status.set("Edited text saved. The original is unchanged.")
        except ValueError as e: self.status.set(str(e))

    def copy(self,original):
        if self.id is None:return
        value=self.history.get(self.id)["raw"] if original else self.edited.get("1.0","end-1c")
        self.root.clipboard_clear();self.root.clipboard_append(value);self.last_clip=value
        self.status.set("Copied. Paste into the app you want.")

    def capture(self):
        try:
            raw=self.root.clipboard_get()
            self.add("clipboard",raw);self.last_clip=raw;self.status.set("Clipboard text saved.")
        except (tk.TclError,ValueError): self.status.set("No usable clipboard text (max 100,000 characters).")

    def set_watch(self):
        if self.watch.get():
            if not messagebox.askyesno("Capture copied text?", "Watch mode records copied text locally, including passwords and other sensitive text. Turn it off before copying secrets. Enable now?"):
                self.watch.set(False);return
            try:self.last_clip=self.root.clipboard_get()
            except tk.TclError:self.last_clip=None
        self.status.set("Clipboard watch is ON. Turn off before copying secrets." if self.watch.get() else "Clipboard watch is OFF.")

    def poll(self):
        if self.closing:return
        if self.watch.get():
            try:
                value=self.root.clipboard_get()
                if value!=self.last_clip:
                    self.last_clip=value
                    if value.strip() and len(value)<=MAX_TEXT:self.add("clipboard",value,focus=False)
            except (tk.TclError,ValueError):pass
        if self.rec.stream is not None and self.rec.frames>=self.rec.max_frames:
            self.record()
        try:
            kind,payload=self.results.get_nowait()
            self.set_busy(False)
            if kind=="ok":
                try:
                    self.add("voice",payload);self.status.set("Speech saved locally. Review and edit before copying.")
                except ValueError as e:
                    self.status.set(str(e));messagebox.showerror("Cannot save transcript",str(e))
            else:self.status.set("Voice error: "+payload);messagebox.showerror("Voice error",payload)
        except queue.Empty:pass
        self.root.after(450,self.poll)

    def set_busy(self,value):
        self.busy=value
        self.record_button.configure(state="disabled" if value else "normal")
        self.import_button.configure(state="disabled" if value else "normal")

    def record(self):
        if self.busy:return
        if self.rec.stream is not None:
            try:
                pcm=self.rec.stop()
                self.record_button.configure(text="Record voice")
                self.import_button.configure(state="normal")
                self.process(pcm=pcm)
            except Exception as e:
                self.record_button.configure(text="Record voice");self.import_button.configure(state="normal");self.status.set(str(e))
            return
        try:
            local_model(self.model.get())
            self.rec.start()
            self.record_button.configure(text="Stop and transcribe")
            self.import_button.configure(state="disabled")
            self.status.set("Recording… only while this indicator is active, maximum 10 minutes.")
        except Exception as e:
            messagebox.showerror("Cannot record",str(e))

    def import_audio(self):
        try:local_model(self.model.get())
        except ValueError as e:messagebox.showerror("Local model needed",str(e));return
        path=filedialog.askopenfilename(title="Choose an audio recording")
        if path:self.process(path=path)

    def process(self,pcm=None,path=None):
        try:model=local_model(self.model.get());language=LANGUAGES[self.language.get()]
        except ValueError as e:messagebox.showerror("Local model needed",str(e));return
        self.set_busy(True);self.status.set("Transcribing locally on CPU…")
        def worker():
            try:
                if pcm is not None:
                    if len(pcm)<3200: raise ValueError("Recording too short")
                    with tempfile.TemporaryDirectory(prefix="knot-audio-") as tmp:
                        audio=tmp+"/recording.wav";write_wav(audio,pcm)
                        text=transcribe(audio,model,language)
                else:text=transcribe(path,model,language)
                self.results.put(("ok",text))
            except Exception as e:self.results.put(("error",str(e)))
        threading.Thread(target=worker,daemon=True).start()

    def delete(self):
        if self.id is not None and messagebox.askyesno("Delete entry?", "Delete both text versions?"):
            self.history.delete(self.id);self.reset()

    def reset(self):
        self.id=None
        self.raw.configure(state="normal");self.raw.delete("1.0","end");self.raw.configure(state="disabled")
        self.edited.delete("1.0","end");self.refresh()

    def clear(self):
        if messagebox.askyesno("Clear history?", "Delete all entries from this database? Exported files will remain."):
            self.watch.set(False);self.history.clear();self.reset();self.status.set("History cleared. Clipboard watch OFF.")

    def export(self):
        path=filedialog.asksaveasfilename(defaultextension=".json",title="Export confidential text history")
        if path:
            try:self.history.export(path);self.status.set("Exported plaintext JSON; keep it private.")
            except OSError as e:messagebox.showerror("Export failed",str(e))

    def close(self):
        if self.busy:
            messagebox.showinfo("Still transcribing","Wait for local transcription to finish before closing.");return
        if self.rec.stream is not None:self.rec.discard()
        self.closing=True;self.history.close();self.root.destroy()

def run(db=None):
    root=tk.Tk();Window(root,db);root.mainloop()
