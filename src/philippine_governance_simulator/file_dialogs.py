"""Native local file and confirmation dialogs, isolated for testing."""
from contextlib import contextmanager

@contextmanager
def _root():
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    try:
        root.attributes("-topmost", True)
        yield root
    finally:
        root.destroy()

def open_save():
    from tkinter import filedialog
    with _root() as root:
        return filedialog.askopenfilename(parent=root, title="Import saves", filetypes=[("PGS saves", "*.pgsave *.pgbundle *.bak"), ("All files", "*.*")])

def export_save(bundle=False):
    from tkinter import filedialog
    with _root() as root:
        return filedialog.asksaveasfilename(parent=root, title="Export saves", defaultextension=".pgbundle" if bundle else ".pgsave")

def rename(current):
    from tkinter import simpledialog
    with _root() as root:
        return simpledialog.askstring("Rename save", "Save name (1-120 characters):", initialvalue=current, parent=root)

def confirm_delete():
    from tkinter import messagebox
    with _root() as root:
        return messagebox.askyesno("Delete save", "Permanently delete this save and its backup?", parent=root)

def error(message):
    from tkinter import messagebox
    with _root() as root:
        messagebox.showerror("Operation failed", message, parent=root)
