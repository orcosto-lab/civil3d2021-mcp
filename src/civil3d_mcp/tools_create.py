from __future__ import annotations
import logging
import time
from typing import Any, Callable
import win32com.client
import pythoncom
from mcp.server.fastmcp import FastMCP
from .client import Civil3DClient, con_reintentos, forzar_escape_civil3d

log = logging.getLogger("civil3d_mcp.tools.create")


def register(mcp: FastMCP, client: Civil3DClient, run_com: Callable) -> None:

    @mcp.tool(
        name="forzar_escape_civil3d",
        description=(
            "Pulsa Escape real a nivel de Windows sobre la ventana de Civil 3D para "
            "liberar un comando colgado tras un SendCommand (p.ej. EXPLODE en 'Designe "
            "objeto:'). Verifica el foco antes de pulsar; si no lo consigue, no envia nada "
            "y lo reporta. Usar solo tras comprobar con "
            "leer_historial_comandos/info_dibujo que hay algo atascado. LECCION: un ESC "
            "dentro de la cadena SendCommand no funciona (se rechaza con 'Entrada no "
            "valida'); solo esta pulsacion real libera la consola. Ruta: "
            "Wiki/paginas/civil3d-com-conexion.md."
        ),
    )
    async def forzar_escape_civil3d_tool() -> dict[str, Any]:
        try:
            def _run():
                return forzar_escape_civil3d(client)
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="borrar_objeto",
        description="Borra un objeto del dibujo identificado por su handle.",
    )
    async def borrar_objeto(
        handle: str,
    ) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                obj = doc.HandleToObject(handle)
                obj.Delete()
                return {"success": True, "handle": handle}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="explotar_objeto",
        description=(
            "Explota un objeto (por handle) via EXPLODE. Espera hasta timeout_seg a que el "
            "handle desaparezca: aqui success: true SI confirma la explosion; si sigue "
            "existiendo, success: false (no explotable o comando en cola: subir "
            "timeout_seg). No lista las entidades resultantes (usar "
            "listar_objetos/escanear_capa_a_db). Un solo Ctrl+Z lo deshace. Libera la "
            "consola con forzar_escape_civil3d; su resultado va en 'escape_aplicado'."
        ),
    )
    async def explotar_objeto(handle: str, timeout_seg: float = 8.0) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                try:
                    doc.HandleToObject(handle)
                except Exception as exc:
                    return {"error": f"Handle '{handle}' no encontrado: {exc}"}

                cmd = (
                    f'(progn (command "_.undo" "_begin") '
                    f'(setq ss (ssadd)) (ssadd (handent "{handle}") ss) '
                    f'(command "_.explode" ss "") '
                    f'(command "_.undo" "_end") (princ)) '
                )
                doc.SendCommand(cmd)

                time.sleep(0.4)
                escape = forzar_escape_civil3d(client)

                explotado = False
                intentos = max(1, int(timeout_seg / 0.5))
                for _ in range(intentos):
                    time.sleep(0.5)
                    try:
                        doc.HandleToObject(handle)
                    except Exception:
                        explotado = True
                        break

                if not explotado:
                    return {
                        "success": False,
                        "handle": handle,
                        "escape_aplicado": escape,
                        "aviso": (
                            f"El objeto sigue existiendo tras {timeout_seg}s: no se "
                            "exploto (tipo no explotable) o el comando sigue en "
                            "cola. Verificar con leer_historial_comandos."
                        ),
                    }

                return {
                    "success": True,
                    "handle_original": handle,
                    "explotado": True,
                    "escape_aplicado": escape,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="explotar_por_handle",
        description=(
            "Explota una lista de objetos (por handle) uno a uno, con un EXPLODE por "
            "handle. Tarda aprox. N x (0.4 s + sondeo); timeout_seg es por handle. Los que "
            "fallen van a no_explotados sin abortar el resto. No lista las entidades "
            "resultantes. Cada objeto se deshace con su propio Ctrl+Z. LECCION: con mas de "
            "~50 handles es mas rapido explotar de forma interactiva en Civil 3D. Ruta: "
            "Wiki/paginas/civil3d-com-comandos.md."
        ),
    )
    async def explotar_por_handle(
        handles: list[str],
        timeout_seg: float = 8.0,
    ) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc

                existentes = []
                no_encontrados = []
                for h in handles:
                    try:
                        doc.HandleToObject(h)
                        existentes.append(h)
                    except Exception:
                        no_encontrados.append(h)

                if not existentes:
                    return {
                        "success": False,
                        "error": "Ninguno de los handles indicados existe en el dibujo.",
                        "no_encontrados": no_encontrados,
                    }

                explotados = []
                no_explotados = []
                escapes_con_error = []

                for h in existentes:
                    cmd = (
                        f'(progn (command "_.undo" "_begin") '
                        f'(setq ss (ssadd)) (ssadd (handent "{h}") ss) '
                        f'(command "_.explode" ss "") '
                        f'(command "_.undo" "_end") (princ)) '
                    )
                    try:
                        doc.SendCommand(cmd)
                    except Exception as exc:
                        escapes_con_error.append({"handle": h, "error_sendcommand": str(exc)})
                        forzar_escape_civil3d(client)
                        no_explotados.append(h)
                        continue

                    time.sleep(0.4)
                    escape = forzar_escape_civil3d(client)
                    if not escape.get("success"):
                        escapes_con_error.append({"handle": h, "escape": escape})

                    ok = False
                    intentos = max(1, int(timeout_seg / 0.5))
                    for _ in range(intentos):
                        time.sleep(0.5)
                        try:
                            doc.HandleToObject(h)
                        except Exception:
                            ok = True
                            break

                    escape_cierre = forzar_escape_civil3d(client)
                    if not escape_cierre.get("success"):
                        escapes_con_error.append({"handle": h, "escape_cierre": escape_cierre})

                    if ok:
                        explotados.append(h)
                    else:
                        no_explotados.append(h)

                return {
                    "success": True,
                    "solicitados": len(handles),
                    "total_explotados": len(explotados),
                    "explotados": explotados,
                    "no_explotados": no_explotados,
                    "no_encontrados": no_encontrados,
                    "escapes_con_error": escapes_con_error,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="crear_circulo",
        description="Crea un circulo en el plano XY centrado en (x, y, z) con el radio indicado.",
    )
    async def crear_circulo(
        x: float,
        y: float,
        z: float,
        radio: float,
        capa: str = "0",
    ) -> dict[str, Any]:
        try:
            def _run():
                ms = client.model_space
                centro = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y, z]
                )
                obj = ms.AddCircle(centro, radio)
                obj.Layer = capa
                return {
                    "success": True,
                    "handle": obj.Handle,
                    "centro": [x, y, z],
                    "radio": radio,
                    "capa": capa,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="crear_punto",
        description=(
            "Crea un punto AutoCAD simple (AcDbPoint) en las coordenadas indicadas. "
            "LECCION: la capa debe existir ya (crear_capa antes) o falla con 'Clave no "
            "encontrada'. Ruta: Wiki/paginas/civil3d-com-comandos.md."
        ),
    )
    async def crear_punto(
        x: float,
        y: float,
        z: float = 0.0,
        capa: str = "0",
    ) -> dict[str, Any]:
        try:
            def _run():
                ms = client.model_space
                pt = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y, z]
                )
                obj = ms.AddPoint(pt)
                obj.Layer = capa
                return {
                    "success": True,
                    "handle": obj.Handle,
                    "coordenadas": [x, y, z],
                    "capa": capa,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="crear_puntos_multiples",
        description=(
            "Crea varios puntos AutoCAD simples (AcDbPoint) en una sola llamada a partir "
            "de una lista [x, y, z]. Un fallo en un punto no aborta el resto (se reporta "
            "en 'errores'). LECCION: la capa debe existir ya (crear_capa antes) o cada "
            "punto falla con 'Clave no encontrada'. Ruta: Wiki/paginas/civil3d-com-comandos.md."
        ),
    )
    async def crear_puntos_multiples(
        coordenadas: list[list[float]],
        capa: str = "0",
    ) -> dict[str, Any]:
        """
        Parameters
        ----------
        coordenadas : list[[x, y, z]]
            Lista de puntos a crear, cada uno como [x, y, z].
        capa : str
            Capa destino para todos los puntos creados (por defecto "0").
        """
        try:
            def _run():
                if not coordenadas:
                    return {"error": "coordenadas no puede estar vacio."}
                ms = client.model_space
                creados = []
                errores = []
                for i, c in enumerate(coordenadas):
                    if len(c) != 3:
                        errores.append({
                            "indice": i,
                            "error": f"cada punto debe tener 3 valores [x,y,z], recibido: {c}",
                        })
                        continue
                    try:
                        def _add_uno():
                            pt_var = win32com.client.VARIANT(
                                pythoncom.VT_ARRAY | pythoncom.VT_R8,
                                [float(c[0]), float(c[1]), float(c[2])],
                            )
                            obj = ms.AddPoint(pt_var)
                            obj.Layer = capa
                            return obj.Handle
                        creados.append(con_reintentos(_add_uno))
                    except Exception as exc:
                        errores.append({"indice": i, "coordenadas": c, "error": str(exc)})
                return {
                    "success": True,
                    "solicitados": len(coordenadas),
                    "creados": len(creados),
                    "handles": creados,
                    "capa": capa,
                    "errores": errores,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="crear_texto",
        description="Inserta un texto de una linea en el dibujo en las coordenadas indicadas.",
    )
    async def crear_texto(
        texto: str,
        x: float,
        y: float,
        z: float = 0.0,
        altura: float = 1.0,
        capa: str = "0",
    ) -> dict[str, Any]:
        try:
            def _run():
                ms = client.model_space
                pt = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8,
                    [x, y, z],
                )
                obj = ms.AddText(texto, pt, altura)
                obj.Layer = capa
                return {
                    "success": True,
                    "handle": obj.Handle,
                    "texto": texto,
                    "capa": capa,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="mover_a_capa",
        description=(
            "Mueve todos los objetos de una capa origen a una capa destino. "
            "Crea la capa destino si no existe."
        ),
    )
    async def mover_a_capa(capa_origen: str, capa_destino: str) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                ms = doc.ModelSpace
                nombres = [c.Name.lower() for c in doc.Layers]
                if capa_destino.lower() not in nombres:
                    doc.Layers.Add(capa_destino)
                movidos = 0
                for obj in ms:
                    if obj.Layer.lower() == capa_origen.lower():
                        obj.Layer = capa_destino
                        movidos += 1
                return {
                    "success": True,
                    "origen": capa_origen,
                    "destino": capa_destino,
                    "objetos_movidos": movidos,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="cambiar_capa_objetos",
        description="Cambia la capa de uno o varios objetos identificados por sus handles.",
    )
    async def cambiar_capa_objetos(
        handles: list[str],
        capa_destino: str,
    ) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                nombres = [c.Name.lower() for c in doc.Layers]
                if capa_destino.lower() not in nombres:
                    doc.Layers.Add(capa_destino)
                movidos = []
                errores = []
                for handle in handles:
                    try:
                        obj = doc.HandleToObject(handle)
                        obj.Layer = capa_destino
                        movidos.append(handle)
                    except Exception as e:
                        errores.append({"handle": handle, "error": str(e)})
                return {
                    "success": True,
                    "movidos": movidos,
                    "capa_destino": capa_destino,
                    "errores": errores,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="copiar_objeto",
        description="Copia un objeto (por handle) desplazado por dx, dy, dz.",
    )
    async def copiar_objeto(
        handle: str,
        dx: float,
        dy: float,
        dz: float = 0.0,
    ) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                obj = doc.HandleToObject(handle)
                pt_base = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8, [0.0, 0.0, 0.0]
                )
                pt_dest = win32com.client.VARIANT(
                    pythoncom.VT_ARRAY | pythoncom.VT_R8, [dx, dy, dz]
                )
                copia = obj.Copy()
                copia.Move(pt_base, pt_dest)
                return {
                    "success": True,
                    "handle_original": handle,
                    "handle_copia": copia.Handle,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}
