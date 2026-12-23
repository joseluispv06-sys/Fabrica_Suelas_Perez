import asyncio
import traceback
import flet as ft
from modulos.paneles.resumen_panel import obtener_resumen_panel
from interfaces.tema import (
    aplicar_tema_pagina,
    obtener_paleta,
    es_movil,
    construir_logo,
    boton_cambiar_tema,
    envolver_modulo,
)

SECCIONES_ORDEN = (
    ("panel", "Panel", ft.Icons.DASHBOARD_OUTLINED),
    ("inventario", "Inventario", ft.Icons.INVENTORY_2_OUTLINED),
    ("pedidos", "Pedidos", ft.Icons.ASSIGNMENT_OUTLINED),
    ("produccion", "Producción", ft.Icons.SHOW_CHART),
    ("configuracion", "Configuración", ft.Icons.SETTINGS_OUTLINED),
)

def _color_estado(estado: str, paleta: dict) -> str:
    if estado == "COMPLETADO":
        return paleta["exito"]
    if estado == "EN PROCESO":
        return paleta["primario"]
    return paleta["alerta"]

def _tarjeta_indicador(titulo: str, valor: str, subtitulo: str, color_sub: str, paleta: dict, ancho=None):
    return ft.Container(
        width=ancho,
        expand=ancho is None,
        bgcolor=paleta["tarjeta"],
        border=ft.Border.all(1, paleta["borde"]),
        border_radius=12,
        padding=14,
        content=ft.Column(
            [
                ft.Text(titulo, size=12, color=paleta["texto_suave"]),
                ft.Text(valor, size=22, weight=ft.FontWeight.BOLD, color=paleta["texto"]),
                ft.Text(subtitulo, size=11, color=color_sub, weight=ft.FontWeight.W_500),
            ],
            tight=True,
            spacing=4,
        ),
    )

def _bloque_rendimiento(semana: list, paleta: dict):
    maximo = max((cant for _, cant in semana), default=0)
    tope = maximo if maximo > 0 else 1
    altura_max = 128
    barras = list()
    for dia_lbl, cant in semana:
        alto_barra = max(6, int((cant / tope) * altura_max)) if cant > 0 else 4
        barras.append(
            ft.Column(
                [
                    ft.Text(f"{cant:,}" if cant > 0 else "0", size=10, color=paleta["texto_suave"]),
                    ft.Container(
                        width=26,
                        height=alto_barra,
                        bgcolor=paleta["primario"] if cant > 0 else paleta["borde"],
                        border_radius=6,
                    ),
                    ft.Text(dia_lbl, size=11, color=paleta["texto_suave"]),
                ],
                alignment=ft.MainAxisAlignment.END,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=4,
            )
        )
    return ft.Container(
        bgcolor=paleta["tarjeta"],
        border=ft.Border.all(1, paleta["borde"]),
        border_radius=12,
        padding=16,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Text("RENDIMIENTO DE LÍNEAS", size=13, weight=ft.FontWeight.BOLD, color=paleta["texto"]),
                        ft.Text("Lun – Vie", size=11, color=paleta["texto_suave"]),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(
                    height=168,
                    alignment=ft.Alignment(0, 1),
                    content=ft.Row(
                        barras,
                        alignment=ft.MainAxisAlignment.SPACE_AROUND,
                        vertical_alignment=ft.CrossAxisAlignment.END,
                    ),
                ),
            ],
            tight=True,
            spacing=8,
        ),
    )
