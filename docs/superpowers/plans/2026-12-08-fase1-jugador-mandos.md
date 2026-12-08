# Fase 1 — Jugador y mandos: plan de implementación

> **Para agentes:** sub-skill: superpowers:executing-plans. Pasos con casillas `- [ ]`.

**Objetivo:** mandos (Xbox y DualSense cable/BT), correr con energía, linterna con batería y pilas, escondites,
indicadores en pantalla, dificultad y pantalla de controles actualizada.

**Arquitectura:** un script `Tools/yuri_fase1.py` (mismo patrón que `yuri_menus.py`: `mp_lib`, helpers de grafo,
idempotencia por existencia de un asset) que crea acciones de entrada, actores, widgets y modifica el personaje,
el PC y los menús. Configuración de GameInput en `Config/DefaultInput.ini` y plugin en `BackrUrms.uproject`.
Prueba PIE `pie_fase1.py` en el scratchpad (no se versiona, como `pie_menus.py`).

**Tecnología:** UE 5.8.4 Blueprint + Python de editor, Enhanced Input, plugin GameInput (beta).

**Spec:** `docs/superpowers/specs/2026-12-08-terror-jugabilidad-contenido-design.md` (secciones 8.2–8.7, 8.15).

## Restricciones globales

- Solo Blueprint; todo generado por script; idempotente (sale si `/Game/BackrUms/Jugador/BP_Pila` existe).
- Nodos impuros con exec conectado; log del script "ERRORS: 0"; log del editor sin "se eliminó".
- Estilo landing (negro, hueso `#efe9df`, carmesí `#d21f2b`, ceniza `#a59e96`; Big Shoulders Display + Archivo).
- No tocar el comportamiento de `BP_Criatura` / `BP_Criatura_CF` ni el blueprint de nivel de Danner.
- Commits en español.

## Revisión — lo que las pruebas no cubren

1. DualSense por Bluetooth vs cable: mismo mapeo (Controller kind de GameInput, HID descriptor) → prueba manual.
2. Mando de Xbox y DualSense conectados a la vez: no deben duplicar eventos (Xbox solo por XInput).
3. Jugador escondido cuando el Tío lo alcanza: sigue atrapándolo (decisión: Tío/Coaquira sin cambios).
4. Pausa abierta desde el mando del J2 en pantalla dividida.
5. Batería a 0 con pila recogida a la vez por los dos jugadores: una pila solo suma a uno.

---

### Tarea 1: Mandos y acciones de entrada

**Archivos:** `BackrUrms.uproject` (plugins `GameInput`, `GameInputWindows`), `Config/DefaultInput.ini`,
`/Game/Input/Actions/IA_Correr|IA_Linterna|IA_Interactuar|IA_Pausa`, `IMC_Default`,
`BP_FirstPersonPlayerController`, `BP_Ajustes` (var `MandoParaJ2` bool, def. true), `WBP_Opciones` (fila MANDO 1 PARA).

- [ ] `DefaultInput.ini`: `[GameInputPlatformSettings_Windows GameInputPlatformSettings]` con `bProcessController=True`,
  `bProcessGamepad=False`; `[/Script/GameInputBase.GameInputDeveloperSettings]` con `DeviceConfigurations` para
  DualSense (VID 1356, PID 3302) y DualSense Edge (1356/3570): botones por bit (0 ▢ `Gamepad_FaceButton_Left`,
  1 ✕ `Bottom`, 2 ◯ `Right`, 3 △ `Top`, 4 L1, 5 R1, 6 L2, 7 R2, 8 Create `Special_Left`, 9 Options `Special_Right`,
  10 L3, 11 R3), ejes (0 LX, 1 LY escala −1, 2 RX, 5 RY escala −1 empaquetados ±; 3 L2, 4 R2 gatillos),
  `bProcessControllerSwitchState=True` (cruceta).
- [ ] IA nuevas (bool) y mapeos: Correr = LeftShift, Gamepad_LeftThumbstick; Linterna = F, Gamepad_RightShoulder;
  Interactuar = E, Gamepad_FaceButton_Left; Pausa = Gamepad_Special_Right.
- [ ] PC: `IA_Pausa` → `AlternarPausa`. PC del J1 (índice 0) lee RightControl / K / I y llama a
  `Correr(bool)` / `AlternarLinterna()` / `Interactuar()` del personaje 1.
