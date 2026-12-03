"use strict";

const elemento = (id) => document.getElementById(id);
const coloresTipos = { BLOQUEO_PROLONGADO: "#b32940", SALTO_FRECUENCIA: "#8c4a00" };
let grafica = null;
let minutoReferencia = null;
let seguirUltimo = true;
let ocupado = false;
let temporizador = null;

function mensaje(texto, error = false) {
  elemento("mensaje").textContent = texto;
  elemento("mensaje").classList.toggle("error", error);
}

function guardarToken() {
  try {
    const token = elemento("token").value.trim();
    if (token) sessionStorage.setItem("sf_token", token);
    else sessionStorage.removeItem("sf_token");
  } catch (error) {
    mensaje("No se puede guardar el token en esta sesión. Puedes seguir usándolo en el campo.", true);
  }
}

function horaUtc(valor) {
  return new Date(valor).toISOString().slice(11, 23);
}

function minutoLocal(instante) {
  const fecha = new Date(instante);
  const dos = (numero) => String(numero).padStart(2, "0");
  return `${fecha.getFullYear()}-${dos(fecha.getMonth() + 1)}-${dos(fecha.getDate())}T${dos(fecha.getHours())}:${dos(fecha.getMinutes())}`;
}

function leerMinuto() {
  const valor = elemento("minuto").value;
  if (!valor) return null;
  const fecha = new Date(valor);
  if (!Number.isFinite(fecha.getTime()) || minutoLocal(fecha) !== valor) {
    throw new Error("Minuto no válido en tu zona horaria. Revisa la fecha y la hora.");
  }
  return fecha.toISOString().replace("Z", "+00:00");
}

async function peticion(recurso, metodo = "GET", cuerpo = undefined) {
  const token = elemento("token").value.trim();
  if (!token) throw new Error("token no válido: introduce tu token de acceso.");
  const dispositivo = elemento("dispositivo").value.trim();
  if (!dispositivo) throw new Error("Introduce el identificador del dispositivo.");
  const respuesta = await fetch(`/dispositivos/${encodeURIComponent(dispositivo)}/${recurso}`, {
    method: metodo,
    headers: { Authorization: `Bearer ${token}`, ...(cuerpo ? { "Content-Type": "application/json" } : {}) },
    body: cuerpo ? JSON.stringify(cuerpo) : undefined,
    cache: "no-store",
    signal: AbortSignal.timeout(180000),
  });
  if (respuesta.status === 401) throw new Error("token no válido");
  if (respuesta.status === 404) throw new Error("sin datos para ese dispositivo o minuto");
  const datos = await respuesta.json();
  if (!respuesta.ok) throw new Error(datos.detalle || `Error HTTP ${respuesta.status}`);
  return datos;
}

function tabla(id, filas, vacio, columnas) {
  const cuerpo = elemento(id);
  cuerpo.replaceChildren();
  if (!filas.length) {
    const celda = document.createElement("td");
    celda.colSpan = columnas;
    celda.textContent = vacio;
    const fila = document.createElement("tr");
    fila.append(celda);
    cuerpo.append(fila);
  }
  for (const valores of filas) {
    const fila = document.createElement("tr");
    for (const valor of valores) {
      const celda = document.createElement("td");
      celda.textContent = valor;
      fila.append(celda);
    }
    cuerpo.append(fila);
  }
}

function limpiar() {
  if (grafica) grafica.destroy();
  grafica = null;
  elemento("titulo-grafica").textContent = "Sin datos consultados";
  elemento("referencia").textContent = "La gráfica y las tablas muestran horas UTC.";
  elemento("resumen").textContent = "Sin datos consultados";
  elemento("ocupacion").textContent = "Ocupación: sin lecturas.";
  elemento("total-incidencias").textContent = "0";
  elemento("total-predicciones").textContent = "0";
  tabla("incidencias", [], "Sin incidencias consultadas.", 4);
  tabla("predicciones", [], "Sin predicciones consultadas.", 2);
}

