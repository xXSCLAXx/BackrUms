# BackrUms: terror, jugabilidad y contenido (antes de exportar)

Fecha: 2026-12-08 · Rama: `feature/yuri` · Estado: diseño aprobado en conversación, pendiente de revisión del documento.

## 1. Intención

El juego ya se puede jugar de principio a fin (llave, TP, fase final con contador, menús). Antes de exportarlo
y probar la red, Yuri quiere que se **sienta** como el juego que promete la landing
(`unifranz_horror_landing/index.html`): un Backrooms de la UNIFRANZ donde el **Kharisiri acecha** (observa,
espera, obliga a cambiar de ruta) y luego el **Jukumari persigue** ("esta vez, toca correr"), jugado entre dos.
Además, que se juegue cómodo con **mando** (DualSense y Xbox).

Éxito = una partida completa con tensión real (sonido, criaturas que se comportan distinto, recursos que
administrar) y cosas que descubrir (notas, acertijo), jugable con teclado o mando, sin romper lo que ya existe.

## 2. Objetivos

1. **Mandos**: Xbox (XInput) y DualSense por **cable y Bluetooth**, en partida y en menús.
2. **Jugador**: correr con energía, linterna con batería y pilas, escondites, indicadores en pantalla,
   selector de dificultad.
3. **Criaturas nuevas** siguiendo la landing: Kharisiri (acecho) y Jukumari (persecución).
4. **Sonido de tensión**: pasos, latido, susurro, retumbe, rugido, música de persecución, ambiente de menú,
   efectos pequeños.
5. **Contenido**: 6 notas de historia, acertijo de candado de 3 cifras, intro, estadísticas y mejor tiempo.

## 3. No objetivos

- Exportar el `.exe` y probar la red: es la etapa siguiente.
- Cambiar el comportamiento del **Tío** (`BP_Criatura`) y de **Coaquira** (`BP_Criatura_CF`): son trabajo de
  compañeros y **se quedan como están** (decisión de Yuri).
- Corregir la landing (errores de nombres "Jhordy"/"Cantuta"): tarea aparte. Los créditos del juego
  ("Jhorddy", "Rojas Catunta") son los correctos.
- Nuevas zonas del mapa, nuevas animaciones hechas a mano, doblaje.

## 4. Anti-objetivos (fracaso aunque "funcione")

- Que el Kharisiri sea otro perseguidor más: su gracia es **mirar y bloquear**, no correr detrás.
- Que el juego se vuelva injusto: el Tío y Coaquira siguen sabiendo siempre dónde estás, así que la
  dificultad debe compensar (más tiempo, criaturas más lentas en FÁCIL).
- Romper la partida en red o la pantalla dividida actuales.
- Introducir C++ (el equipo no tiene Visual Studio configurado; el proyecto es solo Blueprint).
- Que un mando conectado le robe el control al J1 sin que él lo quiera.

## 5. Restricciones

- UE 5.8.4, proyecto solo Blueprint. Todo se genera con scripts Python en `Tools/` (como
  `yuri_flujo_juego.py` y `yuri_menus.py`), ejecutados con el editor completo, y se verifica con pruebas PIE
  automáticas (como `pie_menus.py`).
- En 5.8 los nodos impuros (`GetActorOfClass`, `DoesSaveGameExist`, …) deben tener el pin de ejecución
  conectado o el compilador los elimina: revisar "se eliminó" en el log.
- Widgets nuevos se crean duplicando uno existente; los textos dinámicos van en un botón oculto
  (patrón `valor`/`texto_de_valor` de `yuri_menus.py`).
- Estilo visual de la landing (colores negro/hueso/carmesí, Big Shoulders Display + Archivo) en todo lo nuevo.
- Mandos: no se pueden probar en PIE automático. Yuri prueba DualSense (cable y Bluetooth); un amigo prueba Xbox.
- Sonidos descargados: solo licencia **CC0**, y se pide permiso a Yuri antes de cada descarga (nombre + página).
- Commits en español.

## 6. Cómo está hoy (lo que toca el cambio)

