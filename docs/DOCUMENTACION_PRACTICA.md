# IS-P2-G03 — Documentación de desarrollo

| Campo | Valor |
|---|---|
| Entrega | 18/12/2026, 14:00 |
| Diseño de partida | Repo de P1 `IS-P1-G03`: `UML/arquitectura_grupo3.puml` |
| Estado | Código de las 19 clases de P1 (40 en P2) e interfaz web; 305 tests (303 aprobados, 2 "no aplica"); cobertura del 98 % |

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
| Prompts y resultados | Literales en la tabla 0.1, con lo que se obtuvo de cada uno |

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
| 14 | "en algoritmo de ML q tal predice? tengo que subir graficas, % de aciertos..." | Script `graficas_modelo.py` y gráficas de la sección 8.5 |
| 15 | "crea el notebook. y dime de donde has sacado los datos de las regresion si no la hemos hecho. no te puedes inventar nada [...] rehaz las graficas con este criterio, no te vayas a cosas muy tecnicas, quiero q sean graficas faciles de explicar y de entender" | Notebook `resultados_modelo.ipynb` y 3 gráficas sencillas (sección 8.5) |
| 16 | "que son las lineas rojas de la graficas, no se entienden / pero el modelo no avisa casi nunca antes de las incidencias, es muy malo, no? yo quiero que tenga casi el 100%" | Recuento por incidencia y gráficas 2 y 3 más claras (sección 8.5) |
| 17 | "ha dicho el profe que tenemos que poner una foto en la memoria de las clases que hemos quitado y de las que hemos añadido para q sea visual [...] especifica un poco mas a modo de texto de explicacion de lo q predice" | Imagen `rediseno_clases.png` (sección 4) y explicación sencilla de qué predice (sección 8.0) |
| 18 | "que es la hora utc de la grafica pq se supone q son varios dias, no unas horas, q es un salto en la grafica" | Gráfica 3 con la fecha, la aclaración de UTC y qué es un salto |
| 19 | "como q un dia de la prueba? pon tmb el real aunque se vea poco, es decir, 2 graficas, la de un dia concreto con saltso y tal y la global" | Gráfica global de los 4,8 días de prueba y zoom de 11 minutos (sección 8.5) |
| 20 | "prueba q todo esta bien y el trabajo este 100% listo para subirse. revisa la documentacion y dime si esta todo documentado y justificado" | Prueba en una copia limpia (tests, datos y gráficas idénticos) y correcciones de la memoria |
| 21 | "mi profe nos acaba de mandar esto, lo estamos haciendo bien o tenemos cosas q cambiar?" (con el correo del profesor del 14/12) | Comparación punto por punto: faltaban la gráfica de cambios de estado y las relaciones del UML |
| 22 | "Pues entonces ponte a trabajar con el punto 1, 2 y 5 y vamos a seguir la propuesta esta que me has dado. David no está disponible ahora, entonces quiero que lo hagamos todos nosotros." | Predicción del estado con TDD (sección 8.6), gráficas 5 y 6, relaciones del UML y constructores en el `.puml` (sección 4) |
| 23 | "las pruebas del tester son las mismas que las de los desarrolladores, ¿no? [...] dime por qué son distintas las pruebas del tester de nosotros y simplemente pues nada, pues hazlas" | Pruebas de validación por requisito y medida de la cobertura (sección 5.4) |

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
| matplotlib | 3.11.2 | Gráficas de la memoria (sección 8.5) |
| ipykernel | 7.4.0 | Ejecutar el notebook de resultados |

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --use-feature=truststore -r requirements.txt
.venv\Scripts\python -m pytest -q
```

- `requirements.txt` añade el índice de PyTorch para CPU, porque esa versión no está en PyPI.
- `--use-feature=truststore` es necesario porque el antivirus intercepta HTTPS con su propio certificado.

Para regenerar los datos sintéticos y las imágenes de la memoria (salen idénticas):

```powershell
.venv\Scripts\python -m analisis.generar_datos_sinteticos
.venv\Scripts\python -m analisis.graficas_modelo
.venv\Scripts\python -m analisis.imagen_rediseno
.venv\Scripts\python -m analisis.graficas_estado
.venv\Scripts\python -m analisis.relaciones_uml
```

El modelo del estado se vuelve a entrenar con `.venv\Scripts\python -m analisis.experimento_estado` (unos 2,5 minutos).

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
| D20 | **Predecir el estado** (libre u ocupada) **dentro de 30 s**, con una consulta cada 5 s (cada 2 s en las gráficas) | Indicación del profesor: la gráfica principal es la de cambios de estado, real frente a predicción. Los trenes duran unos 2 minutos: 30 s deja ver la predicción dentro de cada paso |
| D21 | Para el estado, corte por trenes: aprende hasta el 11/04, valida el 11 y 12/04 y prueba desde el 13/04 | Con el corte del 24/04 la prueba no tiene ningún tren. Así la prueba tiene 3 trenes normales y el episodio del 22/04 |
| D22 | Las muestras en las que el estado cambia pesan 8 veces más al entrenar | Sin ese peso, la GRU aprende a repetir el estado actual y nunca anticipa nada (fallo 13) |

#### 3.1 Justificación de las decisiones más importantes

**Datos sintéticos.** En la parte de prueba (el último 20 % de los datos) no había ninguna incidencia. Sin incidencias no se puede comprobar si el modelo acierta. Por eso se añadieron incidencias copiadas de episodios reales, sin inventar ningún valor (sección 7.3).

**Separar los datos por fechas, no al azar.** El modelo aprende con los días más antiguos y se prueba con los más recientes, como pasaría en la realidad. Si se mezclaran al azar, el modelo vería datos "del futuro" al aprender y los resultados parecerían mejores de lo que son.

**Cómo se mide si el modelo es bueno.** No se usa el porcentaje de aciertos. Las incidencias son muy raras (menos del 1 % de los casos): un modelo que nunca avisara acertaría el 99,5 % y no serviría para nada. Se mide con dos cosas:
- cuántas incidencias anticipa (recall, y F1 como equilibrio entre aciertos y avisos);
- cuántas falsas alarmas da. Un sistema que avisa mucho sin motivo acaba ignorado.

**Tiempos de la predicción.**

| Valor | Por qué |
|---|---|
| Avisar con 120 s de antelación | Da tiempo a reaccionar al gestor. Se toman los mismos 2 minutos que el enunciado usa para el bloqueo |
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

La imagen resume qué clases de P1 se han quitado, cuáles siguen igual, cuáles cambian y cuáles son nuevas:

![Clases de P1 frente a P2](graficas/rediseno_clases.png)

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
| Estado libre / ocupado | — | `PredictorEstadoGRU`, `ConfiguracionEstado`, `CambioEstado` | Predicción del estado pedida por el profesor (sección 8.6). Solo se usan en el análisis |
| Clases de datos y excepciones | Sin métodos | Constructor en el diagrama; las excepciones, con su `mensaje` | Una clase sin atributos ni métodos no es válida (indicación del profesor). En Python son `@dataclass` y excepciones: el constructor existe en el código |

#### 4.1 Relaciones entre clases

Se comparan las relaciones del diagrama de clases de P1 (copia en `UML/P1/`) y de P2 con el script `analisis/relaciones_uml.py`. No se cuenta a mano: el script lee los dos `.puml`.

| | Relaciones |
|---|---|
| P1 | 30 |
| P2 | 55 |
| Eliminadas | **0** |
| Cambiadas | **5** |
| Nuevas | **25** |
| Iguales | 25 |

**Cambiadas** (mismas clases, otro significado):

| Relación | P1 | P2 | Motivo |
|---|---|---|---|
| `ServicioAdquisicionDatos` → `MedicionElectrica` | crea | asocia | Las mediciones las crea el lector del CSV; el servicio las asocia al dispositivo |
| `ServicioIncidencias` → `PrediccionIncidencia` | crea | registra | Las predicciones las crea el componente de ML; el servicio las guarda |
| `Usuario` → `VisualizacionController` | HTTP/REST | HTTP/REST, con token | Toda ruta sabe quién llama |
| `Usuario` → `IncidenciasController` | HTTP/REST | HTTP/REST, con token | Igual |
| `Gestor` → `IncidenciasController` | HTTP/REST | HTTP/REST, con token | Igual |

**Nuevas**, agrupadas:

| Grupo | Relaciones | Tipo |
|---|---|---|
| Datos del CSV | `MedicionElectrica` → `Canal`; `AdaptadorLecturaCSV` crea `MedicionElectrica` | Asociación y dependencia |
| Seguridad | `Autenticador` ◇ `Credencial`; `Credencial` → `Rol`; `Usuario` y `Gestor` se identifican con `Autenticador` | Agregación, asociación y dependencia |
| Errores | Lanzan una excepción (`<<throws>>`): `ILectorCSV` y `AdaptadorLecturaCSV` (`ErrorFormatoCSV`), `ViaFerroviaria` (`DispositivoNoEncontrado`), `ServicioSuscripciones` (`SuscripcionNoEncontrada`), `ServicioVisualizacion` (`SinMediciones`) e `IncidenciasController` (`RutaNoPermitida`) | Dependencia (6) |
| Machine Learning | `ComponenteMachineLearning` → `Predictor` y `ConfiguracionVentanas`; usa `SaltoEtiquetado` y `BloqueoEtiquetado`; construye `ConjuntoVentanas`; crea `Incidencia` y `PrediccionIncidencia`. `ClasificadorGRU` → `ConfiguracionEntrenamiento` | Asociación y dependencia |
| Interfaz `Predictor` | `ClasificadorGRU` y `ClasificadorLogistico` la implementan | Realización |
| Estado libre / ocupado | `PredictorEstadoGRU` → `ConfiguracionEstado`; usa `ConjuntoVentanas`. `CambioEstado` → `EstadoOcupacion` (anterior y nuevo) | Asociación y dependencia |

Las 25 relaciones de P1 que siguen igual son las del dominio (vía, dispositivo, mediciones, incidencias) y las de los controladores con los servicios.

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
| Validación (rol de tester) | Que se cumple cada requisito de P1, probando el sistema desde fuera | Sección 5.4 |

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
| `test_estado.py` | La etiqueta es el estado en t + 30 s; el modelo nunca ve lecturas futuras; anticipa la salida cuando se recupera R2; un acierto anterior al cambio previo no cuenta | 18 | ✅ 18 |
| `test_relaciones_uml.py` | Reconoce composición, agregación, asociación, dependencia, realización y herencia; ignora las flechas ocultas; en el diseño real no se elimina ninguna relación de P1 | 6 | ✅ 6 |
| `test_validacion_requisitos.py` (tester) | Cada requisito de P1 desde la API, con el CSV y el modelo reales, y el servidor arrancado en otro proceso (sección 5.4) | 22 | ✅ 22 |
| **Total** | | **305** | **✅ 303 · ⏭️ 2 · ❌ 0** |

**Los 2 tests omitidos (⏭️)** son casos que no aplican, y se dejan escritos para que conste que se pensaron:
- `procesamiento_400`: la ruta de procesar no recibe datos, así que no puede recibir datos erróneos.
- `suscripciones_404`: la ruta no busca nada por id; el gestor sale del token.

#### 5.3 Resultado de la última ejecución

| Campo | Valor |
|---|---|
| Fecha | 15/12/2026 |
| Comando | `.venv\Scripts\python -m pytest -q` |
| Resultado | **303 aprobados, 2 omitidos, 0 fallidos** |
| Duración | 220 s con la medida de cobertura |
| Cobertura | **98 %** del código de `sistema_ferroviario/` (1.374 líneas; 32 sin ejecutar) |
| Avisos | 1, de la librería Starlette (versión de `httpx`). No afecta a los resultados |

Los fallos que aparecieron durante el desarrollo y cómo se resolvieron están en la sección 10.

#### 5.4 Pruebas de validación (rol de tester)

**En qué se diferencian de las de los desarrolladores:**

| | Pruebas de los desarrolladores (5.2) | Pruebas de validación |
|---|---|---|
| Qué comprueban | Que cada clase hace lo que se programó | Que el sistema cumple los **requisitos de P1** |
| Cómo | Por dentro: llaman a cada clase, con dobles de prueba | Por fuera: solo usan la API HTTP, como un usuario |
| Datos | Pequeños, hechos para cada caso | El CSV real completo, el modelo entrenado real y casos límite |
| Cuándo se escriben | Antes del código (TDD) | Después, sobre el sistema terminado |

**Un requisito, una prueba al menos** (`tests/test_validacion_requisitos.py`):

| Requisito | Qué se prueba | Resultado |
|---|---|---|
| RF1, RF1.1 | Con el CSV real se registran 267 saltos, 2 bloqueos y 24 predicciones de la GRU; procesar dos veces no duplica | ✅ |
| RF1.2 | Solo se aceptan los 2 tipos de incidencia; un tercero da 400 | ✅ |
| RF1.3 | 151 s sin datos es un bloqueo; el silencio normal de 60 s no | ✅ |
| RF1.4 | Un cambio de 0,5 V es salto; uno de 0,45 V no | ✅ |
| RF1.5 | La aplicación web se abre desde el servidor | ✅ |
| RF2 | Se leen las 138.450 mediciones del CSV real; un CSV vacío o con otro formato da 400 | ✅ |
| RF2.1 | Cada dato conserva la hora con milisegundos | ✅ |
| RF2.2 | El estado solo es ocupado o libre; un `status` distinto de 0 o 1 da 400 | ✅ |
| RF3, RF3.1 | Dispositivos a 200 o 500 m se aceptan; a 300 m el servidor no arranca | ✅ |
| RF3.2 | Un identificador que no existe da 404 | ✅ |
| RF4.1 | Un usuario publica una incidencia y aparece en la gráfica como manual | ✅ |
| RF4.2 | Un gestor se suscribe (201); un usuario no puede (403) | ✅ |
| RF5.1, RF5.2, RF5.3 | La gráfica trae hora, estado y voltajes de un solo minuto, y muestra el bloqueo real del 22/04 | ✅ |
| RD1 | API REST con JSON; sin token da 401 | ✅ |
| Servidor real | Se arranca en otro proceso, responde por HTTP y carga el CSV real | ✅ |

**Diferencias con los requisitos de P1, ya justificadas:** el bloqueo se detecta a los 90 s y no a los 2 minutos (D11), y la hora usa fecha completa en UTC en vez de `HH:MM:SS:MS` (D2). La prueba de RF1.3 usa un silencio de más de 2 minutos, que cumple las dos cosas.

**Cobertura:** las 305 pruebas ejecutan el 98 % del código. Las 32 líneas sin ejecutar son de 2 tipos:
- comprobaciones de errores muy raros, como un CSV con un `status` sin voltajes o pasar un objeto del tipo equivocado;
- el arranque del servidor (`main`). Sí se ejecuta en la prueba del servidor real, pero en otro proceso, y la herramienta de cobertura no lo mide.

```powershell
.venv\Scripts\python -m pytest -q --cov=sistema_ferroviario
```

**Resultado:** 22 de 22. No se encontró ningún fallo del código. Los 2 fallos que salieron al escribirlas eran del propio test (fallos 16 y 17 de la sección 10).

Estructura:

```
sistema_ferroviario/
├── dominio/            medicion, incidencia, via, suscripcion
├── aplicacion/         lector_csv, modulo_ml, 4 servicios
├── infraestructura/    adaptador_lectura_csv + ml/ (etiquetado, generador_sintetico, ventanas, modelos, evaluacion, componente_ml)
├── presentacion/       api, autenticacion, 2 controladores
└── servidor.py
analisis/               scripts del análisis, de los datos sintéticos, del experimento y de las gráficas; notebook de resultados
docs/graficas/          imágenes de la memoria (generadas por los scripts de analisis/)
modelos/                gru_incidencias.pt (GRU de incidencias) y gru_estado.pt (GRU del estado)
resultados/             bloque3.json y estado.json (métricas)
UML/                    diseño de P2; UML/P1/ guarda una copia del diseño de P1 para comparar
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

