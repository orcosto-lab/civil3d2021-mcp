from __future__ import annotations
import asyncio
import io
import logging
import math
import os
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

import pythoncom
from win32com.client import VARIANT
from mcp.server.fastmcp import FastMCP

from .client import Civil3DClient

log = logging.getLogger("civil3d_mcp.tools.fotorreferencia")

PNOA_WMS_URL = "https://www.ign.es/wms-inspire/pnoa-ma"
PNOA_LAYER = "OI.OrthoimageCoverage"
PNOA_RESOLUCION_M = 0.25
PNOA_MAX_PX = 4096

CAPA_ORTOFOTOS = "99 Ortofotos"
CAPA_MEJORADA = "98 Mejorada"

REALCE_RADIUS = 2
REALCE_PERCENT = 150
REALCE_THRESHOLD = 2

TOLERANCIA_ASPECTO_DEFECTO = 0.02

FILTROS_DIR = Path(__file__).resolve().parent.parent.parent / "Filtros"
REALESRGAN_EXE = FILTROS_DIR / "realesrgan" / "realesrgan-ncnn-vulkan.exe"
REALESRGAN_MODELS = FILTROS_DIR / "realesrgan" / "models"

MODELO_REALESRGAN_DEFECTO = "realesrgan-x4plus"
ESCALA_UPSCALE_NATIVA = 4
ESCALA_FINAL_DEFECTO = 2.0
TIMEOUT_REALESRGAN_S = 300


def _punto(x: float, y: float, z: float = 0.0) -> VARIANT:
    """Punto 3D como VARIANT para AddRaster (mismo helper que tools_view.py)."""
    return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [x, y, z])


def _descargar_imagen_pnoa(minx: float, miny: float, maxx: float, maxy: float) -> bytes:
    """
    Pide al WMS del IGN la ortofoto PNOA para un bbox en EPSG:25830 (metros).
    Resolucion fija a la nativa PNOA MA (0.25 m/pixel), sin sobremuestreo.
    """
    ancho_m = maxx - minx
    alto_m = maxy - miny
    width_px = max(1, min(PNOA_MAX_PX, round(ancho_m / PNOA_RESOLUCION_M)))
    height_px = max(1, min(PNOA_MAX_PX, round(alto_m / PNOA_RESOLUCION_M)))
    params = {
        "SERVICE": "WMS",
        "VERSION": "1.3.0",
        "REQUEST": "GetMap",
        "LAYERS": PNOA_LAYER,
        "STYLES": "",
        "CRS": "EPSG:25830",
        "BBOX": f"{minx},{miny},{maxx},{maxy}",
        "WIDTH": str(width_px),
        "HEIGHT": str(height_px),
        "FORMAT": "image/png",
    }
    url = PNOA_WMS_URL + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "civil3d-mcp/fotorreferencia"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def _descargar_imagen(bbox: tuple[float, float, float, float], fuente: str) -> bytes:
    """Punto unico de despacho por fuente. Anadir fuentes nuevas aqui."""
    fuente_norm = fuente.strip().lower()
    if fuente_norm == "pnoa":
        return _descargar_imagen_pnoa(*bbox)
    raise ValueError(f"Fuente de imagen no soportada: '{fuente}' (disponible: 'pnoa')")


def _realzar_nitidez(imagen_bytes: bytes):
    """Unsharp mask (Pillow). No anade resolucion real, solo refuerza bordes."""
    from PIL import Image, ImageFilter

    img = Image.open(io.BytesIO(imagen_bytes)).convert("RGB")
    return img.filter(
        ImageFilter.UnsharpMask(
            radius=REALCE_RADIUS, percent=REALCE_PERCENT, threshold=REALCE_THRESHOLD
        )
    )


def _dividir_en_teselas(
    minx: float, miny: float, maxx: float, maxy: float, max_lado_m: float
) -> list[tuple[float, float, float, float]]:
    """Trocea un bbox en una cuadricula de teselas, cada una <= max_lado_m de lado."""
    ancho = maxx - minx
    alto = maxy - miny
    ncols = max(1, math.ceil(ancho / max_lado_m))
    nfilas = max(1, math.ceil(alto / max_lado_m))
    lado_x = ancho / ncols
    lado_y = alto / nfilas
    teselas = []
    for j in range(nfilas):
        for i in range(ncols):
            tminx = minx + i * lado_x
            tmaxx = minx + (i + 1) * lado_x
            tminy = miny + j * lado_y
            tmaxy = miny + (j + 1) * lado_y
            teselas.append((tminx, tminy, tmaxx, tmaxy))
    return teselas