- **J1**: Enhanced Input (`IMC_Default`: WASD, Espacio, y ya tiene `Gamepad_Left2D`, `Gamepad_Right2D`,
  `Gamepad_FaceButton_Bottom`; `IMC_MouseLook`: ratón), añadido en `BP_FirstPersonPlayerController.BeginPlay`.
  `E` (interactuar/puertas) es un evento de tecla en `BP_FirstPersonCharacter`. Esc/P → `AlternarPausa` en el PC.
- **J2**: lo crea el blueprint de nivel de `LVL1_University_Danner` (`CreatePlayer`) y en su Tick lee flechas y
  J/L del teclado y mueve al peón 2 (`AddMovementInput`, `AddControllerYawInput`). No tiene saltar ni interactuar.
- Pantalla dividida vertical (`DefaultEngine.ini`).
- **Criaturas**: `BP_Criatura` (modelo Tío): un timer "Perseguir" hace `SimpleMoveToActor` al jugador más
  cercano; al tocarlo → `Atrapado` (replicado) → `WBP_Reintentar`. Aparece al entrar en `BP_ZonaAparicion`.
  `BP_Criatura_CF` (Coaquira) hereda lo mismo.
- **Flujo**: `BP_Llave` en un punto al azar (`PuntoElegido`), pista `SentirLlave` cada 60 s para el J2,
  `BP_Salida`/`BP_SalidaFinal` con `IniciarFaseFinal` (contador 40 s, `WBP_Contador`) y `TiempoAgotado`.
- **Mapa**: tiene casilleros (`Rusty_School_Locker_with_Key`), pizarras (`Whiteboard_Low`), escritorios
  (`Scrivania_2`, `carteira`) y `BP_CartelAula` con `NumeroAula`.
- **Audio**: `SFX_Death/Door/Jump/KeyPickup/Land/Teleport`, `lucesbackrooms`. Volumen global vía `SM_Ajustes`.
- **Ajustes**: `BP_Ajustes` (SaveGame "Ajustes") con Sensibilidad/Volumen/Brillo; `WBP_Opciones`.
- **Modelos nuevos** (de Yuri): `anchanchu loco (1).glb` (humanoide Tripo, 78 huesos, mismo esqueleto que
  Anakin/Richard, sin animaciones; existe `RTG_Mannequin_a_Tripo` para retargetear) y `jukumary xd.glb`
  (cuadrúpedo Tripo, 49 huesos, trae animación `preset:quadruped:walk`).

## 7. Enfoques considerados

| Enfoque | Qué es | A favor | En contra |
|---|---|---|---|
| **A. Lógica propia en Blueprint generada por script** (elegido) | Visión = trazo de línea + ángulo + distancia; oído = radio que crece al correr; estados en una variable | Reproducible, se prueba solo, mismo estilo que la criatura existente | Retocar a mano es más incómodo |
| B. AIPerception + Behavior Tree | Sistema de IA estándar de Unreal | "De manual", editable visualmente | Los árboles casi no se crean por script; quedaría a medias para armar a mano; excesivo para lo necesario |
| C. C++ | Módulo de código | Lógica más cómoda | El equipo no puede compilar; rompe el "solo Blueprint" |

Yuri eligió **A**.

> **Cambio tras probar (8 dic):** GameInput detectaba el DualSense por Bluetooth y lo soltaba a los 0,3 s, y además lo pasaba al informe extendido 0x31, que no se puede leer por HID estándar. Se usa el plugin **RawInput** (lectura HID directa del informe 0x01) con el mapeo en `Config/DefaultInput.ini`. Si el mando queda en modo 0x31 (por Steam u otro programa), basta con apagarlo y encenderlo.

**Mandos DualSense**: plugin **GameInput** de UE 5.8 (beta) con mapeo de reportes crudos HID para el
DualSense (VID `054C`, PID `0CE6`; formato USB y los dos de Bluetooth). Plan B si falla: DS4Windows o Steam
Input (requieren instalar algo en la PC de juego). Xbox: XInput nativo.

## 8. Diseño

### 8.1 Entrega por fases

Cada fase: script propio en `Tools/`, prueba PIE automática, commit en español, Yuri prueba antes de seguir.

