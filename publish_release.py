"""
Publicador de Releases en GitHub para Bot Picadas.
Crea o actualiza la Release en GitHub con notas completas e informativas
(basadas en README.md) y sube Release/BotPicadas.exe como asset.
Uso:
    python publish_release.py [tag] [notas] [--no-build]
Ejemplo:
    python publish_release.py v1.0.0 "Lanzamiento oficial de Bot Picadas"
"""

import os
import sys
import json
import argparse
import subprocess
import requests

GITHUB_REPO = "snolls/Bot-Picadas"

def get_token():
    token = os.environ.get("GITHUB_TOKEN")
    if token and token.strip():
        return token.strip()
    try:
        proc = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            text=True,
            capture_output=True,
            timeout=3
        )
        for line in proc.stdout.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1].strip()
    except Exception:
        pass
    return None

def main():
    parser = argparse.ArgumentParser(description="Publicar release de Bot Picadas en GitHub")
    parser.add_argument("tag", nargs="?", default="v1.0.0", help="Tag del release (ej: v1.0.0)")
    parser.add_argument("notes", nargs="?", default="", help="Notas del release")
    parser.add_argument("--no-build", action="store_true", help="No volver a compilar el .exe antes de subir")
    args = parser.parse_args()

    tag = args.tag if args.tag.startswith("v") else f"v{args.tag}"
    root_dir = os.path.dirname(os.path.abspath(__file__))
    exe_path = os.path.join(root_dir, "Release", "BotPicadas.exe")

    # Localizar intérprete de python con dependencias
    py_exe = os.path.join(root_dir, "..", "Automatizacion-Coord", "python", "python.exe")
    if not os.path.exists(py_exe):
        py_exe = sys.executable

    # Cargar contenido de README.md como documentación completa
    readme_path = os.path.join(root_dir, "README.md")
    readme_content = ""
    if os.path.isfile(readme_path):
        with open(readme_path, "r", encoding="utf-8") as rf:
            readme_content = rf.read()
        # En GitHub Releases (repositorio privado), las imágenes deben apuntar al tag específico para evitar cachés
        raw_base = f"https://github.com/{GITHUB_REPO}/raw/{tag}/"
        readme_content = readme_content.replace(f"https://github.com/{GITHUB_REPO}/raw/main/", raw_base)
        readme_content = readme_content.replace(f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/", raw_base)
        readme_content = readme_content.replace('src="docs/images/', f'src="{raw_base}docs/images/')
        readme_content = readme_content.replace('](docs/images/', f']({raw_base}docs/images/')

    if args.notes and args.notes.strip():
        body = f"## 🚀 Novedades en {tag}\n\n{args.notes.strip()}\n\n---\n\n{readme_content}"
    else:
        body = readme_content if readme_content else f"Lanzamiento de Bot Picadas versión {tag}"

    # 1. Compilación
    if not args.no_build:
        print(f"[*] Compilando ejecutable para {tag}...")
        build_script = os.path.join(root_dir, "build_exe.py")
        subprocess.run([py_exe, build_script], check=True)

    if not os.path.isfile(exe_path):
        print(f"[!] Error: No se encontró el binario en {exe_path}")
        sys.exit(1)

    # 2. Token
    token = get_token()
    if not token:
        print("[!] Error: No se pudo obtener el token de GitHub (define GITHUB_TOKEN o autentica git).")
        sys.exit(1)

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "BotPicadas-Publisher"
    }

    # 3. Crear o actualizar Release
    print(f"[*] Comprobando release {tag} en {GITHUB_REPO}...")
    release_url = f"https://api.github.com/repos/{GITHUB_REPO}/releases"
    payload = {
        "tag_name": tag,
        "target_commitish": "main",
        "name": f"Bot Picadas {tag}",
        "body": body,
        "draft": False,
        "prerelease": False
    }

    resp = requests.post(release_url, headers=headers, json=payload, timeout=15)
    rel_data = None
    if resp.status_code == 422:
        print(f"[i] La release {tag} ya existía en GitHub. Obteniendo datos para actualizar...")
        resp_get = requests.get(f"https://api.github.com/repos/{GITHUB_REPO}/releases/tags/{tag}", headers=headers, timeout=15)
        if resp_get.status_code != 200:
            print(f"[!] Error al obtener release existente: HTTP {resp_get.status_code} - {resp_get.text}")
            sys.exit(1)
        rel_data = resp_get.json()
        rel_id = rel_data["id"]

        # Actualizar título y cuerpo de la release existente vía PATCH
        patch_url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/{rel_id}"
        resp_patch = requests.patch(
            patch_url,
            headers=headers,
            json={"name": f"Bot Picadas {tag}", "body": body},
            timeout=15
        )
        if resp_patch.status_code == 200:
            print(f"[OK] Release {tag} actualizada con documentación completa en GitHub.")
            rel_data = resp_patch.json()
        else:
            print(f"[!] Aviso al actualizar notas de la release: HTTP {resp_patch.status_code}")
    elif resp.status_code in (200, 201):
        rel_data = resp.json()
    else:
        print(f"[!] Error al crear release: HTTP {resp.status_code} - {resp.text}")
        sys.exit(1)

    rel_id = rel_data["id"]
    upload_url_template = rel_data.get("upload_url", "")
    upload_url = upload_url_template.split("{")[0]

    # 4. Eliminar asset anterior si ya existía
    for asset in rel_data.get("assets", []):
        if asset.get("name") == "BotPicadas.exe":
            aid = asset["id"]
            print(f"[*] Eliminando asset previo BotPicadas.exe (ID {aid})...")
            requests.delete(f"https://api.github.com/repos/{GITHUB_REPO}/releases/assets/{aid}", headers=headers, timeout=15)

    # 5. Subir binario a assets
    exe_size = os.path.getsize(exe_path)
    print(f"[*] Subiendo Release/BotPicadas.exe ({exe_size / (1024*1024):.2f} MB)...")
    with open(exe_path, "rb") as f:
        exe_bytes = f.read()

    upload_headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/octet-stream",
        "User-Agent": "BotPicadas-Publisher"
    }
    up_resp = requests.post(f"{upload_url}?name=BotPicadas.exe", headers=upload_headers, data=exe_bytes, timeout=60)
    if up_resp.status_code in (200, 201):
        print(f"\n[OK] Release {tag} publicada con éxito en GitHub!")
        print(f"[OK] Enlace: {rel_data.get('html_url')}")
    else:
        print(f"[!] Error al subir binario: HTTP {up_resp.status_code} - {up_resp.text}")
        sys.exit(1)

    # 6. Sincronizar commit y tag git local y remoto
    try:
        status_proc = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
        if status_proc.stdout.strip():
            subprocess.run(["git", "add", "bot_picadas.py", "frontend/index.html", "Release/BotPicadas.exe"], capture_output=True)
            subprocess.run(["git", "commit", "-m", f"release: {tag} - automated release commit"], capture_output=True)
            subprocess.run(["git", "push", "origin", "main"], capture_output=True)
        subprocess.run(["git", "tag", "-f", "-a", tag, "-m", body[:100]], capture_output=True)
        subprocess.run(["git", "push", "origin", "-f", tag], capture_output=True)
        print(f"[OK] Tag git {tag} sincronizado con origin.")
    except Exception as e:
        print(f"[!] Error sincronizando git: {e}")

if __name__ == "__main__":
    main()
