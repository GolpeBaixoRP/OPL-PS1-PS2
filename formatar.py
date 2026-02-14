import customtkinter as ctk
import win32api
import win32file
import subprocess
import os
import sys
import ctypes

# ================= Função para elevar privilégios =================
def is_admin():
    """Verifica se o script está rodando como administrador"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def relaunch_as_admin():
    """Relança o script com privilégios de administrador"""
    script = os.path.abspath(sys.argv[0])
    params = " ".join([f'"{arg}"' for arg in sys.argv[1:]])
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{script}" {params}', None, 1)
    sys.exit()

# ================= Se não for admin, relança =================
if not is_admin():
    relaunch_as_admin()

# ================= Aba de Formatação =================
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class FormatTabApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Aba de Formatação - PS2 OPL")
        self.geometry("650x550")

        # Variáveis
        self.selected_usb = ctk.StringVar(value="")
        self.selected_hd = ctk.StringVar(value="")
        self.fs_type = ctk.StringVar(value="FAT32")
        self.format_type = ctk.StringVar(value="Rápida")

        # Build da aba
        self.build_tab_format()

        # Atualização automática de drives
        self.update_drives()

    # ================= Scan Drives =================
    def scan_drives(self):
        drives = win32api.GetLogicalDriveStrings().split('\000')[:-1]
        usb_drives = []
        hd_drives = []

        for drive in drives:
            if drive.upper() == "C:\\":
                continue  # Bloqueio da unidade C
            drive_type = win32file.GetDriveType(drive)
            if drive_type == win32file.DRIVE_REMOVABLE:
                usb_drives.append(drive)
            elif drive_type == win32file.DRIVE_FIXED:
                hd_drives.append(drive)
        return usb_drives, hd_drives

    # ================= Atualização dinâmica =================
    def update_drives(self):
        usb_list, hd_list = self.scan_drives()
        self.usb_combo.configure(values=usb_list)
        if self.selected_usb.get() not in usb_list:
            self.selected_usb.set("")
        self.hd_combo.configure(values=hd_list)
        if self.selected_hd.get() not in hd_list:
            self.selected_hd.set("")
        self.after(2000, self.update_drives)

    # ================= Build da Aba =================
    def build_tab_format(self):
        frame = ctk.CTkFrame(self)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(frame, text="Configurações de Formatação", font=("Arial", 18)).pack(pady=10)

        # Selecao de unidades
        usb_list, hd_list = self.scan_drives()

        ctk.CTkLabel(frame, text="Unidades USB:").pack(pady=(5, 0))
        self.usb_combo = ctk.CTkComboBox(frame, values=usb_list, variable=self.selected_usb)
        self.usb_combo.pack(pady=5)

        ctk.CTkLabel(frame, text="HDs Internos:").pack(pady=(10, 0))
        self.hd_combo = ctk.CTkComboBox(frame, values=hd_list, variable=self.selected_hd)
        self.hd_combo.pack(pady=5)

        # Tipo de formatação
        ctk.CTkLabel(frame, text="Tipo de formatação:").pack(pady=(20, 5))
        for tipo in ["Rápida", "Normal", "Completa"]:
            ctk.CTkRadioButton(frame, text=tipo, variable=self.format_type, value=tipo).pack()

        # Sistema de arquivos
        ctk.CTkLabel(frame, text="Sistema de arquivos:").pack(pady=(20, 5))
        self.fs_combo = ctk.CTkComboBox(frame, values=["FAT32", "NTFS", "exFAT"], variable=self.fs_type)
        self.fs_combo.pack()

        # Botões
        btn_frame = ctk.CTkFrame(frame)
        btn_frame.pack(pady=20)
        ctk.CTkButton(btn_frame, text="Formatar Unidade", command=self.confirm_format).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="Criar Pastas OPL", command=self.create_opl_folders).pack(side="left", padx=10)

        # Logs
        self.log_box = ctk.CTkTextbox(frame)
        self.log_box.pack(fill="both", expand=True, pady=10)
        self.log_box.insert("end", "[INFO] Logs aparecerão aqui...\n")

    # ================= Função de Confirmação =================
    def confirm_format(self):
        drive = self.selected_usb.get() or self.selected_hd.get()
        if not drive:
            self.log("[ERRO] Nenhuma unidade selecionada para formatação.")
            return

        # Informações da unidade
        total_bytes = win32api.GetDiskFreeSpaceEx(drive)[1] + win32api.GetDiskFreeSpaceEx(drive)[0]
        total_gb = total_bytes / (1024 ** 3)
        label = win32api.GetVolumeInformation(drive)[0]
        fs = self.fs_type.get()

        # Janela de confirmação
        confirm_window = ctk.CTkToplevel(self)
        confirm_window.title("Confirmação de Formatação")
        confirm_window.geometry("450x250")
        confirm_window.grab_set()  # bloqueia a interface principal

        ctk.CTkLabel(confirm_window, text=f"Você deseja realmente apagar todos os arquivos desta unidade?",
                     font=("Arial", 14, "bold")).pack(pady=10)
        ctk.CTkLabel(confirm_window, text=f"Unidade: {drive}", font=("Arial", 12)).pack(pady=5)
        ctk.CTkLabel(confirm_window, text=f"Label: {label}", font=("Arial", 12)).pack(pady=5)
        ctk.CTkLabel(confirm_window, text=f"Tamanho: {total_gb:.2f} GB", font=("Arial", 12)).pack(pady=5)

        check_var = ctk.BooleanVar(value=False)
        checkbox = ctk.CTkCheckBox(confirm_window, text="Confirmo que desejo apagar esta unidade", variable=check_var)
        checkbox.pack(pady=10)

        btn_frame = ctk.CTkFrame(confirm_window)
        btn_frame.pack(pady=10)

        def cancel():
            confirm_window.destroy()
            self.log("[INFO] Formatação cancelada pelo usuário.")

        def confirm():
            if not check_var.get():
                return
            confirm_window.destroy()
            # FAT32 -> usa fat32format.exe
            if fs == "FAT32":
                self.format_drive(drive, fat32=True)
            else:
                # NTFS/exFAT -> usa format.exe com /Y automático
                self.format_drive(drive, fat32=False)

        ctk.CTkButton(btn_frame, text="Cancelar", command=cancel).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="Sim", command=confirm).pack(side="left", padx=10)

    # ================= Função Formatar =================
    def format_drive(self, drive, fat32=True):
        fs = self.fs_type.get()
        tipo = self.format_type.get()
        self.log(f"[INFO] Iniciando formatação: {drive} ({tipo}, {fs})")

        try:
            if fat32:
                fat32_tool = "fat32format.exe"
                if not os.path.exists(fat32_tool):
                    self.log("[ERRO] fat32format.exe não encontrado. Não é possível formatar FAT32 grande.")
                    return
                q_flag = "/Q" if tipo == "Rápida" else ""
                self.log(f"[INFO] Chamando {fat32_tool} para {drive}...")
                subprocess.run(f'echo Y | "{fat32_tool}" {drive.replace("\\","")} {q_flag}', shell=True, check=True)
                self.log(f"[OK] Formatação FAT32 concluída em {drive}")
            else:
                # NTFS/exFAT
                drive_clean = drive.rstrip("\\")  # remove barra invertida final
                q_flag = "/Q" if tipo == "Rápida" else ""
                label = "OPL"
                label = label[:11].replace(" ", "_")  # Label válido para Windows
                self.log(f"[INFO] Chamando format.exe para {drive_clean} ({fs})...")
                subprocess.run(f'format {drive_clean} /FS:{fs} {q_flag} /V:{label} /Y', shell=True, check=True)
                self.log(f"[OK] Formatação {fs} concluída em {drive_clean}")
        except PermissionError:
            self.log("[ERRO] Falha: execute o script como Administrador.")
        except subprocess.CalledProcessError as e:
            self.log(f"[ERRO] Falha na formatação de {fs} em {drive}: {e}")
        except OSError as e:
            if getattr(e, "winerror", None) == 740:
                self.log("[ERRO] Falha: operação requer privilégios de Administrador.")
            else:
                self.log(f"[ERRO] Falha na formatação: {e}")

    # ================= Função Criar Pastas OPL =================
    def create_opl_folders(self):
        drive = self.selected_usb.get() or self.selected_hd.get()
        if not drive:
            self.log("[ERRO] Nenhuma unidade selecionada para criar pastas OPL.")
            return

        opl_folders = ["CD", "DVD", "VMC", "CFG", "ART", "THM", "LNG", "CHT", "APPS"]
        for folder in opl_folders:
            path = os.path.join(drive, folder)
            try:
                os.makedirs(path, exist_ok=True)
                self.log(f"[OK] Pasta criada: {path}")
            except Exception as e:
                self.log(f"[ERRO] Não foi possível criar {path}: {e}")
        self.log("[INFO] Pastas OPL criadas com sucesso.")

    # ================= Função Logs =================
    def log(self, message: str):
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")


if __name__ == "__main__":
    app = FormatTabApp()
    app.mainloop()
