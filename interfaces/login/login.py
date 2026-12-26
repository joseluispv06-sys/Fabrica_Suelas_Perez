import asyncio
import flet as ft
from modulos.usuarios.usuarios import validar_login
from interfaces.tema import (
    RUTA_ASSETS,
    aplicar_tema_pagina,
    obtener_paleta,
    obtener_modo_oscuro,
    es_movil,
    ancho_adaptable,
    construir_logo,
    boton_cambiar_tema,
    navegar_con_carga,
)

def mostrar_login(page: ft.Page, al_iniciar_sesion_exitosa, usuario_previo: str = "", error_previo: str = ""):
    aplicar_tema_pagina(page, "Iniciar Sesión - Fábrica de Suelas PEREZ")
    paleta = obtener_paleta(page)
    movil = es_movil(page)
    page.clean()
    page.scroll = None

    ancho_campo = ancho_adaptable(page, 340, margen=76 if movil else 56)

    lbl_error = ft.Text(
        error_previo,
        visible=bool(error_previo),
        color=paleta["error"],
        size=13,
        text_align=ft.TextAlign.CENTER,
    )

    def ocultar_error(e=None):
        if lbl_error.visible or lbl_error.value:
            lbl_error.value = ""
            lbl_error.visible = False
            page.update()

    txt_usuario = ft.TextField(
        label="Usuario",
        value=usuario_previo,
        width=ancho_campo,
        prefix_icon=ft.Icons.PERSON_OUTLINE,
        bgcolor=paleta["input_bg"],
        border_color=paleta["borde"],
        focused_border_color=paleta["primario"],
        color=paleta["texto"],
        autofocus=not bool(usuario_previo),
        on_change=ocultar_error,
    )
    txt_contrasena = ft.TextField(
        label="Contraseña",
        password=True,
        can_reveal_password=True,
        width=ancho_campo,
        prefix_icon=ft.Icons.LOCK_OUTLINE,
        bgcolor=paleta["input_bg"],
        border_color=paleta["borde"],
        focused_border_color=paleta["primario"],
        color=paleta["texto"],
        on_change=ocultar_error,
    )

    oscuro = obtener_modo_oscuro(page)
    estado_btn = {"cargando": False}
    bg_ingresar_normal = paleta["primario"]
    bg_ingresar_hover = "#4F94FF" if oscuro else "#326A99"
    borde_ingresar_normal = ft.Border.all(1, paleta["primario"])
    borde_ingresar_hover = ft.Border.all(1, "#93C5FD" if oscuro else paleta["primario"])

    txt_btn_ingresar = ft.Text(
        "Ingresar",
        size=14,
        weight=ft.FontWeight.W_600,
        color=paleta["primario_texto"],
    )
    caja_ingresar = ft.Container(
        width=ancho_campo,
        height=46,
        alignment=ft.Alignment(0, 0),
        border_radius=23,
        bgcolor=bg_ingresar_normal,
        border=borde_ingresar_normal,
        animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
        content=txt_btn_ingresar,
    )

    def hover_ingresar(e):
        if estado_btn["cargando"]:
            return
        encima = str(e.data).lower() == "true"
        caja_ingresar.bgcolor = bg_ingresar_hover if encima else bg_ingresar_normal
        caja_ingresar.border = borde_ingresar_hover if encima else borde_ingresar_normal
        caja_ingresar.update()

    caja_ingresar.on_hover = hover_ingresar
    btn_ingresar = ft.GestureDetector(
        mouse_cursor=ft.MouseCursor.CLICK,
        content=caja_ingresar,
    )

    def recargar_por_tema():
        mostrar_login(
            page,
            al_iniciar_sesion_exitosa,
            usuario_previo=txt_usuario.value or "",
            error_previo=lbl_error.value if lbl_error.visible else "",
        )

    async def intentar_ingresar(e):
        if estado_btn["cargando"]:
            return

        lbl_error.value = ""
        lbl_error.visible = False

        usuario_limpio = (txt_usuario.value or "").strip()
        clave_limpia = (txt_contrasena.value or "").strip()
        if not usuario_limpio or not clave_limpia:
            lbl_error.value = "Ingresa usuario y contraseña."
            lbl_error.visible = True
            page.update()
            return

        estado_btn["cargando"] = True
        txt_btn_ingresar.value = "Verificando..."
        caja_ingresar.opacity = 0.75
        page.update()

        tarea_db = getattr(page, "_tarea_inicio_db", None)
        if tarea_db and not tarea_db.done():
            await tarea_db

        try:
            user_data = await asyncio.to_thread(validar_login, usuario_limpio, clave_limpia)
        except Exception:
            estado_btn["cargando"] = False
            txt_btn_ingresar.value = "Ingresar"
            caja_ingresar.opacity = 1
            lbl_error.value = "No se pudo conectar con la base de datos. Intenta de nuevo."
            lbl_error.visible = True
            page.update()
            return

        if user_data:
            await navegar_con_carga(
                page,
                al_iniciar_sesion_exitosa,
                user_data,
                mensaje="Preparando tu panel...",
            )
        else:
            estado_btn["cargando"] = False
            txt_btn_ingresar.value = "Ingresar"
            caja_ingresar.opacity = 1
            lbl_error.value = "Usuario o contraseña incorrectos."
            lbl_error.visible = True
            page.update()

    btn_ingresar.on_tap = intentar_ingresar
    txt_usuario.on_submit = lambda e: txt_contrasena.focus()
    txt_contrasena.on_submit = intentar_ingresar
    formulario = ft.Column(
        [
            ft.Text(
                "Iniciar Sesión",
                size=26 if not movil else 23,
                weight=ft.FontWeight.BOLD,
                color=paleta["texto"],
            ),
            ft.Text(
                "Ingresa tus credenciales para acceder al sistema",
                size=13,
                color=paleta["texto_suave"],
                text_align=ft.TextAlign.CENTER,
            ),
            ft.Container(height=8),
            txt_usuario,
            txt_contrasena,
            ft.Container(height=4),
            btn_ingresar,
            lbl_error,
            ft.Text(
                "¿Problemas para ingresar? Contacta a soporte técnico de planta.",
                size=11,
                color=paleta["texto_suave"],
                text_align=ft.TextAlign.CENTER,
            ),
        ],
        width=ancho_campo,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=10,
    )

    if movil:
        encabezado_movil = ft.Container(
            bgcolor=paleta["sidebar"],
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
            content=ft.Row(
                [
                    construir_logo(ancho=86, alto=52),
                    ft.Text(
                        "SUELAS PEREZ",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=paleta["sidebar_texto"],
                    ),
                    boton_cambiar_tema(page, recargar_por_tema, color_icono=paleta["sidebar_texto"]),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
        tarjeta_movil = ft.Container(
            bgcolor=paleta["tarjeta"],
            border=ft.Border.all(1, paleta["borde"]),
            border_radius=16,
            padding=ft.Padding.symmetric(horizontal=20, vertical=24),
            content=formulario,
        )
        cuerpo_movil = ft.Container(
            expand=True,
            bgcolor=paleta["fondo"],
            padding=ft.Padding.symmetric(horizontal=18, vertical=16),
            content=ft.Column(
                [
                    ft.Container(
                        expand=True,
                        alignment=ft.Alignment(0, -0.1),
                        content=tarjeta_movil,
                    ),
                    ft.Text(
                        "PLANTA 1 • COLOMBIA",
                        size=11,
                        weight=ft.FontWeight.W_600,
                        color=paleta["texto_suave"],
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
        )
        page.add(ft.Column([encabezado_movil, cuerpo_movil], expand=True, spacing=0))
    else:
        panel_identidad = ft.Container(
            expand=4,
            bgcolor=paleta["sidebar"],
            padding=36,
            alignment=ft.Alignment(0, 0),
            content=ft.Column(
                [
                    construir_logo(ancho=420, alto=270),
                    ft.Container(height=8),
                    ft.Text(
                        "FÁBRICA DE SUELAS PEREZ",
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=paleta["sidebar_texto"],
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        "SISTEMA DE GESTIÓN DE PRODUCCIÓN",
                        size=12,
                        color=paleta["sidebar_suave"],
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(height=12),
                    ft.Container(
                        content=ft.Text(
                            "PLANTA 1 • COLOMBIA",
                            size=11,
                            weight=ft.FontWeight.W_600,
                            color=paleta["sidebar_suave"],
                        ),
                        border=ft.Border.all(1, "#33475E"),
                        border_radius=20,
                        padding=ft.Padding.symmetric(horizontal=14, vertical=6),
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
            ),
        )
        panel_formulario = ft.Container(
            expand=6,
            bgcolor=paleta["fondo"],
            padding=24,
            content=ft.Column(
                [
                    ft.Row(
                        [boton_cambiar_tema(page, recargar_por_tema)],
                        alignment=ft.MainAxisAlignment.END,
                    ),
                    ft.Container(
                        expand=True,
                        alignment=ft.Alignment(0, 0),
                        content=formulario,
                    ),
                ],
                expand=True,
            ),
        )
        page.add(ft.Row([panel_identidad, panel_formulario], expand=True, spacing=0))

        setattr(page, "_vista_actual", "login")
    estado_layout = {"movil": movil}

    def al_redimensionar(e):
        if getattr(page, "_vista_actual", "") != "login":
            return
        ahora_movil = es_movil(page)
        if ahora_movil != estado_layout["movil"]:
            estado_layout["movil"] = ahora_movil
            recargar_por_tema()

    page.on_resize = al_redimensionar
    page.update()


if __name__ == "__main__":
    def prueba_login(page: ft.Page):
        mostrar_login(page, lambda datos: print("Login exitoso:", datos))
    ft.run(prueba_login, assets_dir=RUTA_ASSETS)
