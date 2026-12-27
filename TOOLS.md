# Índice de herramientas

Inventario de herramientas del servidor y su estado: ✅ OK (confirmada por el usuario), ⏳ pendiente de probar, — sin estado registrado. Nada pasa a ✅ sin confirmación explícita. El detalle técnico y las lecciones completas están en el wiki (entrada: `Wiki/paginas/civil3d-mcp.md`).

## `src\civil3d_mcp\`

| Ruta | Descripción |
|---|---|
| `server.py` | Punto de entrada; registra todos los módulos de herramientas |
| `client.py` | Cliente COM de AutoCAD/Civil 3D y helpers `iter_com_collection`, `variant_out_double`, `con_reintentos`, `forzar_escape_civil3d` |

### `tools_alignments.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `list_alignments` | `()` | Lista todas las alineaciones del dibujo con nombre, longitud y PK inicial/final. | — |
| `coordenadas_en_pk` | `(nombre_alineacion, pk)` | Obtiene las coordenadas X,Y de una alineacion en un PK (estacionamiento) dado. | — |
| `pk_en_punto` | `(nombre_alineacion, x, y)` | Dado un punto X,Y, calcula el PK y el offset (signo segun el lado del eje) respecto a una alineacion. | ⏳ |
| `listar_perfiles` | `(nombre_alineacion)` | Lista los perfiles (rasantes) de una alineacion: nombre, tipo, estilo y rango de elevaciones/PK. | ⏳ |
| `info_perfil` | `(nombre_alineacion, nombre_perfil, pk=None)` | Informacion de un perfil de una alineacion: tipo, estilo, rango de elevaciones/PK y, si se indica pk, la elevacion en ese punto. | ⏳ |
| `verificar_valor_k` | `(longitud_m, diferencia_algebraica_pct, k_minimo)` | Calcula el valor K (longitud / diferencia algebraica de pendientes) de una curva vertical y lo compara con el k_minimo indicado (segun la normativa del proyecto; no hay tabla incorporada). | ⏳ |
| `punto_en_pk_offset` | `(nombre_alineacion, pk, offset=0.0)` | Calcula las coordenadas X,Y de un punto dado por PK y offset (positivo=derecha, negativo=izquierda segun el sentido de avance) respecto a una alineacion. | ⏳ |
| `verificar_perfil` | `(nombre_alineacion, nombre_perfil, pendiente_maxima_pct, intervalo_muestreo_m=10.0)` | Verifica la pendiente maxima de un perfil muestreando su elevacion cada intervalo_muestreo_m. | ⏳ |
| `verificar_alineacion` | `(nombre_alineacion, radio_minimo, longitud_minima_curva=None)` | Verifica que las curvas circulares de una alineacion cumplan un radio minimo y, opcionalmente, una longitud minima (valores segun la normativa del proyecto; no hay tabla incorporada). | ⏳ |
| `crear_alineacion_vacia` | `(nombre, estilo, estilo_etiquetas, capa='0')` | Crea una alineacion vacia (sin geometria) en AlignmentsSiteless. | ⏳ |
| `crear_alineacion_desde_polilinea` | `(nombre, handle_polilinea, estilo, estilo_etiquetas, capa='0', anadir_curvas_entre_tangentes=False, borrar_polilinea_original=False)` | Crea una alineacion a partir de una polilinea 2D existente (por handle), con sus tangentes y arcos. | ⏳ |
| `borrar_alineacion` | `(nombre)` | Borra una alineacion por nombre exacto. | ⏳ |
| `crear_perfil_superficie` | `(nombre_alineacion, nombre_perfil, nombre_superficie, estilo, tipo_perfil=1, capa='0', pk_inicio=None, pk_fin=None)` | Crea un perfil (rasante) para una alineacion muestreando las elevaciones de una superficie TIN existente. | ⏳ |
| `crear_perfil_diseno` | `(nombre_alineacion, nombre_perfil, estilo, tipo_perfil=2)` | Crea un perfil vacio (de diseno) para una alineacion, sin informacion de elevacion; la forma vertical se define despues anadiendo tramos con `anadir_tangente_perfil`. | ⏳ |
| `anadir_tangente_perfil` | `(nombre_alineacion, nombre_perfil, pk_inicio, elevacion_inicio, pk_fin, elevacion_fin)` | Anade una tangente fija a un perfil de diseno (creado con crear_perfil_diseno) entre dos puntos. | ⏳ |
| `anadir_curva_vertical_perfil` | `(nombre_alineacion, nombre_perfil, id_tangente_antes, id_tangente_despues, tipo_curva, longitud=None, valor_k=None, preferir_plano=False)` | Acuerda dos tangentes consecutivas de un perfil de diseno con una parabola simetrica, por longitud o por valor K. | ⏳ |
| `eliminar_perfil` | `(nombre_alineacion, nombre_perfil)` | Borra un perfil de una alineacion por nombre exacto. | ⏳ |