1. **Fase 1 — Jugador y mandos**: mandos, correr, linterna, pilas, escondites, indicadores, dificultad,
   pantalla de controles actualizada.
2. **Fase 2 — Criaturas y sonido**: Kharisiri, Jukumari, latido/distorsión, todo el audio. Además: el ajuste de
   velocidad por dificultad recorre todas las criaturas que existan (hoy pide 4 por índice fijo y solo hay 2).
3. **Fase 3 — Contenido**: notas, acertijo, intro, estadísticas y mejor tiempo. Además: pantalla de carga entre el
   menú y la partida (título, "CARGANDO…" y un consejo al azar).
4. **Fase 4 — Preparar la exportación** (añadida el 8 dic): memoria de vídeo (texturas y calidad por defecto),
   opciones de vídeo (resolución, pantalla completa / ventana, calidad), icono y nombre del `.exe`, y mandos:
   cruceta del DualSense, botón atrás, iconos de botones según el dispositivo, prueba por cable USB y con Xbox,
   vibración (solo Xbox), invertir eje Y. Después: exportar y probar en red.

**Fase 1.5 — Mapa** (añadida el 8 dic, va antes de la fase 2): biblioteca y cafetería nuevas, unidas al edificio
de pruebas por un ascensor. Detalle en 8.16.

### 8.2 Controles

| Acción | J1 teclado | J2 teclado | Mando Xbox | DualSense |
|---|---|---|---|---|
| Mover | WASD | Flechas | Stick izq. | Stick izq. |
| Mirar | Ratón | J / L (girar) | Stick der. | Stick der. |
| Saltar | Espacio | — | A | ✕ |
| Interactuar / esconderse / leer nota | E | I | X | ▢ |
| Correr (mantener) | Shift izq. | Ctrl der. | L3 (clic stick izq.) | L3 |
| Linterna | F | K | RB | R1 |
| Pausa | Esc / P | — | Start (Menú) | Options |
| Menús | Ratón | — | Cruceta/stick + A, B atrás | Cruceta/stick + ✕, ◯ atrás |

- **Asignación de mandos**: por defecto, el **primer mando va al J2** (`SetSkipAssigningGamepadToPlayer1(true)`).
  Opción en OPCIONES "MANDO 1 PARA: J1 / J2", guardada en `BP_Ajustes` (detalle en 8.2.1).
- Menús con mando: el primer botón de cada menú recibe el foco al abrirse; B/◯ equivale a VOLVER/CONTINUAR.
- Las teclas nuevas del J2 (Ctrl der., K, I) se leen en el PC del J1 y se reenvían al peón del J2, igual que
  hoy hace el blueprint de nivel con las flechas (no se modifica el blueprint de nivel de Danner salvo que no
  haya otra forma).
- Las acciones nuevas usan Enhanced Input (`IA_Correr`, `IA_Linterna`, `IA_Interactuar`, `IA_Pausa`) en
  `IMC_Default`, para que funcionen igual con teclado y mando en cualquier jugador.

#### 8.2.1 Mandos: detalle

Unreal asigna mandos por índice. Con "saltar J1" activo, mando 0 → J2 y mando 1 → (no hay J3), así que con dos
mandos el J1 se queda con teclado. Por eso la opción es binaria y clara:
- **"MANDO 1 PARA: J2"** (por defecto): J1 teclado+ratón, J2 mando. Un solo mando.
- **"MANDO 1 PARA: J1"**: mando 0 → J1, mando 1 → J2 (dos mandos o J1 con mando).

### 8.3 Correr

- Energía 0–100. Correr gasta ~20/s, caminar/quieto recarga ~12/s tras 1 s sin correr. Con 0 no se puede
  correr hasta llegar a 25 (evita "tartamudeo").
- Velocidad: caminar actual (sin cambios), correr ×1.6.
- Correr genera **ruido** (radio 1500 uu) que oye el Jukumari; caminar 400 uu; agachado/escondido 0.
- Pasos más rápidos y fuertes al correr (fase 2).

### 8.4 Linterna