def _generar_fotorreferencia(doc, margen_m: float, fuente: str) -> dict[str, Any]:
    """
    Cuerpo real de la tool `fotorreferencia` (extraido para poder reutilizarlo desde
    `foto_mejorada` cuando no hay ninguna imagen todavia en capa_referencia).
    """
    try:
        doc.Application.ZoomExtents()
    except Exception:
        pass

    extmin = list(doc.GetVariable("EXTMIN"))
    extmax = list(doc.GetVariable("EXTMAX"))
    minx, miny = extmin[0] - margen_m, extmin[1] - margen_m
    maxx, maxy = extmax[0] + margen_m, extmax[1] + margen_m

    if maxx <= minx or maxy <= miny:
        return {
            "error": (
                "Extension del dibujo invalida o dibujo vacio "
                f"(EXTMIN={extmin}, EXTMAX={extmax})"
            )
        }

    max_lado_m = PNOA_MAX_PX * PNOA_RESOLUCION_M
    teselas = _dividir_en_teselas(minx, miny, maxx, maxy, max_lado_m)

    capa_existe = any(c.Name.lower() == CAPA_ORTOFOTOS.lower() for c in doc.Layers)
    if not capa_existe:
        doc.Layers.Add(CAPA_ORTOFOTOS)

    carpeta = os.path.dirname(doc.FullName) or "."
    base_nombre = os.path.splitext(os.path.basename(doc.FullName))[0]

    insertadas = []
    for idx, (tminx, tminy, tmaxx, tmaxy) in enumerate(teselas):
        try:
            imagen_bytes = _descargar_imagen((tminx, tminy, tmaxx, tmaxy), fuente)
            img = _realzar_nitidez(imagen_bytes)

            nombre_archivo = f"{base_nombre}_ortofoto_{idx + 1:02d}.png"
            ruta = os.path.join(carpeta, nombre_archivo)
            img.save(ruta)

            ancho_m = tmaxx - tminx
            raster = doc.ModelSpace.AddRaster(
                ruta, _punto(tminx, tminy, 0.0), ancho_m, 0.0
            )
            raster.Layer = CAPA_ORTOFOTOS

            insertadas.append({
                "tesela": idx + 1,
                "archivo": ruta,
                "handle": raster.Handle,
                "bbox": [tminx, tminy, tmaxx, tmaxy],
            })
        except Exception as e:
            insertadas.append({"tesela": idx + 1, "error": str(e)})

    try:
        doc.Regen(1)
    except Exception:
        pass

    return {
        "success": True,
        "fuente": fuente,
        "capa": CAPA_ORTOFOTOS,
        "margen_m": margen_m,
        "extension_pedida": [minx, miny, maxx, maxy],
        "total_teselas": len(teselas),
        "insertadas": insertadas,
    }


def _buscar_rasters_en_capa(doc, capa: str) -> list:
    """Devuelve todos los AcDbRasterImage de ModelSpace cuya capa coincide (case-insensitive)."""
    capa_norm = capa.strip().lower()
    encontrados = []
    for obj in doc.ModelSpace:
        try:
            if obj.ObjectName == "AcDbRasterImage" and obj.Layer.lower() == capa_norm:
                encontrados.append(obj)
        except Exception:
            pass
    return encontrados