### `tools_asignar_z.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `asignar_z_desde_cogo` | `(capas=None, tolerancia=0.001, confirmar=False)` | Asigna a cada vertice de AcDbLine, AcDb3dPolyline y AcDbPolyline de las capas indicadas la Z del punto COGO mas cercano en XY dentro de 'tolerancia' (0.001 m por defecto); sin coincidencia, el vertice no cambia. Si un punto COGO no se puede leer (tras reintentos) devuelve error en vez de omitirlo (modificada 03/12/2026, pendiente de reiniciar y probar). | ⏳ |

### `tools_blocks.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `listar_bloques` | `()` | Lista todas las definiciones de bloque en el dibujo. | — |
| `insertar_bloque` | `(nombre, x, y, z=0.0, escala=1.0, rotacion_grados=0.0, capa='0')` | Inserta una referencia de bloque en el dibujo en las coordenadas indicadas. | — |

### `tools_cache.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `escanear_capa_a_db` | `(capa, incluir_vertices=True)` | Escanea todos los objetos de una capa de ModelSpace (sin limite de 100) a una BD SQLite local, una por dibujo. | ✅ |
| `consultar_db` | `(sql)` | Ejecuta una consulta SQL de SOLO LECTURA (SELECT) sobre la BD SQLite del dibujo activo (creada con escanear_capa_a_db). | ✅ |

### `tools_cogo.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `listar_puntos_cogo` | `()` | Lista los puntos COGO del dibujo (maximo 200). Devuelve `total`, `total_en_dibujo` y `omitidos`; reintenta lecturas COM fallidas. Si `omitidos`>0 la lista esta incompleta: repetir. (modificada 03/12/2026, dos correcciones; tras reiniciar, 6 lecturas seguidas completas: 138/138, omitidos 0; pendiente de tu confirmacion) | ⏳ |
| `crear_punto_cogo` | `(numero, norte, este, elevacion=0.0, descripcion='')` | Crea un punto COGO en el dibujo con numero, descripcion y coordenadas. | — |
| `importar_puntos_cogo` | `(ruta_archivo, formato)` | Importa puntos COGO desde un archivo de texto. | ⏳ |
| `exportar_puntos_cogo` | `(ruta_archivo, formato)` | Exporta todos los puntos COGO del dibujo a un archivo de texto. | ⏳ |
| `crear_puntos_cogo_multiples` | `(coordenadas)` | Crea varios puntos COGO en una sola llamada a partir de una lista [este, norte, elevacion]. | ⏳ |
| `listar_grupos_puntos` | `()` | Lista los grupos de puntos COGO del dibujo (Document.PointGroups). | ⏳ |
| `crear_grupo_puntos` | `(nombre, filtro_numeros='')` | Crea un grupo de puntos, opcionalmente filtrado por numero de punto (filtro_numeros, formato de la UI: '10-18' o '1,3,5-9'). | ⏳ |
| `eliminar_grupo_puntos` | `(nombre)` | Borra un grupo de puntos por nombre exacto (no borra los puntos que contiene). | ⏳ |

### `tools_cogo_calculo.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `inversa_cogo` | `(x1, y1, x2, y2)` | Calcula distancia y acimut entre dos puntos (X1,Y1) -> (X2,Y2). | ⏳ |
| `radiacion_cogo` | `(x, y, acimut_grados, distancia, z=None, pendiente_pct=None)` | Operacion COGO clasica 'radiacion': proyecta un punto desde (X,Y) dado un acimut y una distancia (con pendiente opcional para obtener tambien Z). | ⏳ |
| `poligonal_cogo` | `(x_inicio, y_inicio, tramos, cerrar=False)` | Resuelve una poligonal (traverse) a partir de un punto de arranque y una lista ordenada de tramos {acimut_grados, distancia}. | ⏳ |
| `resolver_curva` | `(radio=None, delta_grados=None, longitud=None, tangente=None, cuerda=None)` | Resuelve una curva circular horizontal a partir de 2 de sus 5 elementos (radio, delta_grados, longitud de arco, tangente, cuerda) y calcula los 3 restantes. | ⏳ |

