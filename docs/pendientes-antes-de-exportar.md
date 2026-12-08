# BackrUms — lo que falta antes de exportar

Actualizado: 8 de diciembre de 2026 (rama `feature/yuri`).

## Hecho en esta ronda

- Pantalla dividida **arriba / abajo** (antes izquierda / derecha).
- **Brújula** en la pantalla de cada jugador: flecha que gira según hacia dónde mira, nombre del objetivo y metros
  en tiempo real, y "SUBE UN PISO" / "BAJA UN PISO" si está a otra altura. El objetivo cambia solo:
  PORTAL (en la U) → LLAVE (en el edificio) → SALIDA (con la llave) → SALIDA FINAL (de vuelta en la U).
  Sustituye al aviso de cada 60 s "Sientes la llave…" del jugador 2.
- Fase 1: mandos (DualSense por RawInput, Xbox por XInput), correr con energía, linterna con batería y pilas,
  escondites en los casilleros, indicadores, dificultad.

## Ya planificado

| Qué | Dónde |
|---|---|
| Kharisiri (acecha mientras buscan la llave) y Jukumari (persigue después de cogerla), con los modelos .glb | Fase 2 |
| Sonido: pasos, respiración al correr, latido cerca de una criatura, ambiente, sustos | Fase 2 |
| Notas por el mapa, acertijo del candado (código de 3 cifras en las pizarras), intro, estadísticas y mejor tiempo | Fase 3 |
| Red: que correr, la linterna y los escondites se sincronicen entre jugadores | Etapa de red |
| Exportar el `.exe` y probar la partida en red | Al final |
| Modelos de Richard y Anakin | Compañeros |
| Erratas de la landing ("Jhorddy", "Rojas Catunta") | Tarea aparte |

## Reparto en fases (acordado el 8 dic)

- **Fase 2**: criaturas y sonido + punto 5 (aviso de las criaturas).
- **Fase 3**: contenido + punto 3 (pantalla de carga).
- **Fase 4 (nueva)**: puntos 1, 2 y 4 (memoria de vídeo, opciones de vídeo, icono y nombre del `.exe`) y los de
  mandos (6 a 11). Después, exportar y probar en red.
- Sin fase todavía: 12 a 17.

## Pulido que falta (nuevo)

Ordenado por lo que más se nota al jugar.

### Importante antes de exportar
1. **Memoria de vídeo**: el editor avisa de que se pasa ~500 MB del presupuesto. Revisar texturas grandes y
   la calidad por defecto; en un PC más modesto el juego podría ir a tirones.
2. **Opciones de vídeo**: resolución, pantalla completa / ventana y calidad gráfica. Ahora no hay ninguna en el juego.
3. **Pantalla de carga** entre el menú y la partida (ahora la imagen se queda quieta unos segundos).
4. **Icono y nombre del `.exe`**, y pantalla de inicio con el logo.
5. ~~**Aviso en el registro**: el gestor de la partida pide la criatura 3 y 4 cuando solo hay 2~~ — hecho en la
   fase 2: `VelocidadCriaturas` recorre en bucle todas las criaturas que haya.

### Mandos
6. **Cruceta del DualSense**: ahora no hace nada (RawInput la entrega como un "hat"); usarla para moverse por los menús.
7. **Botón atrás** (B / Círculo) en los menús.
8. **Iconos de botones** en vez de texto ("X / CUADRADO"), y que los avisos cambien según se use teclado o mando.
9. **Probar el DualSense por cable USB** (el orden de ejes podría cambiar) y el **mando de Xbox**.
10. **Vibración** al acercarse una criatura o al ser atrapado (solo posible con el mando de Xbox; el DualSense por
    RawInput no admite vibración).
11. Sensibilidad propia del mando e **invertir el eje Y** en Opciones.

### Jugabilidad y presentación
12. **Recoger la llave / una pila**: mensaje breve ("LLAVE OBTENIDA") y sonido.
13. **Brújula según la dificultad**: por ejemplo, en DIFÍCIL solo la flecha sin metros, o que se pueda
    desactivar en Opciones.
14. **Marca "X FIN DEL CAMINO"** que aparece encima de las barras del HUD: sobra (viene del widget base).
15. **Indicador del compañero** (dónde está el otro jugador) — opcional.
16. **Volumen por separado** de música y efectos (cuando haya sonido).
17. **Créditos de los sonidos CC0** que se descarguen.
