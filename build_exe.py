import os
import sys
import shutil
import subprocess

def clean_dir(dir_path):
    if os.path.exists(dir_path):
        shutil.rmtree(dir_path, ignore_errors=True)

def clean_file(file_path):
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            pass

def main():
    root_dir = os.path.abspath(os.path.dirname(__file__))
    
    print("Paso 1: Limpieza previa...")
    clean_dir(os.path.join(root_dir, "build"))
    clean_dir(os.path.join(root_dir, "dist"))
    for f in os.listdir(root_dir):
        if f.endswith(".spec"):
            clean_file(os.path.join(root_dir, f))

    print("Paso 2: Compilando con PyInstaller (Encapsulando Python)...")
    sep = os.pathsep

    py_exe = os.path.join(root_dir, "..", "Automatizacion-Coord", "python", "python.exe")
    if not os.path.exists(py_exe):
        py_exe = sys.executable

    frontend_dir = os.path.join(root_dir, "frontend")
    icon_file = os.path.join(root_dir, "robot.ico")

    # Generar robot.ico multi-resolución para soporte nativo de icono en conhost y barra de tareas
    try:
        from PIL import Image
        png_path = os.path.join(frontend_dir, "robot.png")
        if os.path.exists(png_path):
            im = Image.open(png_path)
            im.save(icon_file, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
            im.save(os.path.join(frontend_dir, "favicon.ico"), format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
            print("Icono multi-resolución generado correctamente.")
    except Exception as e:
        print(f"Aviso al generar icono: {e}")

    # Detener cualquier instancia previa de BotPicadas
    subprocess.run(["powershell", "-Command", "Stop-Process -Name 'BotPicadas' -Force -ErrorAction SilentlyContinue"], capture_output=True)

    # Localizar cacert.pem de certifi para empaquetarlo explícitamente
    cacert_file = None
    try:
        import certifi
        cacert_file = certifi.where()
    except Exception:
        pass

    pyinstaller_args = [
        py_exe, "-m", "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--noconsole",
        "--clean",
        f"--icon={icon_file}",
        "--name", "BotPicadas",
        "--add-data", f"{frontend_dir};frontend",
        "--add-data", f"{icon_file};.",
        "--collect-all", "certifi",
        "--hidden-import=requests",
        "--hidden-import=urllib3",
        "--hidden-import=charset_normalizer",
        "--hidden-import=certifi",
    ]

    for fname in ["index.html", "favicon.ico", "robot.png"]:
        fpath = os.path.join(frontend_dir, fname)
        if os.path.exists(fpath):
            pyinstaller_args.extend(["--add-data", f"{fpath};frontend"])
            pyinstaller_args.extend(["--add-data", f"{fpath};."])

    if cacert_file and os.path.exists(cacert_file):
        pyinstaller_args.extend(["--add-data", f"{cacert_file};certifi"])
        pyinstaller_args.extend(["--add-data", f"{cacert_file};."])

    pyinstaller_args.append("bot_picadas.py")

    subprocess.run(pyinstaller_args, check=True)

    print("Paso 3: Extracción a Release/...")
    release_dir = os.path.join(root_dir, "Release")
    os.makedirs(release_dir, exist_ok=True)

    # Asegurar que el proceso esté cerrado antes de reemplazar el binario
    subprocess.run(["powershell", "-Command", "Stop-Process -Name 'BotPicadas' -Force -ErrorAction SilentlyContinue"], capture_output=True)

    exe_name = "BotPicadas.exe"
    dist_exe = os.path.join(root_dir, "dist", exe_name)
    release_exe = os.path.join(release_dir, exe_name)

    if os.path.exists(dist_exe):
        if os.path.exists(release_exe):
            try:
                os.remove(release_exe)
            except Exception:
                pass
        shutil.move(dist_exe, release_exe)
        print(f"Ejecutable generado con éxito en: {release_exe}")

        # Copiar icono robot
        icofile = os.path.join(root_dir, "robot.ico")
        if os.path.exists(icofile):
            shutil.copy2(icofile, os.path.join(release_dir, "robot.ico"))

        # Copiar frontend
        fdir = os.path.join(root_dir, "frontend")
        if os.path.exists(fdir):
            shutil.copytree(fdir, os.path.join(release_dir, "frontend"), dirs_exist_ok=True)
    else:
        print("Error: No se encontró dist/BotPicadas.exe")
        return

    # Paso 3.5: Compilar Instalador por Usuario (sin permisos de administrador)
    installer_script = os.path.join(root_dir, "installer.py")
    if os.path.exists(installer_script) and os.path.exists(release_exe):
        print("Paso 3.5: Compilando instalador por usuario (Release/BotPicadas_Setup.exe)...")
        clean_dir(os.path.join(root_dir, "build"))
        clean_dir(os.path.join(root_dir, "dist"))
        setup_args = [
            py_exe, "-m", "PyInstaller",
            "--noconfirm",
            "--onefile",
            "--noconsole",
            "--clean",
            f"--icon={icon_file}",
            "--name", "BotPicadas_Setup",
            "--add-data", f"{release_exe};payload",
        ]
        if os.path.exists(icon_file):
            setup_args.extend(["--add-data", f"{icon_file};payload"])
        setup_args.append(installer_script)
        subprocess.run(setup_args, check=True)

        dist_setup = os.path.join(root_dir, "dist", "BotPicadas_Setup.exe")
        release_setup = os.path.join(release_dir, "BotPicadas_Setup.exe")
        if os.path.exists(dist_setup):
            if os.path.exists(release_setup):
                try:
                    os.remove(release_setup)
                except Exception:
                    pass
            shutil.move(dist_setup, release_setup)
            print(f"Instalador generado con éxito en: {release_setup}")

    print("Paso 4: Limpieza final...")
    clean_dir(os.path.join(root_dir, "build"))
    clean_dir(os.path.join(root_dir, "dist"))
    for f in os.listdir(root_dir):
        if f.endswith(".spec"):
            clean_file(os.path.join(root_dir, f))

    print("\n¡Encapsulado completado! El ejecutable autónomo está en: Release/BotPicadas.exe")

if __name__ == "__main__":
    main()
