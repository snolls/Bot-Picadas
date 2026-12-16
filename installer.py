r"""
Instalador por usuario (sin permisos de administrador) para Bot Picadas.
Compilado a Release/BotPicadas_Setup.exe mediante build_exe.py.
Instala en %LOCALAPPDATA%\BotPicadas, registra en Agregar/Quitar Programas (HKCU),
crea accesos directos (Menú Inicio / Escritorio) y mantiene 100% intactas las
auto-actualizaciones desde GitHub Releases.
"""

import os
import sys
import json
import time
import shutil
import ctypes
import winreg
import argparse
import subprocess

APP_NAME = "Bot Picadas"
APP_DISPLAY_NAME = "Servicio del Sistema (Bot Picadas)"
APP_PUBLISHER = "snolls"
APP_VERSION = "1.5.1"
APP_EXE_NAME = "BotPicadas.exe"
UNINSTALL_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\BotPicadas"
RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def get_payload_dir() -> str:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        p = os.path.join(getattr(sys, "_MEIPASS"), "payload")
        if os.path.isdir(p):
            return p
        return getattr(sys, "_MEIPASS")
    root = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(root, "Release")


def get_desktop_dir() -> str:
    try:
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(0, 0x0010, 0, 0, buf) == 0 and buf.value:
            return buf.value
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Desktop")


def get_install_dir() -> str:
    local_app = os.environ.get("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local")
    return os.path.join(local_app, "BotPicadas")


def stop_running_app():
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Stop-Process -Name 'BotPicadas' -Force -ErrorAction SilentlyContinue"],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
    )
    time.sleep(0.6)


def create_shortcut(lnk_path: str, target_exe: str, working_dir: str, icon_path: str, args: str = "web"):
    os.makedirs(os.path.dirname(lnk_path), exist_ok=True)
    ps_script = (
        "$WshShell = New-Object -ComObject WScript.Shell; "
        f"$S = $WshShell.CreateShortcut('{lnk_path.replace(chr(39), chr(39)*2)}'); "
        f"$S.TargetPath = '{target_exe.replace(chr(39), chr(39)*2)}'; "
        f"$S.Arguments = '{args}'; "
        f"$S.WorkingDirectory = '{working_dir.replace(chr(39), chr(39)*2)}'; "
        f"$S.IconLocation = '{icon_path.replace(chr(39), chr(39)*2)},0'; "
        "$S.Description = 'Servicio del Sistema'; "
        "$S.Save()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        check=True,
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
    )


def register_hkcu_uninstall(install_dir: str, target_exe: str, icon_path: str):
    size_kb = max(1, os.path.getsize(target_exe) // 1024) if os.path.isfile(target_exe) else 15000
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_REG_PATH) as key:
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_DISPLAY_NAME)
        winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
        winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, APP_PUBLISHER)
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, install_dir)
        winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, icon_path)
        winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, f'"{target_exe}" uninstall')
        winreg.SetValueEx(key, "EstimatedSize", 0, winreg.REG_DWORD, int(size_kb))
        winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)


def set_windows_autostart(enabled: bool, target_exe: str):
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH) as key:
            if enabled:
                winreg.SetValueEx(key, "BotPicadas", 0, winreg.REG_SZ, f'"{target_exe}" web --no-browser')
            else:
                try:
                    winreg.DeleteValue(key, "BotPicadas")
                except FileNotFoundError:
                    pass
    except Exception:
        pass


