from __future__ import annotations
import logging
import time
from typing import Any, Callable
from mcp.server.fastmcp import FastMCP
from .client import Civil3DClient

log = logging.getLogger("civil3d_mcp.tools.lines")


def register(mcp: FastMCP, client: Civil3DClient, run_com: Callable) -> None:

    @mcp.tool(
        name="crear_linea",
        description=(
            "Crea una linea 3D entre dos puntos. Coordenadas en el SRC del dibujo (UTM o "
            "locales). LECCION: el objeto puede caer en capa 0; verificar tras crear y "
            "reasignar con cambiar_capa_objetos. Ruta: Wiki/paginas/civil3d-com-comandos.md. LECCION: va por SendCommand y puede fallar sin devolver "
            "error; verificar el resultado con leer_historial_comandos (si el registro "
            "esta desactivado, pedir autorizacion para activar_historial_comandos). Ruta: "
            "Wiki/paginas/civil3d-com-comandos.md."
        ),
    )
    async def crear_linea(
        x1: float, y1: float, z1: float,
        x2: float, y2: float, z2: float,
        capa: str = "0",
    ) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                cmd = (
                    f"_CLAYER\n{capa}\n"
                    f"_LINE\n{x1},{y1},{z1}\n{x2},{y2},{z2}\n\n"
                )
                doc.SendCommand(cmd)
                time.sleep(0.3)
                return {"success": True, "capa": capa,
                        "p1": [x1, y1, z1], "p2": [x2, y2, z2]}
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="crear_polilinea",
        description=(
            "Crea una polilinea 2D a partir de una lista de puntos [x1,y1, x2,y2, ...]. "
            "LECCION: solo 2D; para polilineas 3D con cota usar _3DPOLY (no 3DPOL) via "
            "ejecutar_lisp o script .scr. Ruta: Wiki/paginas/civil3d-com-comandos.md. LECCION: el objeto puede caer en capa 0; verificar tras "
            "crear y reasignar con cambiar_capa_objetos. Ruta: Wiki/paginas/civil3d-com-comandos.md. LECCION: va por SendCommand y puede fallar sin "
            "devolver error; verificar el resultado con leer_historial_comandos (si el "
            "registro esta desactivado, pedir autorizacion para "
            "activar_historial_comandos). Ruta: Wiki/paginas/civil3d-com-comandos.md."
        ),
    )
    async def crear_polilinea(
        puntos: list[float],
        capa: str = "0",
        cerrada: bool = False,
    ) -> dict[str, Any]:
        """
        Parameters
        ----------
        puntos : list[float]
            Lista plana: [x1, y1, x2, y2, ...]. Minimo 4 valores (2 puntos).
        capa : str
            Capa destino.
        cerrada : bool
            Si True, cierra la polilinea.
        """
        try:
            def _run():
                if len(puntos) < 4 or len(puntos) % 2 != 0:
                    return {"error": "Minimo 2 puntos (4 valores x,y)"}
                doc = client.active_doc
                cmd = f"_CLAYER\n{capa}\n_PLINE\n"
                for i in range(0, len(puntos), 2):
                    cmd += f"{puntos[i]},{puntos[i+1]}\n"
                cmd += "C\n" if cerrada else "\n"
                doc.SendCommand(cmd)
                time.sleep(0.3)
                return {
                    "success": True,
                    "capa": capa,
                    "cerrada": cerrada,
                    "num_vertices": len(puntos) // 2,
                }
            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}