### `tools_corridors.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `list_corridors` | `()` | Lista los corredores del dibujo con nombre, descripcion, baselines (alineacion y perfil), regiones y ensamblaje por region. | ⏳ |
| `listar_feature_lines_corredor` | `(nombre_corredor)` | Lista las feature lines generadas por un corredor a lo largo de su baseline principal (ej. borde de calzada, cuneta...), agrupadas por codigo, con las coordenadas XYZ de cada punto. | ⏳ |

### `tools_cotas.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `acotar_seccion` | `(handle_seccion, handle_bloque, capas_modelo, capa_destino='IA', tolerancia=0.02, longitud_directriz=0.5, decimales=3, altura_texto=0.2, vertices_seccion=None)` | Acota con MLeaders de nivel (Z real) un bloque de seccion generado desde un AcDbSection: interseca el plano de corte con las lineas y polilineas 3D de capas_modelo y crea un MLeader por punto (admite vistas especulares). | ✅ |
| `acotar_solidos_seccion` | `(handle_bloque, vertices_seccion, capa_solidos, elevacion, capa_destino='IA', tolerancia_rango=0.05, tolerancia_calibracion=0.02, longitud_directriz=0.35, decimales=3, altura_texto=0.15, dimensiones=['top', 'bottom'])` | Acota con MLeaders de nivel (top y bottom reales) los AcDb3dSolid (p.ej. vigas) que corta un tramo de seccion. | ✅ |
| `detectar_seccion` | `(capa_seccion, min_lineas=1)` | Dada una capa de seccion, localiza sus AcDbSection y AcDbBlockReference y propone capas_modelo candidatas para acotar_seccion/acotar_solidos_seccion (capas con AcDbLine o AcDb3dPolyline, ordenadas por recuento). | ⏳ |

### `tools_create.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `forzar_escape_civil3d` | `()` | Pulsa Escape real a nivel de Windows sobre la ventana de Civil 3D para liberar un comando colgado tras un SendCommand (p.ej. EXPLODE en 'Designe objeto:'). | ⏳ |
| `borrar_objeto` | `(handle)` | Borra un objeto del dibujo identificado por su handle. | — |
| `explotar_objeto` | `(handle, timeout_seg=8.0)` | Explota un objeto (por handle) via EXPLODE. | ⏳ |
| `explotar_por_handle` | `(handles, timeout_seg=8.0)` | Explota una lista de objetos (por handle) uno a uno, con un EXPLODE por handle. | ⏳ |
| `crear_circulo` | `(x, y, z, radio, capa='0')` | Crea un circulo en el plano XY centrado en (x, y, z) con el radio indicado. | — |
| `crear_punto` | `(x, y, z=0.0, capa='0')` | Crea un punto AutoCAD simple (AcDbPoint) en las coordenadas indicadas. | ✅ |
| `crear_puntos_multiples` | `(coordenadas, capa='0')` | Crea varios puntos AutoCAD simples (AcDbPoint) en una sola llamada a partir de una lista [x, y, z]. | ✅ |
| `crear_texto` | `(texto, x, y, z=0.0, altura=1.0, capa='0')` | Inserta un texto de una linea en el dibujo en las coordenadas indicadas. | — |
| `mover_a_capa` | `(capa_origen, capa_destino)` | Mueve todos los objetos de una capa origen a una capa destino. | — |
| `cambiar_capa_objetos` | `(handles, capa_destino)` | Cambia la capa de uno o varios objetos identificados por sus handles. | — |
| `copiar_objeto` | `(handle, dx, dy, dz=0.0)` | Copia un objeto (por handle) desplazado por dx, dy, dz. | — |

### `tools_drawing.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `info_dibujo` | `()` | Devuelve nombre, ruta y estado de modificacion del dibujo activo. | — |
| `listar_capas` | `()` | Lista todas las capas del dibujo con su estado (activa, congelada, bloqueada). | — |
| `contar_objetos` | `(capa='')` | Cuenta los objetos en ModelSpace, opcionalmente filtrados por capa. | ⏳ |
| `listar_objetos` | `(capa)` | Lista objetos de ModelSpace en una capa especifica (maximo 100). | ⏳ |