#### 8.0 Qué predice, explicado de forma sencilla

El sensor de la vía envía lecturas de voltaje de forma continua. El modelo **vigila esas lecturas** y avisa **antes** de que ocurra un problema, para que el gestor pueda reaccionar a tiempo.

**Cada 10 segundos**, el sistema hace dos preguntas al modelo:

1. ¿Habrá un **salto de frecuencia** en los **próximos 2 minutos**? Un salto es un cambio brusco del voltaje (0,5 V o más) entre dos lecturas seguidas.
2. ¿Habrá un **bloqueo prolongado** en los **próximos 2 minutos**? Un bloqueo es cuando el sensor deja de enviar datos durante más de 90 segundos.

**Para responder**, el modelo mira:
- las **últimas 40 lecturas**, unos 10 minutos de historia, en orden;
- cuánto tiempo pasa entre una lectura y la siguiente;
- cuánto tiempo lleva el sensor sin enviar nada.

**Qué devuelve:** una probabilidad para cada pregunta. Si supera el umbral elegido, el sistema crea un **aviso** (`PrediccionIncidencia`) con la hora y el tipo. El aviso se ve en la gráfica de la web como una línea discontinua con la letra P.

**Ejemplo de la prueba (26/04, hora UTC; es una copia exacta de un episodio real del 08/04):** a las 04:01:02 el voltaje cae de golpe. El modelo ve el cambio y empieza a avisar: "en los próximos 2 minutos habrá otro salto". Entre las 04:01:26 y las 04:03:06 llegan 4 saltos más, y la GRU avisó antes de todos ellos (gráfica 4 de la sección 8.5).

