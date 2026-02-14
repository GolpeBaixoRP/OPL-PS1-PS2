import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
import json

# ---------------- CONFIG ----------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

QUEUE_JSON = "popstarter_games.json"

# Formatos de arquivos de jogos aceitos na lista de ORIGEM
ORIGIN_FORMATS = (".iso", ".bin", ".img", ".vcd", ".qe", ".pdb", ".qi", ".cue", ".pbp")
DEST_FORMATS = (".vcd",)


class PopStarterGamesApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Seleção de Jogos - PopStarter (PS1)")
        self.geometry("1400x750")

        self.origem = ""
        self.destino = ""

        self.origem_jogos = {}
        self.fila_jogos = {}

        self.check_vars_origem = {}

        self.build_ui()

    # ---------- UI ----------
    def build_ui(self):
        ctk.CTkLabel(
            self,
            text="Seleção de Jogos - PopStarter (PS1)",
            font=("Arial", 22, "bold")
        ).pack(pady=10)

        main = ctk.CTkFrame(self)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        # ===== ORIGEM =====
        col_left = ctk.CTkFrame(main)
        col_left.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(col_left, text="Jogos de Origem").pack(pady=5)

        self.list_origem = ctk.CTkScrollableFrame(col_left)
        self.list_origem.pack(fill="both", expand=True, padx=5, pady=5)

        btns_left = ctk.CTkFrame(col_left)
        btns_left.pack(pady=5)

        ctk.CTkButton(
            btns_left, text="Selecionar Origem", command=self.select_origem
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            btns_left, text="Atualizar", command=self.load_origem
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            btns_left, text="Adicionar ➜", command=self.add_to_queue
        ).pack(side="left", padx=5)

        # ===== FILA =====
        col_mid = ctk.CTkFrame(main)
        col_mid.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(col_mid, text="Fila de Gravação").pack(pady=5)

        self.list_queue = ctk.CTkScrollableFrame(col_mid)
        self.list_queue.pack(fill="both", expand=True, padx=5, pady=5)

        btns_mid = ctk.CTkFrame(col_mid)
        btns_mid.pack(pady=5)

        ctk.CTkButton(
            btns_mid, text="Remover Selecionados", command=self.remove_from_queue
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            btns_mid, text="Salvar Fila", command=self.save_queue
        ).pack(side="left", padx=5)

        # ===== DESTINO =====
        col_right = ctk.CTkFrame(main)
        col_right.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(col_right, text="Jogos no Destino (VCD)").pack(pady=5)

        self.list_dest = ctk.CTkScrollableFrame(col_right)
        self.list_dest.pack(fill="both", expand=True, padx=5, pady=5)

        btns_right = ctk.CTkFrame(col_right)
        btns_right.pack(pady=5)

        ctk.CTkButton(
            btns_right, text="Selecionar Destino", command=self.select_destino
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            btns_right, text="Atualizar", command=self.load_destino
        ).pack(side="left", padx=5)

    # ---------- ORIGEM ----------
    def select_origem(self):
        path = filedialog.askdirectory(title="Selecione a pasta de origem")
        if not path:
            return
        self.origem = path
        self.load_origem()

    def load_origem(self):
        for w in self.list_origem.winfo_children():
            w.destroy()

        self.origem_jogos.clear()
        self.check_vars_origem.clear()

        if not self.origem:
            return

        for root, _, files in os.walk(self.origem):
            for f in files:
                if f.lower().endswith(ORIGIN_FORMATS):
                    full = os.path.join(root, f)
                    size_mb = os.path.getsize(full) / (1024 * 1024)

                    self.origem_jogos[f] = {
                        "path": full,
                        "size": size_mb,
                        "type": f.split(".")[-1].upper()
                    }

        for name, d in sorted(self.origem_jogos.items()):
            var = ctk.BooleanVar(value=False)
            txt = f"[{d['type']}] {name} ({d['size']:.1f} MB)"
            ctk.CTkCheckBox(self.list_origem, text=txt, variable=var).pack(anchor="w")
            self.check_vars_origem[name] = var

    # ---------- FILA ----------
    def add_to_queue(self):
        for name, var in self.check_vars_origem.items():
            if var.get() and name not in self.fila_jogos:
                self.fila_jogos[name] = self.origem_jogos[name]
        self.refresh_queue()

    def remove_from_queue(self):
        to_remove = []
        for w in self.list_queue.winfo_children():
            if isinstance(w, ctk.CTkCheckBox) and w.var.get():
                to_remove.append(w.name)

        for name in to_remove:
            self.fila_jogos.pop(name, None)

        self.refresh_queue()

    def refresh_queue(self):
        for w in self.list_queue.winfo_children():
            w.destroy()

        for name, d in sorted(self.fila_jogos.items()):
            var = ctk.BooleanVar(value=False)
            chk = ctk.CTkCheckBox(
                self.list_queue,
                text=f"[{d['type']}] {name} ({d['size']:.1f} MB)",
                variable=var
            )
            chk.var = var
            chk.name = name
            chk.pack(anchor="w")

    # ---------- DESTINO ----------
    def select_destino(self):
        path = filedialog.askdirectory(title="Selecione o destino (POPS)")
        if not path:
            return
        self.destino = path
        self.load_destino()

    def load_destino(self):
        for w in self.list_dest.winfo_children():
            w.destroy()

        if not self.destino:
            return

        for root, _, files in os.walk(self.destino):
            for f in files:
                if f.lower().endswith(DEST_FORMATS):
                    ctk.CTkLabel(self.list_dest, text=f).pack(anchor="w")

    # ---------- JSON ----------
    def save_queue(self):
        if not self.fila_jogos or not self.destino:
            messagebox.showwarning(
                "Aviso",
                "Selecione jogos e defina um destino antes de salvar."
            )
            return

        data = {
            "destino": self.destino,
            "jogos": self.fila_jogos
        }

        with open(QUEUE_JSON, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

        messagebox.showinfo(
            "Fila salva",
            f"Fila de jogos salva com sucesso em:\n{QUEUE_JSON}"
        )


# ---------- RUN SOLO ----------
if __name__ == "__main__":
    app = PopStarterGamesApp()
    app.mainloop()