### `tools_files.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `guardar_dibujo` | `()` | Guarda el dibujo activo (equivalente a CTRL+S). | — |
| `guardar_como` | `(ruta)` | Guarda el dibujo activo con un nombre y ruta nuevos. | — |
| `purgar_dibujo` | `()` | Purga todos los elementos con nombre sin referencia (capas, bloques, tipos de linea, estilos...), sin dialogos. | ⏳ |
| `activar_dibujo` | `(nombre)` | Activa un documento DWG abierto por nombre parcial (p.ej. 'Drawing2'). | — |
| `listar_dibujos_abiertos` | `()` | Lista todos los documentos DWG actualmente abiertos en Civil 3D. | — |

### `tools_fotorreferencia.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `fotorreferencia` | `(margen_m=20.0, fuente='pnoa')` | Inserta una ortofoto georreferenciada (PNOA por defecto) que cubre la extension de los objetos del dibujo mas margen_m, en la capa '99 Ortofotos' (se crea si no existe). | ✅ |
| `foto_mejorada` | `(ruta_imagen_mejorada, capa_destino=CAPA_MEJORADA, capa_referencia=CAPA_ORTOFOTOS, handle_referencia='', tolerancia_aspecto=TOLERANCIA_ASPECTO_DEFECTO, margen_m=20.0, fuente='pnoa')` | Inserta una version mejorada externamente de una ortofoto de fotorreferencia en la misma posicion, en capa_destino ('98 Mejorada' por defecto); la original no se toca. | ✅ |
| `mejorar_ortofoto_local` | `(ruta_imagen_original, ruta_salida='', escala_final=ESCALA_FINAL_DEFECTO, modelo=MODELO_REALESRGAN_DEFECTO)` | Genera en local una version mejorada de una imagen de fotorreferencia (RealESRGAN x4 y reduccion a escala_final veces el tamano original; 2 por defecto, maximo 4). | ⏳ |

### `tools_geometria.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `obtener_bounding_box` | `(handle)` | Devuelve el bounding box (min/max X,Y,Z en WCS) de un objeto por handle. | ✅ |
| `encajar_bloque_en_superficie` | `(handle_bloque, nombre_superficie, holgura=0.0)` | Eleva un bloque (AcDbBlockReference) en Z, sin cambiar X/Y, hasta que su cara superior quede bajo una superficie TIN en el punto mas desfavorable de su huella real (respeta rotacion en planta y escala X/Y), menos la holgura indicada. | ✅ |

### `tools_hidrologia_calculo.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `estimar_escorrentia` | `(coeficiente_c, intensidad_mm_h, area_ha)` | Estima el caudal punta con el Metodo Racional Q = C*I*A/360 (Q en m3/s, C 0-1, I en mm/h, A en ha). | ⏳ |
| `tiempo_concentracion` | `(metodo, longitud_m, pendiente, curve_number=None)` | Calcula el tiempo de concentracion de una cuenca por el metodo indicado. | ⏳ |
| `generar_hidrograma` | `(area_km2, precipitacion_efectiva_mm, tiempo_pico_h)` | Genera un hidrograma unitario sintetico triangular SCS a partir del area de la cuenca, la precipitacion efectiva y el tiempo al pico: Qp[m3/s] = 0.208 * A[km2] * Q[mm] / Tp[h], base Tb = 2.67*Tp. | ⏳ |
| `dimensionar_cuenca_detencion` | `(caudal_entrada_m3s, caudal_salida_m3s, tiempo_concentracion_min)` | Estima el volumen de una cuenca de detencion dados el caudal punta de entrada y el caudal maximo de salida, con hidrograma de entrada triangular simetrico de base 2*Tc: Vs = Tc*(Qin-Qout)^2/Qin. | ⏳ |

