from __future__ import annotations
import json
import logging
import os
import re
import sqlite3
from typing import Any, Callable
from mcp.server.fastmcp import FastMCP
from .client import Civil3DClient, Civil3DError
from .tools_cache import _db_path_for

log = logging.getLogger("civil3d_mcp.tools.textos")

MAX_RESULTADOS = 200


def _coincide(texto: str, patron: str, es_regex: bool) -> bool:
    if es_regex:
        return re.search(patron, texto, re.IGNORECASE) is not None
    return patron.lower() in texto.lower()


def _buscar_en_cache(db_path: str, capa: str, patron: str, es_regex: bool):
    """Devuelve (resultados, timestamp_escaneo) o None si la capa no esta escaneada."""
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        cur = conn.execute(
            "SELECT timestamp FROM escaneos WHERE lower(capa) = lower(?)", (capa,)
        )
        fila = cur.fetchone()
        if not fila:
            return None
        timestamp = fila[0]
        cur = conn.execute(
            "SELECT handle, tipo, capa, texto, punto_insercion FROM entidades "
            "WHERE lower(capa) = lower(?) AND texto IS NOT NULL",
            (capa,),
        )
        resultados = []
        for handle, tipo, capa_obj, texto, pin in cur:
            if not _coincide(texto, patron, es_regex):
                continue
            resultados.append({
                "handle": handle,
                "tipo": tipo,
                "capa": capa_obj,
                "texto": texto,
                "punto_insercion": json.loads(pin) if pin else None,
            })
            if len(resultados) >= MAX_RESULTADOS:
                break
        return resultados, timestamp
    finally:
        conn.close()