**Tercera pregunta, el estado de la vía:** ¿estará ocupada dentro de 30 segundos? Es la gráfica principal que pidió el profesor (sección 8.6).

**Diferencia con detectar:** detectar es decir que una incidencia **ya ha ocurrido**, y se hace con reglas exactas (sección 7.1). Predecir es avisar **antes** de que ocurra, y para eso se usa el modelo.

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

#### 8.5 Gráficas y notebook

Todo sale de lo que se ejecutó: los resultados guardados al entrenar (`resultados/bloque3.json`) y el modelo final. El notebook [`analisis/resultados_modelo.ipynb`](../analisis/resultados_modelo.ipynb) reúne las cifras y las 6 gráficas (4 de incidencias y 2 del estado, sección 8.6) con su explicación; GitHub lo muestra ya dibujado. Las imágenes se generan con `analisis/graficas_modelo.py`.

**1. GRU frente a regresión logística (saltos).** Las dos anticipan una cantidad parecida de saltos, pero la GRU da 4 falsas alarmas y la regresión logística 46.

![Comparación GRU y regresión logística](graficas/comparacion_modelos.png)

**2. ¿Avisó antes de cada incidencia?** Se cuentan las incidencias del periodo de prueba, una a una. Cuenta como avisada si la GRU avisó en los 2 minutos anteriores.

| Incidencias de la prueba | Avisadas antes |
|---|---|
| Saltos de frecuencia | **21 de 21** |
| Bloqueos prolongados | **8 de 8** |

No se cuentan los 8 saltos que llegan de golpe, sin ningún cambio previo en las lecturas: no hay nada que permita verlos venir.

La tabla 8.3 da porcentajes más bajos porque cuenta cada consulta de 10 s, no cada incidencia: para una incidencia hay 12 consultas en los 2 minutos anteriores, y en las más lejanas todavía no hay señal.

![Incidencias anticipadas](graficas/incidencias_anticipadas.png)

**3. Todo el periodo de prueba.** Los 4,8 días (24/04 a 28/04) que el modelo no vio al aprender. En esos días no había incidencias, así que se añadieron copiando episodios reales de saltos y borrando lecturas para crear bloqueos (sección 7.3). Los triángulos verdes son los saltos y los cuadrados negros, los bloqueos. Las franjas azules son los avisos de la GRU: casi todas coinciden con una incidencia. A esta escala cada incidencia dura muy poco y se ve como una línea fina; por eso la gráfica 4 hace zoom en una de ellas.

![Todo el periodo de prueba](graficas/vista_global_prueba.png)

**4. Zoom en un episodio.** Son 11 minutos del 26/04/2025, marcados con una flecha roja en la gráfica 3. El episodio es una copia exacta de uno real del 08/04. La zona azul es cuando la GRU avisa de que viene un salto. Las líneas verdes son los saltos: todos llegan con la zona azul ya activa.

![Ejemplo de predicción](graficas/ejemplo_prediccion.png)

#### 8.6 Predicción del estado de la vía (gráfica principal)

El profesor pidió que la gráfica principal sea la de **cambios de estado** (libre u ocupada), con dos líneas: la real y la predicción.

**Qué hay en los datos** (`TTC_4.csv`, sin tocar):

| Dato | Valor |
|---|---|
| Cambios de estado | **88**: 44 llegadas de tren (libre → ocupada) y 44 salidas (ocupada → libre) |
| Trenes normales | 17, del 05/04 al 15/04. Cada uno ocupa la vía unos 2 minutos |
| Episodio irregular | 22/04 de 21:58 a 22:29: 27 llegadas y salidas de 0 a 95 s. Es el mismo episodio que los 2 bloqueos reales |
| Lecturas por minuto | 4 en reposo; unas 7 cuando pasa un tren. No se pueden añadir más sin inventar datos |

**Qué se predice:** cada 5 s, "¿estará la vía ocupada dentro de 30 s?" (D20). La GRU recibe lo mismo que la de incidencias: las 40 últimas lecturas, en orden, y el silencio.

**Qué se puede anticipar y qué no:**
- **La llegada no.** Hasta la primera lectura ocupada, los voltajes son normales (R1 ≈ 1,7 V y R2 ≈ 1,6 V en los 17 trenes). Nada la anuncia.
- **La salida sí.** Al pasar el tren cae un receptor y después el otro (R2 primero en 16 de los 17 trenes). Al irse, R2 se recupera y, unos 25–35 s después, la vía queda libre. La GRU aprende ese orden.

**Resultados en la prueba** (desde el 13/04, datos que el modelo no vio; D21):

| | Trenes normales (3) | Episodio del 22/04 |
|---|---|---|
| Salidas predichas antes de ocurrir | **3 de 3** (unos 27 s antes) | 5 de 27 |
| Llegadas predichas antes de ocurrir | 0 de 3 | 0 de 27 |

En validación (3 trenes) predijo las 3 salidas. Repetir el estado actual ("seguirá igual") no anticipa ningún cambio. Por consulta, los dos aciertan más del 99,9 %, porque casi siempre la vía está libre; por eso se cuentan los cambios uno a uno (sección 3.1). En la prueba la GRU falla 90 consultas de 273.172 y "seguirá igual", 92.

**5. Estado real frente a predicción.** Los 3 trenes de la prueba, con una consulta cada 2 s (30 marcas por minuto). La línea negra es el estado real; la azul, el estado que la GRU predijo 30 s antes, dibujado en el momento al que se refiere. Los puntos grises son las lecturas del sensor.

![Estado real y predicho](graficas/estado_real_y_predicho.png)

Cómo se lee:
- **Llegada:** la línea azul sube unos 30 s después de la negra. Es el retraso del horizonte: el tren llega sin aviso.
- **Salida:** la línea azul baja **antes** que la negra: la GRU ve venir la salida. No acierta el segundo exacto: se adelanta de 4 a 53 s.