### `tools_hidrologia_superficie.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `trazar_flujo` | `(nombre_superficie, x_inicio, y_inicio, paso_m=5.0, max_pasos=200)` | Traza la linea de flujo superficial desde un punto siguiendo la maxima pendiente descendente entre 8 vecinos (D8) hasta un sumidero local o hasta agotar max_pasos. | ⏳ |
| `punto_mas_bajo` | `(nombre_superficie, x_centro, y_centro, radio_m, resolucion_m=10.0)` | Busca el punto de menor elevacion dentro de un circulo (x_centro, y_centro, radio_m) sobre una superficie, muestreando una malla cuadrada de paso resolucion_m y descartando los puntos fuera del circulo o fuera de la superficie. | ⏳ |
| `delinear_cuenca` | `(nombre_superficie, x_salida, y_salida, x_min, y_min, x_max, y_max, resolucion_m=10.0, max_pasos_por_traza=60, tolerancia_llegada_m=None)` | Delineacion APROXIMADA de la cuenca vertiente a un punto de salida: para cada celda de una malla sobre el bounding box indicado traza el descenso D8 y la incluye si termina a menos de tolerancia_llegada_m de la salida. | ⏳ |
| `area_cuenca` | `(nombre_superficie, x_salida, y_salida, x_min, y_min, x_max, y_max, resolucion_m=10.0, max_pasos_por_traza=60, tolerancia_llegada_m=None)` | Como delinear_cuenca (mismo algoritmo y limites), pero solo devuelve el area aproximada (m2 y ha) y el numero de puntos contribuyentes. | ⏳ |

### `tools_historial.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `leer_historial_comandos` | `(n_lineas=20, marcar_tras_leer=True)` | Lee las ultimas n lineas del historial de la consola de Civil 3D (archivo .log de LOGFILEMODE); el log incluye comandos, salida y errores. | ✅ |
| `activar_historial_comandos` | `(activar=True)` | Activa o desactiva el registro en archivo del historial de comandos (LOGFILEMODE). | ✅ |

### `tools_layers.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `crear_capa` | `(nombre, color=7)` | Crea una nueva capa en el dibujo. | ✅ |
| `activar_capa` | `(nombre)` | Activa una capa (la hace la capa actual del dibujo). | ✅ |
| `congelar_capa` | `(nombre, congelar=True)` | Congela o descongela una capa. | ✅ |
| `bloquear_capa` | `(nombre, bloquear=True)` | Bloquea o desbloquea una capa. | ✅ |
| `eliminar_capa` | `(nombre)` | Elimina una capa vacia del dibujo. | ✅ |
| `eliminar_capas_vacias` | `()` | Elimina todas las capas sin objetos (excepto la '0' y la capa activa). | ✅ |
| `cambiar_color_capa` | `(nombre, color)` | Cambia el color ACI de una capa (1=rojo, 2=amarillo, 3=verde, 4=cyan, 5=azul, 6=magenta, 7=blanco). | ✅ |
| `activar_visibilidad_capa` | `(nombre, encender=True)` | Enciende o apaga una capa (LayerOn). | ✅ |
| `imprimir_capa` | `(nombre, imprimir=True)` | Activa o desactiva si una capa se imprime (Plottable), independientemente de su visibilidad. | ⏳ |
| `linea_capa` | `(nombre, linetype=None, lineweight=None)` | Cambia el tipo de linea y/o el grosor de una capa (al menos uno). | ⏳ |
| `renombrar_capa` | `(nombre_actual, nombre_nuevo)` | Renombra una capa. | ✅ |
| `get_geometria_handles` | `(handles)` | Devuelve la geometria real (coordenadas UTM) de objetos AutoCAD dado sus handles. | — |
| `auditar_capas` | `(patron_nombre=None, colores_permitidos=None, lineweights_permitidos=None)` | Audita las capas contra reglas que indica el llamante: patron de nombre (regex), colores ACI permitidos y lineweights permitidos (centesimas de mm, ver linea_capa). | ⏳ |
| `corregir_capas` | `(renombrar=None, color=None, lineweight=None)` | Corrige capas renombrando (mapa nombre_actual->nombre_nuevo), recoloreando o cambiando el lineweight. | ⏳ |

### `tools_lineas_muestreo.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `crear_lineas_muestreo` | `(nombre_alineacion, nombre_grupo, intervalo_m, ancho_izquierda=20.0, ancho_derecha=20.0, capa='0', nombre_superficie=None, pk_inicio=None, pk_fin=None)` | Crea un grupo de lineas de muestreo de Civil 3D sobre una alineacion, con una linea perpendicular cada intervalo_m metros, y opcionalmente le asocia una superficie. | ⏳ |

