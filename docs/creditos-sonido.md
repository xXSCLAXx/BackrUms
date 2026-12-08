# Créditos de sonido

Todos los sonidos de terceros son **CC0 (dominio público)**: no exigen atribución, pero la dejamos por cortesía.
Los originales están en `Tools/recursos_audio/cc0/`; los assets importados, en `Content/BackrUms/Audio/Fase2/`.

| Asset | Archivo original | Autor | Fuente | Licencia |
|---|---|---|---|---|
| A_PasoMadera1/2/3, A_PasoPiedra | `pasos_tinyworlds_*.ogg` (Different steps on wood, stone, leaves, gravel and mud) | TinyWorlds | https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud | CC0 |
| A_Rugido | `rugido_trazzz123.wav` (CC0 Deep Monster Roar) | trazzz123 | https://opengameart.org/content/cc0-deep-monster-roar | CC0 |
| A_MusicaPersecucion | `persecucion_horror_cliche.mp3` (Horror Cliché) | Indieteur | https://opengameart.org/content/horror-cliche | CC0 |

## Sonidos propios (generados)

Sintetizados con `Tools/recursos_audio/generar.py` (numpy/scipy, semilla 1234, 44.1 kHz, 16 bits mono); son del proyecto:
A_Latido, A_Susurro, A_Retumbe, A_AmbienteMenu, A_ClicLinterna, A_Pila, A_Casillero, A_PisadaPesada.

Para regenerarlos: `python Tools/recursos_audio/generar.py` y luego `yuri_criaturas.py --audio` desde el editor.