- [ ] Asignación: en `CargarYAplicar` de `WBP_Opciones`, `SetSkipAssigningGamepadToPlayer1(MandoParaJ2)`.
- [ ] Prueba: el log del editor muestra el plugin cargado; IMC contiene los 4 mapeos; compilación sin errores.

### Tarea 2: Correr con energía

**Archivos:** `BP_FirstPersonCharacter` (vars replicadas `Energia` float 100, `Corriendo` bool; `Ruido` float;
evento `Correr(Pulsado: bool)`; función `ActualizarEnergia` cada 0.1 s).

- [ ] Velocidad: guardar `MaxWalkSpeed` base en BeginPlay; corriendo = base × 1.6.
- [ ] Gasto 20/s; recarga 12/s tras 1 s sin correr; con 0 bloquea hasta 25 (`Agotado` bool).
- [ ] `Ruido` = 1500 corriendo y moviéndose, 400 caminando, 0 quieto o escondido.
- [ ] Prueba PIE: mantener Correr 2 s → velocidad ×1.6 y Energia ≈ 60; soltar 3 s → sube; vaciar → no corre hasta 25.

### Tarea 3: Linterna, batería y pilas

**Archivos:** `BP_FirstPersonCharacter` (SpotLight `Linterna` en la cámara; vars replicadas `LinternaOn`,
`Bateria` 100; `AlternarLinterna()`; parpadeo < 20), `/Game/BackrUms/Jugador/BP_Pila` (+40, replicado, tag
"Pila"). El factor de gasto sale de `BFL_Dificultad` (tarea 5).

- [ ] Gasto 1/s × factor de dificultad; en 0 se apaga y no enciende.
- [ ] Pilas: N según dificultad (10/8/5) en puntos al azar de candidatos (TargetPoints con tag "PuntoPila",
  colocados por el script sobre el NavMesh del mapa de backrooms y la U); servidor decide; se destruye al recoger.
- [ ] Prueba PIE: F enciende; 5 s → Bateria ≈ 95; recoger pila → +40 (tope 100); pilas en el mapa = 8 en NORMAL.

### Tarea 4: Escondites

**Archivos:** `/Game/BackrUms/Jugador/BP_Escondite` (caja de interacción, punto de cámara, `Ocupante`),
personaje (`Escondido` replicado, `EsconditeActual`), `Interactuar()` existente de E se extiende.

- [ ] Script coloca BP_Escondite delante de cada casillero `rusty_school_locker_with_key` y escritorio
  `Scrivania_2` del mapa (sin mover nada existente).
- [ ] Entrar: desactiva movimiento, oculta malla, apaga linterna, `Escondido`=true, cámara al punto del escondite
  mirando hacia afuera, viñeta oscura. Salir: restaura. Ocupado → no entra.
- [ ] Prueba PIE: colocar jugador junto a un escondite → Interactuar → `Escondido` true y no se mueve;
  Interactuar → false; segundo jugador no puede entrar en el ocupado.

### Tarea 5: Dificultad, indicadores y controles

**Archivos:** `BP_Ajustes` (`Dificultad` int 0/1/2, def. 1), Blueprint Function Library
`/Game/BackrUms/Jugador/BFL_Dificultad` con funciones puras `Contador`, `Velocidad`, `GastoBateria`, `Pilas`,
`EsperaKharisiri` (entrada `Dificultad: int`),
`WBP_MenuConexion` (selector en panel JUGAR), `WBP_HUD` (energía y batería), `WBP_Controles` (columna mando),
`BP_SalidaFinal` (contador según dificultad), Tío/Coaquira velocidad × factor (solo el valor `Velocidad` al
aparecer — no cambia su comportamiento).

- [ ] Tabla del spec 8.7 en `BFL_Dificultad`.
- [ ] HUD por jugador (AddToPlayerScreen): barra de energía oculta si = 100; batería 4 rayas; aviso de interacción.
- [ ] Prueba PIE: elegir FÁCIL → contador 55 s y pilas 10; HUD visible en las dos mitades.

### Tarea 6: Verificación y commit

- [ ] Prueba PIE completa (`pie_fase1.py`) + re-ejecución de `pie_menus.py` (no romper menús).
- [ ] Capturas: HUD, escondite, selector de dificultad, controles.
- [ ] Lista de comprobación de mandos para Yuri (DualSense cable y BT) y su amigo (Xbox).
- [ ] Commit en español; preguntar antes de subir.
