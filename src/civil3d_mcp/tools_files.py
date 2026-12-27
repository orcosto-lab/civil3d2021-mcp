from __future__ import annotations
import logging
from typing import Any, Callable
from mcp.server.fastmcp import FastMCP
from .client import Civil3DClient

log = logging.getLogger("civil3d_mcp.tools.files")


def register(mcp: FastMCP, client: Civil3DClient, run_com: Callable) -> None:

    @mcp.tool(
        name="guardar_dibujo",
        description="Guarda el dibujo activo (equivalente a CTRL+S).",
    )
    async def guardar_dibujo() -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                doc.Save()
                return {"success": True, "archivo": doc.FullName}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="guardar_como",
        description="Guarda el dibujo activo con un nombre y ruta nuevos.",
    )
    async def guardar_como(ruta: str) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                doc.SaveAs(ruta)
                return {"success": True, "ruta": ruta}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="purgar_dibujo",
        description=(
            "Purga todos los elementos con nombre sin referencia (capas, bloques, tipos de "
            "linea, estilos...), sin dialogos. Equivale a PURGE > Todos. No borra nada en "
            "uso. LECCION: para purgar solo capas vacias protegiendo la capa activa y la "
            "'0', usar eliminar_capas_vacias. Ruta: Wiki/paginas/civil3d-com-comandos.md."
        ),
    )
    async def purgar_dibujo() -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                antes_capas = doc.Layers.Count
                antes_bloques = doc.Blocks.Count
                doc.PurgeAll()
                doc.PurgeAll()
                despues_capas = doc.Layers.Count
                despues_bloques = doc.Blocks.Count
                return {
                    "success": True,
                    "capas_eliminadas": antes_capas - despues_capas,
                    "bloques_eliminados": antes_bloques - despues_bloques,
                    "capas_restantes": despues_capas,
                    "bloques_restantes": despues_bloques,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="activar_dibujo",
        description=(
            "Activa un documento DWG abierto por nombre parcial (p.ej. 'Drawing2'). Si no "
            "lo encuentra, devuelve la lista de documentos abiertos."
        ),
    )
    async def activar_dibujo(nombre: str) -> dict[str, Any]:
        """
        Parameters
        ----------
        nombre : str
            Parte del nombre del documento a activar (sin distinguir mayusculas).
        """
        try:
            def _run():
                acad = client._get_acad()
                docs = acad.Documents
                nombres = []
                for doc in docs:
                    nombres.append(doc.Name)
                    if nombre.lower() in doc.Name.lower():
                        doc.Activate()
                        return {"success": True, "dibujo_activado": doc.Name}
                return {
                    "error": f"No encontrado '{nombre}'",
                    "documentos_abiertos": nombres,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="listar_dibujos_abiertos",
        description="Lista todos los documentos DWG actualmente abiertos en Civil 3D.",
    )
    async def listar_dibujos_abiertos() -> dict[str, Any]:
        try:
            def _run():
                acad = client._get_acad()
                docs = []
                for doc in acad.Documents:
                    docs.append({
                        "nombre": doc.Name,
                        "ruta": doc.FullName,
                        "activo": doc.Name == acad.ActiveDocument.Name,
                    })
                return {"total": len(docs), "documentos": docs}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}