### `tools_lines.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `crear_linea` | `(x1, y1, z1, x2, y2, z2, capa='0')` | Crea una linea 3D entre dos puntos. | ✅ |
| `crear_polilinea` | `(puntos, capa='0', cerrada=False)` | Crea una polilinea 2D a partir de una lista de puntos [x1,y1, x2,y2, ...]. | ✅ |

### `tools_mesh.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `crear_malla_desde_triangulacion` | `(capa_origen, capa_destino)` | Convierte la triangulacion 3D de una capa en caras 3D (3DFace) via COM puro. | — |
| `crear_malla_desde_polilineas` | `(capa_origen, capa_destino)` | Convierte cada polilinea de una capa directamente en una o varias 3DFace, sin necesidad de triangulacion explicita por adyacencia. | — |

### `tools_perpendiculares.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `generar_perpendiculares` | `(handle_eje, capa_bordes, distancia_estaciones=5.0, umbral_pendiente=1.5, ventana_deteccion=3.0, pendiente_pct=2.0, capa_destino='IA', longitud_max_busqueda=40.0)` | Genera lineas 3D perpendiculares a un eje (AcDb3dPolyline con cota real) cada N metros y donde la pendiente longitudinal cambia mas de umbral_pendiente (deteccion por ventana). | ✅ |

### `tools_script.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `listar_scripts` | `()` | Lista todos los scripts .scr disponibles en la carpeta scripts/ del servidor MCP. | — |
| `ejecutar_script` | `(nombre_script)` | Ejecuta un script .scr de la carpeta scripts/ del MCP en Civil 3D. | — |
| `cargar_plugin_dll` | `(ruta_dll)` | Carga un plugin .NET (.dll) en Civil 3D via NETLOAD (FILEDIA=0). | — |

### `tools_sight_distance.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `distancia_visibilidad` | `(tipo, velocidad_kmh, coeficiente_rozamiento=None, pendiente=0.0, tiempo_reaccion_s=2.5)` | Calcula la distancia de visibilidad segun AASHTO (EEUU; en Espana aplica la 3.1-IC, con valores distintos: no asumir AASHTO sin confirmarlo). | ⏳ |

### `tools_solidos.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `solidificar_viga` | `(handles, altura=0.2, capa_destino=None, borrar_original=True)` | Convierte un perfil de viga en un AcDb3dSolid extruido `altura` m perpendicular al plano del perfil (vale para vigas inclinadas). | ✅ |

### `tools_surfaces.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `list_surfaces` | `()` | Lista todas las superficies TIN del dibujo con nombre, descripcion y estadisticas. | — |
| `elevacion_en_punto` | `(nombre_superficie, x, y)` | Obtiene la elevacion de una superficie TIN en las coordenadas X,Y dadas. | — |
| `definicion_superficie` | `(nombre_superficie)` | Lista los elementos que definen una superficie TIN: contornos, lineas de rotura, curvas de nivel, archivos DEM, grupos de puntos y figuras/puntos de topografia. | ⏳ |
| `verificar_superficie` | `(nombre_superficie, x_min, y_min, x_max, y_max, resolucion_m=10.0, umbral_anomalia_m=1.0)` | Detecta picos/simas evidentes en una superficie TIN: muestrea una malla regular en el bounding box indicado y marca los puntos cuya elevacion difiere del promedio de sus 4 vecinos mas que umbral_anomalia_m. | ⏳ |
| `crear_superficie` | `(nombre, filtro_numeros='', grupo_puntos_existente='', estilo='', capa='IA', descripcion='')` | Crea una superficie TIN nueva (capa 'IA' por defecto), opcionalmente con puntos COGO via un grupo nuevo filtrado por numero (filtro_numeros: '10-18' o '1,3,5-9') o un grupo existente. | ⏳ |

### `tools_taludes.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `calcular_geometria_talud` | `(nombre_superficie, x_inicio, y_inicio, z_inicio, acimut_grados, relacion_h_v, sentido, distancia_maxima_m=50.0, paso_busqueda_m=1.0)` | Calcula el punto de encuentro (catch point) entre un talud de pendiente constante y una superficie TIN, desde un punto conocido y en la direccion acimut_grados (desde el norte, sentido horario) con la relacion H:V dada. | ⏳ |