def _mejorar_ortofoto_local_sync(
    ruta_imagen_original: str,
    ruta_salida: str,
    escala_final: float,
    modelo: str,
) -> dict[str, Any]:
    """
    Cuerpo real de `mejorar_ortofoto_local`. Sincrono a proposito (subprocess +
    PIL bloqueantes); la tool async lo lanza via asyncio.to_thread. No toca Civil 3D
    para nada - no usa run_com ni client.
    """
    from PIL import Image

    if not os.path.isfile(ruta_imagen_original):
        return {"error": f"No existe el archivo: {ruta_imagen_original}"}

    if not REALESRGAN_EXE.is_file():
        return {
            "error": (
                f"No se encuentra el ejecutable de RealESRGAN en '{REALESRGAN_EXE}'. "
                "Ver cabecera del modulo para de donde descargarlo."
            )
        }
    if not REALESRGAN_MODELS.is_dir():
        return {
            "error": (
                f"No se encuentra la carpeta de modelos en '{REALESRGAN_MODELS}'. Los "
                "modelos NO vienen en el release oficial (bug conocido, ver cabecera "
                "del modulo) - hay que sacarlos del release v0.2.5.0 del repo "
                "xinntao/Real-ESRGAN."
            )
        }

    if not (0 < escala_final <= ESCALA_UPSCALE_NATIVA):
        return {
            "error": (
                f"escala_final={escala_final} fuera de rango: debe ser > 0 y <= "
                f"{ESCALA_UPSCALE_NATIVA} (factor nativo del modelo x4plus; no se puede "
                "pedir mas resolucion final que la que produce el propio upscale)."
            )
        }

    carpeta = os.path.dirname(os.path.abspath(ruta_imagen_original))
    base_nombre = os.path.splitext(os.path.basename(ruta_imagen_original))[0]

    if not ruta_salida:
        ruta_salida = os.path.join(carpeta, f"{base_nombre}_mejorada_local.png")

    ruta_tmp_upscale = os.path.join(carpeta, f"{base_nombre}_tmp_realesrgan_x4.png")

    with Image.open(ruta_imagen_original) as img_orig:
        ancho_orig, alto_orig = img_orig.size

    comando = [
        str(REALESRGAN_EXE),
        "-i", os.path.abspath(ruta_imagen_original),
        "-o", ruta_tmp_upscale,
        "-m", str(REALESRGAN_MODELS),
        "-n", modelo,
        "-s", str(ESCALA_UPSCALE_NATIVA),
    ]

    try:
        resultado = subprocess.run(
            comando, capture_output=True, text=True, timeout=TIMEOUT_REALESRGAN_S
        )
    except subprocess.TimeoutExpired:
        return {
            "error": (
                f"RealESRGAN no termino en {TIMEOUT_REALESRGAN_S}s (imagen demasiado "
                "grande o GPU ocupada)."
            )
        }
    except OSError as e:
        return {"error": f"No se pudo ejecutar el .exe de RealESRGAN: {e}"}

    if resultado.returncode != 0 or not os.path.isfile(ruta_tmp_upscale):
        return {
            "error": (
                f"RealESRGAN termino con codigo {resultado.returncode} y no genero "
                f"salida valida. stderr: {resultado.stderr.strip()[:500]}"
            )
        }

    try:
        with Image.open(ruta_tmp_upscale) as img_upscale:
            ancho_final = max(1, round(ancho_orig * escala_final))
            alto_final = max(1, round(alto_orig * escala_final))
            img_final = img_upscale.resize((ancho_final, alto_final), Image.LANCZOS)
            img_final.save(ruta_salida, optimize=True)
    finally:
        try:
            os.remove(ruta_tmp_upscale)
        except OSError:
            pass

    return {
        "success": True,
        "ruta_salida": ruta_salida,
        "modelo": modelo,
        "dims_original_px": [ancho_orig, alto_orig],
        "dims_finales_px": [ancho_final, alto_final],
        "escala_final": escala_final,
        "peso_bytes": os.path.getsize(ruta_salida),
    }


