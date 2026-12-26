import os
import flet as ft
import asyncio
RUTA_ASSETS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets",
)
from datetime import timedelta, timezone

PALETA_CLARA = {
    "modo": "claro",
    "sidebar": "#1B2A3D",
    "fondo": "#F6F7F9",
    "tarjeta": "#FFFFFF",
    "input_bg": "#FFFFFF",
    "borde": "#D8DEE6",
    "primario": "#25547B",
    "primario_texto": "#FFFFFF",
    "texto": "#1B2A3D",
    "texto_suave": "#5A6878",
    "sidebar_texto": "#E2E8F0",
    "sidebar_suave": "#9FB0C4",
    "exito": "#2E7D32",
    "alerta": "#B26A00",
    "error": "#C62828",
}

PALETA_OSCURA = {
    "modo": "oscuro",
    "sidebar": "#142030",
    "fondo": "#1E2D42",
    "tarjeta": "#1B2A3D",
    "input_bg": "#111B29",
    "borde": "#2B3E56",
    "primario": "#3B82F6",
    "primario_texto": "#FFFFFF",
    "texto": "#E2E8F0",
    "texto_suave": "#94A3B8",
    "sidebar_texto": "#E2E8F0",
    "sidebar_suave": "#94A3B8",
    "exito": "#34D399",
    "alerta": "#FBBF24",
    "error": "#F87171",
}

def es_movil(page: ft.Page) -> bool:
    return (page.width or 1024) < 640

def ancho_adaptable(page: ft.Page, ancho_pc: int, margen: int = 48) -> int:
    disponible = int(page.width or ancho_pc) - margen
    return max(220, min(ancho_pc, disponible))

def obtener_modo_oscuro(page: ft.Page) -> bool:
    return bool(getattr(page, "_modo_oscuro_sp", False))

def obtener_paleta(page: ft.Page) -> dict:
    return PALETA_OSCURA if obtener_modo_oscuro(page) else PALETA_CLARA

def alternar_tema(page: ft.Page, al_cambiar=None):
    actual = obtener_modo_oscuro(page)
    setattr(page, "_modo_oscuro_sp", not actual)
    aplicar_tema_pagina(page)
    if al_cambiar:
        al_cambiar()
    else:
        page.update()

def aplicar_tema_pagina(page: ft.Page, titulo: str = "Fábrica de Suelas Perez"):
    paleta = obtener_paleta(page)
    oscuro = obtener_modo_oscuro(page)
    page.title = titulo
    page.theme_mode = ft.ThemeMode.DARK if oscuro else ft.ThemeMode.LIGHT
    page.bgcolor = paleta["fondo"]
    page.padding = 0
    page.on_resize = None
    page.theme = ft.Theme(
        color_scheme_seed=paleta["primario"],
        use_material3=True,
    )
def construir_logo(ancho: int = 96, alto: int = 64):
    ruta_logo = os.path.join(RUTA_ASSETS, "logo_blanco.png")
    if os.path.exists(ruta_logo):
        return ft.Image(
            src="logo_blanco.png",
            width=ancho,
            height=alto,
            fit=ft.BoxFit.CONTAIN,
        )
    return ft.Container(
        content=ft.Text(
            "P",
            size=int(alto * 0.62),
            weight=ft.FontWeight.BOLD,
            color="#E2E8F0",
        ),
        width=ancho,
        height=alto,
        alignment=ft.Alignment(0, 0),
        border=ft.Border.all(2, "#E2E8F0"),
        border_radius=14,
    )


def boton_cambiar_tema(page: ft.Page, al_cambiar=None, color_icono: str = None):
    paleta = obtener_paleta(page)
    oscuro = obtener_modo_oscuro(page)
    return ft.IconButton(
        icon=ft.Icons.LIGHT_MODE if oscuro else ft.Icons.DARK_MODE,
        icon_color=color_icono or paleta["texto"],
        tooltip="Cambiar a modo claro" if oscuro else "Cambiar a modo oscuro",
        on_click=lambda e: alternar_tema(page, al_cambiar),
    )

