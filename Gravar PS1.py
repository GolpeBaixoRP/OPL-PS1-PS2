import customtkinter as ctk
from tkinter import messagebox
import os
import json
import shutil
import threading
import subprocess
import traceback

# ---------------- CONFIG ----------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

JSON_FILE = os.path.join(BASE_DIR, "PopStarter_Games.json")
POPSTART_SRC = os.path.join(BASE_DIR, "Popstart")
OPL_SRC = os.path.join(BASE_DIR, "OPL DB")
CUI2POPS_DIR = r"E:\Python app\meu_projeto\venv\Scripts\PSXOPL\programas"  # diretório onde está o BAT
CONVERT_BAT = "convert_to_vcd.bat"  # apenas o nome do arquivo BAT

POPS_FOLDER = "POPS"
OPL_FOLDER = "OPL"

SUPPORTED_PS1 = (".iso", ".bin", ".img", ".vcd", ".cue", ".ecm")

# ---------------- PASTAS FIXAS ----------------
TEMP_CONV_DIR = os.path.join(BASE_DIR, "Temp_Conversion")
TEMP_OUT_DIR = os.path.join(BASE_DIR, "Temp_Output")
BACKUP_DIR = os.path.join(BASE_DIR, "Backup_VCDs")
os.makedirs(TEMP_CONV_DIR, exist_ok=True)
os.makedirs(TEMP_OUT_DIR, exist_ok=True)
os.makedirs(BACKUP_DIR, exist_ok=True)


