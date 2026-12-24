import os
import flet as ft
import asyncio
RUTA_ASSETS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets",
)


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
        padding=ft.Padding.symmetric(horizontal=20, vertical=10),
        content=ft.Row(
            [
                ft.Text(titulo_barra, size=17, weight=ft.FontWeight.BOLD, color=paleta["texto"]),
                ft.Row(
                    list(extras) + [boton_cambiar_tema(page, al_recargar)],
                    spacing=6,
                    wrap=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            wrap=True,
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
):
    aplicar_tema_pagina(page, f"{titulo} - Fábrica de Suelas PEREZ")
    setattr(page, "_vista_actual", "modulo")
   
    ruta_ico = os.path.join(RUTA_ASSETS, "icon.ico")
    if not page.web and os.path.exists(ruta_ico):
        page.window.icon = "icon.ico"

    paleta = obtener_paleta(page)
    movil = es_movil(page)
    extras = list(acciones_extra) if acciones_extra is not None else list()
    extras.insert(
        0,
        ft.IconButton(
            icon=ft.Icons.ARROW_BACK,
            icon_color=paleta["sidebar_texto"] if movil else paleta["texto"],
            tooltip="Volver",
            on_click=al_volver,
        ),       
    )

    cuerpo = ft.Container(
        expand=True,
        bgcolor=paleta["fondo"],
        padding=12 if movil else 20,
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
    )
    page.add(vista_final)
    page.update()
