# OZKIU Arena 1.3

[English](README.md)

Módulo opcional y autohospedado de juegos para OZKIU y OZKIU Community. Permite jugar en casa desde un dispositivo, en una red local de confianza o contra rivales automáticos ligeros. No requiere Ollama, servicios de IA en la nube, Stockfish, Pi-hole ni paquetes externos de Python.

## Juegos y modos

| Juego | Jugadores |
| --- | --- |
| Ajedrez, damas inglesas, batalla naval, cuatro en línea, tres en raya y reversi | 2 |
| Dominó doble seis | 2–4 |
| Trivia familiar y Cambio de color (juego original de cartas de números y colores) | 2–6 |

- **Red local:** crea una sala, comparte su código de ocho caracteres e ingresa desde otros dispositivos con nombres diferentes. El anfitrión inicia al alcanzar el mínimo de participantes. No se admiten jugadores nuevos en una partida activa.
- **Mismo dispositivo:** pasa el dispositivo al siguiente jugador. Ajedrez y damas giran el tablero según el turno; las manos, flotas y preguntas se ocultan hasta que el siguiente jugador confirma.
- **Solitario:** los nueve juegos admiten rivales automáticos en dificultad fácil, normal y difícil. Hasta cinco rivales en cartas y trivia, y hasta tres en dominó. Usan estrategias locales específicas del juego; en trivia simulan respuestas según la dificultad.
- **Trivia cronometrada:** elige 15, 30, 45 o 60 segundos (30 por defecto). El jugador acepta antes de ver la pregunta. El servidor controla el vencimiento incluso al recargar. Si se agota el tiempo no se suman puntos.
- El historial, las victorias por sala y las revanchas aceptadas se guardan en SQLite. El navegador recupera su última sala hasta crear o unirse a otra.

## Inicio rápido sin privilegios administrativos

Requiere Python 3.11+ y un navegador moderno. Desde la raíz del repositorio:

```sh
cd modules/arena
python3 server.py
```

Abre http://127.0.0.1:8096/arena/ en el mismo equipo. Detén el proceso con Ctrl+C.

El servidor escucha únicamente en loopback. Para jugar desde otros dispositivos de forma persistente, un administrador de confianza debe configurar un proxy inverso HTTPS restringido a la LAN doméstica. Community no incluye el portal personal ni configura Nginx automáticamente. No expongas Arena directamente a Internet.

## Instalación opcional en OZKIU completo compatible

Requiere Linux, Python, systemd, Nginx y un bloque HTTPS existente de OZKIU con controles de acceso a nivel de servidor. Revisa el instalador antes de utilizarlo. Verifica el archivo comprimido interno, ejecuta pruebas y aborta si no identifica la configuración esperada.

```sh
cd modules/arena
bash instalar_ozkiu_arena.sh --verificar
sudo bash instalar_ozkiu_arena.sh
```

Abre https://ozkiu.local/arena/ (o https://ozkiu/arena/ si ese nombre resuelve).

El instalador:
- instala los archivos en /opt/ozkiu-arena y un servicio systemd restringido;
- conserva los datos en /var/lib/ozkiu-arena;
- añade solamente la ruta /arena/ al servidor HTTPS existente, conservando sus controles de acceso;
- no instala paquetes ni modifica DNS, Pi-hole, voz o el backend del portal;
- respalda la aplicación anterior antes de actualizar e intenta revertir si falla.

Está dirigido a una instalación compatible existente, no a un sistema operativo recién instalado.

## Arquitectura y privacidad

| Componente | Responsabilidad |
| --- | --- |
| games.py | Reglas, movimientos legales, puntuación y vistas por jugador |
| bots.py | Rivales automáticos locales |
| server.py | API HTTP de loopback, credenciales de sala, validación, persistencia y vencimientos |
| app.js, index.html, style.css | Interfaz adaptable y consultas de estado |
| ozkiu-arena.service.txt | Referencia del servicio systemd; el instalador contiene la unidad real |

Los clientes consultan el servidor aproximadamente cada segundo. Cada navegador recibe credenciales de sala; las vistas de red omiten las manos y flotas rivales. El modo compartido protege frente a miradas accidentales, no frente a personas con acceso a herramientas de desarrollo o al dispositivo. Las salas no son cuentas de usuario completas y el historial no está cifrado. No subas datos generados, credenciales ni registros personales.

## Verificación y desarrollo

Desde la raíz del repositorio:

```sh
python3 -m unittest discover -s tests -v
cd modules/arena
bash instalar_ozkiu_arena.sh --verificar
node --check app.js
```

El ejecutor de pruebas del repositorio invoca las cuatro suites unitarias y la integración HTTP. La verificación del instalador ejecuta las mismas suites sobre su contenido interno sin cambiar servicios. Para desarrollo, test_ui_shared.js verifica la lógica de interfaz con un DOM simulado y un servidor de pruebas en loopback, puerto 18096; no es una prueba visual de navegador. Node.js es opcional y solo se requiere para desarrollo.

## Estado y desinstalación

```sh
systemctl status ozkiu-arena --no-pager
journalctl -u ozkiu-arena -n 50 --no-pager
```

Para retirar Arena y conservar su historial, solicita a un administrador de confianza que quite solamente el include de /etc/nginx/ozkiu-arena-location.conf del servidor HTTPS existente, valide y recargue Nginx, deshabilite y detenga ozkiu-arena.service, retire la unidad, configuración adicional y directorio de aplicación y ejecute systemctl daemon-reload. Conserva /var/lib/ozkiu-arena. No restaures toda la configuración HTTPS original si hubo cambios de red posteriores ajenos a Arena.

## Limitaciones actuales

Arena es experimental: incluye 36 preguntas originales de trivia, colocación automática de flotas y estrategias básicas por juego. No incorpora los perfiles familiares existentes, ranking global, autenticación de cuentas ni sincronización en la nube. Se han ejecutado pruebas automatizadas del motor, HTTP e interfaz simulada; quedan pendientes la validación real multidispositivo, instalación desde un sistema limpio y pruebas visuales en navegador. No implica una garantía de rendimiento ni de disponibilidad de servicios en la nube.
