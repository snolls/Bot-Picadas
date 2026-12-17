# Bot Picadas — Control Horario Automatizado

<p align="center">
  <img src="https://github.com/snolls/Bot-Picadas/raw/main/docs/images/robot.png" alt="Bot Picadas Logo" width="100" />
</p>

<p align="center">
  <strong>Automatización inteligente del control horario corporativo</strong><br>
  Single Sign-On (SSO) vía Microsoft Edge, arquitectura REST ultrarrápida, interfaz web reactiva inspirada en el Pip-Boy 3000 de Fallout y auto-actualizador integrado desde GitHub Releases.
</p>

---

## 📦 Instalación (Sin Permisos de Administrador)

Descarga **`BotPicadas_Setup.exe`** desde la [última release en GitHub](https://github.com/snolls/Bot-Picadas/releases/latest) y ejecútalo:
- Se instala en `%LOCALAPPDATA%\BotPicadas` (sin UAC ni permisos de administrador).
- Se ejecuta como **aplicación de escritorio independiente** (ventana propia sin barra de direcciones y perfil aislado `%LOCALAPPDATA%\BotPicadas\ui_profile` que no interfiere con otros navegadores ni WebViews) y **sin ventana CMD**, con icono discreto en la **bandeja del sistema**.
- Permite **importar y exportar** archivos `.json` con tus horarios y días festivos directamente desde la interfaz web.
- Crea accesos directos en **Menú Inicio** y **Escritorio**, con opción de inicio automático con Windows.
- Aparece en **Configuración → Aplicaciones** para desinstalación limpia.
- Mantiene 100% activas las **actualizaciones automáticas desde GitHub** desde la propia interfaz web.

---

## 🔒 Seguridad y Configuración del Portal

Por motivos de seguridad y privacidad, **este repositorio no incluye ninguna URL corporativa, cookie ni dato personal**.

Antes del primer uso, configura la URL HTTPS de tu portal de fichaje de una de estas dos formas:
1. **Desde la interfaz web**: en la pantalla de inicio de sesión, introduce tu `URL del Portal (HTTPS)` (se guarda localmente en `horarios_config.json`, excluido de Git).
2. **Mediante variable de entorno**:
   ```powershell
   $env:PORTAL_URL = "https://portal.tu-empresa.com/usuario/bienvenida.aspx"
   ```

Medidas de seguridad integradas:
- Servidor HTTP enlazado estrictamente a `127.0.0.1` (sin exposición en LAN).
- Protección CORS/CSRF restringida a orígenes `localhost`/`127.0.0.1`.
- Verificación TLS estricta en todas las peticiones HTTPS.
- Hook `pre-commit` (`scripts/security_check.py`) que bloquea secretos, cookies, PII o URLs corporativas antes de confirmar cambios.

---

## 📸 Vistas de la Interfaz Web (`http://127.0.0.1:8090`)

Selector multi-skin persistente en cabecera: **Fallout Pip-Boy 3000** y **Metal Gear Solid CODEC (140.85 MHz)**, ambos con 5 paletas cromáticas, efectos de sonido temáticos y animaciones de patrulla opcionales:

### ☢ Skin Fallout Pip-Boy 3000
![Interfaz Pip-Boy](https://github.com/snolls/Bot-Picadas/raw/main/docs/images/interfaz_dashboard.png)

### 📡 Skin Metal Gear Solid CODEC
![Interfaz MGS CODEC](https://github.com/snolls/Bot-Picadas/raw/main/docs/images/interfaz_codec.png)

### 🔥 Skin Diablo IV (Sanctuary)
![Interfaz Diablo IV](https://github.com/snolls/Bot-Picadas/raw/main/docs/images/interfaz_diablo.png)

### 🌟 Elementos y Funcionalidades Destacadas (`v1.3.5`):
1. **Selector Multi-Skin (`☢ PIP-BOY` / `📡 MGS CODEC` / `🔥 DIABLO IV`)**: Cambio instantáneo y persistente entre Fallout Pip-Boy 3000, Metal Gear Solid CODEC (con retratos, Radar Soliton y Solid Snake en caja de cartón) y Diablo IV Sanctuary (con orbes de Vida/Furia, selector de Nivel de Mundo, SFX góticos y Bárbaro cazando Goblins del Tesoro con haz de botín Legendario).
2. **Audio y SFX Auténticos**: Efectos de sonido originales de Pip-Boy para clics, pestañas y acciones, acompañados de un botón de silencio persistente `[ 🔊 SFX ]` / `[ 🔇 SFX ]`.
3. **Easter Egg Vault Boy & Mutarachas**: Vault Boy patrullando la base de la terminal y cazando mutarachas radioactivas con su láser VATS (`[ 🪳 VATS ]`).
4. **Cabecera y Versión**: Indicador de versión activa (`v1.3.0`) con comprobación automática y manual al hacer clic.
5. **Estado de Sesión SSO**: Identificación activa mediante autenticación única con Microsoft Edge y botón de cierre de sesión.
6. **Banner de Automatismo**: Información del próximo fichaje programado con botón de cancelación inmediata.
7. **Monitor de Registro**: Estado actual del fichaje en el portal (`ENTRADA` / `SALIDA`) y hora exacta de registro.
8. **Fichaje Manual Rápido**: Selector de modalidad (`Cliente`, `Teletrabajo`, `Oficina`) y botones retroiluminados de Entrada y Salida.
9. **Planificador Semanal Flexible**: Configuración de jornadas continuas o partidas (Tramo 1 mañana, Tramo 2 tarde) con deduplicación anti-doble fichaje.
10. **Calendario de Festivos y Excepciones**: Marcador visual de días libres, puentes y vacaciones para pausar automáticamente los fichajes.
11. **Historial y Consola en Vivo**: Registro diario detallado de picadas y consola interactiva de eventos en tiempo real.

---

## ⚙️ Consola de Fondo Autónoma

La aplicación se ejecuta como un servicio independiente en consola Windows (`conhost.exe`) con icono de robot personalizado:

![Consola Servidor](https://github.com/snolls/Bot-Picadas/raw/main/docs/images/consola_servidor.png)

> [!NOTE]
> **No es necesario mantener abierta la pestaña del navegador**: el planificador interno (`scheduler_worker`) opera en segundo plano dentro de la consola minimizada y fichará a las horas exactas aunque cierres el navegador.

---

## 🔄 Control de Versiones y Auto-Actualización

- **Comprobación automática**: al abrir la web, consulta `https://api.github.com/repos/snolls/Bot-Picadas/releases/latest`.
- **Reemplazo en caliente**: al pulsar **"Actualizar"**, descarga el binario a `%TEMP%`, sustituye `BotPicadas.exe` mediante script desacoplado y recarga la pestaña automáticamente.

---

## 📜 Historial de Parches y Versiones

Consulta el archivo completo en [CHANGELOG.md](CHANGELOG.md).

---

## 💻 Guía Rápida de Comandos CLI

```powershell
# Iniciar servidor web y abrir navegador
.\Release\BotPicadas.exe web

# Consultar estado actual y último fichaje por consola (CLI)
.\Release\BotPicadas.exe status

# Fichaje manual puntual de entrada (CLI)
.\Release\BotPicadas.exe entrada --tipo Cliente

# Fichaje manual puntual de salida (CLI)
.\Release\BotPicadas.exe salida
```

---

## ⚖️ Licencia y Copyright

Copyright © 2026 Alejandro Pérez Soto (`snolls`). Todos los derechos reservados.