**6. Cambios de estado de la prueba, uno a uno.**

![Cambios anticipados](graficas/cambios_anticipados.png)

El episodio del 22/04 tiene cambios cada pocos segundos, sin el patrón de un tren: el modelo apenas puede anticiparlos.

Reproducible: `analisis/experimento_estado.py` → `resultados/estado.json` y `modelos/gru_estado.pt`; gráficas con `analisis/graficas_estado.py`.

**Limitación:** solo hay 17 trenes normales (11 para aprender). Con más trenes, el momento exacto de la salida mejoraría.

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
| 13 | La GRU del estado acertaba lo mismo que "seguirá igual" | El 99,9 % de las muestras repite el estado actual: copiarlo era lo más fácil | D22: las muestras con cambio pesan 8 veces más |
| 14 | Se contaban como anticipados cambios del 22/04 que no lo eran | Hay cambios separados por 1 s: una predicción hecha antes del cambio anterior "acertaba" por casualidad | Solo cuentan las consultas posteriores al cambio anterior, con su test |
| 15 | La gráfica 5 decía que la salida se predecía 132 s antes | Medía desde el retraso de la llegada, no desde la bajada de la línea azul | Se mide sobre las líneas que se dibujan |
| 16 | Validación de RF1.4: esperaba 1 salto y salieron 2 | El voltaje baja 0,5 V y luego vuelve a subir 0,5 V: son 2 saltos. El sistema estaba bien | Se corrigió lo que esperaba el test |
| 17 | Validación de RF1.3: no encontraba el bloqueo | Lo buscaba en el minuto en que vuelven los datos, pero se registra en el minuto en que empieza el silencio | Se busca en todos los minutos de la prueba |

---

## 11. Pendiente y reparto del grupo

### 11.1 Actualizar el UML de P1

Tiene que reflejar todo lo de la sección 4. Al arquitecto se le envió por correo un prompt para su IA con todos los cambios, comprobado contra el código y el `.puml` de P1.

**Hecho:** el arquitecto subió el UML actualizado (`UML/arquitectura_grupo3.puml` y sus 4 imágenes) a este repositorio y al de P1; el `.mdj` de StarUML está en el de P1. Se revisó contra el código: están las 37 clases, sus métodos coinciden y los diagramas de secuencia siguen el orden real (buscar el dispositivo antes de leer; cargar y procesar en dos peticiones).

### 11.2 Tareas

| Tarea | Rol | Estado |
|---|---|---|
| Código de las 4 capas, ML e integración | Dev B | ✅ |
| Tests (274 de Dev B; 283 con los de Dev A) y fallos documentados | Dev B | ✅ |
| Actualizar el UML (`.puml` y `.mdj`) e imágenes | Arquitecto | ✅ Revisado contra el código (`.puml`, `.mdj` e imágenes) |
| Añadir al `.puml` las clases del estado, los constructores y las relaciones (sección 4.1) | Dev B (el arquitecto no estaba disponible) | ✅ `.puml` e imágenes de `UML/diagramas/` (PlantUML 1.2026.10, la misma versión que usó el arquitecto); ✅ `.mdj` de StarUML (actualizado por el arquitecto) |
| Explicar el rediseño en el PowerPoint | Arquitecto | ❌ |
| Documentar su parte y sus prompts en esta memoria | Arquitecto | ✅ |
| Interfaz web de la gráfica | Dev A | ✅ Implementada y verificada; capturas en `docs/capturas/` |
| Avisar a los gestores suscritos (Observer) | Dev A | Opcional |
| Pruebas independientes (cobertura, casos límite, servidor real) | Tester | ✅ Sección 5.4: 22 pruebas y 98 % de cobertura |
| Segunda versión con lo que encuentre el tester | Desarrolladores | ✅ La validación no encontró fallos del código. La segunda versión añadió la predicción del estado y el UML final |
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

---

## Parte del arquitecto (David)

| Campo | Valor |
|---|---|
| Responsable | David, arquitecto software |
| Aportación | Actualización del diseño UML (`.puml` y `.mdj`), diagramas regenerados y revisión frente al código |

### 13. Diseño UML

#### 13.1 Qué se ha actualizado

El diseño de P1 se actualizó para coincidir con la implementación final de P2, tanto en PlantUML ([`UML/arquitectura_grupo3.puml`](../UML/arquitectura_grupo3.puml)) como en StarUML ([`UML/arquitectura_grupo3.mdj`](../UML/arquitectura_grupo3.mdj)):

- **Diagrama de paquetes** ([`UML/diagramas/diagrama_paquetes.png`](../UML/diagramas/diagrama_paquetes.png)): añade el paquete *Autenticación* (`Autenticador`, `Credencial`, `Rol`) y `RutaNoPermitida` en Presentación, las excepciones de Aplicación y Dominio, `Canal` en Dominio y la división de Infraestructura en *Lectura CSV*, *Machine Learning* y *Entrenamiento (offline)*, junto con las notas de FastAPI y del arranque en `servidor.py`.
- **Diagrama de clases** ([`UML/diagramas/diagrama_clases.png`](../UML/diagramas/diagrama_clases.png)): pasa de 19 a **40 clases** (más los 2 actores) y de 30 a **55 relaciones**. Incorpora los 2 receptores y canales del CSV, fechas en `DateTime` UTC, constructores en servicios y tipos de datos, las 5 excepciones con su `mensaje` y constructor, el módulo de ML (`ComponenteMachineLearning`, `Predictor`, `ClasificadorGRU` y tipos de apoyo) y el paquete offline (`ClasificadorLogistico`, `ConfiguracionSintetica`, `PredictorEstadoGRU`, `ConfiguracionEstado` y `CambioEstado`).
- **Diagrama de secuencia 1 — ingesta CSV y análisis ML** ([`UML/diagramas/diagrama_secuencia_ingesta_ml.png`](../UML/diagramas/diagrama_secuencia_ingesta_ml.png)): añade la autenticación por token Bearer y `resolverRuta()`, busca el dispositivo antes de leer el CSV, separa el procesamiento ML en su propia petición (`POST /dispositivos/TTC_4/procesamiento`) omitiendo ids ya registrados y resume los códigos HTTP de error (400, 401 y 404).
- **Diagrama de secuencia 2 — consulta de la gráfica** ([`UML/diagramas/diagrama_secuencia_visualizacion.png`](../UML/diagramas/diagrama_secuencia_visualizacion.png)): añade autenticación, el parámetro `minuto` opcional, el caso `SinMediciones` (404), la respuesta JSON, elimina el método inexistente `agruparPorMinuto()` y corrige la errata `deactivate DispVis` → `deactivate DispVia`.

#### 13.2 Cómo se comprobó

- Se contrastó cada clase, atributo, método, excepción y relación del `.puml` directamente con el código de `sistema_ferroviario/`.
- Se comprobó el orden real de ejecución de los dos diagramas de secuencia frente a `servicio_adquisicion_datos.py`, `servicio_incidencias.py` y `servicio_visualizacion.py`.
- Los 4 diagramas de `UML/arquitectura_grupo3.puml` compilaron sin errores ni recortes con PlantUML 1.2026.10 (PNG y SVG) y se verificó con `tests/test_relaciones_uml.py` que no se elimina ninguna de las 30 relaciones de P1.
- El 14/12, Dev B añadió al `.puml` las 3 clases de predicción del estado (`PredictorEstadoGRU`, `ConfiguracionEstado`, `CambioEstado`), los constructores de los 5 `<<dataType>>` que faltaban y `+ mensaje: String` con constructor en las 5 excepciones, y regeneró las imágenes. El arquitecto revisó esos cambios frente a `estado.py` y el resto del código y los pasó al modelo de StarUML (`UML/arquitectura_grupo3.mdj`), comprobando que contiene las mismas 40 clases, sus atributos y métodos, las 55 relaciones y que los 4 diagramas se exportan sin errores desde StarUML.

