import asyncio
import flet as ft
from interfaces.tema import (
    envolver_modulo,
    obtener_paleta,
    obtener_modo_oscuro,
    mostrar_aviso_flotante,
    es_movil,
    abrir_modal_adaptativo,
    crear_pill_error,
)
from modulos.config.configuracion import listar_parametros, guardar_parametro
from modulos.suelas.inventario_suelas import (
    guardar_catalogo_referencia,
    editar_catalogo_referencia,
    eliminar_catalogo_referencia,
    listar_catalogo_referencias,
)

COLORES_BASE = ["Negra", "Goma", "Salpicón", "Color", "Multicolor"]

def obtener_colores_base():
    for clave, valor, _ in listar_parametros():
        if clave == "colores_base" and (valor or "").strip():
            lista = list()
            for item in valor.split(","):
                limpio = item.strip()
                if limpio and limpio not in lista:
                    lista.append(limpio)
            if lista:
                return lista
    return list(COLORES_BASE)

def generar_lista_rango(desde_txt, hasta_txt, doble: bool = False):
    raw_d = (desde_txt or "").strip()
    raw_h = (hasta_txt or "").strip()
    if not raw_d.isdigit() or not raw_h.isdigit():
        return list()
    ini, fin = int(raw_d), int(raw_h)
    if ini < 10 or fin > 50 or ini > fin:
        return list()
    if not doble:
        return [str(n) for n in range(ini, fin + 1)]
    pares = list()
    n = ini
    while n <= fin:
        if n + 1 > 50:
            return list()
        pares.append(f"{n}-{n + 1}")
        n += 2
    return pares

def _capitalizar_primera(texto: str) -> str:
    limpio = (texto or "").strip()
    if not limpio:
        return ""
    return limpio[0].upper() + limpio[1:]

