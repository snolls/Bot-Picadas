"""
Bot Picadas - Control Horario Automatizado
Arquitectura:
1. Autenticación SSO Edge vía Chrome DevTools Protocol (CDP) -> session_cookies.json.
2. Peticiones REST nativas ultra-rápidas vía requests.Session con verificación TLS estricta.
3. Servidor Web local interactivo (127.0.0.1:8090) y modo CLI.
"""

import os
import sys
import time
import json
import socket
import base64
import struct
import shutil
import argparse
import datetime
import threading
import tempfile
import webbrowser
import subprocess
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from typing import Optional, Dict, Any, List, Tuple
import requests
import re

# Limpiar variables SSL si no son archivos válidos en disco
for _var in ["REQUESTS_CA_BUNDLE", "SSL_CERT_FILE"]:
    if _var in os.environ and not os.path.isfile(os.environ[_var]):
        del os.environ[_var]

def get_ca_bundle_path() -> Optional[str]:
    bundle_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    base_dir = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(bundle_dir, "certifi", "cacert.pem"),
        os.path.join(bundle_dir, "cacert.pem"),
        os.path.join(base_dir, "certifi", "cacert.pem"),
        os.path.join(base_dir, "cacert.pem"),
    ]
    try:
        import certifi
        candidates.append(certifi.where())
    except Exception:
        pass
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None

DEFAULT_WEB_PORT = 8090
_LOCK = threading.Lock()

def get_portal_url() -> str:
    env_url = os.environ.get("PORTAL_URL", "").strip()
    if env_url:
        return env_url
    cfg = load_config()
    return str(cfg.get("portal_url", "") or "").strip()

def get_portal_origin(url: Optional[str] = None) -> str:
    u = url or get_portal_url()
    if not u:
        return ""
    p = urllib.parse.urlparse(u)
    return f"{p.scheme}://{p.netloc}" if p.scheme and p.netloc else ""

def get_portal_host(url: Optional[str] = None) -> str:
    u = url or get_portal_url()
    if not u:
        return ""
    return (urllib.parse.urlparse(u).hostname or "").lower()

def get_bundle_dir() -> str:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return getattr(sys, "_MEIPASS")
    return os.path.dirname(os.path.abspath(__file__))

def get_base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def get_cookie_file() -> str:
    f1 = os.path.join(get_base_dir(), "session_cookies.json")
    if os.path.exists(f1):
        return f1
    parent_f = os.path.join(os.path.dirname(get_base_dir()), "session_cookies.json")
    if os.path.exists(parent_f):
        return parent_f
    return f1

def get_config_file() -> str:
    f1 = os.path.join(get_base_dir(), "horarios_config.json")
    if os.path.exists(f1):
        return f1
    # Soporte desarrollo: si se ejecuta desde Release/, buscar en raíz del proyecto
    if os.path.basename(get_base_dir()).lower() == "release":
        parent_f = os.path.join(os.path.dirname(get_base_dir()), "horarios_config.json")
        if os.path.exists(parent_f):
            return parent_f
    return f1

def get_default_dias_config() -> Dict[str, Any]:
    nombres = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    res = {}
    for i in range(7):
        res[str(i)] = {
            "nombre": nombres[i],
            "activo": (i < 5),
            "partido": False,
            "entrada_1": "08:00",
            "salida_1": "15:00" if i == 4 else "16:30",
            "entrada_2": "15:30",
            "salida_2": "19:00",
            "tipo": "Cliente"
        }
    return res

def purge_past_festivos(cfg: Dict[str, Any]) -> bool:
    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
    festivos = cfg.get("festivos", [])
    if not festivos:
        return False
    nuevos = []
    purged = False
    for f in festivos:
        f_date = f if isinstance(f, str) else (f.get("fecha") if isinstance(f, dict) else "")
        if f_date and f_date >= today_str:
            nuevos.append(f)
        else:
            purged = True
    if purged:
        cfg["festivos"] = nuevos
    return purged