def mostrar_pantalla_carga(page: ft.Page, mensaje: str = "Cargando datos..."):
    aplicar_tema_pagina(page)
    paleta = obtener_paleta(page)
    movil = es_movil(page)
    color_acento = "#3B82F6" if obtener_modo_oscuro(page) else "#E2E8F0"
    ancho_barra = ancho_adaptable(page, 280, margen=64)

    page.clean()
    page.scroll = None
    page.add(
        ft.Container(
            expand=True,
            bgcolor=paleta["sidebar"],
            alignment=ft.Alignment(0, 0),
            padding=24,
            content=ft.Column(
                [
                    construir_logo(
                        ancho=130 if movil else 380,
                        alto=84 if movil else 245,
                    ),
                    ft.Text(
                        "FÁBRICA DE SUELAS PEREZ",
                        size=18 if movil else 22,
                        weight=ft.FontWeight.BOLD,
                        color=paleta["sidebar_texto"],
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(height=8),
                    ft.ProgressBar(
                        width=ancho_barra,
                        color=color_acento,
                        bgcolor="#2B3E56",
                    ),
                    ft.Text(
                        mensaje,
                        size=13,
                        color=paleta["sidebar_suave"],
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(height=6),
                    ft.Text(
                        "PLANTA 1 • COLOMBIA",
                        size=10,
                        weight=ft.FontWeight.W_600,
                        color=paleta["sidebar_suave"],
                    ),
                ],
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
            ),
        )
    )
    page.update()

async def navegar_con_carga(page: ft.Page, accion, *args, mensaje: str = "Cargando vista..."):
    mostrar_pantalla_carga(page, mensaje)
    await asyncio.sleep(0.05)

    clean_original = page.clean
    update_original = page.update
    pendientes = []

    def clean_en_memoria():
        pendientes.clear()

    def update_en_memoria(*u_args, **u_kwargs):
        pass

    add_original = page.add

    def add_en_memoria(*controles, **a_kwargs):
        pendientes.extend(controles)

    page.clean = clean_en_memoria
    page.add = add_en_memoria
    page.update = update_en_memoria
    try:
        await asyncio.to_thread(accion, *args)
    finally:
        page.clean = clean_original
        page.add = add_original
        page.update = update_original

    if pendientes:
        clean_original()
        add_original(*pendientes)
    update_original()
def construir_marco_con_sidebar(
    page: ft.Page,
    titulo_barra: str,
    contenido_central: ft.Control,
    acciones_barra: list = None,
    al_recargar=None,
    clave_activa: str = "",
    siempre_expandido: bool = False,
    al_volver_barra=None,
):
    paleta = obtener_paleta(page)
    movil = es_movil(page)
    ctx = getattr(page, "_contexto_shell", None)
    extras = acciones_barra if acciones_barra is not None else list()

    if not ctx:
        return contenido_central

    datos_usuario = ctx["datos_usuario"]
    al_cerrar_sesion = ctx["al_cerrar_sesion"]
    items_menu = ctx["items_menu"]
    _, nombre_usuario, rol_usuario, cargo_usuario = datos_usuario
    inicial_usr = (next(iter((nombre_usuario or "U").strip()), "U")).upper()

    if movil:
        filas_drawer = list()
        for clave_it, nombre_it, icono_it, fn_it in items_menu:
            activa = (clave_it == clave_activa)

            def seleccionar_movil(e, f=fn_it):
                panel_movil.visible = False
                fondo_oscuro_movil.visible = False
                f(e)

            filas_drawer.append(
                ft.Container(
                    bgcolor=paleta["primario"] if activa else None,
                    border_radius=8,
                    padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                    ink=True,
                    on_click=seleccionar_movil,
                    content=ft.Row(
                        [
                            ft.Icon(icono_it, size=19, color="#FFFFFF" if activa else paleta["sidebar_suave"]),
                            ft.Text(
                                nombre_it,
                                size=13,
                                color="#FFFFFF" if activa else paleta["sidebar_texto"],
                                expand=True,
                            ),
                        ],
                        spacing=10,
                    ),
                )
            )

        def alternar_menu_movil(e=None):
            nuevo = not panel_movil.visible
            panel_movil.visible = nuevo
            fondo_oscuro_movil.visible = nuevo
            page.update()

        fondo_oscuro_movil = ft.Container(
            left=0,
            right=0,
            top=0,
            bottom=0,
            bgcolor="#66000000",
            visible=False,
            on_click=alternar_menu_movil,
        )
        panel_movil = ft.Container(
            left=0,
            top=0,
            bottom=0,
            width=250,
            bgcolor=paleta["sidebar"],
            padding=14,
            visible=False,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            construir_logo(ancho=56, alto=36),
                            ft.Text("SUELAS PEREZ", size=14, weight=ft.FontWeight.BOLD, color=paleta["sidebar_texto"], expand=True),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_color=paleta["sidebar_suave"],
                                on_click=alternar_menu_movil,
                            ),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Divider(color="#2B3E56"),
                    ft.Column(filas_drawer, spacing=4, expand=True, scroll=ft.ScrollMode.AUTO),
                    ft.Divider(color="#2B3E56"),
                    ft.TextButton(
                        "Cerrar sesión",
                        icon=ft.Icons.LOGOUT,
                        on_click=al_cerrar_sesion,
                    ),
                ],
                expand=True,
                spacing=6,
            ),
        )

        btn_volver_movil = (
            [
                ft.IconButton(
                    icon=ft.Icons.ARROW_BACK,
                    icon_size=20,
                    icon_color=paleta["sidebar_texto"],
                    tooltip="Volver",
                    on_click=al_volver_barra,
                )
            ]
            if al_volver_barra
            else []
        )

        barra_movil = ft.Container(
            bgcolor=paleta["sidebar"],
            padding=ft.Padding.symmetric(horizontal=8, vertical=6),
            content=ft.Row(
                [
                    ft.IconButton(
                        icon=ft.Icons.MENU,
                        icon_color=paleta["sidebar_texto"],
                        tooltip="Menú",
                        on_click=alternar_menu_movil,
                    ),
                    *btn_volver_movil,
                    ft.Text(
                        titulo_barra,
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=paleta["sidebar_texto"],
                        expand=True,
                        no_wrap=True,
                    ),
                    ft.Row(
                        list(extras) + [boton_cambiar_tema(page, al_recargar, color_icono=paleta["sidebar_texto"])],
                        spacing=2,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=4,
            ),
        )
        base_movil = ft.Column(
            [barra_movil, contenido_central],
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        return ft.Stack([base_movil, fondo_oscuro_movil, panel_movil], expand=True)

    etiquetas_ocultables = list()
    filas_pc = list()
    color_hover_item = "#324E70"
    borde_hover_item = ft.Border.all(1, "#5B82B0")
    borde_sin_hover = ft.Border.all(1, "transparent")

    for clave_it, nombre_it, icono_it, fn_it in items_menu:
        activa = (clave_it == clave_activa)
        icono_ctrl = ft.Icon(
            icono_it,
            size=19,
            color="#FFFFFF" if activa else paleta["sidebar_suave"],
        )
        lbl_it = ft.Text(
            nombre_it,
            size=13,
            color="#FFFFFF" if activa else paleta["sidebar_texto"],
            weight=ft.FontWeight.W_600 if activa else None,
            visible=siempre_expandido,
            no_wrap=True,
            overflow=ft.TextOverflow.ELLIPSIS,
            expand=True,
        )
        etiquetas_ocultables.append(lbl_it)
        fila_item = ft.Container(
            bgcolor=paleta["primario"] if activa else None,
            border=borde_sin_hover,
            animate=ft.Animation(110, ft.AnimationCurve.EASE_OUT),
            border_radius=8,
            padding=ft.Padding.symmetric(horizontal=8, vertical=10),
            tooltip=nombre_it,
            on_click=fn_it,
            content=ft.Row(
                [icono_ctrl, lbl_it],
                spacing=10 if siempre_expandido else 0,
                alignment=ft.MainAxisAlignment.START if siempre_expandido else ft.MainAxisAlignment.CENTER,
            ),
        )
        if not activa:
            def al_hover_item(e, cont=fila_item, ic=icono_ctrl, tx=lbl_it):
                encima = (str(e.data).lower() == "true")
                cont.bgcolor = color_hover_item if encima else None
                cont.border = borde_hover_item if encima else borde_sin_hover
                ic.color = "#FFFFFF" if encima else paleta["sidebar_suave"]
                tx.color = "#FFFFFF" if encima else paleta["sidebar_texto"]
                cont.update()

            fila_item.on_hover = al_hover_item
        filas_pc.append(
            ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                content=fila_item,
            )
        )

    logo_sidebar = construir_logo(
        ancho=124 if siempre_expandido else 44,
        alto=76 if siempre_expandido else 32,
    )
    titulo_logo = ft.Text(
        "SUELAS PEREZ",
        size=14,
        weight=ft.FontWeight.BOLD,
        color=paleta["sidebar_texto"],
        text_align=ft.TextAlign.CENTER,
        visible=siempre_expandido,
        no_wrap=True,
    )
    info_usuario = ft.Column(
        [
            ft.Text(
                nombre_usuario,
                size=12,
                color=paleta["sidebar_texto"],
                weight=ft.FontWeight.W_600,
                no_wrap=True,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
            ft.Text(
                cargo_usuario or rol_usuario.upper(),
                size=10,
                color=paleta["sidebar_suave"],
                no_wrap=True,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
        ],
        expand=True,
        tight=True,
        spacing=0,
        visible=siempre_expandido,
    )
    btn_salir = ft.IconButton(
        icon=ft.Icons.LOGOUT,
        icon_color=paleta["sidebar_suave"],
        tooltip="Cerrar sesión",
        on_click=al_cerrar_sesion,
        visible=siempre_expandido,
    )
    fila_usuario = ft.Row(
        [
            ft.CircleAvatar(
                content=ft.Text(inicial_usr, size=12, color="#FFFFFF"),
                bgcolor=paleta["primario"],
                radius=15,
            ),
            info_usuario,
            btn_salir,
        ],
        spacing=8 if siempre_expandido else 0,
        alignment=ft.MainAxisAlignment.START if siempre_expandido else ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    sidebar = ft.Container(
        width=258 if siempre_expandido else 64,
        animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
        bgcolor=paleta["sidebar"],
        padding=ft.Padding.symmetric(horizontal=10 if siempre_expandido else 6, vertical=14),
        content=ft.Column(
            [
                ft.Container(
                    alignment=ft.Alignment(0, 0),
                    content=ft.Column(
                        [logo_sidebar, titulo_logo],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=4,
                    ),
                ),
                ft.Container(height=10),
                ft.Column(filas_pc, spacing=4, expand=True, scroll=ft.ScrollMode.AUTO),
                ft.Divider(color="#2B3E56"),
                fila_usuario,
            ],
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )

    if not siempre_expandido:
        def al_pasar_mouse(e):
            expandido = (str(e.data).lower() == "true")
            sidebar.width = 258 if expandido else 64
            sidebar.padding = ft.Padding.symmetric(horizontal=10 if expandido else 6, vertical=14)
            logo_sidebar.width = 124 if expandido else 44
            logo_sidebar.height = 76 if expandido else 32
            titulo_logo.visible = expandido
            info_usuario.visible = expandido
            btn_salir.visible = expandido
            fila_usuario.spacing = 8 if expandido else 0
            fila_usuario.alignment = (
                ft.MainAxisAlignment.START if expandido else ft.MainAxisAlignment.CENTER
            )
            for lbl in etiquetas_ocultables:
                lbl.visible = expandido
            for gd in filas_pc:
                fila_int = gd.content.content
                fila_int.spacing = 10 if expandido else 0
                fila_int.alignment = (
                    ft.MainAxisAlignment.START if expandido else ft.MainAxisAlignment.CENTER
                )
            sidebar.update()

        sidebar.on_hover = al_pasar_mouse
    barra_pc = ft.Container(
        bgcolor=paleta["tarjeta"],
        border=ft.Border.only(bottom=ft.BorderSide(1, paleta["borde"])),
        padding=ft.Padding.only(
            left=8 if al_volver_barra else 20,
            right=20,
            top=10,
            bottom=10,
        ),
        content=ft.Row(
            [
                ft.Row(
                    (
                        [
                            ft.IconButton(
                                icon=ft.Icons.ARROW_BACK,
                                icon_size=20,
                                width=32,
                                height=32,
                                padding=0,
                                icon_color=paleta["texto"],
                                tooltip="Volver",
                                on_click=al_volver_barra,
                            )
                        ]
                        if al_volver_barra
                        else []
                    )
                    + [
                        ft.Text(
                            titulo_barra,
                            size=17,
                            weight=ft.FontWeight.BOLD,
                            color=paleta["texto"],
                        )
                    ],
                    tight=True,
                    spacing=4,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    list(extras) + [boton_cambiar_tema(page, al_recargar)],
                    spacing=6,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    columna_der = ft.Column(
        [barra_pc, contenido_central],
        expand=True,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    if siempre_expandido:
        return ft.Row([sidebar, columna_der], expand=True, spacing=0)

    return ft.Stack(
        [
            ft.Container(left=64, right=0, top=0, bottom=0, content=columna_der),
            ft.Container(left=0, top=0, bottom=0, content=sidebar),
        ],
        expand=True,
    )
        
def envolver_modulo(
    page: ft.Page,
    titulo: str,
    al_volver,
    controles: list,
    acciones_extra: list = None,
    al_recargar=None,
    mostrar_volver: bool = False,
):
    aplicar_tema_pagina(page, f"{titulo} - Fábrica de Suelas PEREZ")
    setattr(page, "_vista_actual", "modulo")
   
    ruta_ico = os.path.join(RUTA_ASSETS, "icon.ico")
    if not page.web and os.path.exists(ruta_ico):
        page.window.icon = "icon.ico"

    paleta = obtener_paleta(page)
    movil = es_movil(page)
    extras = list(acciones_extra) if acciones_extra is not None else list()

    cuerpo = ft.Container(
        expand=True,
        bgcolor=paleta["fondo"],
        padding=ft.Padding.only(left=12 if movil else 20, right=12 if movil else 20, top=12, bottom=20),
        content=ft.Column(
            list(controles),
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=12,
        ),
    )

    page.clean()
    page.scroll = None
    vista_final = construir_marco_con_sidebar(
        page,
        titulo_barra=titulo,
        contenido_central=cuerpo,
        acciones_barra=extras,
        al_recargar=al_recargar,
        clave_activa=titulo,
        al_volver_barra=al_volver if mostrar_volver else None,
    )
    page.add(vista_final)
    if al_recargar is not None:
        estado_movil = {"valor": movil}

        def al_redimensionar(e):
            ahora_movil = es_movil(page)
            if ahora_movil != estado_movil["valor"]:
                estado_movil["valor"] = ahora_movil
                al_recargar()

        page.on_resize = al_redimensionar   
    page.update()
TITULOS_MOVIMIENTO = {
    "AÑADIR": "Entrada registrada",
    "QUITAR": "Salida registrada",
    "DAÑO": "Daño registrado",
    "REASIGNAR": "Saldo ajustado",
}

def mostrar_aviso_flotante(
    page: ft.Page,
    tipo_accion: str,
    detalle_referencia: str,
    es_stock_bajo: bool = False,
    duracion_seg: int = 10,
):
    paleta = obtener_paleta(page)
    oscuro = obtener_modo_oscuro(page)
    movil = es_movil(page)

    version = int(getattr(page, "_aviso_version_sp", 0)) + 1
    setattr(page, "_aviso_version_sp", version)

    previo = getattr(page, "_aviso_overlay_sp", None)
    if previo is not None and previo in page.overlay:
        page.overlay.remove(previo)

    titulo = TITULOS_MOVIMIENTO.get(tipo_accion, "Movimiento guardado")
    color_borde = "#34D399" if oscuro else "#047857"
    bg_icono = "#1E3A3A" if oscuro else "#ECFDF5"
    bg_pill_tipo = "#27374D" if oscuro else "#E5E9F0"
    color_pill_tipo = "#CBD5E1" if oscuro else "#334155"
    bg_pill_bajo = "#4A3516" if oscuro else "#FEF3C7"
    color_pill_bajo = "#FCD34D" if oscuro else "#92400E"

    fila_inferior = [
        ft.Text(
            detalle_referencia,
            size=12,
            color=paleta["texto_suave"],
            weight=ft.FontWeight.W_500,
        )
    ]
    if es_stock_bajo:
        fila_inferior.append(
            ft.Container(
                bgcolor=bg_pill_bajo,
                border_radius=10,
                padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                content=ft.Text(
                    "Stock bajo",
                    size=10,
                    color=color_pill_bajo,
                    weight=ft.FontWeight.W_600,
                ),
            )
        )

    cerrado = {"ok": False}

    async def ocultar_con_desvanecimiento():
        if cerrado["ok"]:
            return
        cerrado["ok"] = True
        tarjeta.opacity = 0
        page.update()
        await asyncio.sleep(0.38)
        if contenedor_flotante in page.overlay:
            page.overlay.remove(contenedor_flotante)
            page.update()

    async def temporizador_auto():
        await asyncio.sleep(duracion_seg)
        if getattr(page, "_aviso_version_sp", 0) == version:
            await ocultar_con_desvanecimiento()

    tarjeta = ft.Container(
        width=None if movil else 360,
        bgcolor=paleta["tarjeta"],
        border_radius=12,
        opacity=0,
        animate_opacity=ft.Animation(350, ft.AnimationCurve.EASE_OUT),
        border=ft.Border(
            left=ft.BorderSide(4, color_borde),
            bottom=ft.BorderSide(3, color_borde),
            top=ft.BorderSide(1, paleta["borde"]),
            right=ft.BorderSide(1, paleta["borde"]),
        ),
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        content=ft.Row(
            [
                ft.Container(
                    width=36,
                    height=36,
                    border_radius=10,
                    bgcolor=bg_icono,
                    alignment=ft.Alignment(0, 0),
                    content=ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=color_borde, size=20),
                ),
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Text(
                                    titulo,
                                    size=13,
                                    weight=ft.FontWeight.BOLD,
                                    color=paleta["texto"],
                                ),
                                ft.Container(
                                    bgcolor=bg_pill_tipo,
                                    border_radius=10,
                                    padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                                    content=ft.Text(
                                        tipo_accion,
                                        size=10,
                                        color=color_pill_tipo,
                                        weight=ft.FontWeight.W_600,
                                    ),
                                ),
                            ],
                            spacing=8,
                            wrap=True,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Row(
                            fila_inferior,
                            spacing=8,
                            wrap=True,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    ],
                    expand=True,
                    tight=True,
                    spacing=4,
                ),
                ft.IconButton(
                    icon=ft.Icons.CLOSE,
                    icon_size=16,
                    icon_color=paleta["texto_suave"],
                    tooltip="Cerrar",
                    on_click=lambda e: page.run_task(ocultar_con_desvanecimiento),
                ),
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    contenedor_flotante = ft.Container(
        right=14 if movil else 22,
        left=14 if movil else None,
        bottom=16 if movil else 22,
        content=tarjeta,
    )
    setattr(page, "_aviso_overlay_sp", contenedor_flotante)
    page.overlay.append(contenedor_flotante)
    page.update()

    async def mostrar_suave():
        await asyncio.sleep(0.02)
        tarjeta.opacity = 1
        page.update()

    page.run_task(mostrar_suave)
    page.run_task(temporizador_auto)

ZONA_COLOMBIA = timezone(timedelta(hours=-5))

def a_hora_colombia(fecha_dt):
    if fecha_dt is None:
        return None
    if fecha_dt.tzinfo is None:
        return fecha_dt - timedelta(hours=5)
    return fecha_dt.astimezone(ZONA_COLOMBIA)

def formatear_fecha_colombia(fecha_dt, formato: str = "%Y-%m-%d %H:%M") -> str:
    local = a_hora_colombia(fecha_dt)
    return local.strftime(formato) if local else "-"

def abrir_modal_adaptativo(
    page: ft.Page,
    titulo_control: ft.Control,
    cuerpo: ft.Control,
    texto_confirmar: str,
    al_confirmar,
    aviso_pie: ft.Control = None,
    texto_cancelar: str = "Cancelar",
    color_confirmar: str = None,
    title_padding=None,
    content_padding=None,
    actions_padding=None,
):
    paleta = obtener_paleta(page)
    movil = es_movil(page)
    bg_confirmar = color_confirmar or paleta["primario"]
    ref_modal = {"ctrl": None, "es_hoja": movil}

    def cerrar(ev=None):
        actual = ref_modal["ctrl"]
        if actual is None:
            return
        if ref_modal["es_hoja"]:
            if actual in page.overlay:
                page.overlay.remove(actual)
        else:
            actual.open = False
        page.update()

    if movil:
        controles_hoja = [
            ft.Row(
                [
                    ft.Container(
                        width=38,
                        height=4,
                        border_radius=2,
                        bgcolor=paleta["borde"],
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.Row(
                [
                    ft.Container(expand=True, content=titulo_control),
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        icon_size=18,
                        icon_color=paleta["texto_suave"],
                        tooltip="Cerrar",
                        on_click=cerrar,
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            cuerpo,
        ]
        if aviso_pie is not None:
            controles_hoja.append(aviso_pie)
        controles_hoja.append(
            ft.Row(
                [
                    ft.OutlinedButton(
                        texto_cancelar,
                        expand=True,
                        height=44,
                        on_click=cerrar,
                    ),
                    ft.Button(
                        texto_confirmar,
                        expand=True,
                        height=44,
                        on_click=al_confirmar,
                        bgcolor=bg_confirmar,
                        color="#FFFFFF",
                    ),
                ],
                spacing=10,
            )
        )
        panel_inferior = ft.Container(
            left=0,
            right=0,
            bottom=0,
            bgcolor=paleta["tarjeta"],
            border_radius=ft.BorderRadius.only(top_left=20, top_right=20),
            padding=ft.Padding.only(left=16, right=16, top=10, bottom=18),
            content=ft.Column(
                controles_hoja,
                tight=True,
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        )
        fondo_oscuro = ft.Container(
            left=0,
            right=0,
            top=0,
            bottom=0,
            bgcolor="#66000000",
            on_click=cerrar,
        )
        hoja = ft.Stack([fondo_oscuro, panel_inferior], expand=True)
        ref_modal["ctrl"] = hoja
        page.overlay.append(hoja)
        page.update()
        return cerrar

    fila_acciones = list()
    if aviso_pie is not None:
        fila_acciones.append(
            ft.Container(expand=True, alignment=ft.Alignment(-1, 0), content=aviso_pie)
        )
    fila_acciones.extend(
        [
            ft.TextButton(texto_cancelar, on_click=cerrar),
            ft.Button(
                texto_confirmar,
                on_click=al_confirmar,
                bgcolor=bg_confirmar,
                color="#FFFFFF",
            ),
        ]
    )
    dlg = ft.AlertDialog(
        modal=True,
        bgcolor=paleta["tarjeta"],
        shape=ft.RoundedRectangleBorder(radius=12),
        title_padding=title_padding or ft.Padding.only(left=18, right=10, top=14, bottom=4),
        content_padding=content_padding or ft.Padding.symmetric(horizontal=18, vertical=8),
        actions_padding=actions_padding or ft.Padding.only(left=18, right=18, top=6, bottom=14),
        title=ft.Row(
            [
                ft.Container(expand=True, content=titulo_control),
                ft.IconButton(
                    icon=ft.Icons.CLOSE,
                    icon_size=18,
                    icon_color=paleta["texto_suave"],
                    tooltip="Cerrar",
                    on_click=cerrar,
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        content=cuerpo,
        actions=[
            ft.Row(
                fila_acciones,
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        ],
    )
    ref_modal["ctrl"] = dlg
    if dlg not in page.overlay:
        page.overlay.append(dlg)
    dlg.open = True
    page.update()
    return cerrar
def crear_boton_accion(
    texto: str,
    icono,
    al_clic,
    paleta: dict,
    oscuro: bool,
    primario: bool = False,
    altura: int = 42,
    ancho: int = None,
):
    bg_normal = paleta["primario"] if primario else paleta["input_bg"]
    bg_hover = (
        "#4F94FF"
        if (primario and oscuro)
        else ("#326A99" if primario else ("#2A3E57" if oscuro else "#E8EFF6"))
    )
    borde_normal = ft.Border.all(1, paleta["primario"] if primario else paleta["borde"])
    borde_hover = ft.Border.all(1, "#93C5FD" if oscuro else paleta["primario"])
    color_txt = "#FFFFFF" if primario else paleta["texto"]

    contenido_fila = list()
    if icono is not None:
        contenido_fila.append(ft.Icon(icono, size=16, color=color_txt))
    contenido_fila.append(
        ft.Text(texto, size=13, weight=ft.FontWeight.W_600, color=color_txt, no_wrap=True)
    )

    cont = ft.Container(
        width=ancho,
        height=altura,
        alignment=ft.Alignment(0, 0),
        padding=ft.Padding.symmetric(horizontal=14),
        border_radius=10,
        bgcolor=bg_normal,
        border=borde_normal,
        animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
        content=ft.Row(
            contenido_fila,
            tight=True,
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    def al_hover(e):
        encima = str(e.data).lower() == "true"
        cont.bgcolor = bg_hover if encima else bg_normal
        cont.border = borde_hover if encima else borde_normal
        cont.update()

    cont.on_hover = al_hover
    return ft.GestureDetector(
        mouse_cursor=ft.MouseCursor.CLICK,
        on_tap=al_clic,
        content=cont,
    )


def crear_pill_error(
    page: ft.Page,
    paleta: dict,
    oscuro: bool,
    ancho: int = 176,
    duracion_seg: int = 4,
):
    bg = "#451A1A" if oscuro else "#FEF2F2"
    borde = "#991B1B" if oscuro else "#FECACA"
    fg = "#FCA5A5" if oscuro else "#B91C1C"

    estado = {"v": 0}
    txt = ft.Text(
        "",
        size=11,
        weight=ft.FontWeight.W_600,
        color=fg,
        no_wrap=True,
        overflow=ft.TextOverflow.ELLIPSIS,
        expand=True,
    )
    pill = ft.Container(
        width=ancho,
        height=30,
        opacity=0,
        animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
        bgcolor=bg,
        border=ft.Border.all(1, borde),
        border_radius=16,
        padding=ft.Padding.symmetric(horizontal=9),
        alignment=ft.Alignment(-1, 0),
        content=ft.Row(
            [
                ft.Icon(ft.Icons.ERROR_OUTLINE, size=14, color=fg),
                txt,
            ],
            spacing=5,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    def fijar(mensaje: str = ""):
        estado["v"] += 1
        version = estado["v"]
        limpio = (mensaje or "").strip()
        if not limpio:
            pill.opacity = 0
            return
        txt.value = limpio
        pill.opacity = 1

        async def ocultar_solo():
            await asyncio.sleep(duracion_seg)
            if estado["v"] == version:
                pill.opacity = 0
                try:
                    pill.update()
                except Exception:
                    pass

        page.run_task(ocultar_solo)

    return pill, fijar


def abrir_modal_confirmacion(
    page: ft.Page,
    titulo: str,
    spans: list,
    texto_confirmar: str,
    al_confirmar,
    peligroso: bool = True,
    texto_cancelar: str = "Cancelar",
):
    paleta = obtener_paleta(page)
    dlg = ft.AlertDialog(
        modal=True,
        bgcolor=paleta["tarjeta"],
        shape=ft.RoundedRectangleBorder(radius=12),
        title=ft.Text(
            titulo,
            size=16,
            weight=ft.FontWeight.BOLD,
            color=paleta["texto"],
        ),
        content=ft.Text(spans=spans, color=paleta["texto"]),
        actions=[
            ft.TextButton(texto_cancelar, on_click=lambda ev: cerrar()),
            ft.Button(
                texto_confirmar,
                on_click=lambda ev: (cerrar(), al_confirmar(ev)),
                bgcolor=paleta["error"] if peligroso else paleta["primario"],
                color="#FFFFFF",
            ),
        ],
    )

    def cerrar():
        dlg.open = False
        page.update()

    if dlg not in page.overlay:
        page.overlay.append(dlg)
    dlg.open = True
    page.update()
    return cerrar

def crear_tarjeta_movil_registro(
    paleta: dict,
    oscuro: bool,
    titulo: str,
    subtitulo: str,
    valor_derecha: str,
    fila_media: list = None,
    pie_texto: str = "",
    acciones_pie: list = None,
    destacado_ambar: bool = False,
):
    bg = (
        ("#2F2617" if oscuro else "#FFFBEB")
        if destacado_ambar
        else paleta["input_bg"]
    )
    borde = (
        ("#92400E" if oscuro else "#FCD34D")
        if destacado_ambar
        else paleta["borde"]
    )
    color_valor = (
        ("#FCD34D" if oscuro else "#92400E")
        if destacado_ambar
        else paleta["texto"]
    )

    lineas = [
        ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(
                            titulo,
                            size=14,
                            weight=ft.FontWeight.BOLD,
                            color=paleta["texto"],
                        ),
                        ft.Text(
                            subtitulo,
                            size=11,
                            color=paleta["texto_suave"],
                        ),
                    ],
                    tight=True,
                    spacing=1,
                    expand=True,
                ),
                ft.Text(
                    valor_derecha,
                    size=13,
                    weight=ft.FontWeight.BOLD,
                    color=color_valor,
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.START,
        )
    ]

    if fila_media:
        lineas.append(
            ft.Row(
                fila_media,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            )
        )

    if pie_texto or acciones_pie:
        controles_pie = [
            ft.Text(
                pie_texto,
                size=11,
                color=paleta["texto_suave"],
                expand=True,
            )
        ]
        if acciones_pie:
            controles_pie.append(ft.Row(acciones_pie, tight=True, spacing=0))
        lineas.append(ft.Divider(height=1, color=paleta["borde"]))
        lineas.append(
            ft.Row(
                controles_pie,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )

    return ft.Container(
        bgcolor=bg,
        border=ft.Border.all(1, borde),
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
        content=ft.Column(lineas, tight=True, spacing=7),
    )
