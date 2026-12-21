# 📜 Historial de Versiones y Parches (Changelog) — Bot Picadas

Todas las modificaciones, parches y mejoras notables de este proyecto quedan documentadas en este archivo. El versionado sigue el estándar [SemVer](https://semver.org/lang/es/).

---

## [v1.5.3] — 2026-12-21

### ⏱️ Jornadas Reducidas en el Calendario
- **Marcado de jornadas reducidas**: Al seleccionar un día en el calendario, ahora puedes elegir entre **Pausa / Festivo** (ámbar, sin fichajes) o **Jornada Reducida** (cian, por defecto `07:30`–`15:30`, editable).
- **Prioridad automática en el programador**: Los días marcados como jornada reducida anulan el horario habitual (incluso jornada partida) y fichan automáticamente en las horas reducidas configuradas.
- **Totalmente compatible con Importar / Exportar JSON**: Las jornadas reducidas se guardan e importan junto con los festivos en `horarios_config.json`.

---

## [v1.5.2] — 2026-12-17

### 🪟 Aplicación de Escritorio Independiente (Perfil Aislado)
- **Ventana nativa sin navegador**: Al iniciar o abrir desde la bandeja del sistema, la app se abre en su propia ventana de escritorio independiente (`--app`, sin barra de direcciones ni pestañas) con título discreto (`Pip-Boy 3000 // Sistema`).
- **Aislamiento total**: Utiliza su propio perfil dedicado (`%LOCALAPPDATA%\BotPicadas\ui_profile`), sin compartir ni interferir con el navegador normal, otros WebViews ni el perfil de inicio de sesión SSO.

---

## [v1.5.1] — 2026-12-16

### 🖥️ Ejecución Silenciosa sin CMD + Importar/Exportar JSON
- **Sin ventana CMD**: `BotPicadas.exe` se compila ahora con `--noconsole` y muestra un icono discreto en la **bandeja del sistema de Windows** (clic para abrir el panel web, clic derecho para *Abrir Panel* o *Salir*).
- **Instancia única inteligente**: Si ya está ejecutándose en segundo plano y vuelves a abrir el acceso directo, abre directamente el panel web sin lanzar procesos duplicados.
- **Importar y Exportar configuración JSON**: Nuevos botones `📥 Importar JSON` y `📤 Exportar JSON` junto al planificador semanal para cargar o respaldar horarios (`dias_config`) y días festivos (`festivos`) desde archivos `.json` con validación automática (`POST /api/config/import`).

---

## [v1.5.0] — 2026-12-16

### 📦 Aplicación Instalable por Usuario (Sin Permisos de Administrador)
- **Instalador Windows (`BotPicadas_Setup.exe`)**: Nuevo asistente gráfico nativo que instala la aplicación en `%LOCALAPPDATA%\BotPicadas` sin requerir UAC ni privilegios de administrador.
- **Integración Completa con Windows**: Crea accesos directos en Menú Inicio y Escritorio, opción de arranque automático con Windows (`HKCU\...\Run`) y registro en **Configuración → Aplicaciones** (`HKCU\...\Uninstall\BotPicadas`) con desinstalador integrado (`BotPicadas.exe uninstall`).
- **Auto-actualización desde GitHub intacta**: Al residir en `%LOCALAPPDATA%\BotPicadas`, la aplicación sigue actualizándose en caliente desde GitHub Releases sin permisos de administrador y sincroniza automáticamente su versión en el registro de Windows.

---

## [v1.4.6] — 2026-12-02

### 🕶️ Leyenda Discreta Bajo Demanda
- **Botón `[ ? ]` y Tooltips**: Añadido botón discreto `[ ? ]` oculto por defecto para desplegar la equivalencia exacta de zonas y acciones según la skin activa, además de tooltips nativos al pasar el ratón por cada botón.

---

## [v1.4.5] — 2026-12-02

### 🕶️ Camuflaje Total 100% UI
- **Editor de Días, Festivos, Historial y Log Discretos**: Eliminadas todas las menciones restantes a "Día laborable", "Jornada partida", "Tramo", "Hora Entrada/Salida", "Cliente/Teletrabajo/Oficina", "Excepciones", "Portal" y ubicaciones corporativas en el historial; todo usa terminología del universo de cada skin.

---

## [v1.4.4] — 2026-12-02

### 🐛 Hotfix Crítico
- **Inicialización de UI**: Corregido error `ReferenceError` (TDZ) en `applyUiSkin()` al arrancar antes de inicializar `_lastStatusCache` y `configState`, que impedía renderizar el panel principal en `v1.4.3`.

---

## [v1.4.3] — 2026-12-02

### 🕶️ Modo Discreto In-Universe (100% Español)
- **Terminología Camuflada por Temática**: Todas las etiquetas visibles de fichajes, horarios, entrada/salida y festivos se adaptan automáticamente al universo de cada skin (Fallout Pip-Boy, Metal Gear Solid CODEC y Diablo IV) para pasar totalmente desapercibidas.
- **Ventana de Consola Discreta**: Título de la ventana de Windows cambiado a `Servicio del Sistema`.

---

## [v1.4.2] — 2026-12-02

### 🎨 Ajuste Diablo IV
- **Paleta Carmesí Fija**: Ocultado el selector de colores en la skin Diablo IV y bloqueada la estética siempre en rojo carmesí de Lilith (conservando el color guardado para Pip-Boy y MGS CODEC).

---

## [v1.4.1] — 2026-12-02

### 🎨 Rediseño Auténtico Diablo IV (Estilo Juego Real) + Fix Desbordamiento
- **HUD Inferior Auténtico de Diablo IV**: Sustituido el pie de página tipo Pip-Boy por los **Orbes de Vida y Recurso** en la parte inferior flanqueando una **barra de Experiencia/Paragon de 10 segmentos dorados**, igual que en el juego real.
- **Tipografía y Pantalla de Login Gótica**: Tipografía serif *Cinzel* + *EB Garamond* en toda la interfaz Diablo IV y tarjeta de login estilo Puerta de Santuario.
- **Fix Desbordamiento en Banner de Actualización**: Corregido el desbordamiento del botón `ACTUALIZAR` en pantallas estrechas (login) con ajuste flexible (`flex-wrap` + `overflow-wrap`).

---

## [v1.4.0] — 2026-12-02

### 🎨 Ajuste UX Diablo IV
- **Eliminación de Barra de Habilidades**: Retirados los 6 botones de habilidades del HUD de Santuario para evitar confusiones con los controles reales de fichaje, manteniendo los orbes de Vida/Recurso, selector de clase y Nivel de Mundo.

---

## [v1.3.9] — 2026-12-02

### 🎨 Rediseño Total Diablo IV (100% Cobertura UI)
- **Estética Unificada de Santuario**: Todos los componentes (banner de próximo registro, botones Entrada/Salida/Modalidad/Guardar, pestañas de días, inputs de hora, toggles, historial diario, calendario, lista de festivos, consola de log, modal y barras de desplazamiento) adoptan por completo el estilo forjado de hierro oscuro, carmesí y oro envejecido de Diablo IV con tipografía *Cinzel*.

---

## [v1.3.8] — 2026-12-02

### 🐛 Correcciones y Mejoras Diablo IV
- **Correspondencia Exacta de Colores**: Corregido el mapeo de los 5 puntos de color en la skin Diablo IV (punto rojo → Carmesí de Lilith, punto verde → Veneno/Blight, etc.).
- **Selector de Clase Funcional**: Cambiar de clase (`BARBARIAN`, `NECROMANCER`, `SORCERER`, `ROGUE`, `DRUID`) ahora cambia el personaje animado en la pista inferior, su habilidad de ataque y el orbe de recurso, persistiendo en `localStorage`.
- **Barra de 6 Habilidades con Acciones Reales**: `[1]` Consultar estado, `[2]` Invocar Goblin del Tesoro, `[3]` Alternar Auto-fichaje, `[4]` Cambiar paleta de color, `[Q]` Guardar configuración semanal y `[T]` Buscar actualizaciones.

---

## [v1.3.7] — 2026-12-02

### 🐛 Correcciones y Mejoras
- **Auto-actualizador Inmune al Rate Limit de GitHub (HTTP 403)**: La comprobación y descarga de actualizaciones usa ahora redirección directa de GitHub Releases (`github.com/.../releases/latest` y `releases/download/...`), eliminando el límite de 60 peticiones/hora por IP compartida.
- **Notas de Release Concisas**: Las releases en GitHub muestran únicamente las novedades y cambios de cada versión sin duplicar el README completo.

---

## [v1.3.6] — 2026-12-02

### 🎨 Mejora Integral Skin Diablo IV (Sanctuary)
- **Barra de Habilidades Interactiva**: 6 ranuras clásicas (`[1] Bash`, `[2] Whirlwind`, `[3] Iron Skin`, `[4] Wrath`, `[Q] Poción`, `[T] Portal`) con cooldown y sonido gótico (pulsar Whirlwind invoca un Goblin del Tesoro).
- **Selector de Clase Dinámico**: Alterna entre `BARBARIAN`, `NECROMANCER`, `SORCERER`, `ROGUE` y `DRUID`, cambiando el orbe de recurso (`FURY` / `ESSENCE` / `MANA` / `ENERGY` / `SPIRIT`), su color y frases de Santuario.
- **Emblema de Lilith, Cresta Helltide y Filigranas**: Corona astada de Lilith en cabecera, medalla **HELLTIDE** en la tarjeta de estado y diamantes dorados `✦` en paneles.

---

## [v1.3.5] — 2026-12-02

### 🎨 Nueva Temática: Diablo IV (Sanctuary)
- **Skin `🔥 DIABLO IV`**: Estética gótica de Santuario con tipografía *Cinzel*, bordes de hierro/oro envejecido, 5 paletas de clase (Sangre de Lilith, Catedral de la Luz, Hechicera de Escarcha, Nigromante Hueso y Veneno), y barra HUD con orbes animados de **LIFE** y **FURY** + selector interactivo de **Nivel de Mundo** (`WT I` – `WT IV: TORMENT`).
- **Audio Gótico Sintetizado**: Gong de catedral, golpes de piedra/acero y campana de botín legendario.
- **Animación `[ ⚔️ SLAY ]`**: Bárbaro con yelmo astado y mandoble persiguiendo Goblins del Tesoro que sueltan un **Haz de Botín Legendario naranja (`★ LEGENDARY DROP!`)**.

---

## [v1.3.4] — 2026-12-02

### 🐛 Correcciones (Fixes)
- **Animación Solid Snake en Caja de Cartón**: Corregido bloqueo en los bordes donde el soldado Genoma aparecía encima de Snake sin activar el escondite; ahora el guardia aparece siempre desde el extremo opuesto, avanza hacia Snake, y Snake se esconde inmediatamente en su caja `THE ORANGE` (`📦 ESCONDIDO...`) hasta que el guardia inspecciona y se retira.

---

## [v1.3.3] — 2026-12-02

### 🎨 Mejora Integral Skin Metal Gear Solid CODEC
- **Panel CODEC Clásico de 3 Módulos**: Retratos tácticos de fósforo (`COLONEL` / `OTACON` / `MERYL` / `MEI LING` / `MASTER` ↔ `SOLID SNAKE`), selector interactivo de frecuencias (`[ ◄ ] MEMORY [ ► ]`), ecualizador de voz y diálogos temáticos.
- **Radar Soliton Animado**: Mini-radar táctico con barrido rotatorio integrado en la tarjeta de estado.
- **Animación Solid Snake en Caja de Cartón (`[ 📦 STEALTH ]`)**: Solid Snake patrulla en sigilo y se esconde dentro de la caja `THE ORANGE` al acercarse un soldado Genoma, quien investiga con `? "SOLO UNA CAJA..."` antes de marcharse.

---

## [v1.3.2] — 2026-12-02

### 🐛 Correcciones Críticas (Hotfix)
- **Persistencia de `portal_url` y `ui_skin` en `load_config()`**: Corregido fallo por el que la URL del portal guardada desde la pantalla de login no se cargaba de `horarios_config.json`, impidiendo abrir Edge SSO.
- **Feedback Visible en Pantalla de Login**: Añadido indicador de estado/error directamente en la tarjeta de login y autocompletado automático del prefijo `https://`.

---

## [v1.3.1] — 2026-12-02

### 🎨 Skins y Temáticas (Multi-Skin System)
- **Selector de Skins Persistente**: Nuevo selector en cabecera (`☢ PIP-BOY` / `📡 MGS CODEC`) guardado permanentemente en `localStorage` y `horarios_config.json` (`ui_skin`).
- **Skin Metal Gear Solid CODEC**: Estética táctica MGS (`140.85 MHz`), barra HUD con ecualizador de señal animado, 5 variantes cromáticas CODEC (Shadow Moses Jade, Big Shell Cyan, Snake Eater Olive, Otacon Ice, FOXHOUND Alert), sonidos CODEC sintetizados (ring/beep/alert) y Easter Egg de Solid Snake en caja de cartón (`[ 📦 STEALTH ]`).

---

## [v1.3.0] — 2026-12-01

### 🔒 Seguridad (Security Hardening)
- **Externalización de URL del Portal**: Eliminada toda URL o referencia corporativa del código; ahora se configura localmente vía UI (`portal_url` en `horarios_config.json`) o variable de entorno `PORTAL_URL`.
- **Aislamiento de Red y CSRF**: Servidor HTTP restringido estrictamente a `127.0.0.1` (antes `0.0.0.0`) y protección CORS/CSRF limitada a orígenes locales.
- **Verificación TLS Estricta**: Eliminado cualquier fallback `verify=False` en peticiones HTTPS.
- **Captura Anonimizada y Pre-Commit Hook**: Imagen de documentación regenerada con datos ficticios y añadido `scripts/security_check.py` para bloquear fugas en futuros commits.

### 🐛 Correcciones y Ajustes (Fixes)
- **Prevención de Doble Fichaje Automático**: Deduplicación por minuto/acción entre salida puntual programada y horario recurrente + validación de último estado (`skip_if_same_last`).
- **Eliminación de Error `git.exe (0xc0000142)`**: Eliminada la invocación a `git credential fill` en el comprobador de actualizaciones.

---

## [v1.2.9] — 2026-11-30

### 🐛 Correcciones y Ajustes (Fixes)
- **Vault Boy Runway**: Se corrigió y ancló la pista de patrulla de Vault Boy para que recorra de forma fluida el pie interior del chasis terminal Pip-Boy, evitando desbordamientos o solapamientos con los botones inferiores.
- **Sincronización de Animación**: Ajuste de coordenadas del rayo láser VATS y detección de colisión con mutarachas en pantalla completa.

---

## [v1.2.8] — 2026-11-30

### 🚀 Nuevas Funcionalidades (Features)
- **Easter Egg Vault Boy & Mutarachas**: Integración de personaje animado Vault Boy patrullando la consola y eliminando mutarachas radioactivas de manera ambiental y no intrusiva.
- **Botón VATS en Cabecera**: Nuevo botón `[ 🪳 VATS ]` para alternar la visibilidad de la caza o invocar mutarachas bajo demanda.

---

## [v1.2.7] — 2026-11-30

### 🐛 Correcciones y Ajustes (Fixes)
- **Persistencia de Silencio SFX**: El estado del botón de sonido (`[ 🔊 SFX ]` / `[ 🔇 SFX ]`) ahora se almacena permanentemente en `localStorage`. Al cerrar y volver a abrir la aplicación o refrescar la página, el estado de silencio o activación elegido por el usuario se respeta fielmente.

---

## [v1.2.6] — 2026-11-30

### 🎨 Diseño y Animaciones (UI/UX)
- **Micro-animaciones Pip-Boy**: Incorporación de retroalimentación táctil Pip-Boy (hover, active, transiciones de resplandor fósforo y micro-desplazamiento) a los botones de **Cerrar Sesión**, **Cancelar Salida** y a los selectores de modalidad de presencia (`Teletrabajo` / `Oficina`).

---

## [v1.2.5] — 2026-11-30

### 🔊 Audio y Efectos de Sonido (Audio)
- **Sonidos Auténticos de Fallout**: Inclusión de archivos de sonido locales `.ogg` extraídos del Pip-Boy original de Fallout:
  - Clic de navegación (`pipboy_click.ogg`)
  - Cambio de pestañas y botones (`pipboy_tab.ogg`)
  - Confirmación de acciones (`pipboy_action.ogg`)
  - Cancelación e interrupción (`pipboy_cancel.ogg`)
  - Hover reactivo (`pipboy_hover.ogg`)

---

## [v1.2.4] — 2026-11-30

### 🚀 Nuevas Funcionalidades (Features)
- **Selector de Paleta de Color Pip-Boy**: Selector circular de 4 temas cromáticos clásicos en la cabecera:
  - 🟢 **Verde Fósforo Clásico** (Pip-Boy 3000 Standard)
  - 🟡 **Ámbar Radiactivo** (Fallout New Vegas)
  - 🔵 **Cian Terminal** (Fallout 4 / 76)
  - ⚪ **Blanco Instituto** (Institute CRT)
- **Persistencia de Tema**: La elección del color de la terminal se guarda de forma permanente en `localStorage`.

---

## [v1.2.3] — 2026-11-30

### 🔊 Audio y Efectos de Sonido (Audio)
- **Web Audio SFX Engine**: Motor de síntesis de audio retro y beeps terminales sintetizados mediante Web Audio API para interacción en tiempo real.
- **Botón Mute en Cabecera**: Control rápido de audio `[ 🔊 SFX ]` integrado en la barra de control.

---

## [v1.2.2] — 2026-11-30

### 🎨 Rediseño Temático Mayor (Major UI Theme)
- **RobCo Industries Termlink / Pip-Boy 3000**: Transformación integral de la interfaz a la estética del Pip-Boy de Fallout:
  - Pantalla curva de tubo catódico (CRT) con bordes biselados.
  - Efecto de líneas de escaneo de fósforo (scanlines) y parpadeo retro sutil.
  - Chasis militar blindado con tornillería y remaches grabados.
  - Tipografía monoespaciada táctica *Share Tech Mono*.
  - Indicadores de estado *CND*, *HP*, *RADS* y *AP*.

---

## [v1.2.1] — 2026-11-30

### 🎨 Diseño y Accesibilidad (UI/UX)
- **Barras de Scroll Industriales**: Barras de desplazamiento estilizadas en verde fósforo oscuro con pista oculta para mantener la inmersión retro.

---

## [v1.2.0] — 2026-11-30

### 🐛 Correcciones y Ajustes (Fixes)
- **Protección contra Resets en Formulario**: Detección de edición activa del usuario en el planificador semanal para evitar que el sondeo en segundo plano sobreescriba los cambios antes de guardar.
- **Persistencia de Configuración**: Guardado inmediato en `horarios_config.json`.

---

## [v1.1.9] — 2026-11-30

### 🚀 Nuevas Funcionalidades (Features)
- **Selector de Calendario Visual**: Selector visual de fechas para festivos y días libres con marcado directo en cuadrícula.
- **Auto-purga de Fechas Pasadas**: Limpieza automática de festivos y excepciones pasadas en cada sincronización.

---

## [v1.1.5 - v1.1.8] — 2026-11-30

### 🚀 Mejoras y Estabilidad (Features & Fixes)
- **Módulo de Excepciones y Festivos**: Soporte para programar días de vacaciones, puentes o bajas que pausan automáticamente los fichajes automáticos.
- **Sondeo Inteligente de Actualizaciones**: Verificación periódica silenciosa contra GitHub Releases.
- **Insignia de Versión Clicable**: Búsqueda forzada de actualizaciones manuales al hacer clic en el badge de versión.

---

## [v1.1.1 - v1.1.4] — 2026-11-30

### 🔄 Auto-Actualizador (Auto-Updater Engine)
- **Reemplazo en Caliente con Runner Desacoplado**: Script `.bat` temporal que gestiona el cierre del proceso actual, espera la liberación de bloqueos en Windows y relanza `BotPicadas.exe`.
- **Modo `--no-browser`**: El nuevo ejecutable arranca sin abrir una ventana adicional de Edge, recargando directamente la pestaña abierta.

---

## [v1.1.0] — 2026-11-30

### 🎨 Rediseño Industrial (UI)
- Interfaz moderna en doble columna inspirada en diseño industrial Teenage Engineering / Braun.
- Desactivación de caché HTTP en assets estáticos para garantizar recargas instantáneas.

---

## [v1.0.0] — 2026-11-26

### 🚀 Lanzamiento Oficial Inicial (Initial Release)
- **Arquitectura REST Ultrarrápida**: Peticiones directas HTTPS al portal configurado.
- **Autenticación SSO Microsoft Edge**: Inicio de sesión único reutilizando cookies locales del navegador.
- **Planificador Semanal Automático**: Hilo demonio (`scheduler_worker`) que realiza los fichajes en segundo plano.
- **Ejecutable Autónomo Portable**: Empaquetado completo en un único archivo ejecutable `BotPicadas.exe` para Windows.
