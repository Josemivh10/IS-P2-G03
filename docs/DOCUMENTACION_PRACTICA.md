# IS-P2-G03 — Documentación de desarrollo

| Campo | Valor |
|---|---|
| Entrega | 18/12/2026, 14:00 |
| Diseño de partida | Repo de P1 `IS-P1-G03`: `UML/arquitectura_grupo3.puml` |
| Estado | Código de las 19 clases de P1 e interfaz web; 259 tests (257 aprobados, 2 "no aplica") |

---

## Parte de Dev B (José Miguel)

| Campo | Valor |
|---|---|
| Responsable | José Miguel, desarrollador B |
| Aportación | Adaptación del dataset, módulo de ML e integración |

### 0. Uso de IA generativa (punto 4 del enunciado)

| Campo | Valor |
|---|---|
| Herramienta | Claude Code (app de escritorio de Claude, pestaña Code) |
| Modelo | Claude Opus 5.5 (`claude-opus-5-5`) |
| Configuración | Valores por defecto. Esta herramienta no permite configurar la temperatura |
| Entrada | Enunciado de P2, PDF de P1 (anexo con el caso de estudio) y diseño UML de P1 |
| Revisión humana | Cada cifra se comprueba con un script y cada clase con tests |
| Capturas de pantalla | ❌ Pendiente: añadir una por bloque |

#### 0.1 Prompts

| # | Prompt (literal) | Resultado |
|---|---|---|
| 1 | "vamos con el bloque 1 / ve apuntando todo en un documento para poner en la memoria todo y que quede documentado" | `AdaptadorLecturaCSV` con TDD (23 tests) y este documento |
| 2 | "pon en pendiente de este trabajo q hay q actualziar el uml con lo q hemos añadido / implementa alguna clases mas" | `TipoIncidencia`, `Incidencia`, `PrediccionIncidencia` e `IModuloMachineLearning` con TDD |
| 3 | "Más clases del diagrama" | `DispositivoVia`, `ViaFerroviaria`, `Suscripcion` y `ServicioAdquisicionDatos` con TDD |
| 4 | "Más clases" | `ServicioIncidencias`, `ServicioSuscripciones`, `ServicioVisualizacion` y `DatosGraficaMinuto` con TDD |
| 5 | "implementa del clases que queden y luego pasamos al bloque 2" | Controladores, autenticación y API REST con TDD (sección 6) |
| 6 | "Sí, impleméntalo" | Etiquetado de saltos y bloqueos con TDD (`etiquetado.py`, 17 tests) |
| 7 | "ponlo en 90 segundos" | Umbral de bloqueo de 90 s con TDD: 2 bloqueos en los datos reales |
| 8 | "implementalo y apunta q numero te has inventado/ borrado" | Generador de datos sintéticos v1 con TDD |
| 9 | "Sí, rehazlo" | Generador v2 con TDD (16 tests): copia episodios reales completos (sección 7.3) |
| 10 | "Sí, bloque 3" | Ventanas, GRU, regresión logística y experimento 80/20 con TDD (sección 8) |
| 11 | "Sí, bloque 4" | `ComponenteMachineLearning`, servidor y prueba real con TDD (sección 9) |
| 12 | "he hablado con el profe y me ha dicho que en la memoria tenemos que justificar pq hemos usado ese algoritmo de ML y no otros (explicar lo del tiempo q los demas no lo tenian en cuenta y por tanto, noo lo podian predecir en tiempo real, pero me algoritmo si). justificar tmb el rediseño, pq ha hecho falta, q hemos añadido..." | Justificaciones de las secciones 3.1, 4 y 8.4 |
| 13 | "Dice mi profe que el testing es de lo más importante. Tenemos que declarar que test hemos hecho y si los pasa o no y con que resultado" | Ejecución de los 259 tests y sección 5 de testing |

---

### 1. Entorno y librerías