def mostrar_plantilla_panel(
    page: ft.Page,
    datos_usuario,
    al_cerrar_sesion,
    secciones: dict,
    accion_nuevo_pedido=None,
    contenido_config_extra=None,
    seccion_inicial: str = "panel",
    datos_resumen_inicial: dict = None,
):
    datos_resumen = datos_resumen_inicial if datos_resumen_inicial is not None else obtener_resumen_panel()
    aplicar_tema_pagina(page, "Fábrica de Suelas PEREZ")
    setattr(page, "_vista_actual", "panel")

    paleta = obtener_paleta(page)
    movil = es_movil(page)
    page.clean()
    page.scroll = None

    _, nombre_usuario, rol_usuario, cargo_usuario = datos_usuario
    inicial_usr = (next(iter((nombre_usuario or "U").strip()), "U")).upper()
    estado = {
        "seccion": seccion_inicial,
        "resumen": datos_resumen,
        "busqueda": "",
    }

    def redibujar():
        mostrar_plantilla_panel(
            page,
            datos_usuario,
            al_cerrar_sesion,
            secciones=secciones,
            accion_nuevo_pedido=accion_nuevo_pedido,
            contenido_config_extra=contenido_config_extra,
            seccion_inicial=estado["seccion"],
            datos_resumen_inicial=estado["resumen"],
        )

    def cambiar_seccion(clave: str):
        estado["seccion"] = clave
        redibujar()

    async def filtrar_ordenes(e):
        texto = (txt_buscar.value or "").strip()
        estado["busqueda"] = texto
        estado["resumen"] = await asyncio.to_thread(obtener_resumen_panel, texto)
        estado["seccion"] = "panel"
        redibujar()

    txt_buscar = ft.TextField(
        hint_text="Buscar referencias, órdenes o clientes...",
        value=estado["busqueda"],
        prefix_icon=ft.Icons.SEARCH,
        height=38,
        text_size=13,
        bgcolor=paleta["input_bg"],
        border_color=paleta["borde"],
        focused_border_color=paleta["primario"],
        color=paleta["texto"],
        border_radius=8,
        expand=not movil,
        on_submit=filtrar_ordenes,
    )

    def construir_cuerpo_resumen():
        res = estado["resumen"]
        ancho_kpi = 152 if movil else None
        tarjetas_kpi = [
            _tarjeta_indicador("Producción Hoy", f"{res['produccion_hoy']:,} pares", "Ingresados en planta", paleta["exito"], paleta, None),
            _tarjeta_indicador("Pedidos Activos", f"{res['pedidos_activos']} órdenes", "Pendientes / en proceso", paleta["primario"], paleta, None),
            _tarjeta_indicador("Inventario Disponible", f"{res['inventario_pares']:,} pares", "Stock total en bodega", paleta["texto_suave"], paleta, None),
            _tarjeta_indicador("Por Facturar", f"{res['pendientes_facturar']} órdenes", "Completadas sin factura", paleta["alerta"], paleta, None),
        ]
        t1, t2, t3, t4 = tarjetas_kpi
        fila_kpis = (
            ft.Column(
                [
                    ft.Row([t1, t2], spacing=10),
                    ft.Row([t3, t4], spacing=10),
                ],
                spacing=10,
            )
            if movil
            else ft.Row(tarjetas_kpi, spacing=12)
        )

        filas_tabla = list()
        for ref_o, talla_o, col_o, cant_o, est_o, _ in res["ordenes_recientes"]:
            color_badge = _color_estado(est_o, paleta)
            filas_tabla.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(ref_o), color=paleta["texto"], weight=ft.FontWeight.W_600)),
                        ft.DataCell(ft.Text(str(talla_o), color=paleta["texto"])),
                        ft.DataCell(ft.Text(str(col_o), color=paleta["texto"])),
                        ft.DataCell(ft.Text(f"{int(cant_o):,} pares", color=paleta["texto"])),
                        ft.DataCell(
                            ft.Container(
                                bgcolor=color_badge,
                                border_radius=12,
                                padding=ft.Padding.symmetric(horizontal=10, vertical=3),
                                content=ft.Text(est_o, size=11, color="#FFFFFF", weight=ft.FontWeight.W_600),
                            )
                        ),
                    ]
                )
            )

        if filas_tabla:
            contenido_tabla = ft.Row(
                [
                    ft.DataTable(
                        heading_text_style=ft.TextStyle(color=paleta["texto_suave"], size=12, weight=ft.FontWeight.W_600),
                        columns=[
                            ft.DataColumn(ft.Text("Referencia")),
                            ft.DataColumn(ft.Text("Talla")),
                            ft.DataColumn(ft.Text("Color")),
                            ft.DataColumn(ft.Text("Cantidad")),
                            ft.DataColumn(ft.Text("Estado")),
                        ],
                        rows=filas_tabla,
                    )
                ],
                scroll=ft.ScrollMode.AUTO,
            )
        else:
            contenido_tabla = ft.Text(
                "Sin órdenes recientes para mostrar.",
                size=13,
                color=paleta["texto_suave"],
            )

        bloque_tabla = ft.Container(
            bgcolor=paleta["tarjeta"],
            border=ft.Border.all(1, paleta["borde"]),
            border_radius=12,
            padding=16,
            content=ft.Column(
                [
                    ft.Text("ÓRDENES Y REFERENCIAS RECIENTES", size=13, weight=ft.FontWeight.BOLD, color=paleta["texto"]),
                    contenido_tabla,
                ],
                tight=True,
                spacing=10,
            ),
        )
        bloque_grafica = _bloque_rendimiento(res["rendimiento_semana"], paleta)

        if movil:
            return ft.Column([txt_buscar, fila_kpis, bloque_tabla, bloque_grafica], spacing=12)
        return ft.Column(
            [
                fila_kpis,
                ft.Row(
                    [
                        ft.Container(expand=6, content=bloque_tabla),
                        ft.Container(expand=4, content=bloque_grafica),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
            ],
            spacing=14,
        )
    def mostrar_error_modulo(nom_mod: str, err: Exception):
        detalle = "".join(traceback.format_exception_only(type(err), err)).strip()
        traza = traceback.format_exc()
        envolver_modulo(
            page,
            f"Error en {nom_mod}",
            lambda ev=None: cambiar_seccion("panel"),
            [
                ft.Text(
                    f"No se pudo abrir '{nom_mod}':",
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color=paleta["error"],
                ),
                ft.Text(detalle, size=13, selectable=True, color=paleta["texto"]),
                ft.Container(
                    bgcolor=paleta["tarjeta"],
                    border=ft.Border.all(1, paleta["borde"]),
                    border_radius=8,
                    padding=12,
                    content=ft.Text(traza, size=11, selectable=True, color=paleta["texto_suave"]),
                ),
            ],
        )

    items_menu = [
        ("panel", "Panel", ft.Icons.DASHBOARD_OUTLINED, lambda e: cambiar_seccion("panel")),
    ]
    for clave_s, _, _ in SECCIONES_ORDEN:
        if clave_s == "panel":
            continue
        for titulo_acc, _, icono_acc, fn_acc in secciones.get(clave_s, list()):
            def abrir_item(e, accion=fn_acc, nom_mod=titulo_acc):
                try:
                    accion(e)
                except Exception as err:
                    mostrar_error_modulo(nom_mod, err)
            items_menu.append((titulo_acc, titulo_acc, icono_acc, abrir_item))

    if contenido_config_extra is not None:
        items_menu.append(
            ("consola_dev", "Consola Técnica", ft.Icons.TUNE, lambda e: cambiar_seccion("consola_dev"))
        )

    setattr(
        page,
        "_contexto_shell",
        {
            "datos_usuario": datos_usuario,
            "al_cerrar_sesion": al_cerrar_sesion,
            "items_menu": items_menu,
        },
    )

    def abrir_nuevo_pedido_seguro(e):
        if accion_nuevo_pedido is None:
            return
        try:
            accion_nuevo_pedido(e)
        except Exception as err:
            mostrar_error_modulo("Nuevo Pedido", err)

    cuerpo_actual = (
        contenido_config_extra
        if (estado["seccion"] == "consola_dev" and contenido_config_extra is not None)
        else construir_cuerpo_resumen()
    )

    contenido_central = ft.Container(
        expand=True,
        bgcolor=paleta["fondo"],
        padding=14 if movil else 20,
        content=ft.Column(
            [cuerpo_actual],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=14,
        ),
    )

    acciones_top = list()
    if not movil:
        acciones_top.append(ft.Container(width=250, content=txt_buscar))
    if accion_nuevo_pedido is not None:
        if movil:
            acciones_top.append(
                ft.IconButton(
                    icon=ft.Icons.ADD_BOX,
                    icon_color=paleta["sidebar_texto"],
                    tooltip="Nuevo Pedido",
                    on_click=abrir_nuevo_pedido_seguro,
                )
            )
        else:
            acciones_top.append(
                ft.Button(
                    "+ Nuevo Pedido",
                    on_click=abrir_nuevo_pedido_seguro,
                    bgcolor=paleta["primario"],
                    color=paleta["primario_texto"],
                    height=36,
                )
            )

    from interfaces.tema import construir_marco_con_sidebar
    page.add(
        construir_marco_con_sidebar(
            page,
            titulo_barra="Consola Técnica" if estado["seccion"] == "consola_dev" else "Resumen de Producción",
            contenido_central=contenido_central,
            acciones_barra=acciones_top,
            al_recargar=redibujar,
            clave_activa=estado["seccion"],
            siempre_expandido=True,
        )
    )

    estado_layout = {"movil": movil}

    def al_redimensionar(e):
        if getattr(page, "_vista_actual", "") != "panel":
            return
        ahora_movil = es_movil(page)
        if ahora_movil != estado_layout["movil"]:
            estado_layout["movil"] = ahora_movil
            redibujar()

    page.on_resize = al_redimensionar
    page.update()
