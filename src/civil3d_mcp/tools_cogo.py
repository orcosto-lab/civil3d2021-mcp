from __future__ import annotations
import logging
from typing import Any, Callable
import win32com.client
import pythoncom
from mcp.server.fastmcp import FastMCP
from .client import Civil3DClient, Civil3DError, con_reintentos

log = logging.getLogger("civil3d_mcp.tools.cogo")


def register(mcp: FastMCP, client: Civil3DClient, run_com: Callable) -> None:

    @mcp.tool(
        name="listar_puntos_cogo",
        description=(
            "Lista los puntos COGO del dibujo (maximo 200). Devuelve numero, "
            "descripcion y coordenadas. "
            "LECCION: 'total' son los puntos devueltos; comparar con "
            "'total_en_dibujo' y 'omitidos'. Si omitidos>0 la lista esta "
            "incompleta (lecturas COM fallidas): repetir la llamada antes de "
            "usarla para contar o calcular. "
            "Ruta: Wiki/paginas/civil3d-com-conexion.md."
        ),
    )
    async def listar_puntos_cogo() -> dict[str, Any]:
        try:
            def _leer_punto(pt):
                return {
                    "numero": pt.Number,
                    "descripcion": pt.RawDescription,
                    "norte": pt.Northing,
                    "este": pt.Easting,
                    "elevacion": pt.Elevation,
                }

            def _run():
                points_col = client._get_cogo_collection()
                puntos = []
                omitidos = []
                total_en_dibujo = None
                if points_col is not None:
                    try:
                        total_en_dibujo = int(points_col.Count)
                    except Exception:
                        total_en_dibujo = None

                    def _recorrer():
                        # Se reintenta la lectura de cada punto (propiedades
                        # de un objeto ya obtenido, seguro de repetir) y el
                        # recorrido completo si falla el propio iterador.
                        puntos.clear()
                        omitidos.clear()
                        for pt in points_col:
                            try:
                                puntos.append(con_reintentos(lambda: _leer_punto(pt)))
                            except Exception as exc:
                                omitidos.append(str(exc)[:80])
                            if len(puntos) >= 200:
                                break

                    con_reintentos(_recorrer)
                else:
                    def _recorrer_ms():
                        # Recorrido alternativo completo bajo reintentos
                        # (ModelSpace, iteracion y ObjectName tambien pueden
                        # ser rechazados por COM).
                        puntos.clear()
                        omitidos.clear()
                        ms = client.model_space
                        for obj in ms:
                            if "CogoPoint" in obj.ObjectName or "AeccDb" in obj.ObjectName:
                                try:
                                    puntos.append(con_reintentos(lambda: _leer_punto(obj)))
                                except Exception as exc:
                                    omitidos.append(str(exc)[:80])
                                if len(puntos) >= 200:
                                    break

                    con_reintentos(_recorrer_ms)
                resultado = {"total": len(puntos), "omitidos": len(omitidos)}
                if total_en_dibujo is not None:
                    resultado["total_en_dibujo"] = total_en_dibujo
                    if total_en_dibujo > len(puntos) and len(puntos) < 200:
                        resultado["omitidos"] = total_en_dibujo - len(puntos)
                if resultado["omitidos"] > 0 and len(puntos) < 200:
                    resultado["aviso"] = (
                        "Lista incompleta: hay puntos que no se pudieron leer. "
                        "Repetir la llamada."
                    )
                resultado["puntos"] = puntos
                return resultado
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="crear_punto_cogo",
        description="Crea un punto COGO en el dibujo con numero, descripcion y coordenadas.",
    )
    async def crear_punto_cogo(
        numero: int,
        norte: float,
        este: float,
        elevacion: float = 0.0,
        descripcion: str = "",
    ) -> dict[str, Any]:
        """
        Parameters
        ----------
        numero : int
            Numero del punto COGO.
        norte : float
            Coordenada Norte (Y).
        este : float
            Coordenada Este (X).
        elevacion : float
            Elevacion Z (por defecto 0).
        descripcion : str
            Descripcion raw del punto.
        """
        try:
            def _run():
                points_col = client._get_cogo_collection()
                if points_col is None:
                    raise Civil3DError("Civil 3D no disponible para crear puntos COGO.")
                coords = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8,
                    [float(este), float(norte), float(elevacion)]
                )
                pt = points_col.Add(coords)
                if descripcion:
                    pt.RawDescription = descripcion
                pt.Number = numero
                return {
                    "success": True,
                    "numero": pt.Number,
                    "norte": pt.Northing,
                    "este": pt.Easting,
                    "elevacion": pt.Elevation,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}


    @mcp.tool(
        name="importar_puntos_cogo",
        description=(
            "Importa puntos COGO desde un archivo de texto. No admite opciones de "
            "importacion (duplicados, grupo destino, offsets). LECCION: `formato` debe ser "
            "exactamente uno de: 'PENZD (space delimited)', 'PENZD (comma delimited)', "
            "'PENZ (space delimited)', 'PENZ (comma delimited)', 'PNEZD (space "
            "delimited)', 'PNEZD (comma delimited)', 'PNEZ (space delimited)', 'PNEZ "
            "(comma delimited)', 'ENZ (space delimited)', 'ENZ (comma delimited)', 'NEZ "
            "(space delimited)', 'NEZ (comma delimited)', 'PNE (space delimited)', 'PNE "
            "(comma delimited)', 'Autodesk Uploadable File'. Ruta: "
            "Wiki/paginas/civil3d-com-puntos-superficies.md."
        ),
    )
    async def importar_puntos_cogo(ruta_archivo: str, formato: str) -> dict[str, Any]:
        try:
            def _run():
                if client._doc is None:
                    raise Civil3DError("Civil 3D no conectado.")
                try:
                    puntos_col = client._doc.Points
                except Exception as exc:
                    return {"error": f"No se pudo acceder a Document.Points: {exc}"}
                try:
                    n = puntos_col.ImportPoints(ruta_archivo, formato, pythoncom.Missing)
                except Exception as exc:
                    return {
                        "error": (
                            f"ImportPoints fallo (puede exigir un objeto "
                            f"AeccPointImportOptions no soportado aqui, o el formato/ruta "
                            f"son invalidos): {exc}"
                        )
                    }
                return {"success": True, "ruta_archivo": ruta_archivo, "formato": formato, "puntos_importados": int(n)}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="exportar_puntos_cogo",
        description=(
            "Exporta todos los puntos COGO del dibujo a un archivo de texto. No admite "
            "opciones de exportacion. LECCION: `formato`: los mismos literales que "
            "importar_puntos_cogo. Ruta: Wiki/paginas/civil3d-com-puntos-superficies.md."
        ),
    )
    async def exportar_puntos_cogo(ruta_archivo: str, formato: str) -> dict[str, Any]:
        try:
            def _run():
                if client._doc is None:
                    raise Civil3DError("Civil 3D no conectado.")
                try:
                    puntos_col = client._doc.Points
                except Exception as exc:
                    return {"error": f"No se pudo acceder a Document.Points: {exc}"}
                try:
                    puntos_col.ExportPoints(ruta_archivo, formato, pythoncom.Missing)
                except Exception as exc:
                    return {
                        "error": (
                            f"ExportPoints fallo (puede exigir un objeto "
                            f"AeccPointExportOptions no soportado aqui, o el formato/ruta "
                            f"son invalidos): {exc}"
                        )
                    }
                return {"success": True, "ruta_archivo": ruta_archivo, "formato": formato}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}


    @mcp.tool(
        name="crear_puntos_cogo_multiples",
        description=(
            "Crea varios puntos COGO en una sola llamada a partir de una lista [este, "
            "norte, elevacion]. LECCION: no permite fijar numero/descripcion en la misma "
            "llamada; hacerlo despues. Ruta: Wiki/paginas/civil3d-com-puntos-superficies.md."
        ),
    )
    async def crear_puntos_cogo_multiples(
        coordenadas: list[list[float]],
    ) -> dict[str, Any]:
        """
        Parameters
        ----------
        coordenadas : list[[este, norte, elevacion]]
            Lista de puntos a crear, cada uno como [este, norte, elevacion].
        """
        try:
            def _run():
                if client._doc is None:
                    raise Civil3DError("Civil 3D no conectado.")
                if not coordenadas:
                    return {"error": "coordenadas no puede estar vacio."}
                plano: list[float] = []
                for c in coordenadas:
                    if len(c) != 3:
                        return {"error": f"Cada punto debe tener 3 valores [este, norte, elevacion], recibido: {c}"}
                    plano.extend([float(c[0]), float(c[1]), float(c[2])])
                array_var = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8, plano
                )
                try:
                    n_creados = client._doc.Points.AddMultiple(len(coordenadas), array_var, 0)
                except Exception as exc:
                    return {"error": f"AddMultiple fallo: {exc}"}
                return {"success": True, "solicitados": len(coordenadas), "creados": int(n_creados)}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="listar_grupos_puntos",
        description="Lista los grupos de puntos COGO del dibujo (Document.PointGroups).",
    )
    async def listar_grupos_puntos() -> dict[str, Any]:
        try:
            def _run():
                if client._doc is None:
                    raise Civil3DError("Civil 3D no conectado.")
                grupos = []
                for g in client._doc.PointGroups:
                    info = {"nombre": g.Name}
                    try:
                        info["total_puntos"] = g.Points.Count
                    except Exception:
                        pass
                    grupos.append(info)
                return {"total": len(grupos), "grupos": grupos}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="crear_grupo_puntos",
        description=(
            "Crea un grupo de puntos, opcionalmente filtrado por numero de punto "
            "(filtro_numeros, formato de la UI: '10-18' o '1,3,5-9'). Sin filtro, el grupo "
            "se crea vacio."
        ),
    )
    async def crear_grupo_puntos(nombre: str, filtro_numeros: str = "") -> dict[str, Any]:
        """
        Parameters
        ----------
        nombre : str
            Nombre del nuevo grupo de puntos.
        filtro_numeros : str
            Opcional. Filtro de numeros de punto a incluir en el grupo, formato
            Civil3D nativo: lista separada por comas y/o rangos con guion
            (ej. '10-18' o '1,3,5-9'). Si se omite, el grupo se crea vacio.
        """
        try:
            def _run():
                if client._doc is None:
                    raise Civil3DError("Civil 3D no conectado.")
                try:
                    grupo = client._doc.PointGroups.Add(nombre)
                except Exception as exc:
                    return {"error": f"No se pudo crear el grupo de puntos: {exc}"}
                if filtro_numeros:
                    try:
                        grupo.QueryBuilder.IncludeNumbers = filtro_numeros
                    except Exception as exc:
                        return {
                            "success": True,
                            "nombre": grupo.Name,
                            "aviso": f"Grupo creado pero el filtro fallo: {exc}",
                        }
                total_puntos = None
                try:
                    total_puntos = grupo.Points.Count
                except Exception:
                    pass
                return {
                    "success": True,
                    "nombre": grupo.Name,
                    "filtro_numeros": filtro_numeros or None,
                    "total_puntos": total_puntos,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="eliminar_grupo_puntos",
        description="Borra un grupo de puntos por nombre exacto (no borra los puntos que contiene).",
    )
    async def eliminar_grupo_puntos(nombre: str) -> dict[str, Any]:
        try:
            def _run():
                if client._doc is None:
                    raise Civil3DError("Civil 3D no conectado.")
                grupo = None
                for g in client._doc.PointGroups:
                    if g.Name == nombre:
                        grupo = g
                        break
                if grupo is None:
                    return {"error": f"Grupo de puntos '{nombre}' no encontrado."}
                grupo.Delete()
                return {"success": True, "nombre": nombre}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}
