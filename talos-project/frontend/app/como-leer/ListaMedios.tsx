"use client";

import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import { FONDO, NOMBRE, ORIENTACIONES } from "@/lib/orientacion";

/* Lista de medios leída desde la API, para que siempre coincida con los medios activos de sources.json */
export default function ListaMedios() {
  const { datos, error } = useApi(() => api.medios(), "medios");
  if (error) return <p className="text-sm text-gray-500">No se pudo cargar la lista de medios.</p>;
  if (!datos) return <p className="text-sm text-gray-500">Cargando la lista de medios…</p>;
  const ordenados = [...datos].sort(
    (a, b) => ORIENTACIONES.indexOf(a.sesgo_politico) - ORIENTACIONES.indexOf(b.sesgo_politico) || a.nombre.localeCompare(b.nombre),
  );
  return (
    <>
      <p className="text-sm text-gray-600">Talos trabaja hoy con {datos.length} medios:</p>
      <ul className="grid gap-2 sm:grid-cols-2">
        {ordenados.map((m) => (
          <li key={m.medio_id} className="flex items-center gap-2 text-sm">
            <span className={`inline-block h-2.5 w-2.5 rounded-full ${FONDO[m.sesgo_politico]}`} aria-hidden="true" />
            <span className="font-medium text-gray-900">{m.nombre}</span>
            <span className="text-gray-500">{NOMBRE[m.sesgo_politico]}</span>
          </li>
        ))}
      </ul>
    </>
  );
}