- Luz focal en la cámara de cada jugador (replicada su estado on/off para que el otro la vea en red).
- Batería 0–100, se gasta ~1/s encendida (ajustado por dificultad). Por debajo de 20 parpadea al azar; en 0 se
  apaga y no enciende.
- **Pilas**: actor `BP_Pila` (+40), 8 por partida en puntos al azar (mismo método que la llave), compartidas.
- Empieza al 100 %, apagada.

### 8.5 Escondites

- Actor `BP_Escondite` colocado sobre casilleros y escritorios de docente existentes (≈8–12 en el mapa; el
  script los busca por la malla y coloca el actor encima, sin mover nada del mapa).
- Interactuar → el jugador entra (cámara fija mirando hacia afuera por una rendija/oscurecido, sin moverse,
  linterna apagada); interactuar otra vez → sale.
- Escondido = **invisible e inaudible para Kharisiri y Jukumari**. El Tío y Coaquira **no cambian** (siguen
  persiguiendo).
- Cada escondite admite un solo jugador; si está ocupado, no deja entrar.

### 8.6 Indicadores en pantalla

- Esquina inferior izquierda de cada mitad: barra fina de energía (solo visible si no está llena) e icono de
  batería con 4 rayas; estilo landing (hueso/carmesí). Sin números.
- Texto de interacción contextual ("E · ESCONDERSE", "▢ · LEER NOTA") según el último dispositivo usado.

### 8.7 Dificultad

Se elige en el panel JUGAR antes de LOCAL/CREAR (FÁCIL / NORMAL / DIFÍCIL), se recuerda la última.

| Parámetro | Fácil | Normal | Difícil |
|---|---|---|---|
| Contador fase final | 55 s | 40 s | 30 s |
| Velocidad Tío/Coaquira/Jukumari | ×0.8 | ×1 | ×1.15 |
| Gasto de batería | ×0.6 | ×1 | ×1.4 |
| Kharisiri: espera entre apariciones | 90–120 s | 50–80 s | 30–50 s |
| Pilas en el mapa | 10 | 8 | 5 |

### 8.8 Kharisiri (modelo anchanchu)

- Fases: desde el inicio hasta tomar la llave. Uno solo para los dos jugadores.
- **Aparecer**: tras la espera de dificultad, elige un jugador no escondido (el "objetivo") y un punto del
  NavMesh **a 12–25 m en la dirección en que avanza**, que no esté dentro del encuadre de su cámara en ese
  instante (aparece "sin aviso": lo ve al girar o al doblar). Susurro 3D. Si no encuentra punto, reintenta en 10 s.
- **Observar**: quieto, girado hacia el jugador, animación de idle. Mientras tiene línea de visión:
  latido + viñeta y grano que crecen con la cercanía.
- **"A la vista"** = trazo de línea sin obstáculos entre sus ojos y la cabeza del jugador, a menos de 25 m.
- **Atacar**: si **cualquier** jugador no escondido está a **< 6 m**, o el objetivo está a la vista más de
  **6 s seguidos**, se lanza (sprint corto) y lo atrapa → mismo flujo de "Atrapado" que `BP_Criatura`
  (`MostrarAtrapado` → `WBP_Reintentar`; reutilizar, no duplicar la lógica de fin de partida).
- **Irse**: si pierde la línea de visión **3 s** (el jugador dio la vuelta, cambió de ruta o se escondió), se
  desvanece. También se va tras 25 s si nadie se acerca.
- Animaciones por retarget desde el maniquí (idle, caminar, correr).

### 8.9 Jukumari (modelo jukumary)

- Aparece **al tomar la llave** (comienzo de la fase final), en un punto del NavMesh a 25–40 m del jugador
  más cercano y sin línea de visión con ningún jugador.
- **Antes**: 3 s de retumbe grave + temblor de cámara en ambos jugadores.
- Estados:
  - **Persigue** al jugador visible más cercano (vista: cono 70°, 30 m, trazo de línea). Velocidad ≈ caminar×1.45
    (más lento que correr, más rápido que caminar). Rugido al detectar. Música de persecución.
  - **Busca**: si pierde de vista a todos 4 s → va al último punto visto, mira alrededor 6 s.
  - **Ronda**: puntos al azar del NavMesh; si oye ruido (correr) dentro del radio → va al origen del ruido.
