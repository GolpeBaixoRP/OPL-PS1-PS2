import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
import json

# ---------------- CONFIG ----------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

SUPPORTED_FORMATS = (".iso", ".cso", ".bin", ".img")
QUEUE_JSON = "games_to_write.json"


# ---------------- UTIL ----------------
def scan_recursive(path):
    games = {}
    for root, _, files in os.walk(path):
        for f in files:
            if f.lower().endswith(SUPPORTED_FORMATS):
                full = os.path.normpath(os.path.join(root, f))
                size = os.path.getsize(full) / (1024 * 1024)
                games[f] = {
                    "path": full,
                    "size": size,
                    "type": "CD" if size < 900 else "DVD"
                }
    return games


# ---------------- MAIN ----------------
class JogosTab(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Gerenciador de Jogos - PS2")
        self.geometry("1400x750")

        self.origin_games = {}
        self.dest_games = {}
        self.queue_games = {}

        self.origin_vars = {}
        self.dest_vars = {}
        self.queue_vars = {}

        self.origin_path = ""
        self.dest_path = ""

        self.load_queue()
        self.build_ui()

    # ---------- JSON ----------
    def load_queue(self):
        if not os.path.exists(QUEUE_JSON):
            return

        with open(QUEUE_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)

        if "jogos" in data and "destino" in data:
            self.dest_path = data.get("destino", "")
            self.queue_games = data.get("jogos", {})
        else:
            self.queue_games = data
            self.dest_path = ""
            self.save_queue()

    def save_queue(self):
        data = {
            "destino": self.dest_path,
            "jogos": self.queue_games
        }
        with open(QUEUE_JSON, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    # ---------- UI ----------
    def build_ui(self):
        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(
            header,
            text="Gerenciador de Jogos - PS2",
            font=("Arial", 20)
        ).pack(side="left", padx=10)

        ctk.CTkButton(
            header,
            text="▶ GRAVAR",
            height=40,
            command=self.go_to_write
        ).pack(side="right", padx=10)

        cols = ctk.CTkFrame(self)
        cols.pack(fill="both", expand=True, padx=10, pady=10)

        # -------- ORIGEM --------
        col_origin = ctk.CTkFrame(cols)
        col_origin.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(col_origin, text="Origem (ISOs)").pack(pady=5)

        self.origin_list = ctk.CTkScrollableFrame(col_origin)
        self.origin_list.pack(fill="both", expand=True, pady=5)

        ctk.CTkButton(col_origin, text="Selecionar Pasta", command=self.select_origin).pack(pady=2)
        ctk.CTkButton(col_origin, text="Adicionar à Fila", command=self.add_to_queue).pack(pady=2)

        # -------- FILA --------
        col_queue = ctk.CTkFrame(cols)
        col_queue.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(col_queue, text="Fila de Gravação").pack(pady=5)

        self.queue_list = ctk.CTkScrollableFrame(col_queue)
        self.queue_list.pack(fill="both", expand=True, pady=5)

        ctk.CTkButton(col_queue, text="Remover Selecionados", command=self.remove_from_queue).pack(pady=2)

        # -------- DESTINO --------
        col_dest = ctk.CTkFrame(cols)
        col_dest.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(col_dest, text="Destino (Jogos Existentes)").pack(pady=5)

        self.dest_list = ctk.CTkScrollableFrame(col_dest)
        self.dest_list.pack(fill="both", expand=True, pady=5)

        ctk.CTkButton(col_dest, text="Selecionar Destino", command=self.select_dest).pack(pady=2)
        ctk.CTkButton(col_dest, text="Excluir Selecionados", command=self.remove_from_dest).pack(pady=2)

        self.refresh_queue()

    # ---------- ORIGEM ----------
    def select_origin(self):
        path = filedialog.askdirectory()
        if not path:
            return
        self.origin_path = path
        self.origin_games = scan_recursive(path)
        self.refresh_origin()

    def refresh_origin(self):
        for w in self.origin_list.winfo_children():
            w.destroy()
        self.origin_vars.clear()

        for name, d in self.origin_games.items():
            var = ctk.BooleanVar()
            txt = f"[{d['type']}] {name} ({d['size']:.1f} MB)"
            ctk.CTkCheckBox(self.origin_list, text=txt, variable=var).pack(anchor="w")
            self.origin_vars[name] = var

    # ---------- DESTINO ----------
    def select_dest(self):
        path = filedialog.askdirectory()
        if not path:
            return
        self.dest_path = path
        self.dest_games = scan_recursive(path)
        self.refresh_dest()
        self.save_queue()

    def refresh_dest(self):
        for w in self.dest_list.winfo_children():
            w.destroy()
        self.dest_vars.clear()

        for name, d in self.dest_games.items():
            var = ctk.BooleanVar()
            txt = f"[{d['type']}] {name} ({d['size']:.1f} MB)"
            ctk.CTkCheckBox(self.dest_list, text=txt, variable=var).pack(anchor="w")
            self.dest_vars[name] = var

    def remove_from_dest(self):
        selected = [n for n, v in self.dest_vars.items() if v.get()]
        if not selected:
            return
        if not messagebox.askyesno("Confirmação", "Excluir jogos do destino?"):
            return
        for n in selected:
            os.remove(self.dest_games[n]["path"])
            del self.dest_games[n]
        self.refresh_dest()

    # ---------- FILA ----------
    def add_to_queue(self):
        if not self.dest_path:
            messagebox.showwarning("Destino", "Selecione o destino primeiro.")
            return

        conflicts = {}

        for name, v in self.origin_vars.items():
            if v.get():
                if name in self.dest_games:
                    conflicts[name] = self.origin_games[name]
                else:
                    self.queue_games[name] = {
                        **self.origin_games[name],
                        "action": "copy"
                    }

        if conflicts:
            self.conflict_popup(conflicts)
        else:
            self.save_queue()
            self.refresh_queue()

    def conflict_popup(self, conflicts):
        win = ctk.CTkToplevel(self)
        win.title("Conflitos Encontrados")
        win.geometry("450x450")
        win.grab_set()

        vars_conf = {}
        for n in conflicts:
            v = ctk.BooleanVar(value=True)
            ctk.CTkCheckBox(win, text=n, variable=v).pack(anchor="w", padx=10)
            vars_conf[n] = v

        action = ctk.StringVar(value="replace")
        ctk.CTkRadioButton(win, text="Substituir", variable=action, value="replace").pack()
        ctk.CTkRadioButton(win, text="Ignorar", variable=action, value="ignore").pack()

        confirm = ctk.BooleanVar()
        ctk.CTkCheckBox(win, text="Confirmo que entendi essa ação", variable=confirm).pack(pady=10)

        def apply():
            if not confirm.get():
                return
            for n, v in vars_conf.items():
                if v.get() and action.get() != "ignore":
                    self.queue_games[n] = {
                        **conflicts[n],
                        "action": action.get()
                    }
            self.save_queue()
            self.refresh_queue()
            win.destroy()

        ctk.CTkButton(win, text="Confirmar", command=apply).pack(pady=10)

    def refresh_queue(self):
        for w in self.queue_list.winfo_children():
            w.destroy()
        self.queue_vars.clear()

        for name, d in self.queue_games.items():
            var = ctk.BooleanVar(value=True)
            txt = f"[{d['type']}] {name} → {d['action']}"
            ctk.CTkCheckBox(self.queue_list, text=txt, variable=var).pack(anchor="w")
            self.queue_vars[name] = var

    def remove_from_queue(self):
        for n, v in list(self.queue_vars.items()):
            if v.get():
                del self.queue_games[n]
        self.save_queue()
        self.refresh_queue()

    # ---------- GRAVAR ----------
    def go_to_write(self):
        if not self.queue_games:
            messagebox.showwarning("Fila vazia", "Nenhum jogo na fila.")
            return
        if not self.dest_path:
            messagebox.showwarning("Destino", "Destino não definido.")
            return
        self.save_queue()
        messagebox.showinfo("Pronto", "Fila salva. Vá para a aba GRAVAR.")


# ---------------- RUN ----------------
if __name__ == "__main__":
    app = JogosTab()
    app.mainloop()