class PopstarterPS1App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("PopStart PS1 – OPL DB com aba PS1")
        self.geometry("1400x750")

        self.queue = {}
        self.games = {}
        self.destino_root = ""
        self.cancel_flag = False

        try:
            self.load_json()
            self.build_ui()
        except Exception as e:
            messagebox.showerror(
                "Erro crítico ao iniciar",
                f"{e}\n\n{traceback.format_exc()}"
            )
            self.destroy()

    # ---------- JSON ----------
    def load_json(self):
        if not os.path.exists(JSON_FILE):
            raise FileNotFoundError(f"Arquivo JSON não encontrado:\n{JSON_FILE}")

        with open(JSON_FILE, "r", encoding="utf-8") as f:
            self.queue = json.load(f)

        destino = self.queue.get("destino")
        self.games = self.queue.get("jogos")

        if not destino or not self.games:
            raise ValueError("JSON inválido ou incompleto.")

        # 🔒 FORÇA RAIZ DA UNIDADE
        self.destino_root = os.path.splitdrive(destino)[0] + "\\"

    # ---------- UI ----------
    def build_ui(self):
        ctk.CTkLabel(
            self,
            text="PopStart PS1 – OPL DB com aba PS1",
            font=("Arial", 22, "bold")
        ).pack(pady=10)

        ctk.CTkLabel(
            self,
            text=f"Unidade de destino (forçada): {self.destino_root}"
        ).pack(pady=5)

        main = ctk.CTkFrame(self)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        # ---- LEFT ----
        left = ctk.CTkFrame(main)
        left.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(left, text="Jogos a Gravar").pack()
        self.games_list = ctk.CTkScrollableFrame(left)
        self.games_list.pack(fill="both", expand=True)

        self.game_vars = {}
        for name, d in self.games.items():
            var = ctk.BooleanVar(value=True)
            self.game_vars[name] = var
            ctk.CTkCheckBox(
                self.games_list,
                text=f"{name} ({d['size']:.1f} MB)",
                variable=var
            ).pack(anchor="w")

        # ---- MID ----
        mid = ctk.CTkFrame(main)
        mid.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(mid, text="Log").pack()
        self.log_box = ctk.CTkTextbox(mid)
        self.log_box.pack(fill="both", expand=True)
        self.log("Pronto para iniciar.")

        # ---- RIGHT ----
        right = ctk.CTkFrame(main)
        right.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(right, text="Jogos no Destino (VCD)").pack()
        self.dest_list = ctk.CTkScrollableFrame(right)
        self.dest_list.pack(fill="both", expand=True)
        self.refresh_dest()

        # ---- PROGRESS ----
        self.file_progress = ctk.CTkProgressBar(self, height=18)
        self.file_progress.pack(fill="x", padx=30, pady=(10, 4))
        self.file_progress.set(0)

        self.total_progress = ctk.CTkProgressBar(self, height=18)
        self.total_progress.pack(fill="x", padx=30, pady=(4, 10))
        self.total_progress.set(0)

        # ---- BUTTONS ----
        bottom = ctk.CTkFrame(self)
        bottom.pack(fill="x", padx=20, pady=10)

        ctk.CTkButton(
            bottom,
            text="Instalador do OPL com aba PS1",
            command=self.install_opl
        ).pack(side="left")

        ctk.CTkButton(
            bottom,
            text="Iniciar Gravação",
            command=self.start_write
        ).pack(side="left", expand=True, padx=20)

        ctk.CTkButton(
            bottom,
            text="Cancelar",
            fg_color="red",
            command=self.cancel
        ).pack(side="left")

        ctk.CTkButton(
            bottom,
            text="Instalador do Pop!_starter para OPL com aba PS1",
            command=self.install_popstarter
        ).pack(side="right")

    # ---------- UTIL ----------
    def log(self, msg):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")

    def refresh_dest(self):
        dest = os.path.join(self.destino_root, POPS_FOLDER)
        if not os.path.exists(dest):
            return

        for widget in self.dest_list.winfo_children():
            widget.destroy()

        for f in os.listdir(dest):
            if f.lower().endswith(".vcd"):
                ctk.CTkLabel(self.dest_list, text=f).pack(anchor="w")

    # ---------- INSTALL ----------
    def install_opl(self):
        self.log("Instalando OPL na raiz...")
        shutil.copytree(OPL_SRC, os.path.join(self.destino_root, OPL_FOLDER), dirs_exist_ok=True)
        self.log("OPL instalado.")

    def install_popstarter(self):
        self.log("Instalando Popstarter...")
        shutil.copytree(POPSTART_SRC, os.path.join(self.destino_root, POPS_FOLDER), dirs_exist_ok=True)
        self.log("Popstarter instalado.")

    # ---------- WRITE ----------
    def start_write(self):
        self.cancel_flag = False
        threading.Thread(target=self.write_thread, daemon=True).start()

    def cancel(self):
        self.cancel_flag = True
        self.log("Cancelamento solicitado.")

    def write_thread(self):
        selected = [
            (n, d) for n, d in self.games.items()
            if self.game_vars.get(n) and self.game_vars[n].get()
        ]

        if not selected:
            self.log("Nenhum jogo selecionado para gravação.")
            return

        total = len(selected)
        done = 0
        dest = os.path.join(self.destino_root, POPS_FOLDER)
        os.makedirs(dest, exist_ok=True)

        try:
            # Copia arquivos para conversão ou direto se VCD
            for name, d in selected:
                if self.cancel_flag:
                    self.log("Gravação cancelada antes da cópia.")
                    return

                src_path = d["path"]
                ext = os.path.splitext(src_path)[1].lower()

                if ext == ".vcd":
                    self.log(f"{name}: VCD detectado – copiando direto para destino e backup.")
                    shutil.copy2(src_path, dest)
                    shutil.copy2(src_path, BACKUP_DIR)
                    done += 1
                    self.file_progress.set(1)
                    self.total_progress.set(done / total)
                    continue

                self.log(f"{name}: requer conversão – copiando para Temp_Conversion.")
                shutil.copy2(src_path, TEMP_CONV_DIR)

            # Executa BAT se houver arquivos para converter
            if os.listdir(TEMP_CONV_DIR):
                self.log("Iniciando conversão via BAT personalizado...")

                # Comando ajustado usando cd /d ... && BAT
                bat_cmd = f'cd /d "{CUI2POPS_DIR}" && {CONVERT_BAT} "{TEMP_CONV_DIR}" "{TEMP_OUT_DIR}"'
                self.log(f"Comando BAT: {bat_cmd}")

                process = subprocess.Popen(
                    bat_cmd,
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True
                )

                for line in process.stdout:
                    self.log(line.strip())
                    if self.cancel_flag:
                        process.terminate()
                        self.log("Conversão cancelada pelo usuário.")
                        return

                process.wait()
                self.log("Conversão finalizada.")

                # Copia VCDs convertidos para destino e backup
                for f in os.listdir(TEMP_OUT_DIR):
                    src_file = os.path.join(TEMP_OUT_DIR, f)
                    shutil.copy2(src_file, dest)
                    shutil.copy2(src_file, BACKUP_DIR)
                    done += 1
                    self.total_progress.set(done / total)

            self.log("Processo de gravação finalizado.")
            self.refresh_dest()

        except Exception as e:
            self.log(f"Erro durante a gravação: {e}")


if __name__ == "__main__":
    app = PopstarterPS1App()
    app.mainloop()