def perform_install(create_start_menu: bool, create_desktop: bool, autostart: bool, launch_after: bool) -> tuple:
    payload_dir = get_payload_dir()
    src_exe = os.path.join(payload_dir, APP_EXE_NAME)
    src_ico = os.path.join(payload_dir, "robot.ico")

    if not os.path.isfile(src_exe):
        return False, f"No se encontró el paquete interno {APP_EXE_NAME}."

    install_dir = get_install_dir()
    os.makedirs(install_dir, exist_ok=True)

    stop_running_app()

    target_exe = os.path.join(install_dir, APP_EXE_NAME)
    target_ico = os.path.join(install_dir, "robot.ico")

    # Copiar binario principal e icono
    for attempt in range(8):
        try:
            shutil.copy2(src_exe, target_exe)
            break
        except PermissionError:
            stop_running_app()
            if attempt == 7:
                return False, "No se pudo sobrescribir BotPicadas.exe (archivo en uso)."

    if os.path.isfile(src_ico):
        shutil.copy2(src_ico, target_ico)
    else:
        target_ico = target_exe

    # Migrar configuración o sesión existente junto al instalador (si no existe ya en destino)
    caller_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    for fname in ("horarios_config.json", "session_cookies.json"):
        src_cfg = os.path.join(caller_dir, fname)
        dst_cfg = os.path.join(install_dir, fname)
        if os.path.isfile(src_cfg) and not os.path.isfile(dst_cfg):
            try:
                shutil.copy2(src_cfg, dst_cfg)
            except Exception:
                pass

    # Accesos directos (solo perfil de usuario, cero permisos de administrador)
    if create_start_menu:
        start_menu = os.path.join(
            os.environ.get("APPDATA") or os.path.expanduser(r"~\AppData\Roaming"),
            r"Microsoft\Windows\Start Menu\Programs",
        )
        create_shortcut(os.path.join(start_menu, f"{APP_NAME}.lnk"), target_exe, install_dir, target_ico)

    if create_desktop:
        desktop = get_desktop_dir()
        if os.path.isdir(desktop):
            create_shortcut(os.path.join(desktop, f"{APP_NAME}.lnk"), target_exe, install_dir, target_ico)

    register_hkcu_uninstall(install_dir, target_exe, target_ico)
    set_windows_autostart(autostart, target_exe)

    if launch_after:
        subprocess.Popen(
            [target_exe, "web"],
            cwd=install_dir,
            creationflags=0x00000010,  # CREATE_NEW_CONSOLE
        )

    return True, install_dir


def show_winforms_wizard() -> dict:
    """Muestra un asistente gráfico nativo de Windows (WinForms, sin UAC ni dependencias externas)."""
    install_dir = get_install_dir().replace("\\", "\\\\")
    ps_gui = f"""
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

[System.Windows.Forms.Application]::EnableVisualStyles()

$form = New-Object System.Windows.Forms.Form
$form.Text = "Instalador — {APP_NAME} v{APP_VERSION}"
$form.Size = New-Object System.Drawing.Size(470, 340)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.BackColor = [System.Drawing.Color]::FromArgb(14, 18, 22)
$form.ForeColor = [System.Drawing.Color]::FromArgb(230, 238, 244)

$lblTitle = New-Object System.Windows.Forms.Label
$lblTitle.Text = "{APP_NAME}  v{APP_VERSION}"
$lblTitle.Font = New-Object System.Drawing.Font("Segoe UI", 14, [System.Drawing.FontStyle]::Bold)
$lblTitle.ForeColor = [System.Drawing.Color]::FromArgb(41, 216, 255)
$lblTitle.Location = New-Object System.Drawing.Point(22, 18)
$lblTitle.AutoSize = $true
$form.Controls.Add($lblTitle)

$lblSub = New-Object System.Windows.Forms.Label
$lblSub.Text = "Instalación para el usuario actual (sin permisos de administrador).`nCompatible con actualizaciones automáticas desde GitHub."
$lblSub.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$lblSub.ForeColor = [System.Drawing.Color]::FromArgb(165, 180, 195)
$lblSub.Location = New-Object System.Drawing.Point(22, 50)
$lblSub.Size = New-Object System.Drawing.Size(415, 36)
$form.Controls.Add($lblSub)

$lblPath = New-Object System.Windows.Forms.Label
$lblPath.Text = "Carpeta de instalación: {install_dir}"
$lblPath.Font = New-Object System.Drawing.Font("Consolas", 8.2)
$lblPath.ForeColor = [System.Drawing.Color]::FromArgb(130, 220, 160)
$lblPath.Location = New-Object System.Drawing.Point(22, 94)
$lblPath.Size = New-Object System.Drawing.Size(420, 22)
$form.Controls.Add($lblPath)

$chkStart = New-Object System.Windows.Forms.CheckBox
$chkStart.Text = "Crear acceso directo en el Menú Inicio"
$chkStart.Checked = $true
$chkStart.Location = New-Object System.Drawing.Point(26, 128)
$chkStart.AutoSize = $true
$form.Controls.Add($chkStart)

$chkDesk = New-Object System.Windows.Forms.CheckBox
$chkDesk.Text = "Crear acceso directo en el Escritorio"
$chkDesk.Checked = $true
$chkDesk.Location = New-Object System.Drawing.Point(26, 156)
$chkDesk.AutoSize = $true
$form.Controls.Add($chkDesk)

$chkAuto = New-Object System.Windows.Forms.CheckBox
$chkAuto.Text = "Iniciar automáticamente al arrancar Windows"
$chkAuto.Checked = $false
$chkAuto.Location = New-Object System.Drawing.Point(26, 184)
$chkAuto.AutoSize = $true
$form.Controls.Add($chkAuto)

$chkLaunch = New-Object System.Windows.Forms.CheckBox
$chkLaunch.Text = "Abrir aplicación al finalizar la instalación"
$chkLaunch.Checked = $true
$chkLaunch.Location = New-Object System.Drawing.Point(26, 212)
$chkLaunch.AutoSize = $true
$form.Controls.Add($chkLaunch)

$btnInstall = New-Object System.Windows.Forms.Button
$btnInstall.Text = "Instalar"
$btnInstall.Location = New-Object System.Drawing.Point(242, 255)
$btnInstall.Size = New-Object System.Drawing.Size(96, 32)
$btnInstall.BackColor = [System.Drawing.Color]::FromArgb(20, 140, 175)
$btnInstall.ForeColor = [System.Drawing.Color]::White
$btnInstall.FlatStyle = "Flat"
$btnInstall.DialogResult = [System.Windows.Forms.DialogResult]::OK
$form.Controls.Add($btnInstall)

$btnCancel = New-Object System.Windows.Forms.Button
$btnCancel.Text = "Cancelar"
$btnCancel.Location = New-Object System.Drawing.Point(346, 255)
$btnCancel.Size = New-Object System.Drawing.Size(90, 32)
$btnCancel.BackColor = [System.Drawing.Color]::FromArgb(45, 52, 60)
$btnCancel.ForeColor = [System.Drawing.Color]::White
$btnCancel.FlatStyle = "Flat"
$btnCancel.DialogResult = [System.Windows.Forms.DialogResult]::Cancel
$form.Controls.Add($btnCancel)

$form.AcceptButton = $btnInstall
$form.CancelButton = $btnCancel

$res = $form.ShowDialog()
if ($res -eq [System.Windows.Forms.DialogResult]::OK) {{
    @{{
        confirmed = $true
        start_menu = $chkStart.Checked
        desktop = $chkDesk.Checked
        autostart = $chkAuto.Checked
        launch = $chkLaunch.Checked
    }} | ConvertTo-Json -Compress
}} else {{
    '{{"confirmed":false}}'
}}
"""
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-STA", "-Command", ps_gui],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
    )
    out = (proc.stdout or "").strip().splitlines()
    for line in reversed(out):
        if line.strip().startswith("{"):
            try:
                return json.loads(line.strip())
            except Exception:
                pass
    return {"confirmed": False}