function dibujar(datos) {
  if (typeof Chart === "undefined") throw new Error("No se ha podido cargar Chart.js. Revisa la conexión al CDN y recarga la página.");
  const inicio = Date.parse(datos.minuto_referencia);
  const fin = inicio + 60000;
  const mediciones = [...datos.mediciones].sort((a, b) => Date.parse(a.hora) - Date.parse(b.hora));
  const series = [];
  const colores = ["#1265a8", "#087e83", "#7847b5", "#b55b0b"];
  for (const canal of ["a", "b"]) {
    for (const receptor of [1, 2]) {
      series.push({
        label: `R${receptor} canal ${canal}`,
        data: mediciones.filter((m) => m.canal === canal).map((m) => ({ x: Date.parse(m.hora), y: m[`voltaje_receptor${receptor}`] })),
        borderColor: colores[series.length], backgroundColor: colores[series.length],
        borderWidth: 1.7, pointRadius: mediciones.length < 50 ? 2 : 0,
        pointHitRadius: 8, tension: 0, borderDash: receptor === 2 ? [5, 3] : [],
      });
    }
  }
  const superposiciones = {
    id: "ocupacionEIncidencias",
    beforeDatasetsDraw(grafico) {
      const { ctx, chartArea: area, scales: { x } } = grafico;
      ctx.save();
      ctx.beginPath(); ctx.rect(area.left, area.top, area.width, area.height); ctx.clip();
      mediciones.forEach((medicion, indice) => {
        const desde = x.getPixelForValue(Date.parse(medicion.hora));
        const hasta = x.getPixelForValue(indice + 1 < mediciones.length ? Date.parse(mediciones[indice + 1].hora) : fin);
        ctx.fillStyle = medicion.estado === "OCUPADO" ? "#f3d9a880" : "#d3efea80";
        ctx.fillRect(desde, area.top, hasta - desde, area.height);
      });
      ctx.restore();
    },
    afterDatasetsDraw(grafico) {
      const { ctx, chartArea: area, scales: { x } } = grafico;
      ctx.save();
      const marcas = [
        ...datos.incidencias.map((i) => ({ hora: i.timestamp, tipo: i.tipo, prediccion: false })),
        ...datos.predicciones.map((p) => ({ hora: p.timestamp_prediccion, tipo: p.tipo, prediccion: true })),
      ];
      for (const marca of marcas) {
        const posicion = x.getPixelForValue(Date.parse(marca.hora));
        if (posicion < area.left || posicion > area.right) continue;
        ctx.strokeStyle = coloresTipos[marca.tipo] || "#485461";
        ctx.lineWidth = marca.prediccion ? 2 : 2.5;
        ctx.setLineDash(marca.prediccion ? [6, 5] : []);
        ctx.beginPath(); ctx.moveTo(posicion, area.top); ctx.lineTo(posicion, area.bottom); ctx.stroke();
        ctx.fillStyle = ctx.strokeStyle;
        ctx.font = "bold 11px Segoe UI";
        ctx.fillText(marca.prediccion ? "P" : "I", Math.min(posicion + 4, area.right - 10), area.top + (marca.prediccion ? 28 : 13));
      }
      ctx.restore();
    },
  };
  if (grafica) grafica.destroy();
  grafica = new Chart(elemento("grafica"), {
    type: "line", data: { datasets: series }, plugins: [superposiciones],
    options: {
      responsive: true, maintainAspectRatio: false, animation: false, parsing: false,
      interaction: { mode: "nearest", intersect: false },
      scales: {
        x: { type: "linear", min: inicio, max: fin, title: { display: true, text: "Hora UTC dentro del minuto" }, ticks: { stepSize: 10000, maxRotation: 0, callback: (valor) => horaUtc(valor).slice(0, 8) } },
        y: { title: { display: true, text: "Voltios (V)" } },
      },
      plugins: {
        legend: { position: "bottom", labels: { boxWidth: 20, color: "#172d40" } },
        tooltip: { callbacks: { title: (puntos) => `${horaUtc(puntos[0].parsed.x)} UTC`, label: (punto) => `${punto.dataset.label}: ${punto.parsed.y} V` } },
      },
    },
  });
  const dispositivo = elemento("dispositivo").value.trim();
  elemento("titulo-grafica").textContent = `${dispositivo} · ${datos.minuto_referencia.slice(0, 10)} · ${horaUtc(inicio).slice(0, 5)} UTC`;
  elemento("referencia").textContent = `${seguirUltimo ? "Último minuto disponible" : "Minuto histórico"} · ${new Date(inicio).toLocaleString("es-ES")} en tu hora local`;
  elemento("resumen").textContent = `${mediciones.length.toLocaleString("es-ES")} mediciones`;
  const ocupadas = mediciones.filter((m) => m.estado === "OCUPADO").length;
  elemento("ocupacion").textContent = `Lecturas: ${ocupadas} OCUPADO · ${mediciones.length - ocupadas} LIBRE. No son duraciones.`;
  elemento("total-incidencias").textContent = datos.incidencias.length;
  elemento("total-predicciones").textContent = datos.predicciones.length;
  tabla("incidencias", datos.incidencias.map((i) => [i.tipo.replaceAll("_", " "), horaUtc(i.timestamp), i.descripcion, i.manual ? "Sí" : "No"]), "Sin incidencias en este minuto.", 4);
  tabla("predicciones", datos.predicciones.map((p) => [p.tipo.replaceAll("_", " "), horaUtc(p.timestamp_prediccion)]), "Sin predicciones en este minuto.", 2);
}