def register(mcp: FastMCP, client: Civil3DClient, run_com: Callable) -> None:

    @mcp.tool(
        name="fotorreferencia",
        description=(
            "Inserta una ortofoto georreferenciada (PNOA por defecto) que cubre la "
            "extension de los objetos del dibujo mas margen_m, en la capa '99 Ortofotos' "
            "(se crea si no existe). Si supera una tesela WMS (1024x1024 m a 25 cm/px) la "
            "divide en varias imagenes. Aplica un realce de nitidez que no anade "
            "resolucion real: no usar para medicion ni trazado fino. Guarda los PNG junto "
            "al DWG como '<nombre_dwg>_ortofoto_NN.png'."
        ),
    )
    async def fotorreferencia(margen_m: float = 20.0, fuente: str = "pnoa") -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc
                return _generar_fotorreferencia(doc, margen_m, fuente)

            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="foto_mejorada",
        description=(
            "Inserta una version mejorada externamente de una ortofoto de fotorreferencia "
            "en la misma posicion, en capa_destino ('98 Mejorada' por defecto); la "
            "original no se toca. La posicion se lee del raster original en "
            "capa_referencia ('99 Ortofotos'); si no hay ninguno, lo regenera. Si hay "
            "varios, devuelve los candidatos y hay que repetir con handle_referencia. Si "
            "el aspect ratio difiere del original mas que tolerancia_aspecto (2%), no "
            "inserta y devuelve el detalle."
        ),
    )
    async def foto_mejorada(
        ruta_imagen_mejorada: str,
        capa_destino: str = CAPA_MEJORADA,
        capa_referencia: str = CAPA_ORTOFOTOS,
        handle_referencia: str = "",
        tolerancia_aspecto: float = TOLERANCIA_ASPECTO_DEFECTO,
        margen_m: float = 20.0,
        fuente: str = "pnoa",
    ) -> dict[str, Any]:
        try:
            def _run():
                doc = client.active_doc

                if not os.path.isfile(ruta_imagen_mejorada):
                    return {"error": f"No existe el archivo: {ruta_imagen_mejorada}"}

                raster_ref = None

                if handle_referencia:
                    try:
                        obj = doc.HandleToObject(handle_referencia)
                    except Exception as e:
                        return {
                            "error": f"No se pudo resolver handle_referencia '{handle_referencia}': {e}"
                        }
                    if obj.ObjectName != "AcDbRasterImage":
                        return {
                            "error": (
                                f"El handle '{handle_referencia}' no es una imagen raster "
                                f"(es {obj.ObjectName})"
                            )
                        }
                    raster_ref = obj
                else:
                    candidatos = _buscar_rasters_en_capa(doc, capa_referencia)

                    if len(candidatos) == 0:
                        if capa_referencia.strip().lower() == CAPA_ORTOFOTOS.lower():
                            resultado_regen = _generar_fotorreferencia(doc, margen_m, fuente)
                            if "error" in resultado_regen:
                                return {
                                    "error": (
                                        f"No habia ninguna imagen en la capa '{capa_referencia}' "
                                        "y la regeneracion automatica via fotorreferencia fallo: "
                                        f"{resultado_regen['error']}"
                                    )
                                }
                            candidatos = _buscar_rasters_en_capa(doc, capa_referencia)

                        if len(candidatos) == 0:
                            return {
                                "error": (
                                    f"No hay ninguna imagen en la capa '{capa_referencia}' y no "
                                    "se pudo generar automaticamente. Ejecuta 'fotorreferencia' "
                                    "manualmente primero."
                                )
                            }

                    if len(candidatos) > 1:
                        return {
                            "error": (
                                f"Hay {len(candidatos)} imagenes en la capa '{capa_referencia}'; "
                                "especifica cual es la referencia con el parametro "
                                "handle_referencia."
                            ),
                            "candidatos": [
                                {
                                    "handle": c.Handle,
                                    "ancho_px": c.Width,
                                    "alto_px": c.Height,
                                    "ancho_m": c.ImageWidth,
                                }
                                for c in candidatos
                            ],
                        }

                    raster_ref = candidatos[0]

                from PIL import Image

                with Image.open(ruta_imagen_mejorada) as img_nueva:
                    w_nueva, h_nueva = img_nueva.size

                w_ref, h_ref = raster_ref.Width, raster_ref.Height
                aspecto_ref = w_ref / h_ref
                aspecto_nueva = w_nueva / h_nueva
                diferencia_relativa = abs(aspecto_nueva - aspecto_ref) / aspecto_ref

                if diferencia_relativa > tolerancia_aspecto:
                    return {
                        "error": (
                            "La imagen mejorada no parece corresponder a la misma zona (o "
                            "cambio de relacion de aspecto): "
                            f"original={aspecto_ref:.4f} ({w_ref:.0f}x{h_ref:.0f} px) vs "
                            f"mejorada={aspecto_nueva:.4f} ({w_nueva}x{h_nueva} px), "
                            f"diferencia {diferencia_relativa * 100:.2f}% > tolerancia "
                            f"{tolerancia_aspecto * 100:.1f}%. No se ha insertado nada."
                        ),
                        "referencia_handle": raster_ref.Handle,
                    }

                bbox_min, bbox_max = raster_ref.GetBoundingBox()
                punto = _punto(bbox_min[0], bbox_min[1], 0.0)
                ancho_m = raster_ref.ImageWidth

                capa_existe = any(c.Name.lower() == capa_destino.lower() for c in doc.Layers)
                if not capa_existe:
                    doc.Layers.Add(capa_destino)

                raster_nuevo = doc.ModelSpace.AddRaster(
                    ruta_imagen_mejorada, punto, ancho_m, 0.0
                )
                raster_nuevo.Layer = capa_destino

                try:
                    doc.Regen(1)
                except Exception:
                    pass

                return {
                    "success": True,
                    "handle": raster_nuevo.Handle,
                    "capa": capa_destino,
                    "referencia_handle": raster_ref.Handle,
                    "referencia_capa": raster_ref.Layer,
                    "ancho_m": ancho_m,
                    "aspecto_original": aspecto_ref,
                    "aspecto_mejorada": aspecto_nueva,
                    "diferencia_relativa_pct": diferencia_relativa * 100,
                }

            return await run_com(_run)
        except Exception as exc:
            return {"error": str(exc)}

    @mcp.tool(
        name="mejorar_ortofoto_local",
        description=(
            "Genera en local una version mejorada de una imagen de fotorreferencia "
            "(RealESRGAN x4 y reduccion a escala_final veces el tamano original; 2 por "
            "defecto, maximo 4). Guarda el PNG junto al original (o en ruta_salida) sin "
            "tocar el dibujo; pasar la ruta devuelta a foto_mejorada. NO PROBADA."
        ),
    )
    async def mejorar_ortofoto_local(
        ruta_imagen_original: str,
        ruta_salida: str = "",
        escala_final: float = ESCALA_FINAL_DEFECTO,
        modelo: str = MODELO_REALESRGAN_DEFECTO,
    ) -> dict[str, Any]:
        try:
            return await asyncio.to_thread(
                _mejorar_ortofoto_local_sync,
                ruta_imagen_original,
                ruta_salida,
                escala_final,
                modelo,
            )
        except Exception as exc:
            return {"error": str(exc)}