#### 13.3 Justificación

El enunciado penaliza que el código no coincida con el diseño, por lo que era imprescindible actualizar el UML de P1 para reflejar los datos reales, la seguridad y el módulo de ML. El listado completo de clases y relaciones nuevas, eliminadas y cambiadas está en las **secciones 4 y 4.1**.

Además de los cambios ya recogidos en la sección 4, en la revisión arquitectónica se tomaron estas decisiones de modelado:

| Decisión | Por qué |
|---|---|
| Colocar la comprobación de `minuto` y `SinMediciones` antes de pedir incidencias y predicciones (secuencia 2) | En `servicio_visualizacion.py`, si no hay mediciones se corta en ese punto sin consultar incidencias ni predicciones; el diagrama sigue el flujo real. |
| Separar `Entrenamiento (offline)` con dependencia unidireccional | Sus clases implementan `Predictor` o usan `ConjuntoVentanas`, pero ninguna clase del servidor depende de ellas. Así queda claro qué forma parte de producción y qué es solo experimentación. |
| Mantener los `getX()` de P1 con nota de inmutabilidad | Conserva la continuidad con el diseño de P1 y aclara que en Python son propiedades de solo lectura y objetos inmutables (`frozen`) salvo `DispositivoVia`, `ViaFerroviaria` y `Suscripcion`. |
| Cambiar `crea` por `asocia` / `registra` en los servicios de aplicación | Quien instancia `MedicionElectrica` es `AdaptadorLecturaCSV` y quien instancia `PrediccionIncidencia` es `ComponenteMachineLearning`; los servicios solo las asocian o registran. |
| Compactar la disposición en PlantUML y organizar por capas el `.mdj` | Evita que PlantUML recorte las imágenes por encima de 4096 px de ancho y mantiene legibles las 40 clases y 55 relaciones sin solapes. |

#### 13.4 Uso de IA generativa (punto 4 del enunciado)

| Campo | Valor |
|---|---|
| Herramienta | Antigravity CLI |
| Modelo | Gemini (modos Orchestrator y Gemini 4 en Antigravity) |
| Configuración | Valores por defecto. Esta herramienta no permite configurar la temperatura. |
| Entrada | Sí: enunciado de la práctica, diseño UML de P1 (`IS-P1-G03/UML/arquitectura_grupo3.puml` y `.mdj`) y código de `IS-P2-G03` (`sistema_ferroviario/`). |
| Revisión humana | Comprobación de todas las clases, métodos, relaciones y secuencias frente al código, revisión de las discrepancias detectadas y validación visual de los 4 diagramas en PlantUML y StarUML antes de subirlos. |
| Capturas del uso de la IA | Pendientes de incorporar. |

##### 13.4.1 Prompts

| # | Prompt (literal) | Resultado |
|---|---|---|
| 1 | Prompt recibido por correo para actualizar el UML de P1 al código de P2 (texto completo abajo) | Actualización de los 4 diagramas en `.puml`, tabla de rediseño y detección de discrepancias frente al código |
| 2 | `"haz comit de los cambios al repositorio IS..."` *(respuestas de confirmación: `IS-P1-G03`, `.puml` + PNG/SVG, commit y push)* | Commit `dffd82e` y push en `IS-P1-G03` con `.puml` y las 8 imágenes regeneradas |
| 3 | `"necesito q hagas un commit con este contenido a ~/Estudios/Universidad/Software/IS-P2-G03"` | Commit local en `IS-P2-G03` con `UML/arquitectura_grupo3.puml` y `UML/diagramas/` |
| 4 | `"haz el push"` | Rebase limpio sobre `origin/main` y push (`adfa96f`) en `IS-P2-G03` |
| 5 | Prompt para sincronizar el `.mdj` de StarUML y redactar la sección 13 de esta memoria (texto completo abajo) | Modelo `UML/arquitectura_grupo3.mdj` con las 40 clases y 55 relaciones verificado con StarUML, actualización de la sección 11.2 y redacción de esta sección 13 |

<details>
<summary>Prompt 1 literal</summary>