async function consultar() {
  const minuto = seguirUltimo ? null : leerMinuto();
  const consulta = minuto ? `?${new URLSearchParams({ minuto })}` : "";
  const datos = await peticion(`grafica${consulta}`);
  dibujar(datos);
  minutoReferencia = Date.parse(datos.minuto_referencia);
  elemento("minuto").value = minutoLocal(minutoReferencia);
  mensaje(datos.mediciones.length ? "Consulta actualizada. Las horas de la gráfica y las tablas están en UTC." : "Sin mediciones en este minuto. Las incidencias y predicciones disponibles se muestran igualmente.");
}

async function ejecutar(accion, aviso = "Consultando el minuto…") {
  if (ocupado) return;
  ocupado = true;
  elemento("controles").disabled = true;
  elemento("consulta").setAttribute("aria-busy", "true");
  mensaje(aviso);
  try {
    await accion();
  } catch (error) {
    limpiar();
    mensaje(error.name === "TimeoutError" ? "La petición ha tardado demasiado. Comprueba el servidor y vuelve a consultar." : `No se pudo completar la operación: ${error.message}`, true);
  } finally {
    ocupado = false;
    elemento("controles").disabled = false;
    elemento("consulta").setAttribute("aria-busy", "false");
  }
}

elemento("consulta").addEventListener("submit", (evento) => {
  evento.preventDefault();
  seguirUltimo = !elemento("minuto").value;
  ejecutar(consultar);
});
elemento("minuto").addEventListener("change", () => { seguirUltimo = !elemento("minuto").value; });
elemento("ultimo").addEventListener("click", () => { seguirUltimo = true; ejecutar(consultar); });
for (const [id, desplazamiento] of [["anterior", -60000], ["siguiente", 60000]]) {
  elemento(id).addEventListener("click", () => ejecutar(async () => {
    const seleccionado = leerMinuto();
    const base = seleccionado ? Date.parse(seleccionado) : minutoReferencia;
    if (base === null) throw new Error("Consulta primero un minuto o selecciona una fecha.");
    elemento("minuto").value = minutoLocal(base + desplazamiento);
    seguirUltimo = false;
    await consultar();
  }));
}
elemento("cargar").addEventListener("click", () => ejecutar(async () => {
  const datos = await peticion("cargas", "POST", { ruta_fichero: "TTC_4.csv" });
  limpiar();
  minutoReferencia = null;
  mensaje(`${datos.mediciones_cargadas.toLocaleString("es-ES")} mediciones cargadas. Pulsa Procesar para detectar incidencias y generar predicciones.`);
}, "Cargando TTC_4.csv… Puede tardar unos segundos."));
elemento("procesar").addEventListener("click", () => ejecutar(async () => {
  const datos = await peticion("procesamiento", "POST");
  await consultar();
  mensaje(`Procesamiento completado: ${datos.registradas} registros nuevos. Gráfica actualizada.`);
}, "Procesando las mediciones con el modelo GRU… Puede tardar unos segundos."));
elemento("token").addEventListener("input", guardarToken);
elemento("dispositivo").addEventListener("input", () => {
  minutoReferencia = null;
  limpiar();
  mensaje("Dispositivo cambiado. Pulsa Consultar gráfica o último minuto.");
});
function programarActualizacion() {
  clearInterval(temporizador);
  temporizador = elemento("automatico").checked ? setInterval(() => {
    if (!ocupado && elemento("token").value.trim()) ejecutar(consultar);
  }, 60000) : null;
}
elemento("automatico").addEventListener("change", programarActualizacion);
elemento("zona").textContent = `${Intl.DateTimeFormat().resolvedOptions().timeZone} · se convierte a UTC al consultar.`;
try {
  elemento("token").value = sessionStorage.getItem("sf_token") || "";
} catch (error) {
  mensaje("No se puede recuperar el token de sesión. Escríbelo para consultar.", true);
}
if (typeof Chart === "undefined") mensaje("No se ha podido cargar Chart.js. Revisa la conexión al CDN y recarga la página.", true);
programarActualizacion();