def get_festivo_info(fecha_str: str, cfg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    festivos = cfg.get("festivos", [])
    for f in festivos:
        if isinstance(f, str) and f == fecha_str:
            return {"fecha": f, "motivo": "Día festivo / Excepción", "tipo": "festivo"}
        elif isinstance(f, dict) and f.get("fecha") == fecha_str:
            if f.get("tipo") == "reducida":
                continue
            return {"fecha": f.get("fecha"), "motivo": f.get("motivo") or "Día festivo / Excepción", "tipo": "festivo"}
    return None

def get_jornada_reducida_info(fecha_str: str, cfg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    festivos = cfg.get("festivos", [])
    for f in festivos:
        if isinstance(f, dict) and f.get("fecha") == fecha_str and f.get("tipo") == "reducida":
            return {
                "fecha": f.get("fecha"),
                "motivo": f.get("motivo") or "Jornada reducida",
                "tipo": "reducida",
                "entrada": f.get("entrada") or "07:30",
                "salida": f.get("salida") or "15:30",
            }
    return None

def load_config() -> Dict[str, Any]:
    cpath = get_config_file()
    default_cfg = {
        "portal_url": "",
        "auto_enabled": False,
        "salida_programada_hoy": None,
        "fecha_programada_hoy": None,
        "festivos": [],
        "pipboy_theme": "green",
        "ui_skin": "pipboy",
        "sfx_enabled": True,
        "vats_hunt": True,
        "dias_config": get_default_dias_config()
    }
    if os.path.exists(cpath):
        try:
            with open(cpath, "r", encoding="utf-8") as f:
                saved = json.load(f)
                if isinstance(saved, dict):
                    if "portal_url" in saved and isinstance(saved["portal_url"], str):
                        default_cfg["portal_url"] = saved["portal_url"].strip()
                    if "auto_enabled" in saved:
                        default_cfg["auto_enabled"] = bool(saved["auto_enabled"])
                    if "salida_programada_hoy" in saved:
                        default_cfg["salida_programada_hoy"] = saved["salida_programada_hoy"]
                    if "fecha_programada_hoy" in saved:
                        default_cfg["fecha_programada_hoy"] = saved["fecha_programada_hoy"]
                    if "festivos" in saved and isinstance(saved["festivos"], list):
                        default_cfg["festivos"] = saved["festivos"]
                    if "pipboy_theme" in saved and isinstance(saved["pipboy_theme"], str):
                        default_cfg["pipboy_theme"] = saved["pipboy_theme"]
                    if "ui_skin" in saved and saved["ui_skin"] in ("pipboy", "codec", "diablo"):
                        default_cfg["ui_skin"] = saved["ui_skin"]
                    if "sfx_enabled" in saved:
                        default_cfg["sfx_enabled"] = bool(saved["sfx_enabled"])
                    if "vats_hunt" in saved:
                        default_cfg["vats_hunt"] = bool(saved["vats_hunt"])
                    if "dias_config" in saved and isinstance(saved["dias_config"], dict):
                        for k, v in saved["dias_config"].items():
                            if k in default_cfg["dias_config"] and isinstance(v, dict):
                                default_cfg["dias_config"][k].update(v)
        except Exception:
            pass
    else:
        # Si no existe, guardar configuración por defecto inmediatamente
        try:
            with open(cpath, "w", encoding="utf-8") as f:
                json.dump(default_cfg, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    if purge_past_festivos(default_cfg):
        save_config(default_cfg)
    return default_cfg

def save_config(cfg: Dict[str, Any]):
    cpath = get_config_file()
    try:
        with open(cpath, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        if os.path.basename(get_base_dir()).lower() == "release":
            parent_cpath = os.path.join(os.path.dirname(get_base_dir()), "horarios_config.json")
            if os.path.abspath(parent_cpath) != os.path.abspath(cpath) and os.path.exists(os.path.dirname(parent_cpath)):
                try:
                    shutil.copy2(cpath, parent_cpath)
                except Exception:
                    pass
    except Exception as e:
        print("[!] Error guardando config:", e)

def set_salida_programada_hoy(hora: Optional[str]):
    cfg = load_config()
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    cfg["salida_programada_hoy"] = hora
    cfg["fecha_programada_hoy"] = today if hora else None
    save_config(cfg)
    if hora:
        print(f"[*] Salida programada para hoy ({today}) a las {hora}")
    else:
        print(f"[*] Salida programada de hoy cancelada.")

def calcular_proxima_accion() -> Optional[Dict[str, Any]]:
    cfg = load_config()
    now = datetime.datetime.now()
    today = now.strftime("%Y-%m-%d")
    current_time_str = now.strftime("%H:%M")

    # 1. Prioridad: salida manual programada para hoy (si hoy no es festivo)
    festivo_hoy = get_festivo_info(today, cfg)
    if not festivo_hoy and cfg.get("salida_programada_hoy") and cfg.get("fecha_programada_hoy") == today:
        target_hora = cfg["salida_programada_hoy"]
        if target_hora > current_time_str:
            return {
                "accion": "salida",
                "hora": target_hora,
                "motivo": "Salida puntual programada",
                "hoy": True,
                "tipo": "Cliente"
            }

    # 2. Horario recurrente por días si está activo
    if cfg.get("auto_enabled"):
        dias_cfg = cfg.get("dias_config", {})
        for offset in range(14):
            target_date = now + datetime.timedelta(days=offset)
            target_date_str = target_date.strftime("%Y-%m-%d")
            
            # Omitir días marcados como festivos o excepciones
            if get_festivo_info(target_date_str, cfg):
                continue

            weekday_str = str(target_date.weekday())
            day_cfg = dias_cfg.get(weekday_str, {})
            reducida = get_jornada_reducida_info(target_date_str, cfg)

            slots = []
            if reducida:
                if reducida.get("entrada"):
                    slots.append((reducida["entrada"], "entrada", "Jornada reducida - Entrada"))
                if reducida.get("salida"):
                    slots.append((reducida["salida"], "salida", "Jornada reducida - Salida"))
            else:
                if not day_cfg.get("activo"):
                    continue
                if day_cfg.get("entrada_1"):
                    slots.append((day_cfg["entrada_1"], "entrada", "Tramo 1 - Entrada"))
                if day_cfg.get("salida_1"):
                    slots.append((day_cfg["salida_1"], "salida", "Tramo 1 - Salida"))

                if day_cfg.get("partido"):
                    if day_cfg.get("entrada_2"):
                        slots.append((day_cfg["entrada_2"], "entrada", "Tramo 2 - Entrada"))
                    if day_cfg.get("salida_2"):
                        slots.append((day_cfg["salida_2"], "salida", "Tramo 2 - Salida"))

            slots.sort(key=lambda x: x[0])
            day_name = day_cfg.get("nombre", f"Día {weekday_str}")
            tipo = day_cfg.get("tipo", "Cliente")

            if offset == 0:
                for slot_time, slot_action, slot_label in slots:
                    if slot_time > current_time_str:
                        return {
                            "accion": slot_action,
                            "hora": slot_time,
                            "motivo": f"Hoy {day_name} ({slot_label})",
                            "hoy": True,
                            "tipo": tipo
                        }
            else:
                if slots:
                    slot_time, slot_action, slot_label = slots[0]
                    fecha_str = target_date.strftime("%d/%m")
                    return {
                        "accion": slot_action,
                        "hora": slot_time,
                        "motivo": f"{day_name} {fecha_str} ({slot_label})",
                        "hoy": False,
                        "fecha": fecha_str,
                        "tipo": tipo
                    }

    return None

_LAST_AUTO_PUNCH = {}

def scheduler_worker():
    """Hilo demonio que ejecuta fichajes automáticos según la programación semanal por días."""
    print("[*] Programador de horarios en segundo plano iniciado.")
    while True:
        try:
            time.sleep(15)
            # Si la sesión está cerrada (sin cookies), no ejecutar fichajes automáticos
            if not os.path.exists(get_cookie_file()):
                continue

            now = datetime.datetime.now()
            today = now.strftime("%Y-%m-%d")
            hhmm = now.strftime("%H:%M")
            weekday_str = str(now.weekday())

            cfg = load_config()

            # Comprobar si hoy es día festivo o excepción programada
            festivo_hoy = get_festivo_info(today, cfg)
            if festivo_hoy:
                continue

            # A. Comprobar salida puntual de hoy
            salida_hoy = cfg.get("salida_programada_hoy")
            fecha_hoy = cfg.get("fecha_programada_hoy")
            if salida_hoy and fecha_hoy == today:
                minute_key = f"{today}_{salida_hoy}_salida"
                if hhmm == salida_hoy and _LAST_AUTO_PUNCH.get("salida_hoy") != f"{today}_{salida_hoy}" and not _LAST_AUTO_PUNCH.get(minute_key):
                    print(f"\n[AUTO-SCHEDULER] Ejecutando SALIDA puntual programada ({salida_hoy})...")
                    _LAST_AUTO_PUNCH["salida_hoy"] = f"{today}_{salida_hoy}"
                    _LAST_AUTO_PUNCH[minute_key] = True
                    res = ejecutar_fichaje_api("salida", tipo_fichaje="Cliente", retry_if_cooldown=True, skip_if_same_last=True)
                    print("[AUTO-SCHEDULER] Resultado salida puntual:", res.get("status"))
                    cfg["salida_programada_hoy"] = None
                    save_config(cfg)
                    continue

            # B. Horario recurrente del día de hoy (o jornada reducida si aplica)
            if cfg.get("auto_enabled"):
                dias_cfg = cfg.get("dias_config", {})
                day_cfg = dias_cfg.get(weekday_str, {})
                reducida_hoy = get_jornada_reducida_info(today, cfg)
                if reducida_hoy or day_cfg.get("activo"):
                    tipo = day_cfg.get("tipo", "Cliente")

                    if reducida_hoy:
                        slots_to_check = [
                            ("red_entrada", "entrada", reducida_hoy.get("entrada")),
                            ("red_salida", "salida", reducida_hoy.get("salida")),
                        ]
                    else:
                        slots_to_check = [
                            ("entrada_1", "entrada", day_cfg.get("entrada_1")),
                            ("salida_1", "salida", day_cfg.get("salida_1")),
                        ]
                        if day_cfg.get("partido"):
                            slots_to_check.extend([
                                ("entrada_2", "entrada", day_cfg.get("entrada_2")),
                                ("salida_2", "salida", day_cfg.get("salida_2")),
                            ])

                    for slot_id, action, slot_time in slots_to_check:
                        if slot_time and hhmm == slot_time:
                            key = f"{today}_{weekday_str}_{slot_id}_{slot_time}"
                            minute_key = f"{today}_{slot_time}_{action}"
                            if _LAST_AUTO_PUNCH.get(key) != key and not _LAST_AUTO_PUNCH.get(minute_key):
                                _LAST_AUTO_PUNCH[key] = key
                                _LAST_AUTO_PUNCH[minute_key] = True
                                print(f"\n[AUTO-SCHEDULER] Ejecutando {action.upper()} ({day_cfg.get('nombre')} {slot_id}={slot_time}, {tipo})...")
                                res = ejecutar_fichaje_api(action, tipo_fichaje=tipo, retry_if_cooldown=True, skip_if_same_last=True)
                                print(f"[AUTO-SCHEDULER] Resultado {action}:", res.get("status"))

        except Exception as e:
            print("[AUTO-SCHEDULER] Error en bucle:", e)

def get_profile_dir() -> str:
    pdir = os.path.join(tempfile.gettempdir(), "bot_picadas_edge_profile")
    os.makedirs(pdir, exist_ok=True)
    return pdir

def find_edge_path() -> Optional[str]:
    candidates = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%LocalAppData%\Microsoft\Edge\Application\msedge.exe"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return shutil.which("msedge")

# -------------------------------------------------------------
# 1. CDP LOGIN & COOKIE CAPTURE (Estilo edge_login.py)
# -------------------------------------------------------------
def _cdp_call(port: int, method: str, params: Optional[Dict[str, Any]] = None, timeout: float = 3.0) -> Optional[Dict[str, Any]]:
    try:
        ver_url = f"http://127.0.0.1:{port}/json/version"
        req_ver = urllib.request.Request(ver_url, headers={"User-Agent": "BotPicadas/1.0"})
        with urllib.request.urlopen(req_ver, timeout=timeout) as r:
            info = json.loads(r.read())
        ws_url = info.get("webSocketDebuggerUrl")
        if not ws_url:
            return None
        
        parsed = urllib.parse.urlparse(ws_url)
        host, p, path = parsed.hostname or "127.0.0.1", parsed.port or port, parsed.path
        
        s = socket.create_connection((host, p), timeout=timeout)
        s.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode("utf-8")
        req_str = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{p}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        s.sendall(req_str.encode("utf-8"))
        resp = s.recv(4096)
        if b" 101 " not in resp and b"101" not in resp:
            s.close()
            return None
        
        payload_bytes = json.dumps({"id": 1, "method": method, "params": params or {}}).encode("utf-8")
        mask = os.urandom(4)
        length = len(payload_bytes)
        if length < 126:
            header = bytes([0x81, 0x80 | length]) + mask
        elif length < 65536:
            header = bytes([0x81, 0x80 | 126]) + struct.pack(">H", length) + mask
        else:
            header = bytes([0x81, 0x80 | 127]) + struct.pack(">Q", length) + mask
        
        masked_payload = bytearray(payload_bytes[i] ^ mask[i % 4] for i in range(length))
        s.sendall(header + masked_payload)
        
        data = b""
        start_time = time.time()
        while time.time() - start_time < timeout:
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
            if len(data) > 2:
                plen = data[1] & 0x7F
                if plen < 126:
                    actual_len = plen
                    off = 2
                elif plen == 126:
                    if len(data) < 4:
                        continue
                    actual_len = struct.unpack(">H", data[2:4])[0]
                    off = 4
                else:
                    if len(data) < 10:
                        continue
                    actual_len = struct.unpack(">Q", data[2:10])[0]
                    off = 10
                
                if len(data) >= off + actual_len:
                    res_raw = data[off:off + actual_len].decode("utf-8", errors="ignore")
                    s.close()
                    return json.loads(res_raw)
        s.close()
    except Exception:
        pass
    return None

def trigger_edge_login(visible: bool = False, timeout_seconds: int = 60) -> bool:
    """Abre Edge para capturar cookies de sesión del portal y las guarda localmente."""
    portal_url = get_portal_url()
    if not portal_url:
        return False
    portal_host = get_portal_host(portal_url)
    edge_exe = find_edge_path()
    if not edge_exe:
        return False
        
    pdir = get_profile_dir()

    # Limpiar ficheros de bloqueo huérfanos de Edge
    for lock_name in ["SingletonLock", "SingletonCookie", "SingletonSocket", "lockfile"]:
        lp = os.path.join(pdir, lock_name)
        if os.path.exists(lp):
            try:
                os.remove(lp)
            except Exception:
                pass

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        
    cmd = [
        edge_exe,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={pdir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-features=msEdgeSidebarV2,msHub,msEdgeStartupBoost",
        f"--app={portal_url}"
    ]
    if not visible:
        cmd.extend(["--window-size=920,800"])
        
    proc = subprocess.Popen(cmd)
    captured = {}
    cookie_list = []
    start_time = time.time()
    
    try:
        cdp_ready = False
        for _ in range(30):
            time.sleep(0.5)
            check = _cdp_call(port, "Storage.getCookies", timeout=1.5)
            if check and "result" in check:
                cdp_ready = True
                break
        if not cdp_ready:
            return False
            
        while time.time() - start_time < timeout_seconds:
            time.sleep(1.0)
            res = _cdp_call(port, "Storage.getCookies", timeout=2.0)
            if not res or "result" not in res:
                continue
            raw_cookies = res["result"].get("cookies", [])
            has_session = False
            for c in raw_cookies:
                dom = c.get("domain", "")
                name = c.get("name", "")
                if portal_host and portal_host in dom.lower():
                    captured[name] = c.get("value")
                    cookie_list.append(c)
                    if "SessionId" in name or "Cookies" in name or "AUTH" in name.upper():
                        has_session = True
            if has_session and len(captured) >= 2:
                try:
                    _cdp_call(port, "Browser.close", timeout=0.8)
                except Exception:
                    pass
                break
    finally:
        try:
            _cdp_call(port, "Browser.close", timeout=0.5)
        except Exception:
            pass
        if proc and proc.pid:
            try:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, timeout=2)
            except Exception:
                pass
                
    if captured:
        cfile = get_cookie_file()
        with open(cfile, "w", encoding="utf-8") as f:
            json.dump({"cookies": captured, "cookie_list": cookie_list, "updated_at": time.time()}, f, indent=2)
        return True
    return False

# -------------------------------------------------------------
# 2. SESIÓN HTTP NATIVA
# -------------------------------------------------------------
def get_saved_portal_session() -> Optional[requests.Session]:
    cfile = get_cookie_file()
    if not os.path.exists(cfile):
        return None
    try:
        with open(cfile, "r", encoding="utf-8") as f:
            data = json.load(f)
        cookie_list = data.get("cookie_list", [])
        if not cookie_list:
            return None
        session = requests.Session()
        ca = get_ca_bundle_path()
        session.verify = ca if ca else True
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0"
        })
        default_domain = get_portal_host()
        for c in cookie_list:
            session.cookies.set(
                c["name"],
                c["value"],
                domain=c.get("domain", default_domain),
                path=c.get("path", "/")
            )
        return session
    except Exception:
        return None

def ensure_active_session(force_refresh: bool = False, visible: bool = False) -> requests.Session:
    portal_url = get_portal_url()
    if not portal_url:
        raise Exception("URL del portal no configurada. Configura 'portal_url' en el panel o en horarios_config.json.")
    portal_path = urllib.parse.urlparse(portal_url).path.lower() or "/"
    if not force_refresh:
        session = get_saved_portal_session()
        if session:
            try:
                r = session.get(portal_url, timeout=8, allow_redirects=True)
                if r.status_code == 200 and portal_path in r.url.lower():
                    return session
            except Exception:
                pass
                
    ok = trigger_edge_login(visible=visible)
    if not ok:
        raise Exception("Error al capturar cookies de sesión con Edge.")
    session = get_saved_portal_session()
    if not session:
        raise Exception("No se pudo iniciar sesión en el portal.")
    return session

def logout_session() -> bool:
    """Elimina las cookies y sesión guardada localmente."""
    cfile = get_cookie_file()
    if os.path.exists(cfile):
        try:
            os.remove(cfile)
            print("[*] Sesión cerrada y cookies eliminadas.")
            return True
        except Exception as e:
            print("[!] Error al eliminar cookies:", e)
    return True

def parse_fichajes_html(html: str) -> Dict[str, Any]:
    # 1. Información del usuario conectado
    user_name = ""
    user_email = ""
    m_user = re.search(r'id="lblUsuarioConectado"[^>]*>Usuario:\s*(?:[0-9A-Z]+\s+)?([^<]+)</span>', html)
    if m_user:
        user_name = m_user.group(1).strip()
    if not user_name:
        m_name = re.search(r'name="[^"]*txtNombre"[^>]*value="([^"]+)"', html)
        if m_name:
            user_name = m_name.group(1).strip()

    m_email = re.search(r'name="[^"]*txtCorreo"[^>]*value="([^"]+)"', html)
    if m_email:
        user_email = m_email.group(1).strip()

    # 2. Histórico de fichajes del día actual
    rows = []
    for m in re.finditer(r'<div class="fichaje-row\s+(entrada|salida)">[\s\S]*?<div class="fichaje-time">([^<]+)</div>(?:[\s\S]*?<div class="fichaje-location">([^<]+)</div>)?', html):
        t = m.group(1).strip()
        h = m.group(2).strip()
        loc = m.group(3).strip() if m.group(3) else "Cliente"
        rows.append({"tipo": t, "hora": h, "ubicacion": loc})

    ultimo = rows[-1] if rows else {"tipo": "ninguno", "hora": ""}
    return {
        "tipo": ultimo.get("tipo"),
        "hora": ultimo.get("hora"),
        "total": len(rows),
        "fichajes_hoy": rows,
        "usuario": {
            "nombre": user_name or "Usuario",
            "correo": user_email or "",
            "conectado": bool(user_name or user_email)
        }
    }

def obtener_estado() -> Dict[str, Any]:
    with _LOCK:
        try:
            portal_url = get_portal_url()
            if not portal_url:
                return {"status": "unconfigured", "message": "URL del portal no configurada"}
            portal_path = urllib.parse.urlparse(portal_url).path.lower() or "/"
            session = ensure_active_session()
            r = session.get(portal_url, timeout=10)
            if r.status_code == 200 and portal_path in r.url.lower():
                st = parse_fichajes_html(r.text)
                return {
                    "status": "success",
                    "ultimo_fichaje": {"tipo": st.get("tipo"), "hora": st.get("hora"), "total": st.get("total")},
                    "fichajes_hoy": st.get("fichajes_hoy", []),
                    "usuario": st.get("usuario", {}),
                    "message": f"Último fichaje: {st.get('tipo')} ({st.get('hora') or 'sin fichajes'})"
                }
            return {"status": "error", "message": "Sesión inválida o expirada"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

def ejecutar_fichaje_api(accion: str, tipo_fichaje: str = "Cliente", retry_if_cooldown: bool = True, visible: bool = False, skip_if_same_last: bool = False) -> Dict[str, Any]:
    with _LOCK:
        try:
            portal_url = get_portal_url()
            if not portal_url:
                return {"status": "error", "message": "URL del portal no configurada"}
            portal_path = urllib.parse.urlparse(portal_url).path.lower() or "/"
            session = ensure_active_session(visible=visible)
            r = session.get(portal_url, timeout=10)
            if r.status_code != 200 or portal_path not in r.url.lower():
                session = ensure_active_session(force_refresh=True, visible=visible)
                r = session.get(portal_url, timeout=10)

            html = r.text
            ultimo_fichaje = parse_fichajes_html(html)

            target_action = accion.lower()
            if target_action == "status":
                return {"status": "success", "ultimo_fichaje": ultimo_fichaje}

            if target_action == "auto":
                if ultimo_fichaje.get("tipo") == "entrada":
                    target_action = "salida"
                else:
                    target_action = "entrada"

            if skip_if_same_last and ultimo_fichaje.get("tipo") == target_action:
                return {
                    "status": "skipped",
                    "message": f"Último fichaje ya es {target_action} ({ultimo_fichaje.get('hora')}). Omitido duplicado.",
                    "ultimo_fichaje": ultimo_fichaje
                }

            # Extraer campos de ASP.NET
            post_data = {}
            for field in ["__VIEWSTATE", "__VIEWSTATEGENERATOR", "__PREVIOUSPAGE", "__EVENTVALIDATION"]:
                m = re.search(rf'id="{field}"\s+value="([^"]*)"', html)
                if not m:
                    m = re.search(rf'name="{field}"\s+value="([^"]*)"', html)
                if m:
                    post_data[field] = m.group(1)

            btn_target = "_ctl0:MainContent:btn_Entrar" if target_action == "entrada" else "_ctl0:MainContent:btn_Salir"
            now = datetime.datetime.now()
            fecha_sel = now.strftime("%d/%m/%Y")
            mes_cal = now.strftime("%Y-%m-01")

            payload = {
                "__EVENTTARGET": btn_target,
                "__EVENTARGUMENT": "",
                "__LASTFOCUS": "",
                "_ctl0:estadoFiltros": "visible",
                "_ctl0:ddlSelIdiomaNavbar": "Castellano",
                "_ctl0:ddlSelIdioma": "Castellano",
                "_ctl0:MainContent:hdnFechaSeleccionada": fecha_sel,
                "_ctl0:MainContent:hdnMesCalendario": mes_cal,
                "_ctl0:MainContent:hdnTimeOffset": "-60",
                "_ctl0:MainContent:DropDownList_Incidencias": "0",
                "_ctl0:MainContent:hdnTipoFichaje": tipo_fichaje,
                "_ctl0:MainContent:hdnPermiteOficina": "false",
                "tipoFichajeEntrada": tipo_fichaje,
                "oficinaSeleccionada": "",
                "incidenciaSeleccionada": "0"
            }
            payload.update(post_data)

            headers = {
                "Referer": portal_url,
                "Origin": get_portal_origin(portal_url),
                "Content-Type": "application/x-www-form-urlencoded"
            }

            def do_post():
                return session.post(portal_url, data=payload, headers=headers, timeout=15, allow_redirects=True)

            res = do_post()

            # Comprobar restricción de mismo minuto
            if "mismo minuto" in res.text.lower():
                if retry_if_cooldown:
                    print("[*] Restricción detectada (mismo minuto). Esperando 60s...")
                    time.sleep(61)
                    # Re-obtener viewstate fresco
                    r_fresh = session.get(portal_url, timeout=10)
                    for field in ["__VIEWSTATE", "__VIEWSTATEGENERATOR", "__PREVIOUSPAGE", "__EVENTVALIDATION"]:
                        m = re.search(rf'name="{field}"\s+value="([^"]*)"', r_fresh.text)
                        if m:
                            payload[field] = m.group(1)
                    res = do_post()

            if "mismo minuto" in res.text.lower():
                return {
                    "status": "cooldown",
                    "message": "No se puede fichar en el mismo minuto. Inténtelo más tarde.",
                    "ultimo_fichaje": ultimo_fichaje
                }

            nuevo_fichaje = parse_fichajes_html(res.text)
            return {
                "status": "success",
                "accion": target_action,
                "tipo_fichaje": tipo_fichaje,
                "nuevo_fichaje": {"tipo": nuevo_fichaje.get("tipo"), "hora": nuevo_fichaje.get("hora"), "total": nuevo_fichaje.get("total")},
                "fichajes_hoy": nuevo_fichaje.get("fichajes_hoy", []),
                "usuario": nuevo_fichaje.get("usuario", {})
            }

        except Exception as e:
            return {"status": "error", "message": str(e)}

# -------------------------------------------------------------
# 2.5. AUTO-ACTUALIZACIÓN DESDE GITHUB RELEASES
# -------------------------------------------------------------
APP_VERSION = "1.5.3"
GITHUB_REPO = "snolls/Bot-Picadas"

def get_github_token() -> Optional[str]:
    token = os.environ.get("GITHUB_TOKEN")
    if token and token.strip():
        return token.strip()
    cfg = load_config()
    if cfg.get("github_token"):
        return str(cfg["github_token"]).strip()
    return None

def parse_semver(v_str: str) -> Tuple[int, ...]:
    clean = re.sub(r'^[^\d]*', '', str(v_str).strip())
    parts = []
    for p in re.split(r'[\.\-\_]', clean):
        if p.isdigit():
            parts.append(int(p))
        else:
            break
    return tuple(parts) if parts else (0,)

_LAST_UPDATE_CHECK = {"timestamp": 0.0, "result": None}

def _check_updates_via_web_redirect(ca: Optional[str]) -> Optional[Dict[str, Any]]:
    """Consulta la última release vía redirección web de GitHub (sin límite de API 60/h por IP)."""
    try:
        web_url = f"https://github.com/{GITHUB_REPO}/releases/latest"
        r = requests.get(
            web_url,
            headers={"User-Agent": "BotPicadas-Updater"},
            timeout=8,
            allow_redirects=False,
            verify=ca if ca else True
        )
        loc = r.headers.get("Location", "")
        if r.status_code in (301, 302, 303, 307, 308) and "/releases/tag/" in loc:
            tag = loc.rsplit("/releases/tag/", 1)[-1].split("?")[0].split("#")[0].strip()
            if tag:
                dl_url = f"https://github.com/{GITHUB_REPO}/releases/download/{tag}/BotPicadas.exe"
                return {
                    "update_available": (parse_semver(tag) > parse_semver(APP_VERSION)),
                    "current_version": APP_VERSION,
                    "latest_version": tag,
                    "release_name": tag,
                    "release_notes": f"Nueva versión {tag} disponible en GitHub Releases.",
                    "published_at": None,
                    "html_url": loc,
                    "asset": {
                        "id": tag,
                        "name": "BotPicadas.exe",
                        "size": None,
                        "url": dl_url,
                        "browser_download_url": dl_url
                    }
                }
    except Exception:
        pass
    return None

def check_for_updates(force: bool = False) -> Dict[str, Any]:
    now = time.time()
    if not force and _LAST_UPDATE_CHECK["result"] and (now - _LAST_UPDATE_CHECK["timestamp"] < 30.0):
        return _LAST_UPDATE_CHECK["result"]
    try:
        ca = get_ca_bundle_path()
        token = get_github_token()

        # Sin token, usar redirección web directa (inmune al límite de 60 req/h por IP de oficina)
        if not token:
            web_res = _check_updates_via_web_redirect(ca)
            if web_res:
                _LAST_UPDATE_CHECK["timestamp"] = now
                _LAST_UPDATE_CHECK["result"] = web_res
                return web_res

        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "BotPicadas-Updater"
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
            
        url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
        r = requests.get(url, headers=headers, timeout=6, verify=ca if ca else True)
        if r.status_code in (403, 429):
            web_res = _check_updates_via_web_redirect(ca)
            if web_res:
                _LAST_UPDATE_CHECK["timestamp"] = now
                _LAST_UPDATE_CHECK["result"] = web_res
                return web_res
        if r.status_code == 404:
            return {"update_available": False, "current_version": APP_VERSION, "message": "No hay releases publicadas en GitHub"}
        if r.status_code != 200:
            return {"update_available": False, "current_version": APP_VERSION, "error": f"Error GitHub HTTP {r.status_code}"}
            
        rel = r.json()
        tag = rel.get("tag_name", "").strip()
        latest_semver = parse_semver(tag)
        current_semver = parse_semver(APP_VERSION)
        
        update_available = (latest_semver > current_semver)
        
        asset_info = None
        for a in rel.get("assets", []):
            aname = a.get("name", "").lower()
            if aname == "botpicadas.exe":
                asset_info = {
                    "id": a.get("id"),
                    "name": a.get("name"),
                    "size": a.get("size"),
                    "url": a.get("url"),
                    "browser_download_url": a.get("browser_download_url")
                }
                break
        if not asset_info:
            for a in rel.get("assets", []):
                aname = a.get("name", "").lower()
                if aname.endswith(".exe") and "setup" not in aname:
                    asset_info = {
                        "id": a.get("id"),
                        "name": a.get("name"),
                        "size": a.get("size"),
                        "url": a.get("url"),
                        "browser_download_url": a.get("browser_download_url")
                    }
                    break
                
        res = {
            "update_available": update_available,
            "current_version": APP_VERSION,
            "latest_version": tag,
            "release_name": rel.get("name") or tag,
            "release_notes": rel.get("body") or "",
            "published_at": rel.get("published_at"),
            "html_url": rel.get("html_url"),
            "asset": asset_info
        }
        _LAST_UPDATE_CHECK["timestamp"] = now
        _LAST_UPDATE_CHECK["result"] = res
        return res
    except Exception as e:
        return {"update_available": False, "current_version": APP_VERSION, "error": str(e)}

def download_and_install_update() -> Dict[str, Any]:
    check = check_for_updates(force=True)
    if not check.get("update_available"):
        return {"status": "error", "message": "No hay ninguna actualización disponible."}
        
    asset = check.get("asset")
    if not asset or not (asset.get("browser_download_url") or asset.get("id")):
        return {"status": "error", "message": "La release no contiene ningún archivo ejecutable (.exe)."}

    token = get_github_token()
    if token and str(asset.get("id", "")).isdigit():
        download_url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/assets/{asset['id']}"
        headers = {
            "Accept": "application/octet-stream",
            "User-Agent": "BotPicadas-Updater",
            "Authorization": f"Bearer {token}"
        }
    else:
        download_url = asset.get("browser_download_url") or asset.get("url")
        headers = {
            "User-Agent": "BotPicadas-Updater"
        }
        
    try:
        if getattr(sys, "frozen", False):
            target_exe = os.path.abspath(sys.executable)
            exe_dir = os.path.dirname(target_exe)
            exe_name = os.path.basename(target_exe)
        else:
            target_exe = os.path.abspath(__file__)
            exe_dir = os.path.dirname(target_exe)
            exe_name = "BotPicadas.exe"

        staging_dir = os.path.join(exe_dir, "_update_staging")
        os.makedirs(staging_dir, exist_ok=True)
        safe_id = re.sub(r"[^A-Za-z0-9._-]", "_", str(asset.get("id") or "latest"))
        temp_exe = os.path.join(staging_dir, f"BotPicadas_new_{safe_id}.exe")
        ca = get_ca_bundle_path()
        
        with requests.get(download_url, headers=headers, stream=True, timeout=60, allow_redirects=True, verify=ca if ca else True) as resp:
            if resp.status_code != 200:
                return {"status": "error", "message": f"Error descargando binario: HTTP {resp.status_code}"}
            with open(temp_exe, "wb") as f:
                for chunk in resp.iter_content(chunk_size=65536):
                    if chunk:
                        f.write(chunk)
                        
        if os.path.getsize(temp_exe) < 100_000:
            return {"status": "error", "message": "El archivo descargado es demasiado pequeño o está corrupto."}

        if getattr(sys, "frozen", False):
            old_pid = os.getpid()
            bat_path = os.path.join(staging_dir, "apply_update.bat")
            log_path = os.path.join(staging_dir, "apply_update.log")
            
            # Script batch ASCII puro con limpieza de entorno PyInstaller
            bat_content = (
                "@echo off\r\n"
                "setlocal EnableExtensions\r\n"
                'set "_MEIPASS="\r\n'
                'set "_MEIPASS2="\r\n'
                'set "_PYI_APPLICATION_HOME_DIR="\r\n'
                'set "_PYI_ARCHIVE_FILE="\r\n'
                'set "_PYI_PARENT_PROCESS_LEVEL="\r\n'
                'set "_PYI_SPLASH_IPC="\r\n'
                'set "PYINSTALLER_RESET_ENVIRONMENT="\r\n'
                'set "TCL_LIBRARY="\r\n'
                'set "TK_LIBRARY="\r\n'
                'echo [UPDATER-BAT] Inicio reemplazo PID=%UPD_OLD_PID% > "%UPD_LOG_FILE%"\r\n'
                "set /a WAIT_COUNT=0\r\n"
                ":wait_exit\r\n"
                'tasklist /FI "PID eq %UPD_OLD_PID%" /NH 2>nul | findstr /R "\\<%UPD_OLD_PID%\\>" >nul\r\n'
                "if errorlevel 1 goto after_wait\r\n"
                "if %WAIT_COUNT% GEQ 15 goto force_kill\r\n"
                "set /a WAIT_COUNT+=1\r\n"
                'powershell -NoProfile -Command "Start-Sleep -Milliseconds 1000" >nul 2>&1\r\n'
                "goto wait_exit\r\n"
                ":force_kill\r\n"
                'echo [UPDATER-BAT] Forzando cierre PID=%UPD_OLD_PID% >> "%UPD_LOG_FILE%"\r\n'
                'taskkill /F /PID %UPD_OLD_PID% >nul 2>&1\r\n'
                'taskkill /F /IM "%UPD_EXE_NAME%" >nul 2>&1\r\n'
                'powershell -NoProfile -Command "Start-Sleep -Milliseconds 1000" >nul 2>&1\r\n'
                ":after_wait\r\n"
                'echo [UPDATER-BAT] Proceso salido wait=%WAIT_COUNT% >> "%UPD_LOG_FILE%"\r\n'
                'powershell -NoProfile -Command "Start-Sleep -Milliseconds 1200" >nul 2>&1\r\n'
                "set /a RETRY=0\r\n"
                ":swap_loop\r\n"
                'if exist "%UPD_BAK_EXE%" del /F /Q "%UPD_BAK_EXE%" >nul 2>&1\r\n'
                'if not exist "%UPD_OLD_EXE%" goto do_move_new\r\n'
                'move /Y "%UPD_OLD_EXE%" "%UPD_BAK_EXE%" >> "%UPD_LOG_FILE%" 2>&1\r\n'
                "if not errorlevel 1 goto do_move_new\r\n"
                "if %RETRY% GEQ 20 goto restore_and_run_old\r\n"
                "set /a RETRY+=1\r\n"
                'powershell -NoProfile -Command "Start-Sleep -Milliseconds 1000" >nul 2>&1\r\n'
                "goto swap_loop\r\n"
                ":do_move_new\r\n"
                'move /Y "%UPD_STAGED_EXE%" "%UPD_TARGET_EXE%" >> "%UPD_LOG_FILE%" 2>&1\r\n'
                "if errorlevel 1 goto restore_and_run_old\r\n"
                'if exist "%UPD_BAK_EXE%" del /F /Q "%UPD_BAK_EXE%" >nul 2>&1\r\n'
                'echo [UPDATER-BAT] Iniciando nueva version >> "%UPD_LOG_FILE%"\r\n'
                'powershell -NoProfile -Command "Start-Process -FilePath $env:UPD_TARGET_EXE -ArgumentList \'web\', \'--no-browser\' -WorkingDirectory $env:UPD_EXE_DIR -WindowStyle Minimized" >> "%UPD_LOG_FILE%" 2>&1\r\n'
                "if not errorlevel 1 exit /b 0\r\n"
                'start /min "" "%UPD_TARGET_EXE%" web --no-browser\r\n'
                "exit /b 0\r\n"
                ":restore_and_run_old\r\n"
                'echo [UPDATER-BAT] Error reemplazando, restaurando anterior >> "%UPD_LOG_FILE%"\r\n'
                'if exist "%UPD_BAK_EXE%" if not exist "%UPD_OLD_EXE%" move /Y "%UPD_BAK_EXE%" "%UPD_OLD_EXE%" >nul 2>&1\r\n'
                'powershell -NoProfile -Command "Start-Process -FilePath $env:UPD_OLD_EXE -ArgumentList \'web\', \'--no-browser\' -WorkingDirectory $env:UPD_EXE_DIR -WindowStyle Minimized" >> "%UPD_LOG_FILE%" 2>&1\r\n'
                "if not errorlevel 1 exit /b 1\r\n"
                'start /min "" "%UPD_OLD_EXE%" web --no-browser\r\n'
                "exit /b 1\r\n"
            )
            with open(bat_path, "w", encoding="ascii", errors="ignore") as f:
                f.write(bat_content)

            clean_env = {
                k: v for k, v in os.environ.items()
                if not k.startswith("_PYI_")
                and not k.startswith("_MEI")
                and k not in (
                    "PYINSTALLER_RESET_ENVIRONMENT",
                    "TCL_LIBRARY",
                    "TK_LIBRARY",
                    "WT_SESSION",
                    "WT_PROFILE_ID",
                    "_CONHOST_ACTIVE",
                )
            }
            clean_env.update({
                "UPD_OLD_PID": str(old_pid),
                "UPD_EXE_NAME": exe_name,
                "UPD_STAGED_EXE": temp_exe,
                "UPD_OLD_EXE": target_exe,
                "UPD_TARGET_EXE": target_exe,
                "UPD_BAK_EXE": f"{target_exe}.bak",
                "UPD_EXE_DIR": exe_dir,
                "UPD_LOG_FILE": log_path,
            })

            meipass = getattr(sys, "_MEIPASS", None)
            if meipass and clean_env.get("PATH"):
                norm_mei = os.path.normcase(os.path.abspath(meipass))
                clean_env["PATH"] = os.pathsep.join(
                    p for p in clean_env["PATH"].split(os.pathsep)
                    if p and os.path.normcase(os.path.abspath(p)) != norm_mei
                )

            creation_flags = (
                getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
                | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            )

            subprocess.Popen(
                ["cmd.exe", "/c", bat_path],
                cwd=exe_dir,
                env=clean_env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creation_flags,
                close_fds=True,
            )
            threading.Timer(0.8, lambda: os._exit(0)).start()
            return {"status": "success", "message": "Actualización descargada. Reiniciando aplicación..."}
        else:
            rel_exe = os.path.abspath(os.path.join(get_base_dir(), "Release", "BotPicadas.exe"))
            if os.path.isdir(os.path.dirname(rel_exe)):
                try:
                    shutil.copy2(temp_exe, rel_exe)
                except Exception:
                    pass
            try:
                proc = subprocess.run(["git", "pull", "origin", "main"], capture_output=True, text=True, timeout=10)
                git_msg = proc.stdout.strip()
            except Exception:
                git_msg = "Git no disponible"
            return {"status": "success", "message": f"Modo script: {git_msg}. Binario actualizado en Release/BotPicadas.exe"}
    except Exception as e:
        return {"status": "error", "message": f"Error durante la actualización: {e}"}

# -------------------------------------------------------------
# 3. SERVIDOR WEB LOCAL
# -------------------------------------------------------------
class WebAppHandler(BaseHTTPRequestHandler):
    def _get_allowed_origin(self) -> Optional[str]:
        origin = (self.headers.get("Origin") or "").strip()
        if not origin:
            return None
        parsed = urllib.parse.urlparse(origin)
        if parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost"):
            return origin
        return None

    def _is_csrf_blocked(self) -> bool:
        origin = (self.headers.get("Origin") or "").strip()
        if not origin:
            return False
        return self._get_allowed_origin() is None

    def _send_json(self, data: dict, status_code: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        allowed_origin = self._get_allowed_origin()
        if allowed_origin:
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        allowed_origin = self._get_allowed_origin()
        self.send_response(200 if allowed_origin else 403)
        if allowed_origin:
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            candidates = [
                os.path.join(get_base_dir(), "frontend", "index.html"),
                os.path.join(os.path.dirname(get_base_dir()), "frontend", "index.html"),
                os.path.join(os.getcwd(), "frontend", "index.html"),
                os.path.join(get_bundle_dir(), "frontend", "index.html"),
                os.path.join(get_bundle_dir(), "index.html"),
                os.path.join(get_base_dir(), "index.html"),
            ]
            content = None
            for cp in candidates:
                if os.path.isfile(cp):
                    try:
                        with open(cp, "rb") as f:
                            content = f.read()
                        break
                    except Exception:
                        pass
            if not content:
                content = b"<h1>Bot Picadas UI</h1><p>Archivo frontend/index.html no encontrado</p>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            self.end_headers()
            self.wfile.write(content)
            return

        if path in ("/favicon.ico", "/robot.png", "/robot.ico"):
            fname = os.path.basename(path)
            candidates = [
                os.path.join(get_bundle_dir(), "frontend", fname),
                os.path.join(get_bundle_dir(), fname),
                os.path.join(get_base_dir(), "frontend", fname),
                os.path.join(get_base_dir(), fname),
                os.path.join(os.path.dirname(get_base_dir()), "frontend", fname),
                os.path.join(os.path.dirname(get_base_dir()), fname),
                os.path.join(os.getcwd(), "frontend", fname),
                os.path.join(os.getcwd(), fname),
            ]
            content = None
            for cp in candidates:
                if os.path.isfile(cp):
                    try:
                        with open(cp, "rb") as f:
                            content = f.read()
                        break
                    except Exception:
                        pass

            if content:
                ctype = "image/x-icon" if fname.endswith(".ico") else "image/png"
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

        if path == "/api/status":
            res = obtener_estado()
            self._send_json(res)
            return

        if path == "/api/config":
            cfg = load_config()
            today_str = datetime.datetime.now().strftime("%Y-%m-%d")
            cfg["festivo_hoy"] = get_festivo_info(today_str, cfg)
            cfg["jornada_reducida_hoy"] = get_jornada_reducida_info(today_str, cfg)
            cfg["proxima_accion"] = calcular_proxima_accion()
            self._send_json({"status": "success", "config": cfg})
            return

        if path == "/api/login":
            ok = trigger_edge_login(visible=True)
            if ok:
                res = obtener_estado()
            else:
                res = {"status": "error", "message": "No se detectó sesión en la ventana de Edge"}
            self._send_json(res)
            return

        if path == "/api/logout":
            logout_session()
            self._send_json({"status": "success", "message": "Sesión cerrada"})
            return

        if path == "/api/app/version":
            self._send_json({"version": APP_VERSION, "repo": GITHUB_REPO})
            return

        if path == "/api/app/update-check":
            force = "force=1" in (parsed.query or "")
            res = check_for_updates(force=force)
            self._send_json(res)
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        if self._is_csrf_blocked():
            self._send_json({"status": "error", "message": "Origen no autorizado"}, 403)
            return
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/app/update-install":
            res = download_and_install_update()
            self._send_json(res)
            return
        if parsed.path == "/api/logout":
            logout_session()
            self._send_json({"status": "success", "message": "Sesión cerrada correctamente"})
            return
        if parsed.path == "/api/fichar":
            length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(length).decode("utf-8")
            try:
                data = json.loads(raw_body) if raw_body else {}
            except Exception:
                data = {}

            accion = data.get("accion", "auto")
            tipo = data.get("tipo", "Cliente")
            hora_salida = data.get("hora_salida")
            if accion == "entrada" and hora_salida:
                set_salida_programada_hoy(hora_salida)

            res = ejecutar_fichaje_api(accion=accion, tipo_fichaje=tipo, retry_if_cooldown=False)
            res["salida_programada"] = hora_salida
            self._send_json(res)
            return

        if parsed.path == "/api/config":
            length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(length).decode("utf-8")
            try:
                new_cfg = json.loads(raw_body) if raw_body else {}
            except Exception:
                new_cfg = {}
            cfg = load_config()
            if "portal_url" in new_cfg and isinstance(new_cfg["portal_url"], str):
                candidate_url = new_cfg["portal_url"].strip()
                if candidate_url == "" or candidate_url.lower().startswith("https://"):
                    cfg["portal_url"] = candidate_url
            if "auto_enabled" in new_cfg:
                cfg["auto_enabled"] = bool(new_cfg["auto_enabled"])
            if "festivos" in new_cfg and isinstance(new_cfg["festivos"], list):
                cfg["festivos"] = new_cfg["festivos"]
            if "pipboy_theme" in new_cfg and isinstance(new_cfg["pipboy_theme"], str):
                cfg["pipboy_theme"] = new_cfg["pipboy_theme"]
            if "ui_skin" in new_cfg and new_cfg["ui_skin"] in ("pipboy", "codec", "diablo"):
                cfg["ui_skin"] = new_cfg["ui_skin"]
            if "sfx_enabled" in new_cfg:
                cfg["sfx_enabled"] = bool(new_cfg["sfx_enabled"])
            if "vats_hunt" in new_cfg:
                cfg["vats_hunt"] = bool(new_cfg["vats_hunt"])
            if "dias_config" in new_cfg and isinstance(new_cfg["dias_config"], dict):
                for k, v in new_cfg["dias_config"].items():
                    if k in cfg["dias_config"] and isinstance(v, dict):
                        cfg["dias_config"][k].update(v)
            purge_past_festivos(cfg)
            save_config(cfg)
            today_str = datetime.datetime.now().strftime("%Y-%m-%d")
            cfg["festivo_hoy"] = get_festivo_info(today_str, cfg)
            cfg["jornada_reducida_hoy"] = get_jornada_reducida_info(today_str, cfg)
            cfg["proxima_accion"] = calcular_proxima_accion()
            self._send_json({"status": "success", "config": cfg})
            return

        if parsed.path == "/api/config/import":
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0 or length > 1_048_576:
                self._send_json({"status": "error", "message": "Archivo JSON vacío o demasiado grande."}, 400)
                return
            raw_body = self.rfile.read(length).decode("utf-8", errors="replace")
            try:
                imported = json.loads(raw_body)
            except Exception:
                self._send_json({"status": "error", "message": "El archivo no contiene JSON válido."}, 400)
                return
            if not isinstance(imported, dict):
                self._send_json({"status": "error", "message": "El JSON debe ser un objeto de configuración."}, 400)
                return

            has_dias = isinstance(imported.get("dias_config"), dict)
            has_festivos = isinstance(imported.get("festivos"), list)
            has_auto = "auto_enabled" in imported
            if not (has_dias or has_festivos or has_auto):
                self._send_json(
                    {"status": "error", "message": "El JSON no contiene 'dias_config' ni 'festivos'."},
                    400,
                )
                return

            cfg = load_config()
            imported_days = 0
            imported_festivos = 0

            if has_auto:
                cfg["auto_enabled"] = bool(imported["auto_enabled"])

            if "portal_url" in imported and isinstance(imported["portal_url"], str):
                cand = imported["portal_url"].strip()
                if not cfg.get("portal_url") and cand.lower().startswith("https://"):
                    cfg["portal_url"] = cand

            allowed_day_fields = {"nombre", "activo", "partido", "entrada_1", "salida_1", "entrada_2", "salida_2", "tipo"}
            if has_dias:
                for k, v in imported["dias_config"].items():
                    sk = str(k)
                    if sk in cfg["dias_config"] and isinstance(v, dict):
                        clean_day = {}
                        for fk, fv in v.items():
                            if fk not in allowed_day_fields:
                                continue
                            if fk in ("activo", "partido"):
                                clean_day[fk] = bool(fv)
                            elif fk == "tipo" and fv in ("Cliente", "Teletrabajo", "Oficina"):
                                clean_day[fk] = fv
                            elif isinstance(fv, str):
                                clean_day[fk] = fv.strip()[:32]
                        if clean_day:
                            cfg["dias_config"][sk].update(clean_day)
                            imported_days += 1

            if has_festivos:
                by_date = {}
                for item in imported["festivos"]:
                    fecha = ""
                    motivo = "Festivo"
                    tipo_item = "festivo"
                    entrada_item = None
                    salida_item = None
                    if isinstance(item, dict):
                        fecha = str(item.get("fecha", "")).strip()
                        tipo_item = "reducida" if item.get("tipo") == "reducida" else "festivo"
                        default_motivo = "Jornada reducida" if tipo_item == "reducida" else "Festivo"
                        motivo = str(item.get("motivo", default_motivo)).strip() or default_motivo
                        if tipo_item == "reducida":
                            e_val = str(item.get("entrada", "07:30")).strip()
                            s_val = str(item.get("salida", "15:30")).strip()
                            entrada_item = e_val if re.match(r"^\d{2}:\d{2}$", e_val) else "07:30"
                            salida_item = s_val if re.match(r"^\d{2}:\d{2}$", s_val) else "15:30"
                    elif isinstance(item, str):
                        fecha = item.strip()
                    if re.match(r"^\d{4}-\d{2}-\d{2}$", fecha):
                        entry = {"fecha": fecha, "motivo": motivo[:80]}
                        if tipo_item == "reducida":
                            entry["tipo"] = "reducida"
                            entry["entrada"] = entrada_item
                            entry["salida"] = salida_item
                        by_date[fecha] = entry
                cfg["festivos"] = [by_date[d] for d in sorted(by_date.keys())]
                imported_festivos = len(cfg["festivos"])

            purge_past_festivos(cfg)
            save_config(cfg)
            today_str = datetime.datetime.now().strftime("%Y-%m-%d")
            cfg["festivo_hoy"] = get_festivo_info(today_str, cfg)
            cfg["jornada_reducida_hoy"] = get_jornada_reducida_info(today_str, cfg)
            cfg["proxima_accion"] = calcular_proxima_accion()
            self._send_json({
                "status": "success",
                "config": cfg,
                "imported": {
                    "dias": imported_days,
                    "festivos": len(cfg.get("festivos", [])),
                    "festivos_raw": imported_festivos,
                },
            })
            return

        if parsed.path == "/api/shutdown":
            self._send_json({"status": "success", "message": "Deteniendo servicio..."})
            threading.Timer(0.3, lambda: os._exit(0)).start()
            return

        if parsed.path == "/api/programar-salida":
            length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(length).decode("utf-8")
            try:
                data = json.loads(raw_body) if raw_body else {}
            except Exception:
                data = {}
            hora = data.get("hora")
            if hora:
                set_salida_programada_hoy(hora)
                self._send_json({"status": "success", "salida_programada_hoy": hora})
            else:
                self._send_json({"status": "error", "message": "Hora no proporcionada"}, 400)
            return

        if parsed.path == "/api/login":
            ok = trigger_edge_login(visible=True)
            if ok:
                res = obtener_estado()
            else:
                res = {"status": "error", "message": "No se completó el inicio de sesión"}
            self._send_json(res)
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        pass

def get_ui_app_profile_dir() -> str:
    """Perfil aislado exclusivo para la ventana de escritorio (no interfiere con Edge ni otros WebViews)."""
    local_app = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    pdir = os.path.join(local_app, "BotPicadas", "ui_profile")
    os.makedirs(pdir, exist_ok=True)
    return pdir


def find_chromium_app_exe() -> Optional[str]:
    edge = find_edge_path()
    if edge:
        return edge
    chrome_candidates = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]
    for path in chrome_candidates:
        if os.path.isfile(path):
            return path
    return shutil.which("chrome")


def open_desktop_window(url: str):
    """Abre la interfaz como aplicación de escritorio independiente en un perfil aislado."""
    exe = find_chromium_app_exe()
    if exe:
        try:
            ui_profile = get_ui_app_profile_dir()
            cmd = [
                exe,
                f"--app={url}",
                f"--user-data-dir={ui_profile}",
                "--window-size=1180,860",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--disable-features=msEdgeSidebarV2,msHub,msEdgeStartupBoost",
            ]
            subprocess.Popen(
                cmd,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
                close_fds=True,
            )
            return
        except Exception:
            pass
    webbrowser.open(url)


def _find_app_icon_path() -> Optional[str]:
    candidates = [
        os.path.join(get_bundle_dir(), "robot.ico"),
        os.path.join(get_base_dir(), "robot.ico"),
        os.path.join(os.path.dirname(get_base_dir()), "robot.ico"),
        os.path.join(os.getcwd(), "robot.ico"),
        os.path.join(get_bundle_dir(), "frontend", "favicon.ico"),
        os.path.join(get_base_dir(), "frontend", "favicon.ico"),
    ]
    return next((c for c in candidates if os.path.isfile(c)), None)


def start_system_tray(port: int, server_ref=None):
    """Icono nativo en la bandeja del sistema de Windows (sin ventana CMD)."""
    if sys.platform != "win32":
        return

    def _tray_thread():
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            kernel32 = ctypes.windll.kernel32

            LRESULT = ctypes.c_ssize_t
            WPARAM = ctypes.c_size_t
            LPARAM = ctypes.c_ssize_t
            WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, WPARAM, LPARAM)

            class WNDCLASSEXW(ctypes.Structure):
                _fields_ = [
                    ("cbSize", wintypes.UINT),
                    ("style", wintypes.UINT),
                    ("lpfnWndProc", WNDPROC),
                    ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int),
                    ("hInstance", wintypes.HINSTANCE),
                    ("hIcon", wintypes.HICON),
                    ("hCursor", wintypes.HANDLE),
                    ("hbrBackground", wintypes.HBRUSH),
                    ("lpszMenuName", wintypes.LPCWSTR),
                    ("lpszClassName", wintypes.LPCWSTR),
                    ("hIconSm", wintypes.HICON),
                ]

            class NOTIFYICONDATAW(ctypes.Structure):
                _fields_ = [
                    ("cbSize", wintypes.DWORD),
                    ("hWnd", wintypes.HWND),
                    ("uID", wintypes.UINT),
                    ("uFlags", wintypes.UINT),
                    ("uCallbackMessage", wintypes.UINT),
                    ("hIcon", wintypes.HICON),
                    ("szTip", wintypes.WCHAR * 128),
                    ("dwState", wintypes.DWORD),
                    ("dwStateMask", wintypes.DWORD),
                    ("szInfo", wintypes.WCHAR * 256),
                    ("uVersion", wintypes.UINT),
                    ("szInfoTitle", wintypes.WCHAR * 64),
                    ("dwInfoFlags", wintypes.DWORD),
                ]

            user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
            user32.DefWindowProcW.restype = LRESULT
            user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
            user32.RegisterClassExW.restype = wintypes.ATOM
            user32.CreateWindowExW.argtypes = [
                wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
            ]
            user32.CreateWindowExW.restype = wintypes.HWND
            user32.LoadImageW.argtypes = [
                wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                ctypes.c_int, ctypes.c_int, wintypes.UINT,
            ]
            user32.LoadImageW.restype = wintypes.HANDLE
            user32.CreatePopupMenu.restype = wintypes.HMENU
            user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
            user32.TrackPopupMenu.argtypes = [
                wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
                ctypes.c_int, wintypes.HWND, wintypes.LPVOID,
            ]
            user32.SetForegroundWindow.argtypes = [wintypes.HWND]
            user32.DestroyMenu.argtypes = [wintypes.HMENU]
            user32.DestroyWindow.argtypes = [wintypes.HWND]
            shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
            shell32.Shell_NotifyIconW.restype = wintypes.BOOL
            kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
            kernel32.GetModuleHandleW.restype = wintypes.HINSTANCE

            WM_USER = 0x0400
            WM_TRAY = WM_USER + 20
            WM_COMMAND = 0x0111
            WM_DESTROY = 0x0002
            WM_LBUTTONUP = 0x0202
            WM_LBUTTONDBLCLK = 0x0203
            WM_RBUTTONUP = 0x0205
            NIM_ADD = 0x00000000
            NIM_DELETE = 0x00000002
            NIF_MESSAGE = 0x00000001
            NIF_ICON = 0x00000002
            NIF_TIP = 0x00000004
            MF_STRING = 0x00000000
            MF_SEPARATOR = 0x00000800
            TPM_LEFTALIGN = 0x0000
            TPM_BOTTOMALIGN = 0x0020
            ID_OPEN = 1001
            ID_EXIT = 1002

            url = f"http://127.0.0.1:{port}"
            nid_holder = [None]

            def wnd_proc(hwnd, msg, wparam, lparam):
                if msg == WM_TRAY:
                    ev = lparam & 0xFFFF
                    if ev in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                        open_desktop_window(url)
                        return 0
                    if ev == WM_RBUTTONUP:
                        menu = user32.CreatePopupMenu()
                        user32.AppendMenuW(menu, MF_STRING, ID_OPEN, "Abrir Panel")
                        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
                        user32.AppendMenuW(menu, MF_STRING, ID_EXIT, "Salir")
                        pt = wintypes.POINT()
                        user32.GetCursorPos(ctypes.byref(pt))
                        user32.SetForegroundWindow(hwnd)
                        user32.TrackPopupMenu(menu, TPM_LEFTALIGN | TPM_BOTTOMALIGN, pt.x, pt.y, 0, hwnd, None)
                        user32.DestroyMenu(menu)
                        return 0
                elif msg == WM_COMMAND:
                    cmd_id = wparam & 0xFFFF
                    if cmd_id == ID_OPEN:
                        open_desktop_window(url)
                        return 0
                    if cmd_id == ID_EXIT:
                        if nid_holder[0] is not None:
                            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid_holder[0]))
                        user32.DestroyWindow(hwnd)
                        if server_ref is not None:
                            try:
                                threading.Thread(target=server_ref.shutdown, daemon=True).start()
                            except Exception:
                                pass
                        os._exit(0)
                elif msg == WM_DESTROY:
                    if nid_holder[0] is not None:
                        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid_holder[0]))
                    user32.PostQuitMessage(0)
                    return 0
                return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

            wnd_proc_cb = WNDPROC(wnd_proc)
            hinst = kernel32.GetModuleHandleW(None)
            cls_name = f"BotPicadasTray_{os.getpid()}"

            wc = WNDCLASSEXW()
            wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
            wc.lpfnWndProc = wnd_proc_cb
            wc.hInstance = hinst
            wc.lpszClassName = cls_name
            user32.RegisterClassExW(ctypes.byref(wc))

            hwnd = user32.CreateWindowExW(0, cls_name, "Servicio del Sistema", 0, 0, 0, 0, 0, None, None, hinst, None)
            if not hwnd:
                return

            hicon = None
            ico_path = _find_app_icon_path()
            if ico_path:
                hicon = user32.LoadImageW(None, os.path.abspath(ico_path), 1, 16, 16, 0x00000010)
            if not hicon:
                hicon = user32.LoadIconW(None, 32512)  # IDI_APPLICATION

            nid = NOTIFYICONDATAW()
            nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
            nid.hWnd = hwnd
            nid.uID = 1
            nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
            nid.uCallbackMessage = WM_TRAY
            nid.hIcon = hicon
            nid.szTip = "Servicio del Sistema"
            nid_holder[0] = nid

            shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))

            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        except Exception:
            pass

    threading.Thread(target=_tray_thread, daemon=True).start()


