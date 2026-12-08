# Fase 2: criaturas y sonido — plan

> Ejecución nativa (Claude en esta sesión), como las fases 1 y 1.5. Pasos con casillas `- [ ]`.

**Objetivo:** el Kharisiri acecha mientras se busca la llave y el Jukumari persigue después; latido, viñeta y
sonido de tensión; las criaturas también llegan a la biblioteca y la cafetería.

**Arquitectura:** un generador `Tools/yuri_criaturas.py` (editor completo, re-ejecutable) importa los `.glb` de Yuri,
crea `BP_Kharisiri` y `BP_Jukumari` como **hijos de `BP_Criatura`** (heredan `Atrapado` con aviso de red →
`MostrarAtrapado` → `WBP_Reintentar`, sin duplicar el fin de partida) y un `BP_DirectorCriaturas` (servidor) que
los hace aparecer. El director va en el subnivel propio `LVL_Ala_Yuri`, así no se tocan los mapas de Danner ni de
Aldo. Los efectos (latido, viñeta, grano, música) se calculan en cada máquina a partir de la posición y el
`Estado` replicados de las criaturas, así funcionan en red sin eventos "Run on Server".
Audio generado con numpy en `Tools/recursos_audio/`.

**Spec:** `docs/superpowers/specs/2026-12-08-terror-jugabilidad-contenido-design.md` §8.8, §8.9, §8.10, §8.1

## Restricciones globales

- El Tío (`BP_Criatura`) y Coaquira (`BP_Criatura_CF`) **no cambian**; los hijos nuevos no llaman a su
  `BeginPlay` (no arranca el timer `Perseguir`).
- Los modelos de los compañeros (`Characters/Anchachu`, `Characters/JUKUMARY`, `Characters/juku`) no se tocan:
  los `.glb` de Yuri se importan aparte en `Characters/Kharisiri` y `Characters/Jukumari`.
- Sonidos descargados: solo CC0 y con permiso de Yuri (nombre + página) antes de cada descarga.
- Todo sonido sale por la clase `Master` (la que baja `SM_Ajustes`), así respeta el volumen de OPCIONES.
- Nada "solo local": las criaturas las decide el servidor; `Estado` se replica.
- Commits en español; no subir sin permiso.

## Foco de revisión

1. Jugador escondido justo cuando el Kharisiri iba a atacar: no lo atrapa y se va a los 3 s.
2. Los dos jugadores en pisos distintos (ascensor): el Kharisiri elige a uno, el otro no oye latido.
3. Jukumari al tomar la llave en la biblioteca: aparece en un punto alcanzable del mismo piso, no en el edificio.
4. Pantalla dividida: viñeta y latido solo en la mitad del jugador amenazado.
5. Reintentar tras ser atrapado: no quedan criaturas, música ni latido de la partida anterior.

---

### Tarea 1: Modelos y animaciones

- `anchanchu loco (1).glb` → `Characters/Kharisiri/SK_Kharisiri` (altura ≈ 190 cm). Animaciones idle, caminar y
  correr reasignadas desde el maniquí con `RTG_Mannequin_a_Tripo` (`IKRetargetBatchOperation`).
- `jukumary xd.glb` → `Characters/Jukumari/SK_Jukumari` (largo ≈ 200 cm) + su `walk`.
- [x] Capturas de los dos modelos en el editor (mapa vacío con luces, pose de reposo) → pendiente de que Yuri revise.

### Tarea 2: Kharisiri (§8.8)

`BP_Kharisiri` (hijo de `BP_Criatura`): `Estado` replicado (0 oculto, 1 observa, 2 ataca), `Objetivo`,
`TiempoVisto`, `TiempoSinVer`, `TiempoVivo`. Timer de 0,2 s en el servidor con las reglas de la spec
(< 6 m o 6 s a la vista → ataca a ×1,6; 3 s sin verlo o 25 s → se va). Ignora a quien tenga `Escondido`.
`BP_DirectorCriaturas`: espera según dificultad (90–120 / 50–80 / 30–50 s), elige objetivo no escondido y un
punto del NavMesh a 12–25 m delante, fuera de su encuadre; si no hay, reintenta a los 10 s.

- [x] PIE: aparece a 12–25 m y fuera del encuadre; con el jugador a 5 m → `Atrapado`; escondido → no ataca y
  se va; dándole la espalda 3 s → desaparece. Funciona con el objetivo en la biblioteca.

### Tarea 3: Jukumari (§8.9)

`BP_Jukumari` (hijo de `BP_Criatura`): `Estado` replicado (1 persigue, 2 busca, 3 ronda), cono 70° y 30 m,
`UltimoVisto`, va al `Ruido` de los jugadores que corren. Velocidad = caminar × 1,45 × dificultad.
El director lo crea al tomar la llave, a 25–40 m del jugador más cercano y sin línea de visión, tras 3 s de
retumbe y temblor de cámara. Se destruye al ganar o al acabarse el tiempo.

- [x] PIE: retumbe antes de aparecer; persigue al visible, ignora al escondido; pierde de vista 4 s → busca;
  corre cerca → acude al ruido; contacto → `Atrapado`.

### Tarea 4: Sonido y efectos (§8.10)

Generados: latido, susurro, retumbe, ambiente de menú, clic de linterna, pila, casillero.
Descargados (CC0, con permiso): pasos, rugido, música de persecución.
En el personaje (local): `Amenaza` 0–1 → latido (volumen y ritmo), viñeta y grano en su propia cámara;
pasos por distancia recorrida (más rápidos al correr), audibles también para el otro jugador.
Música de persecución con fundido mientras algún Jukumari persigue.

- [x] PIE: amenaza sube con el Kharisiri mirando y baja al irse; latido y música con el Jukumari.
- [ ] Volumen al 0 % en OPCIONES → silencio: sin probar en PIE (las pruebas van con `-nosound`); los sonidos nuevos
  usan la clase Master, que es la que baja OPCIONES. Comprobarlo a oído.

### Tarea 5: Arreglos y cierre

- [x] `VelocidadCriaturas` recorre todas las criaturas (bucle), sin el aviso de los índices 2 y 3.
- [x] Regresión: `pie_fase1`, `pie_brujula`, `pie_menus`, `pie_ascensor`; ningún "se eliminó" ni Accessed None.
- [x] Créditos de los sonidos CC0 en `docs/creditos-sonido.md`. Commit en español.