### `tools_textos.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `buscar_textos` | `(patron, capa='', regex=False)` | Busca entidades con texto (Text, MText, Attribute, MLeader...) cuyo TextString contenga un patron (sin distinguir mayusculas, o regex si regex=True). | ✅ |
| `seleccionar_objetos` | `(handles, activar=True)` | Selecciona visualmente (grips azules) una lista de objetos por handle. | ✅ |
| `seleccionar_por_filtro` | `(capa='', tipo='', color=0)` | Selecciona visualmente (grips azules) los objetos de ModelSpace que cumplan los filtros: capa (exacta, sin distinguir mayusculas), tipo (ObjectName, p.ej. 'AcDbLine') y color ACI (1-255). | ✅ |
| `borrar_por_filtro` | `(capa='', tipo='', color=0, confirmar=False)` | Borra de ModelSpace los objetos que cumplan los filtros: capa (exacta, sin distinguir mayusculas), tipo (ObjectName) y color ACI (1-255). | — |
| `ejecutar_lisp` | `(codigo)` | Ejecuta codigo AutoLISP arbitrario en Civil 3D via SendCommand, tal cual. | ✅ |

### `tools_view.py`

| Herramienta | Firma | Descripción | Estado |
|---|---|---|---|
| `zoom_extension` | `()` | Ajusta la vista a la extension de los objetos del dibujo. | ⏳ |
| `zoom` | `()` | Zoom Todo: muestra los limites del dibujo o la extension de los objetos, lo que sea mayor. | ⏳ |
| `zoom_escala` | `(escala)` | Aplica un zoom por factor relativo a la vista actual: >1 acerca, <1 aleja (2 dobla el zoom). | ⏳ |
| `zoom_previo` | `()` | Vuelve a la vista inmediatamente anterior. | ⏳ |
| `zoom_ventana` | `(x1, y1, x2, y2)` | Zoom a una ventana rectangular definida por dos esquinas en coordenadas del dibujo. | ⏳ |
| `zoom_centro` | `(x, y, alto_vista)` | Centra la vista en un punto con una altura de vista dada en unidades de dibujo (alto_vista pequeno = mas zoom). | ⏳ |
| `zoom_objeto` | `(handle, margen=0.15)` | Encuadra la vista sobre un objeto (por handle) con un margen porcentual. | ⏳ |
| `vista_planta` | `()` | Activa la vista en planta (vista superior, SCP universal). | ⏳ |
| `vista_isometrica_sw` | `()` | Activa la vista isometrica SW (suroeste). | ⏳ |
| `regenerar_vista` | `()` | Regenera la vista del dibujo (equivalente a REGEN). | ⏳ |

## `scripts\`

Scripts `.scr` ejecutables con `ejecutar_script`.

## `scripts\templates\`

Plantillas Python que se ejecutan contra Civil 3D vía COM sin pasar por el servidor (`GetActiveObject`, nunca `Dispatch`).

| Plantilla | Operación |
|---|---|
| `borrar_objeto_por_handle.py` | Borra un objeto del ModelSpace por handle |
| `crear_circulo.py` | Crea un círculo en la capa y posición indicadas |
| `cambiar_capa_objetos_por_handle.py` | Cambia la capa de uno o varios objetos por handle |
| `copiar_objeto_con_desplazamiento.py` | Copia un objeto desplazado dx/dy/dz |
| `crear_puntos_cogo_desde_lista.py` | Crea puntos COGO desde una lista `[Este, Norte, Elev]` |
| `borrar_puntos_cogo_por_numero.py` | Borra puntos COGO por número |
| `editar_vertices_polilinea.py` | Reemplaza los vértices de una polilínea 2D o 3D por handle |
| `analisis_conectividad_extremos.py` | Detecta extremos libres y pares conectados entre polilíneas |
| `acotar_bloque_seccion.py` | Acota con MLeaders de nivel un bloque de sección (incluye el LISP para volcar `Section.Vertices`) |
| `volcar_typelibs_civil3d.py` | Vuelca enums, coclases e interfaces de las typelib Aecc a `referencia\typelibs_civil3d_2021.json` (no abre Civil 3D) |
| `consultar_enum_com.py` | Valor de un enum y si una coclase es instanciable, desde el JSON de referencia |
| `consultar_firma_metodo_com.py` | Firma de los métodos COM que casen con un término (buscar por prefijo: los sobrecargados van numerados) |

## `referencia\`

| Ruta | Descripción |
|---|---|
| `typelibs_civil3d_2021.json` | Volcado de las type libraries Aecc de Civil 3D 2021; regenerable con `volcar_typelibs_civil3d.py` |