- Atrapa por contacto → "Atrapado".
- Desaparece al ganar o al acabarse el tiempo.
- Animación: la `walk` del glb; correr = misma animación al 1.6×.

### 8.10 Sonido

| Sonido | Origen | Uso |
|---|---|---|
| Zumbido fluorescente | existe (`lucesbackrooms`) | ambiente en partida |
| Pasos jugador (caminar/correr) | descarga CC0 | por distancia recorrida |
| Latido | generado por código | volumen/ritmo según amenaza (Kharisiri mirando / Jukumari cerca) |
| Susurro Kharisiri | generado | al aparecer |
| Retumbe Jukumari | generado | antes de aparecer |
| Pisadas pesadas Jukumari | descarga CC0 | al moverse, 3D |
| Rugido Jukumari | descarga CC0 | al detectar |
| Música de persecución | descarga CC0 | mientras persigue, fundido al perderte |
| Ambiente de menú | generado | pantalla de inicio |
| Clic linterna, pila, papel, puerta de casillero | generado / CC0 | efectos |

Todo pasa por `SM_Ajustes` (respeta el volumen de OPCIONES). Los generados se crean con un script Python
(numpy) en `Tools/recursos_audio/` y se importan como `SoundWave`.

### 8.11 Notas

- 6 `BP_Nota` en puntos al azar entre ~12 candidatos. Interactuar → `WBP_Nota` (papel, texto Archivo) y
  la partida **no** se pausa (tensión). Contador "NOTAS 3/6" breve al recoger.
- Textos: los escribe Claude con el tono de la landing (la noche en que la U se cerró, el Kharisiri, el
  Jukumari, otro estudiante atrapado); Yuri los revisa antes del commit de la fase 3.

### 8.12 Acertijo del candado

- La llave queda dentro de una **caja con candado** (`BP_CajaCandado`) en el `PuntoElegido` de siempre.
- Código de 3 cifras al azar por partida. Cada cifra se escribe en la pizarra de un aula distinta, elegida
  al azar entre las que tienen `Whiteboard_Low`, con el formato "1ª — 7" (orden visible).
- Interactuar con la caja → `WBP_Candado` (3 ruedas, arriba/abajo; usable con mando). Código correcto →
  se abre y aparece la llave (flujo actual sin cambios desde ahí).
- La pista del J2 (`SentirLlave`) sigue apuntando a la caja.
- En red, el código lo decide el servidor y se replica.

### 8.13 Intro