| Librería | Versión | Para qué |
|---|---|---|
| Python | 3.11.9 | — |
| FastAPI | 0.165.0 (con Starlette 1.10.0 y Pydantic 2.14.4) | API REST |
| uvicorn | 0.55.0 | Servidor HTTP |
| PyTorch | 2.15.0+cpu | Red GRU |
| scikit-learn | 1.9.1 | Regresión logística y métricas |
| numpy | 2.4.6 | Ventanas y cálculo |
| pytest | 9.2.0 | Tests |
| httpx | 0.28.1 | Cliente HTTP de los tests de la API |

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --use-feature=truststore -r requirements.txt
.venv\Scripts\python -m pytest -q
```

- `requirements.txt` añade el índice de PyTorch para CPU, porque esa versión no está en PyPI.
- `--use-feature=truststore` es necesario porque el antivirus intercepta HTTPS con su propio certificado.

---

### 2. Dataset `TTC_4.csv`

#### 2.1 Estructura

| Dato | Valor |
|---|---|
| Filas | 415.348, en formato largo: una fila por medida |
| Medidas | `status` (0 = ocupado, 1 = libre), `voltageReceiver1` y `voltageReceiver2`, de los canales `a` y `b` |
| Dispositivo | Uno solo (`TTC_4`) |
| Periodo | Del 04/04/2025 22:00 al 28/04/2025 19:24 (UTC) |
| Mediciones tras leerlo | 138.450 |

**Patrón de envío:**
- Cada ~60 s llega una ráfaga de 4 lecturas: canal a y canal b, separados 0,02 s, y otra vez a y b unos 0,7 s después.
- Después hay ~59 s de silencio.
- Un tren no cambia ese ritmo: solo 13 ráfagas tienen más de 4 lecturas.

**Voltajes:** R1 cae cuando pasa un tren. R2 se mantiene estable en torno a 1,6 V.

#### 2.2 Problema con Excel

Al abrir el CSV con Excel, la hora salía con +2 h (hora de Madrid), sin segundos y con los decimales perdidos.

**Solución:**
- `TTC_4_real.xlsx`, importado con Power Query y comprobado celda a celda: 0 diferencias.
- Regla del grupo: el CSV se lee siempre con código y nunca se guarda desde Excel.

#### 2.3 Anomalías

| # | Anomalía | Casos | Decisión |
|---|---|---|---|
| A1 | Una lectura con los canales a y b juntos | 2 | Se parte en dos mediciones (D4) |
| A2 | Voltaje exactamente 0, siempre con tren | 37 | Se conserva (D8) |
| A3 / A4 | El `status` contradice el voltaje | 138 (132 a menos de 5 s de un cambio de estado) | Se conserva (D9) |
| A5 | La hora tiene un número variable de decimales | ~14.000 | El lector acepta de 0 a 3 (D3) |
| A6 | Corte de ~3 min con una lectura aislada (22/04) | 1 | Se conserva (D10): da los 2 bloqueos reales |

---

### 3. Decisiones

| # | Decisión | Motivo |
|---|---|---|
| D1 | Una `MedicionElectrica` por instante y canal | El dominio trabaja con lecturas completas |
| D2 | Todas las horas en UTC (`datetime` con zona) | Evita el desfase de +2 h de Excel |
| D3 | Lector de horas ISO 8601 con 0–3 decimales | Anomalía A5 |
| D4 | La lectura fusionada se convierte en dos mediciones | No se pierde ni se inventa ningún dato |
| D5 | El lector no limpia valores | Leer y decir qué es anómalo son tareas distintas |
| D6 | Errores con número de línea (`ErrorFormatoCSV`) | Un fichero corrupto no debe dar datos erróneos sin avisar |
| D7 | Un fichero = un dispositivo | Las mediciones se asocian a un `DispositivoVia` |
| D8 / D9 | Se conservan los voltajes a 0 y las contradicciones | El profesor: son anomalías normales en un sistema real |
| D10 | Se conserva la lectura aislada del 22/04 | Se respeta el dato real |
| D11 | Bloqueo: más de **90 s** sin datos | En los datos no hay ningún hueco de 120 s. El profesor indicó bajar el umbral. 90 s = 1,5 veces el latido, con 31 s de margen |
| D12 | Salto: \|ΔV\| ≥ 0,5 V entre lecturas consecutivas del mismo canal y receptor | Regla literal del enunciado |
| D13 | 80/20 en orden temporal (corte: 24/04 00:30:47 UTC) | Enunciado e indicación del profesor |
| D14 | Incidencias sintéticas en entrenamiento y en prueba | En la prueba había 0 incidencias (indicación del profesor) |
| D15 | Sin árboles: modelo secuencial | Indicación del profesor: los árboles no tienen en cuenta el orden temporal |
| D16 | **Predecir**: "¿habrá incidencia en los próximos 120 s?", con una consulta cada 10 s sobre las últimas 40 lecturas | Es la utilidad del sistema: avisar en tiempo real |
| D17 | GRU como modelo principal y regresión logística como referencia | La GRU lee la secuencia en orden y tiene memoria |
| D18 | La salida de bloqueo solo usa el silencio | Con más entradas se sobreajusta (sección 8.2) |
| D19 | Sin muestras mientras dura un bloqueo | En ese momento el estado ya se conoce: no es una predicción |

#### 3.1 Justificación de las decisiones más importantes

**Datos sintéticos.** En la parte de prueba (el último 20 % de los datos) no había ninguna incidencia. Sin incidencias no se puede comprobar si el modelo acierta. Por eso se añadieron incidencias copiadas de episodios reales, sin inventar ningún valor (sección 7.3).

**Separar los datos por fechas, no al azar.** El modelo aprende con los días más antiguos y se prueba con los más recientes, como pasaría en la realidad. Si se mezclaran al azar, el modelo vería datos "del futuro" al aprender y los resultados parecerían mejores de lo que son.

**Cómo se mide si el modelo es bueno.** No se usa el porcentaje de aciertos. Las incidencias son muy raras (menos del 1 % de los casos): un modelo que nunca avisara acertaría el 99,5 % y no serviría para nada. Se mide con dos cosas:
- cuántas incidencias reales detecta (F1);
- cuántas falsas alarmas da. Un sistema que avisa mucho sin motivo acaba ignorado.

**Tiempos de la predicción.**

| Valor | Por qué |
|---|---|
| Avisar con 120 s de antelación | Da tiempo a reaccionar. Son los 2 minutos del enunciado |
| Consultar cada 10 s | Es tiempo real: el aviso llega poco después de cada lectura nueva |
| Mirar las últimas 40 lecturas | Son unos 10 minutos (llegan 4 lecturas por minuto): bastante historia para ver cómo evoluciona la vía |

**Detectar con reglas y predecir con ML.** Lo que ya ha pasado (un salto de 0,5 V o 90 s sin datos) se comprueba con una regla exacta: siempre da el resultado correcto. El ML se usa solo para lo que una regla no puede hacer: adelantarse a lo que va a pasar.

**Tecnología.**
- Python, porque tiene las librerías de ML más usadas (PyTorch y scikit-learn).
- FastAPI para la API REST, porque comprueba automáticamente los datos de cada petición y genera la documentación de la API.
- Se mantienen las capas del diseño de P1 (presentación, aplicación, dominio e infraestructura). Así se puede cambiar una parte, como el modelo de ML, sin tocar el resto.

---

### 4. Rediseño respecto a P1

**Por qué hizo falta.** El diseño de P1 se hizo sin conocer los datos reales ni cómo se iba a predecir. Al trabajar con el CSV y con el modelo aparecieron tres necesidades:

1. **Los datos reales eran distintos de lo previsto.** Cada lectura trae 2 voltajes (uno por receptor), un canal (A o B) y la hora en UTC. P1 tenía un solo voltaje y la hora como texto.
2. **Faltaban piezas para que el sistema funcionara de verdad:** el modelo de ML, los errores, la seguridad (quién llama a la API y con qué rol) y el arranque del servidor.
3. **Había detalles que no funcionaban bien en la práctica.** Por ejemplo, P1 leía el fichero entero antes de comprobar si el dispositivo existía.

**Qué se ha añadido:** el canal y los 2 receptores, las clases del modelo de ML, la autenticación con roles, los errores y el servidor.

**Qué no cambia:** la arquitectura por capas, los casos de uso y los servicios principales.

La tabla recoge cada cambio y su motivo:

| Elemento | P1 | P2 | Motivo |
|---|---|---|---|
| `MedicionElectrica` | `voltaje: double`, `hora: String` | `voltajeReceptor1`, `voltajeReceptor2`, `canal: Canal`, `hora: DateTime` | El CSV trae 2 receptores y 2 canales en UTC |
| `Canal` | — | Nuevo enum (A, B) | Valores fijos del dataset |
| `Incidencia`, `PrediccionIncidencia` | Horas como `String` | `DateTime` en UTC | Para poder ordenar y comparar con las mediciones |
| `Incidencia.idUsuarioPublicador` | Obligatorio | Opcional (nulo = la detecta el sistema) | `esPublicacionManual()` lo necesita |
| Excepciones | — | `ErrorFormatoCSV`, `DispositivoNoEncontrado`, `SuscripcionNoEncontrada`, `SinMediciones`, `RutaNoPermitida` | Errores explícitos que la API traduce a 400 y 404 |
| `TipoIncidencia.desdeTexto()` | — | Nuevo | Pasa el texto de la petición al enum, con validación |
| RF3.1 | Nota en el diagrama | Lo comprueba `ViaFerroviaria.agregarDispositivo()` (200 o 500 m) | La nota pasa a ser una regla comprobada |
| Secuencia de carga | Primero `leerMediciones()` y después `buscarDispositivo()` | Al revés | No se lee un fichero de 415.000 líneas si el dispositivo no existe |
| Constructores de los servicios | Sin definir | Reciben sus dependencias (lector, vía, módulo de ML, generador de ids, reloj) | Inyección de dependencias: se pueden probar con dobles |
| `procesarDispositivo()` | Sin definir | Registra solo lo nuevo y devuelve cuántas son | Procesar dos veces no duplica |
| `generarDatosGraficaMinuto()` | Solo `idDispositivo` | Añade un `minuto` opcional (sin él, usa el último minuto con datos) | Con datos históricos no existe el "minuto actual" |
| `DatosGraficaMinuto` | `voltajes`, horas como `String` | `voltajesReceptor1/2`, `canales` y horas `DateTime` | Mismo cambio que `MedicionElectrica` |
| Autenticación | Solo los actores | `Rol`, `Credencial`, `Autenticador` y token Bearer | Toda ruta debe saber quién llama |
| `publicarIncidencia()` y `suscribirGestor()` | `idUsuario` e `idGestor` como parámetro | **La firma no cambia.** La API REST toma el id del token, no del cuerpo de la petición | Nadie puede actuar en nombre de otro |
| `suscribirGestor()` | Sin control de rol | Solo el rol GESTOR (si no, 403) | "Los gestores se pueden suscribir" |
| `cargarDatosCSV()` | Ruta libre | Ruta dentro de un directorio fijo (`RutaNoPermitida`) | No se puede leer cualquier fichero del servidor |
| `obtenerDatosGrafica()` | Devuelve el objeto | Devuelve JSON y admite `minuto` | Es la frontera HTTP |
| `ComponenteMachineLearning` | Clase vacía | Detecta con reglas, predice con la GRU, `guardar()` / `cargar()` | Implementa `IModuloMachineLearning` |
| Clases de ML | — | `Predictor` (interfaz), `ClasificadorGRU`, `ConfiguracionEntrenamiento`, `ConfiguracionVentanas`, `ConjuntoVentanas`, `SaltoEtiquetado`, `BloqueoEtiquetado` | Las usa `ComponenteMachineLearning` |
| Entrenamiento | — | `ClasificadorLogistico`, `ConfiguracionSintetica` | Solo para entrenar y comparar. El sistema en ejecución no las usa |
| Arranque | — | `servidor.py`: configuración por variables de entorno | Los tokens nunca van en el código |

**Convenciones de Python (no son rediseño):** los métodos van en snake_case (`leerMediciones` → `leer_mediciones`). Los getters de P1 son propiedades de solo lectura.

---

### 5. Implementación y testing

#### 5.1 Cómo se ha probado

Se ha seguido **TDD**: en cada clase se escribió primero el test, se vio fallar por la razón correcta y después se escribió el código.

| Tipo de prueba | Qué comprueba | Dónde |
|---|---|---|
| Unitarias | Cada clase por separado, con casos normales, límite y erróneos | Tablas 5.2 |
| Integración | Varias piezas juntas con el fichero real `TTC_4.csv` | Tests `dataset_real_ttc4` e `integracion_*` |
| API REST | Al menos 6 casos por ruta: éxito, sin permiso (401/403), datos mal (400), no existe (404), fallo interno (500) y el caso más arriesgado | `test_api.py` |
| Extremo a extremo | Arrancar el servidor, cargar, procesar y ver la gráfica | `test_servidor.py` y sección 9 |
| Calidad del modelo | Aciertos y falsas alarmas con datos que el modelo no ha visto | Sección 8.3 |

#### 5.2 Tests por archivo

| Archivo | Qué comprueba (ejemplos) | Tests | Resultado |
|---|---|---|---|
| `test_incidencias.py` | Solo existen los 2 tipos de incidencia; una incidencia mal creada da error; las horas se pasan a UTC | 24 | ✅ 24 |
| `test_via.py` | Los dispositivos solo pueden estar a 200 o 500 m; no se repiten ids; buscar uno que no existe da error | 23 | ✅ 23 |
| `test_suscripcion.py` | Una suscripción nueva está activa; se puede cancelar y reactivar | 7 | ✅ 7 |
| `test_servicio_adquisicion.py` | Si el dispositivo no existe, no se lee el fichero; un error de lectura no deja datos a medias | 7 | ✅ 7 |
| `test_servicio_incidencias.py` | Procesar dos veces no duplica; una incidencia manual se guarda con su id y la hora actual | 11 | ✅ 11 |
| `test_servicio_suscripciones.py` | Suscribirse dos veces da la misma suscripción; al buscar por tipo solo salen las activas | 12 | ✅ 12 |
| `test_servicio_visualizacion.py` | La gráfica devuelve solo el minuto pedido; un minuto sin datos sale vacío, sin error | 9 | ✅ 9 |
| `test_adaptador_lectura_csv.py` | Lee el CSV real; separa las lecturas A y B que llegan juntas; una línea mal da error con su número | 23 | ✅ 23 |
| `test_etiquetado.py` | Un salto de 0,5 V exactos cuenta; un hueco de 90 s exactos no es bloqueo y uno de más sí | 17 | ✅ 17 |
| `test_generador_sintetico.py` | No modifica el fichero original; no inventa valores; un episodio real no está a la vez en entrenamiento y prueba | 16 | ✅ 16 |
| `test_ventanas.py` | El modelo nunca ve lecturas del futuro; la etiqueta solo vale 1 si la incidencia llega en los próximos 120 s | 15 | ✅ 15 |
| `test_modelos.py` | La GRU aprende una tendencia que depende del orden; con la misma semilla da el mismo resultado | 16 | ✅ 16 |
| `test_componente_ml.py` | Detecta cada salto y bloqueo; varias alertas seguidas forman una sola predicción; guardar y cargar da lo mismo | 16 | ✅ 16 |
| `test_api.py` | Las 5 rutas con sus 6 casos; sin token devuelve 401; el autor sale del token, no de la petición | 42 | ✅ 40 · ⏭️ 2 |
| `test_servidor.py` | Sin tokens o sin modelo no arranca; recorrido completo de cargar, procesar y ver la gráfica | 12 | ✅ 12 |
| `test_interfaz_web.py` (Dev A) | La página, el estilo y el JavaScript se sirven; la API sigue pidiendo token; no se puede salir de la carpeta web | 9 | ✅ 9 |
| **Total** | | **259** | **✅ 257 · ⏭️ 2 · ❌ 0** |

**Los 2 tests omitidos (⏭️)** son casos que no aplican, y se dejan escritos para que conste que se pensaron:
- `procesamiento_400`: la ruta de procesar no recibe datos, así que no puede recibir datos erróneos.
- `suscripciones_404`: la ruta no busca nada por id; el gestor sale del token.

#### 5.3 Resultado de la última ejecución

| Campo | Valor |
|---|---|
| Fecha | 14/12/2026 |
| Comando | `.venv\Scripts\python -m pytest -q` |
| Resultado | **257 aprobados, 2 omitidos, 0 fallidos** |
| Duración | 64 s |
| Avisos | 1, de la librería Starlette (versión de `httpx`). No afecta a los resultados |

Los fallos que aparecieron durante el desarrollo y cómo se resolvieron están en la sección 10.

Estructura:

```
sistema_ferroviario/
├── dominio/            medicion, incidencia, via, suscripcion
├── aplicacion/         lector_csv, modulo_ml, 4 servicios
├── infraestructura/    adaptador_lectura_csv + ml/ (etiquetado, generador_sintetico, ventanas, modelos, evaluacion, componente_ml)
├── presentacion/       api, autenticacion, 2 controladores
└── servidor.py
analisis/               scripts del análisis, de los datos sintéticos y del experimento
modelos/                gru_incidencias.pt (GRU entrenada)
resultados/             bloque3.json (métricas)
datos/                  manifiesto de los datos sintéticos. El CSV sintético no se sube: se regenera con analisis/generar_datos_sinteticos.py
```

---

### 6. API REST

| Método | Ruta | Rol | Respuesta |
|---|---|---|---|
| POST | `/dispositivos/{id}/cargas` | Cualquiera | 200 `{"mediciones_cargadas": n}` |
| POST | `/dispositivos/{id}/procesamiento` | Cualquiera | 200 `{"registradas": n}` |
| POST | `/dispositivos/{id}/incidencias` | Cualquiera | 201 `{"id_incidencia": "..."}` |
| POST | `/suscripciones` | Gestor | 201 `{"id_suscripcion": "..."}` |
| GET | `/dispositivos/{id}/grafica?minuto=ISO` | Cualquiera | 200: mediciones, incidencias y predicciones del minuto |

| Error | Código |
|---|---|
| Sin token o con un token inválido | 401 |
| Usuario sin rol gestor en `/suscripciones` | 403 |
| Petición inválida, CSV mal formado, ruta fuera del directorio, minuto sin zona horaria | 400 |
| Dispositivo, fichero o suscripción inexistentes; sin mediciones | 404 |
| Error interno (sin detalles al cliente) | 500 |

**Seguridad:**
- Los tokens se comparan en tiempo constante.
- El autor de una incidencia sale del token.
- Las rutas de CSV no pueden salir del directorio de datos.
- La descripción tiene un máximo de 1000 caracteres.
- Los errores 404 y 500 no revelan rutas ni errores internos.

Tests: al menos 6 por ruta (200/201, 401/403, 400, 404, 500 y el caso más arriesgado de cada una).

---

### 7. Etiquetado y datos sintéticos

#### 7.1 Reglas (`etiquetado.py`)

| Incidencia | Regla | En `TTC_4.csv` |
|---|---|---|
| Salto de frecuencia | \|ΔV\| ≥ 0,5 V entre lecturas consecutivas del mismo canal y receptor | **267** (150 coinciden con la entrada o salida de un tren) |
| Bloqueo prolongado | Más de 90 s sin ninguna lectura | **2** (97,6 s y 95,1 s, el 22/04) |

#### 7.2 Por qué 90 s

| Umbral | Huecos que lo superan | Valoración |
|---|---|---|
| 120 s (enunciado) | 0 | Sin ejemplos: no se puede entrenar |
| 58 s | 34.503 | ❌ Marca como bloqueo el silencio normal de cada minuto |
| **90 s** | **2** | ✅ 1,5 veces el latido (máximo 59,09 s), con 31 s de margen |

#### 7.3 Datos sintéticos (D14)

Con el corte 80/20, la prueba tenía **0 incidencias**. Por indicación del profesor se añadieron incidencias con la misma estructura que los datos reales.

**No se inventa ningún valor:**

| Incidencia | Técnica |
|---|---|
| Bloqueo | Se **borran** de 1 a 4 ráfagas reales seguidas, en reposo |
| Salto | Se **copia un episodio real completo**: el tramo de antes y la serie de saltos. Solo se desplaza la hora. Ningún episodio se usa a la vez en entrenamiento y en prueba |

Antes se midió que **18 de 21** episodios reales llegan sin señal previa. El **primer** salto de un episodio no se puede predecir; los siguientes sí. Por eso se copian episodios completos.

| Cifra (semilla 2026) | Valor |
|---|---|
| Valores inventados | **0** |
| Mediciones borradas | 856 |
| Mediciones copiadas de episodios reales | 722 |

| Parte | Bloqueos | Saltos |
|---|---|---|
| Entrenamiento | 32 (2 reales) | 398 (267 reales) |
| Prueba | 8 | 82 |

Cada cambio queda registrado en `datos/TTC_4_sintetico_manifiesto.json`.

**Limitación:** los episodios de prueba son copias de episodios reales cuyos originales están en el entrenamiento.

---

### 8. Modelo de ML

#### 8.1 Cómo se plantea

| Parámetro | Valor |
|---|---|
| Consulta | Cada 10 s (tiempo real) |
| Ventana | Las últimas 40 lecturas (~10 min) |
| Entradas por lectura | R1, R2, canal, ocupado y segundos desde la lectura anterior |
| Entrada del instante | Segundos de silencio desde la última lectura |
| Etiqueta | 1 si ocurre la incidencia en los próximos 120 s |
| Reparto | 80/20 temporal. La validación es el último 15 % del entrenamiento: con ella se eligen los umbrales y la parada. La prueba no se usa para decidir nada |

#### 8.2 Modelos

| | GRU (elegida) | Regresión logística (referencia) |
|---|---|---|
| Saltos | GRU de 32 unidades que lee las 40 lecturas en orden, más el silencio | Ventana aplanada, más el silencio |
| Bloqueos | Solo el silencio (D18) | Solo el silencio (D18) |
| Desbalance | Peso de los positivos | `class_weight="balanced"` |

**Por qué el bloqueo usa solo el silencio:** con la ventana completa, la PR-AUC en la prueba baja de 0,244 a 0,002. Con solo 30 bloqueos de entrenamiento, cualquier dato de más se memoriza.

#### 8.3 Resultados en la prueba

| Clase | Modelo | Precisión | Recall | F1 | Falsas alarmas |
|---|---|---|---|---|---|
| Salto | Regresión logística | 0,714 | 0,545 | 0,618 | 46 |
| Salto | **GRU** | **0,965** | 0,517 | **0,673** | **4** |
| Bloqueo | Los dos | 0,828 | 0,250 | 0,384 | 5 |

**Se elige la GRU:** tiene el mejor F1 y **11 veces menos falsas alarmas**.

**Techo del recall** (el máximo posible con estos datos):

| Clase | Recall máximo | Motivo |
|---|---|---|
| Salto | ≈ 0,545 | El primer salto de cada episodio no se anuncia. La GRU llega al 95 % del techo |
| Bloqueo | 0,25 | Hasta los 60 s, un silencio es igual que el latido normal. Los dos modelos llegan al techo: avisan ~30 s antes de los 90 s |

Reproducible: `analisis/experimento_bloque3.py` → `resultados/bloque3.json` y `modelos/gru_incidencias.pt`.

#### 8.4 Por qué una GRU y no otro algoritmo

**La clave es el tiempo.** Una incidencia no depende de una lectura suelta, sino de cómo cambian las lecturas y de cuánto tiempo pasa entre ellas. Por ejemplo, un bloqueo empieza como un silencio que dura más de lo normal, y los saltos suelen llegar en rachas.

La GRU es una red neuronal pensada para secuencias:
- lee las lecturas **en orden**, una detrás de otra;
- tiene en cuenta **el tiempo entre lecturas** y cuánto lleva la vía sin enviar datos;
- **recuerda** lo que ha visto antes, igual que una persona que sigue la evolución de la vía.

Por eso puede **predecir en tiempo real**: cada 10 s mira lo último que ha pasado y dice si se espera una incidencia en los próximos 2 minutos.

**Alternativas descartadas:**

| Alternativa | Por qué no |
|---|---|
| Árboles de decisión, Random Forest | No tienen en cuenta el orden ni el paso del tiempo: ven cada dato por separado (indicación del profesor). No pueden seguir la evolución de la vía |
| Regresión logística | Se probó como comparación. Recibe los mismos datos, pero todos a la vez, sin saber cuál fue antes. Da **46 falsas alarmas**, frente a **4** de la GRU |
| Solo reglas | Detectan la incidencia cuando ya ha ocurrido. No avisan antes |
| LSTM o Transformer | No se probaron. Son redes del mismo tipo, pero más grandes. Con tan pocos ejemplos (unos 30 bloqueos para aprender) memorizarían los datos en vez de aprender |
| Predicción clásica de series (ARIMA) | No se probó. Predice el valor del voltaje, no si habrá una incidencia. Además, necesita lecturas a intervalos regulares, y aquí llegan en ráfagas con silencios |

**Conclusión:** la GRU es la opción más sencilla que sigue el orden y el tiempo de las lecturas. Es también la que mejor resultado da y la que menos falsas alarmas genera.

---

### 9. Integración y servidor

`ComponenteMachineLearning` implementa `IModuloMachineLearning`:

| Método | Cómo |
|---|---|
| `detectarIncidencias` | Reglas exactas (sección 7.1): lo que ya ha pasado se comprueba con código |
| `predecirIncidencias` | GRU entrenada, hasta la última lectura. Las alertas seguidas forman una sola predicción |
| `guardar` / `cargar` | Fichero `.pt` con los pesos, los umbrales y la configuración. Se carga de forma segura (`weights_only`) |

Los ids son deterministas (tipo + hora): procesar dos veces no duplica.

**Arranque:**

```powershell
$env:SF_TOKENS = "<token>:USR-1:usuario;<token>:GES-1:gestor"
.venv\Scripts\python -m sistema_ferroviario.servidor
```

Variables opcionales: `SF_MODELO`, `SF_DIRECTORIO_DATOS`, `SF_DISPOSITIVOS`, `SF_HOST` y `SF_PUERTO`.

**Prueba real** (uvicorn, `TTC_4.csv` y el modelo final):

| Petición | Resultado |
|---|---|
| Cargar | 138.450 mediciones en 2,6 s |
| Procesar | 293 registradas (267 saltos, 2 bloqueos y 24 predicciones) en 7,3 s |
| Procesar otra vez | 0 (no duplica) |
| Gráfica del 22/04 a las 22:24 | Muestra el bloqueo real |
| Sin token | 401 |

---

### 10. Fallos de testing y cómo se resolvieron

| # | Fallo | Causa | Solución |
|---|---|---|---|
| 1 | Excel mostraba datos que el código no veía | Excel usaba la hora de Madrid y ocultaba segundos y decimales | Power Query y la regla "el CSV solo se lee con código" |
| 2 | `pip install` fallaba con un error de certificado | El antivirus intercepta HTTPS | `--use-feature=truststore` |
| 3 | El test del CSV real esperaba 387 mediciones ocupadas | Error de cálculo al diseñar el test | Se comprobó con un script: son 386 |
| 4 | 3 tests pasaban en rojo por accidente | Una clase vacía también lanza `TypeError` | Lección: comprobar que el test falla **por la razón correcta** |
| 5 | Un test esperaba los bloqueos en otro orden | El test estaba mal, no el código | Se corrigió el test |
| 6 | El generador fallaba con `IndexError` | El CSV real termina con una línea vacía | Se copia tal cual, con su test |
| 7 | La consola de Windows no imprimía "Δ" | Codificación cp1252 | Se escribe "dV" |
| 8 | Las incidencias sintéticas no se podían predecir (v1) | Se colocaban al azar, sin nada antes | Generador v2: copia episodios reales |
| 9 | Bloqueo con F1 ≈ 0 (1.ª ejecución) | Muestras de un bloqueo ya empezado con etiqueta 0 | D19: se quitan esas muestras |
| 10 | Bloqueo con F1 ≈ 0 (2.ª ejecución) | Sobreajuste a los voltajes | D18: solo el silencio |
| 11 | Regresión logística con F1 de 0,551 | Sin regularización | C elegida en validación: F1 de 0,618 |
| 12 | El servidor real devolvía 401 en la prueba | El token se generaba en otro proceso y seguía vivo un servidor anterior | Se paró el proceso antiguo y se repitió la prueba |

---

## 11. Pendiente y reparto del grupo

### 11.1 Actualizar el UML de P1

Tiene que reflejar todo lo de la sección 4. Al arquitecto se le envió por correo un prompt para su IA con todos los cambios, comprobado contra el código y el `.puml` de P1.

### 11.2 Tareas

| Tarea | Rol | Estado |
|---|---|---|
| Código de las 4 capas, ML e integración | Dev B | ✅ |
| Tests (250 de Dev B; 259 con los de Dev A) y fallos documentados | Dev B | ✅ |
| Actualizar el UML (`.puml` y `.mdj`) e imágenes | Arquitecto | ❌ |
| Explicar el rediseño en el PowerPoint | Arquitecto | ❌ |
| Interfaz web de la gráfica | Dev A | ✅ Implementada y verificada; capturas en `docs/capturas/` |
| Avisar a los gestores suscritos (Observer) | Dev A | Opcional |
| Pruebas independientes (cobertura, casos límite, servidor real) | Tester | ❌ |
| Segunda versión con lo que encuentre el tester | Desarrolladores | ❌ |
| Capturas del uso de la IA | Dev B | ❌ |
| PowerPoint | Todos | ❌ |
| Zip `IS-P2-G03` (PowerPoint + código), antes del 18/12 a las 14:00 | Todos | ❌ |

---

## Parte de Dev A (Marta)

| Campo | Valor |
|---|---|
| Responsable | Marta, desarrolladora A |
| Aportación | Interfaz web de la gráfica por minuto, pruebas y capturas |

### 12. Interfaz de usuario

#### 12.1 Funcionalidad y alcance

La interfaz se sirve desde la propia API en `/web/index.html`; `/` redirige a esa
página. Los recursos estáticos son públicos y las rutas REST mantienen su
autenticación. El único cambio de código Python está en presentación (`api.py`).
No se modifican dominio, aplicación, infraestructura ni los contratos REST.

HTML, CSS y JavaScript sin compilación ni frameworks; Chart.js **4.4.1** se carga
desde el CDN indicado en el enunciado. Se necesita conexión al CDN para dibujar.
El usuario introduce su token en un campo de contraseña: solo se conserva en
`sessionStorage` y se envía en la cabecera `Authorization`, nunca en la URL.
Borrar el campo borra también el token guardado.

La consulta representa cuatro series (R1 y R2 de los canales a y b), fondo de
ocupación, incidencias con líneas continuas y predicciones con líneas discontinuas
y letra P. Los colores identifican el tipo. Las tablas incluyen descripción,
hora y carácter manual de las incidencias; las predicciones advierten de una
incidencia esperada en los 120 s siguientes. Los textos de la API se insertan
como texto, sin interpretar HTML.

El selector utiliza la **zona local del navegador** y envía UTC con `+00:00`.
La gráfica y las tablas indican UTC explícitamente. Los botones permiten avanzar
o retroceder un minuto o seguir el último disponible. La casilla consulta cada
60 s: conserva el minuto histórico o sigue el último, según el modo seleccionado.
No se solapan operaciones y los controles quedan desactivados mientras se espera.

El fondo conserva el estado desde una lectura hasta la siguiente (o hasta el
final del minuto); antes de la primera lectura queda sin color porque el contrato
no incluye el estado previo. Los contadores de ocupación son lecturas, no segundos.
Un minuto sin mediciones puede contener incidencias y sigue mostrándolas.

#### 12.2 Arranque y consulta del bloqueo real

Con el entorno Python y las dependencias de `requirements.txt` instaladas:

```powershell
$env:SF_TOKENS = "<tu-token>:USR-1:usuario"
.venv\Scripts\python -m sistema_ferroviario.servidor
```

Abrir <http://127.0.0.1:8000/>, introducir ese mismo token y dejar `TTC_4` como
dispositivo. Pulsar **1. Cargar CSV** y después **2. Procesar**; cada operación
puede tardar varios segundos. Se utilizan `TTC_4.csv` y el modelo ya existente
`modelos/gru_incidencias.pt`.

Para el bloqueo del **22/04/2025 a las 22:24 UTC**, en un navegador con zona
`Europe/Madrid` hay que seleccionar **23/04/2025 a las 00:24** (horario de verano).
En un navegador configurado en UTC, seleccionar 22/04/2025 a las 22:24.
Comprobar el rótulo UTC de la gráfica después de consultar.

#### 12.3 Fallos encontrados y resolución

| Situación | Resolución |
|---|---|
| Este checkout no tenía `.venv` y el lanzador `py` no encontraba Python | Crear `.venv` con el Python disponible e instalar las versiones de `requirements.txt`; sin modificar las dependencias del repositorio |
| Descarga de PyTorch interrumpida por tiempo de espera | Reintentar la instalación con `--timeout 180` |
| Una descarga de PyTorch llegó incompleta y pip rechazó su hash | Descargar de nuevo sin caché; comprobar el SHA-256 esperado e instalar la rueda local verificada |
| Importación de la fixture como módulo suelto | Importar desde `tests.test_servidor`, porque `tests` es un paquete |
| TestClient quedaba esperando en `socket.accept` del bucle de asyncio | Ejecutar las pruebas fuera del sandbox que bloqueaba el socket local; usar un temporal nuevo del proyecto por los permisos del temporal global |
| El test móvil medía el canvas antes de que terminara de redimensionarse | Esperar al ancho final del canvas antes de comprobar el desbordamiento |
| La tabla estrecha cortaba las palabras en móvil | Mantener columnas legibles y permitir desplazamiento horizontal dentro de la tabla, también con teclado |
| `datetime-local` no incluye zona y la API rechaza instantes sin zona | Convertir desde hora local a ISO UTC con `+00:00` y mostrar ambas referencias |
| La API puede responder 200 con un minuto vacío | Aviso explícito, series vacías y conservación de las incidencias/predicciones del minuto |
| Una consulta fallida podría dejar visible una gráfica anterior | Limpiar gráfica y tablas y mostrar el error; 401 y 404 tienen mensajes específicos, 400 conserva `detalle` |
| Fallo de red o del CDN | Mostrar el fallo en la página, incluido el caso de Chart.js no disponible |

#### 12.4 Uso de IA generativa (punto 4 del enunciado)

| Campo | Valor |
|---|---|
| Herramienta | Codex (aplicación de escritorio) |
| Modelo | Implementación inicial: no consta el identificador exacto. Revisión de esta sección: GPT-6.2-Sol (`gpt-6.2-sol`). |
| Entrada | Especificación de la interfaz, contrato de la API y repositorio de P2 |
| Aportación de la IA | Implementación web, pruebas, capturas y documentación |
| Verificación | Suite pytest y prueba con Chrome, el CSV real y el modelo GRU existente |
| Capturas de la interfaz | Escritorio y móvil, enlazadas en el apartado 12.5 |
| Capturas del uso de la IA | Pendientes de incorporar. Las capturas del apartado 12.5 muestran la interfaz. |

##### 12.4.1 Prompts

| # | Prompt (literal) | Resultado |
|---|---|---|
| 1 | [Especificación completa de la interfaz, conservada literalmente](prompts/interfaz_web.txt) | Interfaz web, pruebas, documentación y capturas |
| 2 | Revisión de la autoría y del uso de IA (texto completo abajo) | Se separaron las partes de Marta y José Miguel, cada una con su registro de IA. |
| 3 | Revisión de la memoria de Dev A (texto completo abajo) | Se añadieron las justificaciones, se amplió el registro de IA y se simplificó la sección. |

<details>
<summary>Prompt 2 literal</summary>

```text
en Documentacion y prompts donde especificas la parte hecha por Dev A?  Quiero decir, Aparece Autor de esta parte desarrollador B y toda su parte pero luego no se encuentra una distincion clara de cuando pasa la parta de Dev A (Marta) y el uso de IA generativa hecha por codex, trata que haya una distincion clara de ambas partes y de que siga mas o menos su estructura
```

</details>

<details>
<summary>Prompt 3 literal</summary>

```text
Trabaja en el repositorio IS-P2-G03. Antes de nada, haz `git pull`.



