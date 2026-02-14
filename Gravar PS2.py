import customtkinter as ctk
from tkinter import messagebox
import os
import json
import shutil
import threading
import time
import math

# ---------------- CONFIG ----------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

QUEUE_JSON = "games_to_write.json"
SUPPORTED_FORMATS = (".iso", ".cso", ".bin", ".img")
TIMEOUT_SECONDS = 180
FAT32_MAX_MB = 4096  # Limite aproximado de FAT32


class WriteGamesApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Gravação de Jogos - PS2 / OPL")
        self.geometry("1400x750")

        self.queue_data = {}
        self.destino = ""
        self.jogos = {}

        self.check_vars = {}
        self.cancel_flag = False
        self.replace_mode = None  # "replace" ou "ignore"

        self.success = []
        self.errors = []

        self.last_progress_time = time.time()

        self.load_queue()
        self.build_ui()

    # ---------- JSON ----------
    def load_queue(self):
        if not os.path.exists(QUEUE_JSON):
            messagebox.showerror(
                "Erro",
                "Arquivo games_to_write.json não encontrado.\n\nAbra a aba Jogos primeiro."
            )
            self.destroy()
            return

        with open(QUEUE_JSON, "r", encoding="utf-8") as f:
            self.queue_data = json.load(f)

        self.destino = self.queue_data.get("destino", "")
        self.jogos = self.queue_data.get("jogos", {})

        if not self.destino or not self.jogos:
            messagebox.showerror("Erro", "Fila vazia ou destino não definido.")
            self.destroy()

    # ---------- UI ----------
    def build_ui(self):
        ctk.CTkLabel(
            self,
            text="Gravação de Jogos - PS2 / OPL",
            font=("Arial", 22, "bold")
        ).pack(pady=10)

        ctk.CTkLabel(self, text=f"Destino: {self.destino}").pack(pady=5)

        main = ctk.CTkFrame(self)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        # -------- Jogos a Gravar --------
        col_left = ctk.CTkFrame(main)
        col_left.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(col_left, text="Jogos a Gravar").pack()

        self.to_write_list = ctk.CTkScrollableFrame(col_left)
        self.to_write_list.pack(fill="both", expand=True, pady=5)

        for name, d in self.jogos.items():
            var = ctk.BooleanVar(value=True)
            txt = f"[{d['type']}] {name} ({d['size']:.1f} MB)"
            ctk.CTkCheckBox(self.to_write_list, text=txt, variable=var).pack(anchor="w")
            self.check_vars[name] = var

        # -------- Log --------
        col_mid = ctk.CTkFrame(main)
        col_mid.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(col_mid, text="Log de Gravação").pack()

        self.log_box = ctk.CTkTextbox(col_mid, fg_color="#1e1e1e", text_color="white")
        self.log_box.pack(fill="both", expand=True, pady=5)
        self.log("Aguardando início da gravação...")

        # -------- Jogos no Destino --------
        col_right = ctk.CTkFrame(main)
        col_right.pack(side="left", fill="both", expand=True, padx=5)

        ctk.CTkLabel(col_right, text="Jogos no Destino").pack()

        self.dest_list = ctk.CTkScrollableFrame(col_right)
        self.dest_list.pack(fill="both", expand=True, pady=5)
        self.refresh_dest_list()

        # -------- Controles / BARRAS --------
        # Barra de progresso geral (em cima)
        self.progress_total = ctk.CTkProgressBar(self, height=25)
        self.progress_total.pack(fill="x", padx=20, pady=(10, 5))
        self.progress_total.set(0)

        # Barra de progresso do arquivo atual (embaixo)
        self.progress_file = ctk.CTkProgressBar(self, height=25)
        self.progress_file.pack(fill="x", padx=20, pady=(5, 10))
        self.progress_file.set(0)

        # Botões
        self.btn_start = ctk.CTkButton(self, text="Iniciar Gravação", command=self.prepare_write)
        self.btn_start.pack(pady=5)

        self.btn_cancel = ctk.CTkButton(
            self, text="Cancelar Gravação", fg_color="red", command=self.cancel_write
        )

    # ---------- Util ----------
    def log(self, msg):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")

    def refresh_dest_list(self):
        for w in self.dest_list.winfo_children():
            w.destroy()

        for root, _, files in os.walk(self.destino):
            for f in files:
                if f.lower().endswith(SUPPORTED_FORMATS):
                    ctk.CTkLabel(self.dest_list, text=f).pack(anchor="w")

    # ---------- Pré-Gravação ----------
    def prepare_write(self):
        selected = [n for n, v in self.check_vars.items() if v.get()]
        if not selected:
            messagebox.showwarning("Aviso", "Nenhum jogo selecionado.")
            return

        conflicts = []
        for name in selected:
            d = self.jogos[name]
            folder = "CD" if d["size"] < 900 else "DVD"
            dest = os.path.join(self.destino, folder, name)
            if os.path.exists(dest):
                conflicts.append(name)

        if conflicts:
            txt = "Os seguintes jogos já existem no destino:\n\n"
            txt += "\n".join(conflicts)
            txt += "\n\nDeseja substituir TODOS eles?"

            if messagebox.askyesno("Conflitos encontrados", txt):
                self.replace_mode = "replace"
            else:
                self.replace_mode = "ignore"
        else:
            self.replace_mode = "replace"

        self.start_write(selected)

    # ---------- Gravação ----------
    def start_write(self, selected):
        self.cancel_flag = False
        self.success.clear()
        self.errors.clear()
        self.progress_total.set(0)
        self.progress_file.set(0)
        self.last_progress_time = time.time()

        self.btn_start.configure(state="disabled")
        self.btn_cancel.pack(pady=5)

        threading.Thread(
            target=self.write_thread,
            args=(selected,),
            daemon=True
        ).start()

    def cancel_write(self):
        self.cancel_flag = True
        self.after(0, self.log, "Cancelamento solicitado...")

    def write_thread(self, selected):
        total = len(selected)
        done = 0

        for name in selected:
            if self.cancel_flag:
                self.after(0, self.abort, "Gravação cancelada pelo usuário.")
                return

            if time.time() - self.last_progress_time > TIMEOUT_SECONDS:
                self.after(0, self.abort, "Processo travado. Gravação abortada automaticamente.")
                return

            d = self.jogos[name]
            src = d["path"]

            folder = "CD" if d["size"] < 900 else "DVD"
            dest_folder = os.path.join(self.destino, folder)
            os.makedirs(dest_folder, exist_ok=True)

            # FAT32 -> verifica necessidade de divisão
            fat32 = self.is_fat32(dest_folder)

            if fat32 and d["size"] > FAT32_MAX_MB:
                # Divide ISO
                self.copy_fat32_split(src, dest_folder, name, d["size"])
            else:
                dest = os.path.join(dest_folder, name)
                if os.path.exists(dest) and self.replace_mode == "ignore":
                    self.after(0, self.log, f"{name} ignorado.")
                    done += 1
                    self.after(0, self.progress_total.set, done / total)
                    continue

                try:
                    if os.path.exists(dest):
                        os.remove(dest)
                    self.after(0, self.log, f"Gravando {name}...")
                    shutil.copy2(src, dest)
                    self.success.append(name)
                    self.after(0, self.log, f"{name} gravado com sucesso.")
                except Exception as e:
                    self.errors.append(name)
                    self.after(0, self.log, f"Erro em {name}: {e}")

            done += 1
            self.last_progress_time = time.time()
            self.after(0, self.progress_total.set, done / total)
            self.after(0, self.refresh_dest_list)

        self.after(0, self.finish)

    # ---------- Funções FAT32 ----------
    def is_fat32(self, path):
        """Verifica se o destino está em FAT32"""
        try:
            import ctypes
            drive = os.path.splitdrive(path)[0] + "\\"
            fs_name_buf = ctypes.create_unicode_buffer(255)
            ctypes.windll.kernel32.GetVolumeInformationW(
                ctypes.c_wchar_p(drive), None, 0, None, None, None, fs_name_buf, 255
            )
            fs_name = fs_name_buf.value
            return fs_name.upper() == "FAT32"
        except Exception:
            return False

    def copy_fat32_split(self, src_path, dest_folder, name, size_mb):
        """Divide arquivos grandes em FAT32"""
        chunk_size = (FAT32_MAX_MB - 10) * 1024 * 1024  # margem de 10MB
        file_size = os.path.getsize(src_path)
        total_chunks = math.ceil(file_size / chunk_size)

        self.after(0, self.log, f"{name} precisa ser dividido em {total_chunks} partes (FAT32).")

        with open(src_path, "rb") as f:
            for i in range(total_chunks):
                if self.cancel_flag:
                    self.after(0, self.abort, "Gravação cancelada pelo usuário.")
                    return

                chunk_name = f"{name}_part{i+1:02d}"
                dest_path = os.path.join(dest_folder, chunk_name)
                with open(dest_path, "wb") as out_f:
                    bytes_written = 0
                    while bytes_written < chunk_size:
                        if self.cancel_flag:
                            self.after(0, self.abort, "Gravação cancelada pelo usuário.")
                            return
                        data = f.read(min(1024*1024, chunk_size - bytes_written))
                        if not data:
                            break
                        out_f.write(data)
                        bytes_written += len(data)
                        self.after(0, self.progress_file.set, bytes_written / chunk_size)
                self.after(0, self.log, f"{chunk_name} gravado com sucesso.")
                self.after(0, self.progress_file.set, 0)

    # ---------- Final ----------
    def abort(self, msg):
        self.log(msg)
        messagebox.showerror("Erro", msg)
        self.btn_cancel.pack_forget()
        self.btn_start.configure(state="normal")
        self.progress_total.set(0)
        self.progress_file.set(0)

    def finish(self):
        self.btn_cancel.pack_forget()
        self.btn_start.configure(state="normal")
        self.progress_total.set(1)
        self.progress_file.set(0)

        msg = ""
        if self.success:
            msg += "🟢 Jogos gravados com sucesso:\n" + "\n".join(self.success) + "\n\n"
        if self.errors:
            msg += "🔴 Jogos com erro:\n" + "\n".join(self.errors)

        messagebox.showinfo("Gravação Finalizada", msg)


# ---------------- RUN SOLO ----------------
if __name__ == "__main__":
    app = WriteGamesApp()
    app.mainloop()