def iniciar_servidor_web(port: int = DEFAULT_WEB_PORT, open_browser: bool = True):
    url = f"http://127.0.0.1:{port}"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), WebAppHandler)
    except OSError:
        # Ya hay una instancia activa en este puerto: abrir ventana de escritorio y salir limpiamente
        if open_browser:
            open_desktop_window(url)
        return

    # Iniciar programador en segundo plano
    sched_thread = threading.Thread(target=scheduler_worker, daemon=True)
    sched_thread.start()

    # Icono discreto en bandeja del sistema (permite abrir panel o salir sin CMD)
    start_system_tray(port, server_ref=server)

    print(f"[*] Interfaz Web iniciada en: {url}")

    if open_browser:
        threading.Timer(0.8, lambda: open_desktop_window(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()

def set_console_icon():
    if sys.platform != "win32":
        return
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        hwnd = k32.GetConsoleWindow()
        if not hwnd:
            return
        k32.SetConsoleTitleW("Servicio del Sistema")
    except Exception:
        pass

def cleanup_post_update():
    try:
        if getattr(sys, "frozen", False):
            exe_path = os.path.abspath(sys.executable)
            exe_dir = os.path.dirname(exe_path)
            for ext in [".bak", ".old"]:
                bak = f"{exe_path}{ext}"
                if os.path.exists(bak):
                    try:
                        os.remove(bak)
                    except Exception:
                        pass
            staging = os.path.join(exe_dir, "_update_staging")
            if os.path.isdir(staging):
                shutil.rmtree(staging, ignore_errors=True)
    except Exception:
        pass

def sync_installed_registry_version():
    """Sincroniza DisplayVersion en HKCU\\Uninstall tras cada auto-actualización."""
    if sys.platform != "win32":
        return
    try:
        import winreg
        reg_path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\BotPicadas"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
    except Exception:
        pass

def uninstall_per_user(silent: bool = False):
    """Desinstalador limpio por usuario (sin permisos de administrador)."""
    if sys.platform != "win32":
        return
    import ctypes
    import winreg
    if not silent:
        res = ctypes.windll.user32.MessageBoxW(
            0,
            "¿Deseas desinstalar Bot Picadas de tu usuario?\nSe eliminarán accesos directos, inicio automático y archivos de la aplicación.",
            "Desinstalar Bot Picadas",
            0x04 | 0x20,  # MB_YESNO | MB_ICONQUESTION
        )
        if res != 6:  # IDYES
            return

    install_dir = get_base_dir()
    # 1. Eliminar entradas de registro HKCU
    for hive_path, val_name in [
        (r"Software\Microsoft\Windows\CurrentVersion\Run", "BotPicadas"),
    ]:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, hive_path, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, val_name)
        except Exception:
            pass
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall\BotPicadas")
    except Exception:
        pass

    # 2. Eliminar accesos directos del usuario
    start_lnk = os.path.join(
        os.environ.get("APPDATA") or os.path.expanduser(r"~\AppData\Roaming"),
        r"Microsoft\Windows\Start Menu\Programs\Bot Picadas.lnk",
    )
    desk_dir = os.path.join(os.path.expanduser("~"), "Desktop")
    try:
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(0, 0x0010, 0, 0, buf) == 0 and buf.value:
            desk_dir = buf.value
    except Exception:
        pass
    desk_lnk = os.path.join(desk_dir, "Bot Picadas.lnk")
    for lnk in (start_lnk, desk_lnk):
        if os.path.isfile(lnk):
            try:
                os.remove(lnk)
            except Exception:
                pass

    # 3. Programar borrado diferido de %LOCALAPPDATA%\BotPicadas si estamos instalados ahí
    norm_inst = os.path.normcase(os.path.abspath(install_dir))
    expected_local = os.path.normcase(os.path.abspath(os.path.join(os.environ.get("LOCALAPPDATA", ""), "BotPicadas")))
    if norm_inst == expected_local:
        bat = os.path.join(tempfile.gettempdir(), f"uninstall_botpicadas_{os.getpid()}.bat")
        with open(bat, "w", encoding="ascii", errors="ignore") as f:
            f.write(
                "@echo off\r\n"
                "ping 127.0.0.1 -n 3 >nul\r\n"
                f'rmdir /S /Q "{install_dir}" >nul 2>&1\r\n'
                'del /F /Q "%~f0" >nul 2>&1\r\n'
            )
        subprocess.Popen(
            ["cmd.exe", "/c", bat],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
            close_fds=True,
        )

    if not silent:
        ctypes.windll.user32.MessageBoxW(0, "Bot Picadas se ha desinstalado correctamente.", "Desinstalación completada", 0x40)
    os._exit(0)

def main():
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    cleanup_post_update()
    sync_installed_registry_version()
    if len(sys.argv) > 1 and sys.argv[1] == "uninstall":
        uninstall_per_user(silent="--silent" in sys.argv)
        return
    set_console_icon()
    parser = argparse.ArgumentParser(description="Bot Picadas - Control Horario Automatizado")
    parser.add_argument("accion", nargs="?", default="web", choices=["entrada", "salida", "auto", "status", "web", "uninstall"], help="Acción a realizar o 'web' para interfaz gráfica")
    parser.add_argument("--tipo", default="Cliente", choices=["Cliente", "Teletrabajo", "Oficina"], help="Tipo de fichaje (default: Cliente)")
    parser.add_argument("--no-retry", action="store_true", help="No esperar 60s si salta restricción de minuto")
    parser.add_argument("--visible", action="store_true", help="Abrir ventana visible de Edge si requiere login")
    parser.add_argument("--port", type=int, default=DEFAULT_WEB_PORT, help=f"Puerto web UI (default: {DEFAULT_WEB_PORT})")
    parser.add_argument("--no-browser", action="store_true", help="No abrir navegador automáticamente al iniciar web")
    args = parser.parse_args()

    if args.accion == "web":
        iniciar_servidor_web(port=args.port, open_browser=not args.no_browser)
        return

    if args.accion == "status":
        res = obtener_estado()
    else:
        res = ejecutar_fichaje_api(
            accion=args.accion,
            tipo_fichaje=args.tipo,
            retry_if_cooldown=not args.no_retry,
            visible=args.visible
        )
    print("\nResultado:", json.dumps(res, indent=2, ensure_ascii=False))
    if res.get("status") == "error":
        sys.exit(1)

if __name__ == "__main__":
    main()