```text
Prompt para la IA del arquitecto: actualizar el UML de P1 al código de P2

    Cómo usarlo: copia todo lo que hay debajo de la línea en la IA. Adjunta también el fichero UML/arquitectura_grupo3.puml del repo de P1 (IS-P1-G03, rama main). Si la IA puede leer el repo de P2 (IS-P2-G03), dale acceso: en caso de duda, manda el código.

Tu tarea

Eres el arquitecto software del grupo 3 de la práctica 2 de Ingeniería del Software (URJC). En la práctica 1 diseñamos un sistema en UML (fichero arquitectura_grupo3.puml, adjunto). En la práctica 2 lo hemos implementado en Python y, al implementarlo, el diseño ha cambiado. El enunciado penaliza que el código no corresponda al diseño. Tu trabajo es actualizar el .puml para que coincida al 100 % con el código.

Reglas:

    El código manda. No inventes clases, atributos, métodos ni relaciones que no estén en este prompt. Si algo del .puml de P1 no aparece aquí como cambio, déjalo igual.
    Nombres en camelCase, como en P1. El código usa snake_case (procesar_fichero_csv en el código = procesarFicheroCSV en el UML). Los nombres de clases son idénticos.
    Tipos UML de P1: String, int, double, boolean, List<X>. Para fechas usa DateTime (en el código es datetime con zona UTC). Para un parámetro opcional, nombre: Tipo [0..1].
    Getters: en P1 hay getX(). En Python son propiedades de solo lectura u objetos inmutables (dataclass(frozen=True)). Mantén los getters de P1 y añade una nota en el diagrama de clases: "Los getX() se implementan como propiedades de solo lectura de Python; las entidades del dominio son inmutables salvo DispositivoVia, ViaFerroviaria y Suscripcion".
    Devuelve el .puml completo (los 4 diagramas: paquetes, clases, secuencia 1 y secuencia 2). Después, una tabla con cada cambio aplicado y su motivo. Esa tabla va a la presentación (apartado "rediseño").
    Conserva el estilo de P1: skinparam, colores de capas y !pragma layout smetana.

1. Diagrama de paquetes

Mantén las 4 capas y los paquetes de P1. Cambios:

    Capa Presentación: añade un paquete "Autenticación" con Autenticador, Credencial y Rol (enumeration). Añade RutaNoPermitida <<exception>> en "Incidencias y Suscripciones REST". Añade una nota: "API REST con FastAPI (crear_app): traduce HTTP a llamadas a los controladores y comprueba el token Bearer con Autenticador".
    Capa Aplicación:
        "Adquisición de Datos": añade ErrorFormatoCSV <<exception>>.
        "Visualización Gráfica": añade SinMediciones <<exception>>.
    Capa Dominio:
        "Gestión de Dispositivos": añade Canal <<enumeration>> y DispositivoNoEncontrado <<exception>>.
        "Suscripciones": añade SuscripcionNoEncontrada <<exception>>.
    Capa Infraestructura: convierte en paquetes:
        "Lectura CSV": AdaptadorLecturaCSV.
        "Machine Learning": ComponenteMachineLearning, Predictor <<interface>>, ClasificadorGRU, ConfiguracionEntrenamiento, ConfiguracionVentanas, ConjuntoVentanas, SaltoEtiquetado, BloqueoEtiquetado.
        "Entrenamiento (offline)": ClasificadorLogistico, ConfiguracionSintetica. Nota: "Solo se usan para entrenar y comparar modelos (scripts de analisis/). El sistema en ejecución no depende de ellas".
    Añade en Infraestructura una nota "servidor (arranque)": "Lee la configuración de variables de entorno (SF_TOKENS, SF_MODELO, SF_DIRECTORIO_DATOS, SF_DISPOSITIVOS), carga el modelo entrenado y monta las 4 capas".
    Relaciones que se mantienen: Presentación ..> Aplicación, Aplicación ..> Dominio, AdaptadorLecturaCSV ..|> ILectorCSV, ComponenteMachineLearning ..|> IModuloMachineLearning. Añade: paquete "Machine Learning" ..> Dominio (usa MedicionElectrica, Incidencia, PrediccionIncidencia).

2. Diagrama de clases: estado final exacto

Cambia el título a "Diagrama de Clases - Diseño actualizado en P2 (Grupo 3)".
2.1 Dominio

MedicionElectrica (cambia):

- hora: DateTime
- canal: Canal
- voltajeReceptor1: double
- voltajeReceptor2: double
- estado: EstadoOcupacion
+ getHora(): DateTime
+ getCanal(): Canal
+ getVoltajeReceptor1(): double
+ getVoltajeReceptor2(): double
+ getEstado(): EstadoOcupacion

Se elimina voltaje: double y getVoltaje(). Motivo: cada lectura del CSV real trae dos voltajes (receptor 1 y 2) y un canal (a o b).

Canal (nueva) <<enumeration>>: A = "a", B = "b". Relación: MedicionElectrica --> "1" Canal : canal.

EstadoOcupacion: sin cambios (OCUPADO = 0, LIBRE = 1).

TipoIncidencia: mismos valores. Añade + {static} desdeTexto(texto: String): TipoIncidencia. Lanza un error si el texto no es un tipo válido. Ignora mayúsculas y espacios.

Incidencia:

    timestamp: DateTime; getTimestamp(): DateTime.
    idUsuarioPublicador: String [0..1]; getIdUsuarioPublicador(): String [0..1]. Es nulo si la detecta el ML y tiene valor si la publica un usuario.
    El resto, igual. esPublicacionManual() devuelve true si idUsuarioPublicador no es nulo.

PrediccionIncidencia: timestampPrediccion: DateTime; getTimestampPrediccion(): DateTime. Es el instante del aviso: la incidencia se espera en los 120 s siguientes.

Suscripcion: sin cambios.

DispositivoVia: mismos métodos. Añade una nota: "posicionMetros ≥ 0. registrarIncidencia/registrarPrediccion rechazan un id ya registrado".

ViaFerroviaria: mismos métodos. Cambios:

    Mueve la nota RF3.1 de DispositivoVia a ViaFerroviaria.agregarDispositivo(), porque es la vía quien la comprueba: "{distancia entre dispositivos consecutivos ∈ {200, 500} m (RF3.1); id de dispositivo único}".
    buscarDispositivo() lanza DispositivoNoEncontrado.

Excepciones nuevas del dominio (<<exception>>): DispositivoNoEncontrado (ViaFerroviaria ..> DispositivoNoEncontrado : <<throws>>) y SuscripcionNoEncontrada.
2.2 Aplicación

ILectorCSV: sin cambios en la firma. Añade ILectorCSV ..> ErrorFormatoCSV : <<throws>>.

ErrorFormatoCSV (nueva) <<exception>>: el CSV no tiene el formato esperado; indica la línea.

IModuloMachineLearning: sin cambios.

ServicioAdquisicionDatos:

- lectorCSV: ILectorCSV
- via: ViaFerroviaria
+ ServicioAdquisicionDatos(lectorCSV: ILectorCSV, via: ViaFerroviaria)
+ procesarFicheroCSV(idDispositivo: String, rutaFichero: String): int
- asociarMediciones(dispositivo: DispositivoVia, mediciones: List<MedicionElectrica>): void

ServicioIncidencias:

- moduloML: IModuloMachineLearning
- via: ViaFerroviaria
- generadorIds: () -> String
- reloj: () -> DateTime
+ ServicioIncidencias(moduloML: IModuloMachineLearning, via: ViaFerroviaria, generadorIds [0..1], reloj [0..1])
+ procesarDispositivo(idDispositivo: String): int
+ evaluarIncidencias(dispositivo: DispositivoVia): List<Incidencia>
+ generarPredicciones(dispositivo: DispositivoVia): List<PrediccionIncidencia>
+ publicarIncidenciaManual(tipo: String, descripcion: String, idUsuario: String, idDispositivo: String): String

Nota en procesarDispositivo: "Registra solo las incidencias y predicciones con id nuevo: procesar dos veces no duplica. Devuelve cuántas registró".

ServicioSuscripciones: añade - generadorIds: () -> String y el constructor + ServicioSuscripciones(generadorIds [0..1]). Los 4 métodos, igual. cancelarSuscripcion lanza SuscripcionNoEncontrada.

ServicioVisualizacion:

- via: ViaFerroviaria
+ ServicioVisualizacion(via: ViaFerroviaria)
+ generarDatosGraficaMinuto(idDispositivo: String, minuto: DateTime [0..1]): DatosGraficaMinuto

Si no se indica minuto, usa el minuto de la última medición. Lanza SinMediciones si no hay mediciones y no se ha indicado minuto. Relación: ServicioVisualizacion ..> SinMediciones : <<throws>>.

DatosGraficaMinuto <<dataType>> (cambia entero):

+ minutoReferencia: DateTime
+ horas: List<DateTime>
+ canales: List<Canal>
+ voltajesReceptor1: List<double>
+ voltajesReceptor2: List<double>
+ estadosOcupacion: List<EstadoOcupacion>
+ incidencias: List<Incidencia>
+ predicciones: List<PrediccionIncidencia>

Se elimina voltajes: List<Double>. Nota: "Inmutable. Las 5 listas de mediciones tienen la misma longitud".

SinMediciones (nueva) <<exception>>.
2.3 Presentación

IncidenciasController:

- servicioAdquisicion: ServicioAdquisicionDatos
- servicioIncidencias: ServicioIncidencias
- servicioSuscripciones: ServicioSuscripciones
- directorioDatos: String
+ IncidenciasController(servicioAdquisicion, servicioIncidencias, servicioSuscripciones, directorioDatos: String)
+ cargarDatosCSV(idDispositivo: String, rutaFichero: String): int
+ procesarDispositivo(idDispositivo: String): int
+ publicarIncidencia(tipo: String, descripcion: String, idUsuario: String, idDispositivo: String): String
+ suscribirGestor(idGestor: String, tipoIncidencia: String): String
- resolverRuta(rutaFichero: String): String

Las firmas de publicarIncidencia y suscribirGestor no cambian. Lo que cambia es de dónde sale el id: la API REST lo toma del token (Credencial.idUsuario), no del cuerpo de la petición. Añade IncidenciasController ..> RutaNoPermitida : <<throws>> y una nota: "resolverRuta rechaza rutas fuera de directorioDatos (.. o rutas absolutas)".

RutaNoPermitida (nueva) <<exception>>.

VisualizacionController:

- servicioVisualizacion: ServicioVisualizacion
+ VisualizacionController(servicioVisualizacion: ServicioVisualizacion)
+ obtenerDatosGrafica(idDispositivo: String, minuto: DateTime [0..1]): Map<String, Object>

Ahora devuelve el JSON de DatosGraficaMinuto (un diccionario), no el objeto.

Rol (nueva) <<enumeration>>: USUARIO = "usuario", GESTOR = "gestor".

Credencial (nueva) <<dataType>>: + idUsuario: String, + rol: Rol.

Autenticador (nueva):

- tokens: Map<String, Credencial>
+ Autenticador(tokens: Map<String, Credencial>)
+ autenticar(token: String [0..1]): Credencial [0..1]

Relaciones: Autenticador "1" o-- "0..*" Credencial, Credencial --> "1" Rol.

Actores (cambia):

    Usuario ..> Autenticador : se identifica (token Bearer) y Gestor ..> Autenticador : se identifica (token Bearer).
    Las flechas a los controladores se mantienen con el texto de P1 y la etiqueta "(HTTP/REST, con token)".
    Nota de permisos: "Sin token válido: 401. suscribirGestor solo para rol GESTOR: 403. Las demás rutas, cualquier rol".

2.4 Infraestructura

AdaptadorLecturaCSV <<component>>: + leerMediciones(rutaFichero: String): List<MedicionElectrica>. Realiza ILectorCSV. ..> ErrorFormatoCSV : <<throws>>. Nota: "Agrupa las filas del CSV de InfluxDB (status, voltageReceiver1, voltageReceiver2) en una MedicionElectrica por instante y canal".

ComponenteMachineLearning <<component>> (realiza IModuloMachineLearning):

- predictor: Predictor
- umbrales: Map<String, double>
- configVentanas: ConfiguracionVentanas
+ ComponenteMachineLearning(predictor: Predictor, umbrales: Map<String, double>, configVentanas: ConfiguracionVentanas)
+ detectarIncidencias(mediciones: List<MedicionElectrica>): List<Incidencia>
+ predecirIncidencias(mediciones: List<MedicionElectrica>): List<PrediccionIncidencia>
+ guardar(ruta: String, version: int = 1): void
+ {static} cargar(ruta: String): ComponenteMachineLearning

umbrales usa como clave el nombre del tipo ("SALTO_FRECUENCIA", "BLOQUEO_PROLONGADO"). cargar lanza un error si el fichero no existe o si su versión no es la esperada. Notas:

    detectarIncidencias: "Reglas exactas: salto si |ΔV| ≥ 0,5 V entre lecturas consecutivas del mismo canal y receptor; bloqueo si pasan más de 90 s sin datos".
    predecirIncidencias: "Cada 10 s toma las últimas 40 lecturas y pregunta a la GRU si habrá incidencia en los próximos 120 s. Las alertas seguidas de un mismo tipo forman una sola predicción".
    "Los ids son deterministas (tipo + hora): procesar dos veces no duplica".

Relaciones: ComponenteMachineLearning --> "1" Predictor, --> "1" ConfiguracionVentanas, ..> SaltoEtiquetado : usa, ..> BloqueoEtiquetado : usa, ..> ConjuntoVentanas : construye, ..> Incidencia : crea, ..> PrediccionIncidencia : crea.

Predictor (nueva) <<interface>>: + predecir(conjunto: ConjuntoVentanas): double[][]. Devuelve una probabilidad por muestra y tipo.

ClasificadorGRU (nueva), realiza Predictor:

- config: ConfiguracionEntrenamiento
+ ClasificadorGRU(config: ConfiguracionEntrenamiento [0..1])
+ entrenar(entrenamiento: ConjuntoVentanas, validacion: ConjuntoVentanas): List<Map>
+ predecir(conjunto: ConjuntoVentanas): double[][]
+ exportar(): Map
+ {static} importar(datos: Map): ClasificadorGRU

Relación: ClasificadorGRU --> "1" ConfiguracionEntrenamiento. Nota: "Red GRU (PyTorch). La cabeza de saltos usa la memoria de la GRU y el silencio; la de bloqueos, solo el silencio".

ConfiguracionEntrenamiento (nueva) <<dataType>>: semilla: int = 2026, oculto: int = 32, epocas: int = 30, tamanoLote: int = 512, tasaAprendizaje: double = 0.001, paciencia: int = 5.

ConfiguracionVentanas (nueva) <<dataType>>: pasoS: double = 10, lecturasVentana: int = 40, horizonteS: double = 120.

ConjuntoVentanas (nueva) <<dataType>>:

+ lecturas: double[][]
+ fin: int[]
+ silencioS: double[]
+ instantes: DateTime[]
+ etiquetas: int[][]
+ lecturasVentana: int
+ ventanas(indices: int[]): double[][][]
+ matrizPlana(): double[][]
+ subconjunto(mascara: boolean[]): ConjuntoVentanas

SaltoEtiquetado (nueva) <<dataType>>: hora: DateTime, canal: Canal, receptor: int, voltajeAnterior: double, voltajeNuevo: double, coincideCambioEstado: boolean, + deltaV(): double.

BloqueoEtiquetado (nueva) <<dataType>>: desde: DateTime, hasta: DateTime, + duracionS(): double. Restricción {hasta ≥ desde}.

Paquete "Entrenamiento (offline)", sin relaciones con el sistema en ejecución:

    ClasificadorLogistico, realiza Predictor: + ClasificadorLogistico(semilla: int = 2026, valoresC: List<double>), + entrenar(entrenamiento: ConjuntoVentanas, validacion: ConjuntoVentanas [0..1]): void, + predecir(conjunto: ConjuntoVentanas): double[][]. Nota: "Modelo de referencia con el que se comparó la GRU".
    ConfiguracionSintetica <<dataType>>: semilla: int = 2026, bloqueosEntrenamiento: int = 30, bloqueosPrueba: int = 8, episodiosEntrenamiento: int = 8, episodiosPrueba: int = 8, fraccionEntrenamiento: double = 0.8, margenCorte: Duration = 2 h. Nota: "Configura el generador de datos sintéticos: borra ráfagas (bloqueos) y copia episodios reales de saltos".

No pongas en el diagrama las clases privadas del código (empiezan por _: _Fila, _RedGRU, _Normalizador, _Grupo, _Lectura, _Episodio, _Planificador). Tampoco las peticiones de la API (PeticionCarga, PeticionIncidencia, PeticionSuscripcion).
3. Diagrama de secuencia 1 (carga de CSV y análisis ML)

Cambia el orden y los pasos para que coincidan con el código:

Parte 1, carga:

    Usuario -> IncidenciasController : cargarDatosCSV("TTC_4", "TTC_4.csv"). Antes, el Usuario pasa por la API con su token. Pon un note o un paso Autenticador.autenticar(token).
    IncidenciasController -> IncidenciasController : resolverRuta(rutaFichero).
    IncidenciasController -> ServicioAdquisicionDatos : procesarFicheroCSV(id, ruta).
    Primero ServicioAdquisicionDatos -> ViaFerroviaria : buscarDispositivo(id) y después -> ILectorCSV : leerMediciones(ruta). En P1 estaba al revés. Motivo: si el dispositivo no existe, no se lee un fichero de 415.000 líneas.
    asociarMediciones con el bucle agregarMedicion, igual que en P1.
    Devuelve numeroMediciones. Respuesta separada: IncidenciasController --> Usuario : 200 OK {mediciones_cargadas}.

Parte 2, análisis. Es otra petición (POST /dispositivos/{id}/procesamiento), no la continuación de la carga:

    Usuario -> IncidenciasController : procesarDispositivo("TTC_4").
    -> ServicioIncidencias : procesarDispositivo(id).
    ServicioIncidencias -> ViaFerroviaria : buscarDispositivo(id).
    ServicioIncidencias -> ServicioIncidencias : evaluarIncidencias(dispositivo). Dentro: DispositivoVia.obtenerMediciones() y luego IModuloMachineLearning.detectarIncidencias(mediciones).
    ServicioIncidencias -> ServicioIncidencias : generarPredicciones(dispositivo). Dentro: obtenerMediciones() y luego predecirIncidencias(mediciones).
    DispositivoVia.obtenerIncidencias() y obtenerPredicciones() para saber qué ids ya están registrados.
    loop por cada incidencia nueva: registrarIncidencia. loop por cada predicción nueva: registrarPrediccion.
    Devuelve totalNuevas. Después, IncidenciasController --> Usuario : 200 OK {registradas}.

Añade un alt o una nota de errores: dispositivo inexistente → 404; fichero inexistente → 404; CSV con formato erróneo → 400; ruta fuera del directorio → 400; sin token → 401.
4. Diagrama de secuencia 2 (consulta de la gráfica)

    Usuario -> VisualizacionController : obtenerDatosGrafica("TTC_4", minuto [opcional]), con token.
    -> ServicioVisualizacion : generarDatosGraficaMinuto(id, minuto).
    buscarDispositivo, obtenerMediciones, obtenerIncidencias y obtenerPredicciones, igual que en P1.
    Quita agruparPorMinuto(...): ese método no existe. Sustitúyelo por:
        alt minuto no indicado: se usa el minuto de la última medición; si no hay mediciones, SinMediciones → 404.
        después, una nota: "filtra mediciones, incidencias y predicciones de ese minuto y construye DatosGraficaMinuto".
    VisualizacionController --> Usuario : 200 OK (JSON: horas, canales, voltajes R1/R2, estados, incidencias, predicciones).
    Corrige la errata de P1: deactivate DispVis debe ser deactivate DispVia.

5. Comprobación final (hazla antes de entregarme el resultado)

    Las 19 clases de P1 siguen en el diagrama: VisualizacionController, IncidenciasController, ServicioAdquisicionDatos, ServicioIncidencias, ServicioSuscripciones, ServicioVisualizacion, ILectorCSV, IModuloMachineLearning, DatosGraficaMinuto, ViaFerroviaria, DispositivoVia, MedicionElectrica, Incidencia, PrediccionIncidencia, Suscripcion, EstadoOcupacion, TipoIncidencia, AdaptadorLecturaCSV y ComponenteMachineLearning.
    Están todas las nuevas:
        excepciones: Canal, ErrorFormatoCSV, DispositivoNoEncontrado, SuscripcionNoEncontrada, SinMediciones, RutaNoPermitida;
        autenticación: Rol, Credencial, Autenticador;
        ML: Predictor, ClasificadorGRU, ConfiguracionEntrenamiento, ConfiguracionVentanas, ConjuntoVentanas, SaltoEtiquetado, BloqueoEtiquetado;
        entrenamiento: ClasificadorLogistico, ConfiguracionSintetica.
    Ya no aparece en ningún sitio voltaje: double, getVoltaje(), voltajes: List<Double> ni agruparPorMinuto.
    Los 4 diagramas compilan en PlantUML sin errores.
    Si algo de este prompt contradice el código del repo IS-P2-G03, avísame en vez de elegir tú.

Después, el grupo regenerará las imágenes (UML/diagramas/*.png y *.svg) y actualizará el .mdj de StarUML con los mismos cambios.
```