def show_message_box(title: str, text: str, is_error: bool = False):
    import ctypes
    flags = 0x10 if is_error else 0x40
    ctypes.windll.user32.MessageBoxW(0, text, title, flags)


def main():
    parser = argparse.ArgumentParser(description=f"Instalador {APP_NAME} v{APP_VERSION}")
    parser.add_argument("--silent", action="store_true", help="Instalación silenciosa sin ventana")
    parser.add_argument("--no-launch", action="store_true", help="No abrir la app al finalizar")
    args = parser.parse_args()

    if args.silent:
        ok, info = perform_install(True, True, False, not args.no_launch)
        if not ok:
            print(f"[ERROR] {info}")
            sys.exit(1)
        print(f"[OK] Instalado en: {info}")
        return

    choice = show_winforms_wizard()
    if not choice.get("confirmed"):
        return

    ok, info = perform_install(
        create_start_menu=bool(choice.get("start_menu", True)),
        create_desktop=bool(choice.get("desktop", True)),
        autostart=bool(choice.get("autostart", False)),
        launch_after=bool(choice.get("launch", True)) and not args.no_launch,
    )
    if ok:
        show_message_box(
            f"{APP_NAME} v{APP_VERSION}",
            f"Instalación completada con éxito en:\n{info}\n\n"
            "Puedes desinstalarla en cualquier momento desde Configuración → Aplicaciones.\n"
            "Las actualizaciones futuras desde GitHub funcionarán automáticamente sin permisos de administrador.",
            is_error=False,
        )
    else:
        show_message_box(f"Error de instalación — {APP_NAME}", str(info), is_error=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