def register(mcp: FastMCP, client: Civil3DClient, run_com: Callable) -> None:

    @mcp.tool(
        name="buscar_textos",
        description=(
            "Busca entidades con texto (Text, MText, Attribute, MLeader...) cuyo "
            "TextString contenga un patron (sin distinguir mayusculas, o regex si "
            "regex=True). Si la capa esta escaneada con escanear_capa_a_db, lee la cache; "
            "si no, escanea ModelSpace. Devuelve handle, tipo, capa, texto y punto de "
            "insercion (maximo 200)."
        ),
    )
    async def buscar_textos(patron: str, capa: str = "", regex: bool = False) -> dict[str, Any]:
        try:
            def _run():
                if regex:
                    try:
                        re.compile(patron)
                    except re.error as e:
                        return {"error": f"Regex invalida: {e}"}
                doc = client.active_doc
                if capa:
                    db_path = _db_path_for(doc)
                    if os.path.isfile(db_path):
                        try:
                            hit = _buscar_en_cache(db_path, capa, patron, regex)
                        except Exception as e:
                            log.warning(f"Cache fallo ({e}), usando COM directo")
                            hit = None
                        if hit is not None:
                            resultados, timestamp = hit
                            return {
                                "fuente": "cache",
                                "escaneado_en": timestamp,
                                "total": len(resultados),
                                "resultados": resultados,
                            }
                ms = doc.ModelSpace
                resultados = []
                for obj in ms:
                    try:
                        if capa and obj.Layer.lower() != capa.lower():
                            continue
                        texto = obj.TextString
                        if not texto or not _coincide(texto, patron, regex):
                            continue
                        info = {
                            "handle": obj.Handle,
                            "tipo": obj.ObjectName,
                            "capa": obj.Layer,
                            "texto": texto,
                        }
                        try:
                            info["punto_insercion"] = list(obj.InsertionPoint)
                        except Exception:
                            info["punto_insercion"] = None
                        resultados.append(info)
                        if len(resultados) >= MAX_RESULTADOS:
                            break
                    except Exception:
                        pass
                return {"fuente": "com", "total": len(resultados), "resultados": resultados}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="seleccionar_objetos",
        description=(
            "Selecciona visualmente (grips azules) una lista de objetos por handle. "
            "activar=False limpia la seleccion. La seleccion se pierde al hacer clic en el "
            "dibujo. No modifica capas ni colores."
        ),
    )
    async def seleccionar_objetos(handles: list[str], activar: bool = True) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                if not activar:
                    doc.SendCommand("(sssetfirst nil nil) ")
                    return {"accion": "quitar_resalte", "total_ok": 0, "ok": [], "fallos": []}
                ok = []
                fallos = []
                for h in handles:
                    try:
                        doc.HandleToObject(h)
                        ok.append(h)
                    except Exception as exc:
                        fallos.append({"handle": h, "error": str(exc)})
                if not ok:
                    return {"accion": "resaltar", "total_ok": 0, "ok": [], "fallos": fallos}
                lisp = "(ssadd)"
                for h in reversed(ok):
                    lisp = f'(ssadd (handent "{h}") {lisp})'
                doc.SendCommand(f"(sssetfirst nil {lisp}) ")
                return {
                    "accion": "resaltar",
                    "total_ok": len(ok),
                    "ok": ok,
                    "fallos": fallos,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="seleccionar_por_filtro",
        description=(
            "Selecciona visualmente (grips azules) los objetos de ModelSpace que cumplan "
            "los filtros: capa (exacta, sin distinguir mayusculas), tipo (ObjectName, "
            "p.ej. 'AcDbLine') y color ACI (1-255). Filtros acumulativos (AND), al menos "
            "uno obligatorio. Devuelve los handles seleccionados y el total."
        ),
    )
    async def seleccionar_por_filtro(
        capa: str = "",
        tipo: str = "",
        color: int = 0,
    ) -> dict[str, Any]:
        try:
            def _run():
                if not capa and not tipo and not color:
                    return {"error": "Especifica al menos un filtro: capa, tipo o color."}
                ms = client.model_space
                ok = []
                for obj in ms:
                    try:
                        if capa and obj.Layer.lower() != capa.lower():
                            continue
                        if tipo and obj.ObjectName.lower() != tipo.lower():
                            continue
                        if color:
                            try:
                                obj_color = int(obj.color)
                            except Exception:
                                continue
                            if obj_color != color:
                                continue
                        ok.append(obj.Handle)
                    except Exception:
                        pass
                if not ok:
                    return {"total": 0, "handles": [], "mensaje": "Ningun objeto coincide con los filtros."}
                lisp = "(ssadd)"
                for h in reversed(ok):
                    lisp = f'(ssadd (handent "{h}") {lisp})'
                client.active_doc.SendCommand(f"(sssetfirst nil {lisp}) ")
                return {
                    "total": len(ok),
                    "handles": ok,
                    "filtros": {
                        "capa": capa or None,
                        "tipo": tipo or None,
                        "color": color or None,
                    },
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="borrar_por_filtro",
        description=(
            "Borra de ModelSpace los objetos que cumplan los filtros: capa (exacta, sin "
            "distinguir mayusculas), tipo (ObjectName) y color ACI (1-255). Filtros "
            "acumulativos (AND), al menos uno obligatorio. LECCION: confirmar=False solo "
            "previsualiza; revisar el recuento y repetir con confirmar=True. Irreversible "
            "salvo Undo manual. Ruta: Wiki/paginas/civil3d-com-comandos.md."
        ),
    )
    async def borrar_por_filtro(
        capa: str = "",
        tipo: str = "",
        color: int = 0,
        confirmar: bool = False,
    ) -> dict[str, Any]:
        try:
            def _run():
                if not capa and not tipo and not color:
                    return {"error": "Especifica al menos un filtro: capa, tipo o color."}
                ms = client.model_space
                objetivos = []
                for obj in ms:
                    try:
                        if capa and obj.Layer.lower() != capa.lower():
                            continue
                        if tipo and obj.ObjectName.lower() != tipo.lower():
                            continue
                        if color:
                            try:
                                obj_color = int(obj.color)
                            except Exception:
                                continue
                            if obj_color != color:
                                continue
                        objetivos.append(obj)
                    except Exception:
                        pass
                filtros = {"capa": capa or None, "tipo": tipo or None, "color": color or None}
                if not objetivos:
                    return {"total": 0, "borrados": 0, "filtros": filtros,
                            "mensaje": "Ningun objeto coincide con los filtros."}
                por_tipo: dict[str, int] = {}
                for obj in objetivos:
                    try:
                        on = obj.ObjectName
                    except Exception:
                        on = "?"
                    por_tipo[on] = por_tipo.get(on, 0) + 1
                if not confirmar:
                    return {
                        "total": len(objetivos),
                        "borrados": 0,
                        "por_tipo": por_tipo,
                        "filtros": filtros,
                        "mensaje": "Vista previa (confirmar=False). Repetir con "
                                   "confirmar=True para borrar de verdad.",
                    }
                borrados, fallos = [], []
                for obj in objetivos:
                    try:
                        h = obj.Handle
                        obj.Delete()
                        borrados.append(h)
                    except Exception:
                        try:
                            fallos.append(obj.Handle)
                        except Exception:
                            fallos.append("?")
                return {
                    "total": len(objetivos),
                    "borrados": len(borrados),
                    "handles_borrados": borrados,
                    "fallos": fallos,
                    "por_tipo": por_tipo,
                    "filtros": filtros,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="ejecutar_lisp",
        description=(
            "Ejecuta codigo AutoLISP arbitrario en Civil 3D via SendCommand, tal cual. No "
            "devuelve el valor de retorno del LISP. LECCION: para polilineas 3D con cota "
            "usar _3DPOLY (no 3DPOL). Ruta: Wiki/paginas/civil3d-com-comandos.md. LECCION: va por SendCommand y puede fallar sin devolver error; "
            "verificar el resultado con leer_historial_comandos (si el registro esta "
            "desactivado, pedir autorizacion para activar_historial_comandos). Ruta: "
            "Wiki/paginas/civil3d-com-comandos.md."
        ),
    )
    async def ejecutar_lisp(codigo: str) -> dict[str, Any]:
        try:
            def _run():
                if not codigo or not codigo.strip():
                    return {"error": "El parametro codigo no puede estar vacio."}
                doc = client.active_doc
                cmd = codigo.strip()
                if not cmd.endswith(" "):
                    cmd += " "
                doc.SendCommand(cmd)
                return {
                    "enviado": codigo.strip(),
                    "nota": "SendCommand no devuelve el valor de retorno LISP. "
                            "Para capturar resultados usa escritura a fichero desde el propio LISP.",
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}
