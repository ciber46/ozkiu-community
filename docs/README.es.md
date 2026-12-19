# OZKIU Community

**Tu IA. Tu hardware. Tu privacidad.**

Edición experimental de chat por terminal derivada del proyecto OZKIU. Permite consultar un modelo local mediante Ollama y guardar recuerdos explícitos en SQLite. No necesita paquetes Python externos.

Incluye chat, memoria persistente, configuración de ejemplo, pruebas y el módulo opcional OZKIU Arena 1.3. El portal familiar, voz, tutor de ajedrez, música, Pi-hole, control de dispositivos y actualizadores históricos permanecen fuera de esta edición.

## Primeros pasos

Necesitas Linux, Python 3.11+ y Ollama instalado y escuchando en loopback. La descarga de modelos requiere conexión y espacio disponible.

```sh
python3 tools/bootstrap.py
ollama pull qwen3:0.6b
python3 main.py --text "Hola OZKIU"
python3 main.py
```

El inicializador no sobrescribe configuraciones ni instala servicios. El cliente acepta solamente endpoints HTTP de loopback, sin proxy ni redirecciones; usa un modelo instalado localmente, no un modelo en la nube.

```sh
python3 main.py --text "recuerda que me gusta el ajedrez"
python3 main.py --text "que recuerdas"
python3 main.py --text "olvida que me gusta el ajedrez"
python3 -m unittest discover -s tests -v
```

La memoria no está cifrada; no incluyas datos sensibles. La eliminación lógica de recuerdos no implica borrado seguro de archivos o respaldos. Esta edición está diseñada para un usuario local de confianza, no para exposición pública.

Las pruebas no ejecutan un modelo real. La inferencia local fue validada en Raspberry Pi 4 con Qwen3 0.6B. Queda pendiente una instalación desde un sistema limpio.


## OZKIU Arena (opcional)

Ejecuta `python3 modules/arena/server.py` desde la raíz y abre `http://127.0.0.1:8096/arena/`. Nueve juegos, partidas en el mismo dispositivo y rivales locales sin Ollama. Para jugar en red, configura un proxy HTTPS restringido a la LAN. Consulta [la documentación de Arena](../modules/arena/README.es.md). No expongas el servicio a Internet.

## Ediciones

Community es la edición pública del asistente por texto y Arena, bajo AGPL-3.0-only. Las integraciones domésticas de la edición personal no se distribuyen aquí. Arena funciona localmente y no necesita inferencia en la nube. Esta versión no incluye un despliegue alojado en la nube.

## Licencia

Copyright (C) 2026 Jesus Nava.

OZKIU Community se distribuye bajo AGPL-3.0-only.
Consulta el archivo [LICENSE](../LICENSE).

El producto privado OZKIU no queda licenciado
por este repositorio.