</details>

<details>
<summary>Prompt 5 literal</summary>

```text
Trabaja en el repositorio IS-P2-G03. Antes de nada, haz `git pull`.

Soy David, el arquitecto. Tengo que dejar terminadas 2 cosas para la entrega del 18/12 a las 14:00:
A) el modelo de StarUML (`.mdj`) igual que el diseño final de P2;
B) mi parte de la memoria (sección 13).

Contexto:
- Mi última versión del UML es mi commit `adfa96f` en este repositorio (y `dffd82e` en el de P1, IS-P1-G03, con el `.mdj`).
- Después, el 14/12, José Miguel (Dev B) cambió `UML/arquitectura_grupo3.puml` porque yo no estaba disponible y el profesor pidió más cosas. También regeneró las imágenes de `UML/diagramas/` con PlantUML 1.2026.10, la misma versión que usé yo.
- Para ver exactamente qué cambió: `git diff adfa96f -- UML/arquitectura_grupo3.puml`. Resumen:
  1. 3 clases nuevas en el paquete "Entrenamiento (offline)": `PredictorEstadoGRU`, `ConfiguracionEstado` y `CambioEstado`, con sus atributos, métodos y relaciones.
  2. Constructor en las 5 clases `<<dataType>>` que no tenían métodos: `Credencial`, `DatosGraficaMinuto`, `ConfiguracionEntrenamiento`, `ConfiguracionVentanas` y `ConfiguracionSintetica`.
  3. Las 5 excepciones tienen ahora `+ mensaje: String` y su constructor.
- Motivo, según el correo del profesor del 14/12: "Las clases que no contengan los atributos y métodos se dan por inválidas", y el diagrama tiene que indicar las clases y relaciones nuevas, eliminadas y cambiadas.

Reglas:
- No inventes nada. Cada clase, atributo, método y relación tiene que salir de `UML/arquitectura_grupo3.puml` o del código de `sistema_ferroviario/`.
- Escribe en castellano, claro y sencillo. Frases cortas. Que no quede largo.
- No cambies el `.puml` ni las imágenes: ya están bien. Si encuentras una diferencia entre el `.puml` y el código, dímelo antes de tocar nada.

A) Modelo de StarUML

1. Parte del `.mdj` de mi commit `dffd82e` del repositorio de P1 (`UML/arquitectura_grupo3.mdj`).
2. Aplica en StarUML los cambios del `git diff` de arriba: las 3 clases nuevas y sus relaciones, los constructores y las excepciones. Si me dices los pasos, los hago yo a mano en StarUML.
3. Guárdalo en ESTE repositorio como `UML/arquitectura_grupo3.mdj`.

Prueba de que está bien:
- El diagrama de clases del `.mdj` tiene las mismas 40 clases que el `.puml`, con los mismos atributos y métodos.
- Ninguna clase se queda sin atributos ni sin métodos, salvo los enumerados (solo tienen sus valores) y los actores.

B) Mi parte de la memoria, en `docs/DOCUMENTACION_PRACTICA.md`

Añade una parte nueva al final, con el mismo formato que las partes de Dev B y Dev A:

## Parte del arquitecto (David)

Tabla inicial: Responsable | Aportación.

### 13. Diseño UML

1. "13.1 Qué se ha actualizado": una lista corta por diagrama (paquetes, clases, secuencia de ingesta y ML, secuencia de visualización), con lo principal que cambió y el enlace a su imagen en `UML/diagramas/` de este repositorio.
2. "13.2 Cómo se comprobó": el diseño se revisó contra el código (las clases, los métodos y el orden de las secuencias coinciden). Di también que el 14/12 Dev B añadió al `.puml` las clases del estado, los constructores y las excepciones, y que yo los revisé y los pasé al `.mdj`.
3. "13.3 Justificación": por qué hacía falta actualizar el diseño (el código de P2 tiene que coincidir con el UML) y las decisiones de diseño que tomé yo y que no estén ya en la sección 4. NO repitas las tablas de clases ni de relaciones: están en las secciones 4 y 4.1. Remite a ellas.
4. "13.4 Uso de IA generativa (punto 4 del enunciado)": tabla con herramienta, modelo exacto, configuración (temperatura, si la herramienta la deja configurar), entrada (requisitos y diseño de P1, sí o no) y revisión humana. Después, "13.4.1 Prompts": tabla "# | Prompt (literal) | Resultado" con TODOS los prompts que usé, copiados literalmente, incluido este. Los prompts largos que recibí por correo se pueden poner en un desplegable `<details>`, como en la sección 12.4.1. Añade una fila "Capturas del uso de la IA" con su estado.
5. En la sección 11.2:
   - "Actualizar el UML (`.puml` y `.mdj`) e imágenes": pon ✅.
   - La fila de Dev B que dice "❌ `.mdj` de StarUML": cambia ese ❌ por ✅.
   - "Documentar su parte y sus prompts en esta memoria": pon ✅.

Prueba de que está bien:
- `git diff` solo muestra la parte nueva, las filas de la sección 11.2 y el `.mdj`.
- Cada archivo enlazado existe en este repositorio.
- La parte nueva es corta y se entiende sin saber programar mucho.

Al terminar, enséñame el resultado. Cuando te diga que está bien, súbelo desde mi cuenta, solo con estos 2 archivos:
1. `git pull` (por si otro compañero ha subido algo mientras tanto)
2. `git add docs/DOCUMENTACION_PRACTICA.md UML/arquitectura_grupo3.mdj`
3. `git commit -m "<mensaje corto en castellano>"`
4. `git push`
```

</details>
