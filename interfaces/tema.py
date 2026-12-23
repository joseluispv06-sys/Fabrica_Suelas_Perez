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

    paleta = obtener_paleta(page)
    movil = es_movil(page)
    extras = acciones_extra if acciones_extra is not None else list()

    barra_superior = ft.Container(
        bgcolor=paleta["sidebar"],
        padding=ft.Padding.symmetric(horizontal=12 if movil else 20, vertical=10),
        content=ft.Row(
            [
                ft.Row(
                    [
                        ft.IconButton(
                            icon=ft.Icons.ARROW_BACK,
                            icon_color=paleta["sidebar_texto"],
                            tooltip="Volver",
                            on_click=al_volver,
                        ),
                        construir_logo(ancho=44, alto=28),
                        ft.Text(
                            titulo,
                            size=15 if movil else 18,
                            weight=ft.FontWeight.BOLD,
                            color=paleta["sidebar_texto"],
                        ),
                    ],
                    spacing=6,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    list(extras) + [boton_cambiar_tema(page, al_recargar, color_icono=paleta["sidebar_texto"])],
                    spacing=4,
                    wrap=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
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
    page.add(ft.Column([barra_superior, cuerpo], expand=True, spacing=0))
    page.update()