Tarea: completar mi parte (Dev A, Marta) en docs/DOCUMENTACION_PRACTICA.md. Es la memoria del grupo. Mi parte es la sección 12 ("Parte de Dev A").



Reglas:

- Toca SOLO la sección 12. No cambies nada de las partes de Dev B ni del arquitecto.
- Escribe en castellano, claro y sencillo. Frases cortas. Nada de detalles muy técnicos que no sean importantes. Que no quede largo.
- No inventes nada: cada dato tiene que salir del código de `sistema_ferroviario/presentacion/web/` o de lo que ya está escrito.

Qué añadir:

1. Una subsección nueva "12.6 Justificación de las decisiones". El profesor pide justificar por qué se ha hecho así y no de otra forma. Explica en pocas líneas, como tabla "Decisión | Por qué":
   - HTML, CSS y JavaScript sin frameworks (sin React, sin compilación).
   - Chart.js para la gráfica.
   - La página la sirve la misma API (no hace falta otro servidor).
   - El token se guarda solo durante la sesión y no va en la URL.
   - La hora se elige en hora local y se envía en UTC.
   - Actualización automática cada 60 s.
   - Cómo se distinguen incidencias (línea continua) y predicciones (línea discontinua).
2. En "12.4.1 Prompts": comprueba que están todos los prompts que se usaron con la IA, copiados literalmente, con su resultado. Añade también el prompt de esta tarea.
3. En "12.4 Uso de IA": añade el modelo exacto que se usó, si se sabe, y una fila "Capturas del uso de la IA" con su estado.
4. Si algún párrafo actual de la sección 12 es demasiado técnico, simplifícalo sin perder información importante.