def _agrupar_en_filas(controles: list, por_fila: int, spacing: int = 8):
    filas = list()
    actual = list()
    for ctrl in controles:
        actual.append(ctrl)
        if len(actual) == por_fila:
            filas.append(
                ft.Row(
                    actual,
                    spacing=spacing,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            )
            actual = list()
    if actual:
        filas.append(
            ft.Row(
                actual,
                spacing=spacing,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
    return filas

def _crear_boton_accion(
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
    bg_hover = "#4F94FF" if (primario and oscuro) else (
        "#326A99" if primario else ("#2A3E57" if oscuro else "#E8EFF6")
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
        encima = (str(e.data).lower() == "true")
        cont.bgcolor = bg_hover if encima else bg_normal
        cont.border = borde_hover if encima else borde_normal
        cont.update()

    cont.on_hover = al_hover
    return ft.GestureDetector(
        mouse_cursor=ft.MouseCursor.CLICK,
        on_tap=al_clic,
        content=cont,
    )
def mostrar_gestion_referencias(page: ft.Page, al_volver):
    paleta = obtener_paleta(page)
    oscuro = obtener_modo_oscuro(page)
    movil = es_movil(page)

    colores_activos = obtener_colores_base()
    estado_vista = {
        "seleccionados": set(),
        "editando_colores": False,
        "talla_doble": False,
    }

    pill_estado, fijar_estado = crear_pill_error(page, paleta, oscuro, ancho=260)
    lbl_resumen = ft.Text("", color=paleta["texto_suave"], size=12, weight=ft.FontWeight.W_500)

    txt_ref = ft.TextField(
        label="Nombre de referencia",
        hint_text="Ej. Guayo",
        border_radius=10,
        bgcolor=paleta["input_bg"],
        border_color=paleta["borde"],
        color=paleta["texto"],
    )
    txt_talla_desde = ft.TextField(
        label="Talla desde",
        hint_text="23",
        expand=True,
        border_radius=10,
        keyboard_type=ft.KeyboardType.NUMBER,
        bgcolor=paleta["input_bg"],
        border_color=paleta["borde"],
        color=paleta["texto"],
        input_filter=ft.InputFilter(regex_string=r"^\d{0,2}$"),
    )
    txt_talla_hasta = ft.TextField(
        label="Talla hasta",
        hint_text="43",
        expand=True,
        border_radius=10,
        keyboard_type=ft.KeyboardType.NUMBER,
        bgcolor=paleta["input_bg"],
        border_color=paleta["borde"],
        color=paleta["texto"],
        input_filter=ft.InputFilter(regex_string=r"^\d{0,2}$"),
    )
    txt_color_extra = ft.TextField(
        label="Otro color",
        hint_text="Opcional",
        expand=True,
        dense=True,
        border_radius=10,
        bgcolor=paleta["input_bg"],
        border_color=paleta["borde"],
        color=paleta["texto"],
    )

    contenedor_chips = ft.Column(tight=True, spacing=8)
    lbl_toggle_lista = ft.Text(
        "Editar lista",
        size=12,
        weight=ft.FontWeight.W_600,
        color=paleta["primario"],
    )

    tabla_refs = ft.DataTable(
        column_spacing=28,
        horizontal_margin=16,        
        heading_text_style=ft.TextStyle(
            color=paleta["texto_suave"],
            size=12,
            weight=ft.FontWeight.W_600,
        ),
        data_row_min_height=50,
        data_row_max_height=76,
        columns=[
            ft.DataColumn(ft.Text("Referencia")),
            ft.DataColumn(ft.Text("Rango")),
            ft.DataColumn(ft.Text("Colores asignados")),
            ft.DataColumn(ft.Text("Acciones")),
        ],
        rows=list(),
    )
    lista_refs_movil = ft.Column(tight=True, spacing=10)
    fila_modo_talla = ft.Row(spacing=6)

    def pintar_modo_talla():
        fila_modo_talla.controls.clear()
        for es_doble, etiqueta in [(False, "Individual"), (True, "Doble (ej. 36-37)")]:
            activa = estado_vista["talla_doble"] == es_doble

            def elegir_modo_t(ev, val=es_doble):
                estado_vista["talla_doble"] = val
                pintar_modo_talla()
                page.update()

            fila_modo_talla.controls.append(
                ft.GestureDetector(
                    expand=True,
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_tap=elegir_modo_t,
                    content=ft.Container(
                        height=30,
                        alignment=ft.Alignment(0, 0),
                        border_radius=8,
                        bgcolor=paleta["primario"] if activa else paleta["input_bg"],
                        border=ft.Border.all(
                            1,
                            paleta["primario"] if activa else paleta["borde"],
                        ),
                        content=ft.Text(
                            etiqueta,
                            size=11,
                            weight=ft.FontWeight.W_600 if activa else ft.FontWeight.W_500,
                            color="#FFFFFF" if activa else paleta["texto"],
                        ),
                    ),
                )
            )

    pintar_modo_talla()

    estado_aviso = {"v": 0}

    def mostrar_estado(texto: str, es_error: bool = False, duracion_seg: int = 5):
        estado_aviso["v"] += 1
        version = estado_aviso["v"]
        fijar_estado(texto, es_error)
        page.update()

        if not texto:
            return

        async def ocultar_despues():
            await asyncio.sleep(duracion_seg)
            if estado_aviso["v"] == version:
                fijar_estado("")
                page.update()

        page.run_task(ocultar_despues)

    def mostrar_modal(dialogo):
        if dialogo not in page.overlay:
            page.overlay.append(dialogo)
        dialogo.open = True
        page.update()

    def cerrar_modal(dialogo):
        dialogo.open = False
        page.update()
    def pintar_chips_colores():
        contenedor_chips.controls.clear()
        editando = estado_vista["editando_colores"]
        lbl_toggle_lista.value = "Listo" if editando else "Editar lista"
        bg_activo = "#1E3A5F" if oscuro else "#EEF5FB"
        chips = list()

        for nom_c in colores_activos:
            activo = (not editando) and (nom_c in estado_vista["seleccionados"])

            def alternar_chip(ev, c=nom_c):
                if estado_vista["editando_colores"]:
                    return
                if c in estado_vista["seleccionados"]:
                    estado_vista["seleccionados"].remove(c)
                else:
                    estado_vista["seleccionados"].add(c)
                pintar_chips_colores()
                contenedor_chips.update()

            partes = [
                ft.Text(
                    nom_c,
                    size=12,
                    weight=ft.FontWeight.W_600 if activo else ft.FontWeight.W_500,
                    color=paleta["primario"] if (activo and not oscuro) else paleta["texto"],
                    no_wrap=True,
                )
            ]
            if editando:
                partes.append(
                    ft.GestureDetector(
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap=lambda ev, c=nom_c: abrir_modal_borrar_color_base(c),
                        content=ft.Container(
                            padding=ft.Padding.only(left=2),
                            content=ft.Icon(ft.Icons.CLOSE, size=14, color=paleta["error"]),
                        ),
                    )
                )
            elif activo:
                partes.append(
                    ft.Icon(
                        ft.Icons.CHECK,
                        size=14,
                        color="#93C5FD" if oscuro else paleta["primario"],
                    )
                )

            chip = ft.Container(
                height=36,
                alignment=ft.Alignment(0, 0),
                padding=ft.Padding.symmetric(horizontal=10),
                border_radius=9,
                bgcolor=bg_activo if activo else paleta["input_bg"],
                border=ft.Border.all(
                    1.5 if activo else 1,
                    paleta["primario"] if activo else paleta["borde"],
                ),
                content=ft.Row(
                    partes,
                    tight=True,
                    spacing=5,
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            )
            chips.append(
                ft.GestureDetector(
                    expand=True,
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_tap=None if editando else alternar_chip,
                    content=chip,
                )
            )

        if len(chips) % 2 == 1:
            chips.append(ft.Container(expand=True, height=36))

        filas = _agrupar_en_filas(chips, por_fila=2, spacing=8)
        if len(filas) > 4:
            contenedor_chips.controls.append(
                ft.Container(
                    height=168,
                    content=ft.Column(
                        filas,
                        tight=True,
                        spacing=8,
                        scroll=ft.ScrollMode.AUTO,
                    ),
                )
            )
        else:
            contenedor_chips.controls.extend(filas)

    def alternar_modo_lista(ev=None):
        estado_vista["editando_colores"] = not estado_vista["editando_colores"]
        pintar_chips_colores()
        page.update()

    def abrir_modal_editar(fila):
        id_r, nom_r, tallas_r, colores_r = fila
        lista_t_act = [t.strip() for t in (tallas_r or "").split(",") if t.strip()]
        es_doble_ed = any("-" in t for t in lista_t_act)
        primera_t = next(iter(lista_t_act), "")
        ultima_t = next(reversed(lista_t_act), "")
        t_ini_act = next(iter(primera_t.split("-")), "") if primera_t else ""
        t_fin_act = next(reversed(ultima_t.split("-")), "") if ultima_t else ""
        colores_act = [c.strip() for c in (colores_r or "").split(",") if c.strip()]

        disponibles_ed = list(colores_activos)
        for c_ex in colores_act:
            if not any(d.lower() == c_ex.lower() for d in disponibles_ed):
                disponibles_ed.append(c_ex)

        seleccion_ed = {
            d for d in disponibles_ed
            if any(c_ex.lower() == d.lower() for c_ex in colores_act)
        }
        ancho_ed = (
            min(360, max(268, int((page.width or 390) - 64)))
            if movil
            else 360
        )

        ed_nom = ft.TextField(
            label="Referencia",
            value=nom_r,
            width=ancho_ed,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
        )
        ed_desde = ft.TextField(
            label="Talla desde",
            value=t_ini_act,
            expand=True,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        ed_hasta = ft.TextField(
            label="Talla hasta",
            value=t_fin_act,
            expand=True,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        lbl_rango_ed = ft.Text("", size=11, color=paleta["texto_suave"])

        def refrescar_rango_ed(ev=None):
            lista_tmp = generar_lista_rango(
                ed_desde.value,
                ed_hasta.value,
                doble=es_doble_ed,
            )
            if not lista_tmp:
                lbl_rango_ed.value = "Ingresa un rango válido (10 a 50)"
            elif len(lista_tmp) == 1:
                lbl_rango_ed.value = f"Rango actual: 1 talla ({next(iter(lista_tmp))})"
            else:
                lbl_rango_ed.value = (
                    f"Rango actual: {len(lista_tmp)} tallas "
                    f"(del {next(iter(lista_tmp))} al {next(reversed(lista_tmp))})"
                )
            if ev is not None:
                lbl_rango_ed.update()


        ed_desde.on_change = refrescar_rango_ed
        ed_hasta.on_change = refrescar_rango_ed
        refrescar_rango_ed()

        lbl_activos_ed = ft.Text("", size=11, weight=ft.FontWeight.W_600, color=paleta["primario"])
        pill_activos_ed = ft.Container(
            bgcolor="#1E3A5F" if oscuro else "#EEF5FB",
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=9, vertical=3),
            content=lbl_activos_ed,
        )
        contenedor_chips_ed = ft.Column(tight=True, spacing=8)
        ed_extra = ft.TextField(
            label="Agregar otro color",
            hint_text="Ej. Café",
            expand=True,
            dense=True,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
        )
        lbl_err = ft.Text("", color=paleta["error"], size=12)
        def pintar_chips_ed():
            contenedor_chips_ed.controls.clear()
            n_act = len(seleccion_ed)
            lbl_activos_ed.value = "1 activo" if n_act == 1 else f"{n_act} activos"
            bg_activo = "#1E3A5F" if oscuro else "#EEF5FB"
            chips = list()

            for nom_c in disponibles_ed:
                activo = nom_c in seleccion_ed

                def alternar_chip_ed(ev, c=nom_c):
                    if c in seleccion_ed:
                        seleccion_ed.remove(c)
                    else:
                        seleccion_ed.add(c)
                    pintar_chips_ed()
                    page.update()

                partes = list()
                if activo:
                    partes.append(
                        ft.Icon(
                            ft.Icons.CHECK,
                            size=14,
                            color="#93C5FD" if oscuro else paleta["primario"],
                        )
                    )
                partes.append(
                    ft.Text(
                        nom_c,
                        size=12,
                        weight=ft.FontWeight.W_600 if activo else ft.FontWeight.W_500,
                        color=paleta["primario"] if (activo and not oscuro) else paleta["texto"],
                        no_wrap=True,
                    )
                )
                chip = ft.Container(
                    height=44 if movil else 36,
                    alignment=ft.Alignment(0, 0),
                    padding=ft.Padding.symmetric(horizontal=10),
                    border_radius=9,
                    bgcolor=bg_activo if activo else paleta["input_bg"],
                    border=ft.Border.all(
                        1.5 if activo else 1,
                        paleta["primario"] if activo else paleta["borde"],
                    ),
                    content=ft.Row(
                        partes,
                        tight=True,
                        spacing=5,
                        alignment=ft.MainAxisAlignment.CENTER,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )
                chips.append(
                    ft.GestureDetector(
                        expand=True,
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap=alternar_chip_ed,
                        content=chip,
                    )
                )

            if len(chips) % 2 == 1:
                chips.append(ft.Container(expand=True, height=44 if movil else 36))

            filas = _agrupar_en_filas(chips, por_fila=2, spacing=8)
            if len(filas) > 4:
                contenedor_chips_ed.controls.append(
                    ft.Container(
                        height=168,
                        content=ft.Column(
                            filas,
                            tight=True,
                            spacing=8,
                            scroll=ft.ScrollMode.AUTO,
                        ),
                    )
                )
            else:
                contenedor_chips_ed.controls.extend(filas)

        def anadir_color_ed(ev=None):
            raw = (ed_extra.value or "").strip()
            if not raw:
                return
            for parte in raw.split(","):
                limpio = _capitalizar_primera(parte)
                if not limpio:
                    continue
                existente = next(
                    (d for d in disponibles_ed if d.lower() == limpio.lower()),
                    None,
                )
                if existente is None:
                    disponibles_ed.append(limpio)
                    seleccion_ed.add(limpio)
                else:
                    seleccion_ed.add(existente)
            ed_extra.value = ""
            lbl_err.value = ""
            pintar_chips_ed()
            page.update()

        btn_add_col_ed = _crear_boton_accion(
            "Añadir",
            ft.Icons.ADD,
            anadir_color_ed,
            paleta,
            oscuro,
            altura=42,
        )
        pintar_chips_ed()

        def guardar_ed(e):
            lista_t = generar_lista_rango(
                ed_desde.value,
                ed_hasta.value,
                doble=es_doble_ed,
            )
            nom_limpio = _capitalizar_primera(ed_nom.value)
            if not nom_limpio or not lista_t:
                lbl_err.value = "Nombre y rango numérico obligatorios."
                page.update()
                return
            sel_colores = [d for d in disponibles_ed if d in seleccion_ed]
            if (ed_extra.value or "").strip():
                for x in ed_extra.value.split(","):
                    limpio = _capitalizar_primera(x)
                    if limpio and not any(s.lower() == limpio.lower() for s in sel_colores):
                        sel_colores.append(limpio)

            exito, msg = editar_catalogo_referencia(id_r, nom_limpio, lista_t, sel_colores)
            if exito:
                cerrar_ed()
                fijar_estado("")
                cargar_tabla()
                mostrar_aviso_flotante(
                    page,
                    "REASIGNAR",
                    f"{nom_limpio} • T. {next(iter(lista_t), '')}–{next(reversed(lista_t), '')}",
                )
            else:
                lbl_err.value = msg
                page.update()

        cuerpo_ed = ft.Column(
            [
                ed_nom,
                ft.Row([ed_desde, ed_hasta], spacing=10),
                lbl_rango_ed,
                ft.Row(
                    [
                        ft.Text(
                            "Colores asignados",
                            size=12,
                            color=paleta["texto_suave"],
                            weight=ft.FontWeight.W_600,
                        ),
                        pill_activos_ed,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                contenedor_chips_ed,
                ft.Row(
                    [ed_extra, btn_add_col_ed],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            tight=True,
            width=None if movil else ancho_ed,
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        
        cerrar_ed = abrir_modal_adaptativo(
            page,
            titulo_control=ft.Text(
                "Editar referencia",
                size=16,
                weight=ft.FontWeight.BOLD,
                color=paleta["texto"],
            ),
            cuerpo=cuerpo_ed,
            texto_confirmar="Guardar cambios",
            al_confirmar=guardar_ed,
            aviso_pie=lbl_err,
        )

    def abrir_modal_eliminar(fila):
        id_r, nom_r, _, _ = fila

        def confirmar(e):
            cerrar_modal(dlg_del)
            exito, msg = eliminar_catalogo_referencia(id_r)
            if exito:
                fijar_estado("")
                cargar_tabla()
                mostrar_aviso_flotante(page, "QUITAR", f"Referencia eliminada • {nom_r}")
            else:
                mostrar_estado(msg, es_error=True)

        dlg_del = ft.AlertDialog(
            modal=True,
            bgcolor=paleta["tarjeta"],
            shape=ft.RoundedRectangleBorder(radius=12),
            title=ft.Text("Eliminar Referencia"),
            content=ft.Text(
                spans=[
                    ft.TextSpan("¿Quieres borrar "),
                    ft.TextSpan(nom_r, style=ft.TextStyle(weight=ft.FontWeight.BOLD)),
                    ft.TextSpan(" y todo el inventario guardado de esta referencia?"),
                ],
                color=paleta["texto"],
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dlg_del)),
                ft.Button(
                    "Eliminar",
                    on_click=confirmar,
                    bgcolor=paleta["error"],
                    color="#FFFFFF",
                ),
            ],
        )
        mostrar_modal(dlg_del)

    def _construir_celda_colores(colores_r: str):
        lista_c = [c.strip() for c in (colores_r or "").split(",") if c.strip()]
        if not lista_c:
            return ft.Text("-", color=paleta["texto_suave"], size=12)
        bg_pill = "#243750" if oscuro else "#F1F5F9"
        pastillas = [
            ft.Container(
                bgcolor=bg_pill,
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=9, vertical=4),
                content=ft.Text(c, size=11, color=paleta["texto"], no_wrap=True),
            )
            for c in lista_c
        ]
        filas_p = _agrupar_en_filas(pastillas, por_fila=5, spacing=6)
        return ft.Container(
            width=None if movil else 310,
            content=ft.Column(filas_p, tight=True, spacing=4),
        )

    def cargar_tabla():
        tabla_refs.rows.clear()
        lista_refs_movil.controls.clear()
        referencias = listar_catalogo_referencias()
        lbl_resumen.value = (
            "1 referencia registrada"
            if len(referencias) == 1
            else f"{len(referencias)} referencias registradas"
        )
        for r in referencias:
            _, nom_r, tallas_r, colores_r = r
            lista_t = [t.strip() for t in (tallas_r or "").split(",") if t.strip()]
            primera_t = next(iter(lista_t), "")
            ultima_t = next(reversed(lista_t), "")
            rango_visual = f"{primera_t} – {ultima_t}" if len(lista_t) > 1 else (tallas_r or "-")

            btn_ed = ft.IconButton(
                icon=ft.Icons.EDIT_OUTLINED,
                icon_size=18,
                icon_color=paleta["primario"],
                tooltip="Editar referencia",
                on_click=lambda e, f=r: abrir_modal_editar(f),
            )
            btn_el = ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                icon_size=18,
                icon_color=paleta["error"],
                tooltip="Eliminar referencia",
                on_click=lambda e, f=r: abrir_modal_eliminar(f),
            )
            if movil:
                id_r, nom_r, tallas_r, colores_r = r
                lista_t = [t.strip() for t in (tallas_r or "").split(",") if t.strip()]
                rango_txt = (
                    f"{next(iter(lista_t))} – {next(reversed(lista_t))}"
                    if len(lista_t) > 1
                    else (next(iter(lista_t), "-"))
                )
                lista_c = [c.strip() for c in (colores_r or "").split(",") if c.strip()]
                chips_col = [
                    ft.Container(
                        bgcolor=paleta["tarjeta"],
                        border=ft.Border.all(1, paleta["borde"]),
                        border_radius=8,
                        padding=ft.Padding.symmetric(horizontal=9, vertical=4),
                        content=ft.Text(
                            nom_c,
                            size=11,
                            weight=ft.FontWeight.W_500,
                            color=paleta["texto"],
                        ),
                    )
                    for nom_c in lista_c
                ]
                lista_refs_movil.controls.append(
                    ft.Container(
                        bgcolor=paleta["input_bg"],
                        border=ft.Border.all(1, paleta["borde"]),
                        border_radius=12,
                        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                        content=ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Column(
                                            [
                                                ft.Text(
                                                    nom_r,
                                                    size=14,
                                                    weight=ft.FontWeight.BOLD,
                                                    color=paleta["texto"],
                                                ),
                                                ft.Text(
                                                    rango_txt,
                                                    size=11,
                                                    color=paleta["texto_suave"],
                                                ),
                                            ],
                                            tight=True,
                                            spacing=1,
                                            expand=True,
                                        ),
                                        ft.Row(
                                            [
                                                ft.IconButton(
                                                    icon=ft.Icons.EDIT_OUTLINED,
                                                    icon_size=18,
                                                    icon_color=paleta["primario"],
                                                    tooltip="Editar",
                                                    on_click=lambda e, f=r: abrir_modal_editar(f),
                                                ),
                                                ft.IconButton(
                                                    icon=ft.Icons.DELETE_OUTLINE,
                                                    icon_size=18,
                                                    icon_color=paleta["error"],
                                                    tooltip="Eliminar",
                                                    on_click=lambda e, f=r: abrir_modal_eliminar(f),
                                                ),
                                            ],
                                            tight=True,
                                            spacing=0,
                                        ),
                                    ],
                                    vertical_alignment=ft.CrossAxisAlignment.START,
                                ),
                                ft.Row(
                                    chips_col,
                                    wrap=True,
                                    spacing=6,
                                    run_spacing=6,
                                ),
                            ],
                            tight=True,
                            spacing=8,
                        ),
                    )
                )
            else:
                lista_t = [t.strip() for t in (tallas_r or "").split(",") if t.strip()]
                rango_txt = (
                    f"{next(iter(lista_t))} – {next(reversed(lista_t))}"
                    if len(lista_t) > 1
                    else (next(iter(lista_t), "-"))
                )
                lista_c = [c.strip() for c in (colores_r or "").split(",") if c.strip()]
                chips_pc = [
                    ft.Container(
                        bgcolor=paleta["input_bg"],
                        border=ft.Border.all(1, paleta["borde"]),
                        border_radius=8,
                        padding=ft.Padding.symmetric(horizontal=9, vertical=4),
                        content=ft.Text(
                            nom_c,
                            size=11,
                            weight=ft.FontWeight.W_500,
                            color=paleta["texto"],
                        ),
                    )
                    for nom_c in lista_c
                ]
                tabla_refs.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(
                                ft.Text(
                                    nom_r,
                                    weight=ft.FontWeight.W_600,
                                    color=paleta["texto"],
                                )
                            ),
                            ft.DataCell(ft.Text(rango_txt, color=paleta["texto_suave"])),
                            ft.DataCell(
                                ft.Row(
                                    chips_pc,
                                    wrap=True,
                                    spacing=6,
                                    run_spacing=4,
                                )
                            ),
                            ft.DataCell(
                                ft.Row(
                                    [
                                        ft.IconButton(
                                            icon=ft.Icons.EDIT_OUTLINED,
                                            icon_size=18,
                                            icon_color=paleta["primario"],
                                            tooltip="Editar",
                                            on_click=lambda e, f=r: abrir_modal_editar(f),
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.DELETE_OUTLINE,
                                            icon_size=18,
                                            icon_color=paleta["error"],
                                            tooltip="Eliminar",
                                            on_click=lambda e, f=r: abrir_modal_eliminar(f),
                                        ),
                                    ],
                                    tight=True,
                                    spacing=0,
                                )
                            ),
                        ]
                    )
                )
        page.update()

    def crear_nueva(e=None):
        nom_limpio = _capitalizar_primera(txt_ref.value)
        if not nom_limpio:
            fijar_estado("Falta el nombre")
            page.update()
            return
        raw_d = (txt_talla_desde.value or "").strip()
        raw_h = (txt_talla_hasta.value or "").strip()
        if not raw_d.isdigit() or not raw_h.isdigit():
            fijar_estado("Rango inválido")
            page.update()
            return
        num_d, num_h = int(raw_d), int(raw_h)
        if num_d < 10 or num_h > 50:
            fijar_estado("Tallas entre 23 y 43")
            page.update()
            return
        if num_d > num_h:
            fijar_estado("Desde mayor que hasta")
            page.update()
            return
        lista_t = generar_lista_rango(
            raw_d,
            raw_h,
            doble=estado_vista["talla_doble"],
        )
        if not lista_t:
            fijar_estado("Tallas entre 10 y 50")
            page.update()
            return
        sel_colores = [c for c in colores_activos if c in estado_vista["seleccionados"]]
        if (txt_color_extra.value or "").strip():
            for parte in txt_color_extra.value.split(","):
                limpio = _capitalizar_primera(parte)
                if limpio and not any(s.lower() == limpio.lower() for s in sel_colores):
                    sel_colores.append(limpio)
        if not sel_colores:
            fijar_estado("Elige al menos 1 color")
            page.update()
            return
        fijar_estado("")
        exito, msg = guardar_catalogo_referencia(nom_limpio, lista_t, sel_colores)
        if exito:
            txt_ref.value = ""
            txt_talla_desde.value = ""
            txt_talla_hasta.value = ""
            txt_color_extra.value = ""
            estado_vista["seleccionados"].clear()
            pintar_chips_colores()
            cargar_tabla()
            mostrar_aviso_flotante(
                page,
                "AÑADIR",
                f"{nom_limpio} • T. {next(iter(lista_t), '')}–{next(reversed(lista_t), '')}",
            )
        else:
            fijar_estado(msg)
            page.update()

    def agregar_color_base(e=None):
        nuevo = _capitalizar_primera(txt_color_extra.value)
        if not nuevo:
            mostrar_estado("Escribe primero el nombre del color en 'Otro color'.", es_error=True)
            return
        lista_actual = obtener_colores_base()
        if any(c.lower() == nuevo.lower() for c in lista_actual):
            mostrar_estado(f"El color '{nuevo}' ya está en los colores base.", es_error=True)
            return

        def confirmar_agregado(ev):
            cerrar_modal(dlg_add_col)
            lista_refrescada = obtener_colores_base()
            if not any(c.lower() == nuevo.lower() for c in lista_refrescada):
                lista_refrescada.append(nuevo)
            ok, msg = guardar_parametro("colores_base", ", ".join(lista_refrescada))
            if ok:
                colores_activos.clear()
                colores_activos.extend(lista_refrescada)
                estado_vista["seleccionados"].add(nuevo)
                txt_color_extra.value = ""
                fijar_estado("")
                pintar_chips_colores()
                page.update()
                mostrar_aviso_flotante(page, "AÑADIR", f"Color base • {nuevo}")
            else:
                mostrar_estado(msg, es_error=True)

        dlg_add_col = ft.AlertDialog(
            modal=True,
            bgcolor=paleta["tarjeta"],
            shape=ft.RoundedRectangleBorder(radius=12),
            title=ft.Text("Agregar color base"),
            content=ft.Text(
                spans=[
                    ft.TextSpan("¿Guardar "),
                    ft.TextSpan(nuevo, style=ft.TextStyle(weight=ft.FontWeight.BOLD)),
                    ft.TextSpan(" en la lista de colores base? Quedará disponible para nuevas referencias."),
                ],
                color=paleta["texto"],
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda ev: cerrar_modal(dlg_add_col)),
                ft.Button(
                    "Guardar",
                    on_click=confirmar_agregado,
                    bgcolor=paleta["primario"],
                    color="#FFFFFF",
                ),
            ],
        )
        mostrar_modal(dlg_add_col)

    def abrir_modal_borrar_color_base(nombre_color: str):
        def confirmar_borrado(ev):
            cerrar_modal(dlg_col)
            lista_actual = obtener_colores_base()
            if len(lista_actual) <= 1:
                mostrar_estado("Debe quedar al menos un color base.", es_error=True)
                return
            nueva_lista = [c for c in lista_actual if c != nombre_color]
            ok, msg = guardar_parametro("colores_base", ", ".join(nueva_lista))
            if ok:
                colores_activos.clear()
                colores_activos.extend(nueva_lista)
                estado_vista["seleccionados"].discard(nombre_color)
                fijar_estado("", False)
                pintar_chips_colores()
                page.update()
                mostrar_aviso_flotante(page, "QUITAR", f"Color base • {nombre_color}")
            else:
                mostrar_estado(msg, es_error=True)

        dlg_col = ft.AlertDialog(
            modal=True,
            bgcolor=paleta["tarjeta"],
            shape=ft.RoundedRectangleBorder(radius=12),
            title=ft.Text("Eliminar color base"),
            content=ft.Text(
                spans=[
                    ft.TextSpan("¿Quitar "),
                    ft.TextSpan(nombre_color, style=ft.TextStyle(weight=ft.FontWeight.BOLD)),
                    ft.TextSpan(" de la lista de colores base? Las referencias ya creadas seguirán igual."),
                ],
                color=paleta["texto"],
            ),

            actions=[
                ft.TextButton("Cancelar", on_click=lambda ev: cerrar_modal(dlg_col)),
                ft.Button(
                    "Eliminar",
                    on_click=confirmar_borrado,
                    bgcolor=paleta["error"],
                    color="#FFFFFF",
                ),
            ],
        )
        mostrar_modal(dlg_col)

    btn_color_base = _crear_boton_accion(
        "Color base",
        ft.Icons.ADD,
        agregar_color_base,
        paleta,
        oscuro,
        altura=42,
    )
    btn_guardar_ref = _crear_boton_accion(
        "Guardar referencia",
        None,
        crear_nueva,
        paleta,
        oscuro,
        primario=True,
        altura=44,
    )

    tarjeta_form = ft.Container(
        width=None if movil else 360,
        bgcolor=paleta["tarjeta"],
        border=ft.Border.all(1, paleta["borde"]),
        border_radius=14,
        padding=18,
        content=ft.Column(
            [
                ft.Text("Nueva referencia", size=15, weight=ft.FontWeight.BOLD, color=paleta["texto"]),
                txt_ref,
                ft.Row([txt_talla_desde, txt_talla_hasta], spacing=10),
                fila_modo_talla,
                ft.Row(
                    [
                        ft.Text(
                            "Colores base",
                            size=12,
                            color=paleta["texto_suave"],
                            weight=ft.FontWeight.W_600,
                        ),
                        ft.GestureDetector(
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=alternar_modo_lista,
                            content=lbl_toggle_lista,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                contenedor_chips,
                ft.Row(
                    [txt_color_extra, btn_color_base],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                pill_estado,
                ft.Container(padding=ft.Padding.only(top=4), content=btn_guardar_ref),
            ],
            tight=True,
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )

    pill_resumen = ft.Container(
        bgcolor="#243750" if oscuro else "#F1F5F9",
        border_radius=16,
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
        content=lbl_resumen,
    )

    tabla_refs.expand = not movil
    bloque_tabla = (
        lista_refs_movil
        if movil
        else ft.Row(
            [tabla_refs],
            vertical_alignment=ft.CrossAxisAlignment.START,
        )
    )

    alto_tarjeta = None if movil else max(460, int((page.height or 720) - 108))
    tarjeta_lista = ft.Container(
        expand=not movil,
        height=alto_tarjeta,
        alignment=ft.Alignment(-1, -1),
        bgcolor=paleta["tarjeta"],
        border=ft.Border.all(1, paleta["borde"]),
        border_radius=14,
        padding=18,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Text(
                            "Referencias registradas",
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=paleta["texto"],
                        ),
                        pill_resumen,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                bloque_tabla,
            ],
            alignment=ft.MainAxisAlignment.START,
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )

    pintar_chips_colores()
    cargar_tabla()

    distribucion = (
        ft.Column([tarjeta_form, tarjeta_lista], tight=True, spacing=14)
        if movil
        else ft.Row(
            [tarjeta_form, tarjeta_lista],
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )
    )

    envolver_modulo(
        page,
        "Gestión de referencias",
        al_volver,
        [distribucion],
        al_recargar=lambda: mostrar_gestion_referencias(page, al_volver),
        mostrar_volver=True,
    )

if __name__ == "__main__":
    def prueba_refs(page: ft.Page):
        mostrar_gestion_referencias(page, lambda e: print("Volver"))

    ft.run(prueba_refs)
