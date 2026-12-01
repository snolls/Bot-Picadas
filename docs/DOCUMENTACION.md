# 📚 Documentación Técnica Oficial — Bot Picadas

<p align="center">
  <img src="https://github.com/snolls/Bot-Picadas/raw/main/docs/images/robot.png" alt="Bot Picadas Logo" width="100" />
</p>

Sistema autónomo para el **Control Horario en portales web ASP.NET** con autenticación Single Sign-On (SSO) mediante Microsoft Edge, interfaz web interactiva tematizada en Pip-Boy 3000 y planificador en segundo plano para Windows.

---

## 1. Arquitectura del Sistema

```mermaid
graph TD
    subgraph Cliente["Entorno Local (127.0.0.1)"]
        Browser["Navegador Web (http://127.0.0.1:8090)"]
        Conhost["Consola Windows conhost.exe (BotPicadas.exe)"]
        Edge["Microsoft Edge (SSO / CDP Local)"]
    end

    subgraph Backend["Núcleo BotPicadas (Python 3.12 / PyInstaller)"]
        HttpServer["Servidor HTTP Local (127.0.0.1 + CORS/CSRF)"]
        Scheduler["Hilo Demonio (scheduler_worker + anti-duplicados)"]
        SessionStore["Cookies Locales (session_cookies.json)"]
        ConfigStore["Configuración Local (horarios_config.json)"]
    end

    subgraph Externo["Servicios HTTPS (TLS Verificado)"]
        Portal["Portal de Control Horario (PORTAL_URL)"]
        GitHub["GitHub Releases API (snolls/Bot-Picadas)"]
    end

    Browser -->|REST Local| HttpServer
    HttpServer --> SessionStore
    HttpServer --> ConfigStore
    Scheduler -->|Comprueba horario y festivos| ConfigStore
    Scheduler -->|POST fichaje HTTPS| Portal
    HttpServer -->|SSO Login CDP| Edge
    Edge -->|Captura Cookies| SessionStore
    HttpServer -->|Verifica/Descarga release| GitHub
```

---

## 2. Seguridad y Privacidad

- **Zero-hardcode**: La URL del portal (`portal_url`) se configura localmente en `horarios_config.json` o mediante `PORTAL_URL`.
- **Aislamiento de red**: El servidor web escucha exclusivamente en `127.0.0.1`.
- **Protección CSRF/CORS**: Solo se aceptan orígenes `http://127.0.0.1` y `http://localhost`.
- **TLS estricto**: Todas las conexiones salientes verifican el certificado del servidor.
- **Pre-commit**: `scripts/security_check.py` valida cada commit para evitar fugas de secretos, cookies o PII.

---

## 3. Interfaz Web Pip-Boy 3000 (`v1.3.0`)

![Interfaz Web](https://github.com/snolls/Bot-Picadas/raw/main/docs/images/interfaz_dashboard.png)

## 4. Consola de Fondo

![Consola de Fondo](https://github.com/snolls/Bot-Picadas/raw/main/docs/images/consola_servidor.png)