Prueba de que está bien:

- `git diff` solo muestra cambios dentro de la sección 12.
- Ninguna cifra ni nombre de archivo nuevo deja de existir en el repositorio.
- La sección 12 sigue siendo corta y se entiende sin saber programar mucho.

Al terminar, enséñame el resultado. Cuando te diga que está bien, súbelo desde mi cuenta, con solo este archivo:

1. `git pull` (por si otro compañero ha subido algo mientras tanto)
2. `git add docs/DOCUMENTACION_PRACTICA.md`
3. `git commit -m "<mensaje corto en castellano>"`
4. `git push`
```

</details>

#### 12.5 Validación y capturas

**TDD:** `tests/test_interfaz_web.py` se escribió antes de añadir la interfaz.
Con el entorno operativo, el rojo fue **5 fallos y 4 aprobados**: faltaban `/`,
HTML, JavaScript y CSS, mientras los casos 404 ya pasaban. Después de implementar,
la suite completa dio **257 aprobados y 2 omitidos** (los dos casos «no aplica»
preexistentes). Los 9 casos nuevos incluyen recursos públicos, autenticación de
la API, CSS y tres variantes de intento de salir del directorio estático.

Comando habitual:

```powershell
.venv\Scripts\python -m pytest -q
```

Durante la comprobación se usó una carpeta temporal del proyecto y se ejecutaron
las pruebas fuera del entorno restringido para permitir las conexiones locales.

Se comprobó además la interfaz con **Chrome sin ventana, Playwright, el CSV real
y la GRU existente**: carga y procesamiento desde los botones; cuatro series
con datos; bloqueo a las 22:24:21; conversión desde Madrid a UTC; token de sesión;
minuto anterior/siguiente; actualización cada 60 s de histórico y último minuto;
desactivación del refresco; minuto vacío; errores 400/401/404/500, fallo de red y
CDN no disponible. Los errores HTTP y de red se simularon para comprobar sus
mensajes. Se verificó el ancho de 375 px sin desbordamiento de página y sin
excepciones JavaScript no controladas. Esta prueba de navegador se ejecutó como
comprobación local adicional; no añade dependencias a la suite pytest.

Capturas del **CSV real**, sin token visible, revisadas visualmente:

- [Interfaz de escritorio para el PowerPoint](capturas/interfaz_web.png).
- [Interfaz a 375 px](capturas/interfaz_web_movil.png).

La captura de escritorio corresponde al minuto del bloqueo real: cuatro
mediciones (dos por canal), una incidencia y ninguna predicción en ese minuto.
La ausencia de predicciones en esa captura es el resultado de la API, no datos
de demostración. Las imágenes están listas para el apartado «Interfaz de usuario»
del PowerPoint.

#### 12.6 Justificación de las decisiones

| Decisión | Por qué |
|---|---|
| HTML, CSS y JavaScript sin frameworks ni compilación | La interfaz se abre directamente en el navegador. No requiere React ni un paso de compilación. |
| Chart.js para la gráfica | Permite dibujar las cuatro series y consultar los valores al pasar sobre la gráfica. |
| Servir la página desde la propia API | Basta con arrancar un servidor. La página y los datos se consultan desde la misma dirección. |
| Guardar el token durante la sesión y enviarlo fuera de la URL | Evita volver a escribirlo al recargar y evita que aparezca en la dirección o en el historial de navegación. |
| Elegir la hora local y enviar UTC | Se elige una hora familiar. UTC da a la API una referencia común para el mismo instante. |
| Actualizar cada 60 s | Permite revisar la ventana de un minuto sin recargar la página. Se puede desactivar para consultar a mano. |
| Línea continua para incidencias y discontinua para predicciones | El trazo separa los hechos registrados de las previsiones, incluso si comparten color. |