- Al cargar la partida: pantalla negra 10 s con las frases de la landing apareciendo de a una
  ("Las clases terminaron." / "La salida debería estar ahí." / "Pero esta noche, la universidad no piensa
  dejarte ir."). Saltar con interactuar/✕/A/Espacio. El tiempo de juego empieza al terminar.

### 8.14 Estadísticas

- En `WBP_Final` (ESCAPARON): tiempo, notas encontradas, dificultad, y "NUEVO RÉCORD" si mejora el mejor
  tiempo guardado de esa dificultad (en `BP_Ajustes` o slot propio "Records").
- En atrapado/sin tiempo: solo tiempo y notas.

### 8.15 Red

- Criaturas, pilas, notas, código del candado y estado de la caja: los decide el servidor y se replican
  (igual que hoy la llave y `Atrapado`).
- Replicados por jugador: escondido, linterna encendida, energía y batería (para HUD y para que el servidor
  decida si una criatura lo ve/oye).
- Prueba real en red: etapa siguiente (no objetivo de esta ronda), pero nada debe asumir "solo local".

### 8.16 Biblioteca, cafetería y ascensor (fase 1.5)

Inspiradas en las fotos que pasó Yuri de la biblioteca y la cafetería de Unifranz La Paz (versión "inspirada en",
no copia exacta). Aprobado el 8 dic.

- **Sin tocar los mapas de Danner**: las salas van en un subnivel propio `LVL_Ala_Yuri`, lejos del resto
  (x ≈ -30000) para que no se vean desde el edificio. De `LVL_Combined` (Aldo) solo se añade la carga de ese
  subnivel (siempre cargado).
- **Biblioteca** (≈ 30 × 20 m, doble altura): vigas en el techo, altillo con escalera metálica y barra frente a
  los ventanales, mesas largas de madera con sillas blancas, estantes con libros, mostrador "BIBLIOTECA".
- **Cafetería** (≈ 25 × 15 m): suelo claro brillante, pared verde de plantas, mesas pequeñas con sillas blancas,
  mostrador, máquinas expendedoras, tele, ventanales.
- Afuera de los ventanales: ciudad de noche (plano oscuro con luces), sin salida por ahí.
- Lo que no existe en el proyecto (estantes, mesas largas, sillas de plástico) se arma con piezas simples
  (`LevelPrototyping`) y materiales de madera y blanco; los libros son el libro de Megascans repetido y teñido.
- **Ascensor**: un ascensor en cada piso (planta baja = junto al panel que ya existe en el edificio de pruebas,
  biblioteca, cafetería). Dentro, un panel con un botón por piso.
  - Cambio frente a lo aprobado: el menú no se maneja con cursor. Python no puede crear eventos "Run on Server",
    así que un menú local no podría mover al jugador en red. En su lugar, al entrar en la cabina aparece en
    pantalla el cartel **"¿A QUÉ PISO?"** con los tres pisos, se resalta el botón al que **miras** y se confirma
    con interactuar (E / I / Cuadrado / X). El servidor decide el piso con la misma dirección de la mirada
    (igual que los escondites: agacharse un instante avisa al servidor).
  - Viaje: pantalla a negro ~1 s y el jugador aparece en la cabina del piso elegido. El piso actual sale atenuado.
- **Juego**: casi todo a oscuras con luces que parpadean; 4 puntos de llave nuevos (`PuntoLlave`), escondites en
  casilleros y bajo el mostrador, pilas, volumen de navegación (la navegación ya es dinámica).
- **Brújula**: si el objetivo está en otra zona (edificio ↔ salas nuevas), apunta al ascensor ("ASCENSOR").
- Fase 2: las criaturas también podrán aparecer en estos pisos, para que el ascensor no sea un escape seguro.

## 9. Pruebas

- Por fase, una prueba PIE automática (estilo `pie_menus.py`) que verifica: valores de energía/batería,
  esconderse y salir, que Kharisiri/Jukumari ignoran al escondido y atrapan al visible, que el retumbe
  precede al Jukumari, candado (código correcto/incorrecto), notas contadas, récord guardado, dificultad
  aplica sus parámetros. Capturas para revisar el estilo.
- Mandos: prueba manual de Yuri (DualSense cable y Bluetooth) y de su amigo (Xbox), con una lista de
  comprobación que se entrega con la fase 1.
- Siempre: "ERRORS 0" en el log del script y ningún "se eliminó" en el log del editor.

## 10. Decisiones de Claude (revisables)

- Valores numéricos (energía, batería, distancias, tiempos, velocidades, tabla de dificultad).
- Botones del mando (L3 correr, R1/RB linterna, ▢/X interactuar).
- Teclas nuevas del J2 (Ctrl der., K, I).
- Primer mando al J2 por defecto.
- Kharisiri: reglas de ataque (< 6 m o 6 s a la vista) y de retirada (3 s sin verte / 25 s).
- Jukumari aparece al tomar la llave; velocidad entre caminar y correr.
- Notas no pausan; 6 notas; pilas compartidas.
- Formato de las cifras en pizarras y caja con candado en el punto de la llave.

## 11. Para quien construye

- Nombres internos, organización de assets (`/Game/BackrUms/...`), cómo dividir los scripts por fase.
- Cómo colocar puntos (pilas, notas, escondites, aulas con pizarra) a partir de lo que ya hay en el mapa.
- Reportes HID exactos del DualSense para GameInput (USB 0x01; Bluetooth 0x01 simple y 0x31 completo).
- Ajuste fino de efectos visuales (viñeta, grano, temblor) dentro del estilo de la landing.
