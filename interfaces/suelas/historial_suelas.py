import flet as ft
from interfaces.tema import (
    envolver_modulo,
    obtener_paleta,
    obtener_modo_oscuro,
    mostrar_aviso_flotante,
    a_hora_colombia,
    formatear_fecha_colombia,
    es_movil,
    abrir_modal_adaptativo,
    crear_pill_error,
    crear_tarjeta_movil_registro,
)
from interfaces.suelas.filtros_suelas import (
    crear_filtros_suelas,
    crear_selector_movimiento,
    MESES_ES,
)
from modulos.config.configuracion import listar_parametros, obtener_mapa_permisos
from modulos.suelas.inventario_suelas import (
    listar_movimientos_suelas,
    listar_catalogo_referencias,
    editar_movimiento_admin,
    eliminar_movimiento_admin,
)
from Database.conexion import obtener_conexion

ETIQUETAS_ACCION = {
    "AÑADIR": "Añadir",
    "QUITAR": "Quitar",
    "DAÑO": "Daño bodega",
    "DAÑO_PRENSA": "Daño prensa",
    "REASIGNAR": "Reasignar",
}

def _obtener_limite_historial() -> int:
    for clave_p, valor_p, _ in listar_parametros():
        if clave_p == "limite_historial" and (valor_p or "").strip().isdigit():
            return max(1, int(valor_p.strip()))
    return 100

def _limpiar_observacion(obs_m: str) -> str:
    texto = (obs_m or "").strip()
    if texto.startswith("[Merma prensa") and "]" in texto:
        _, resto = texto.split("]", 1)
        texto = resto.strip()
    return texto or "-"
def _formatear_cantidad(tipo_m: str, cant_m: int) -> str:
    n = int(cant_m)
    unidad = "par" if n == 1 else "pares"
    if tipo_m == "AÑADIR":
        return f"+{n:,} {unidad}"
    if tipo_m in ("QUITAR", "DAÑO"):
        return f"-{n:,} {unidad}"
    return f"{n:,} {unidad}"

def _fecha_hora_dos_lineas(fecha_m):
    local = a_hora_colombia(fecha_m)
    if local is None:
        return "-", ""
    mes = MESES_ES[local.month].lower()
    return f"{local.day} {mes} {local.year}", local.strftime("%H:%M")

def _coincide_movimiento(tipo_m: str, filtro_mov: str) -> bool:
    if not filtro_mov or filtro_mov == "TODOS":
        return True
    if filtro_mov == "DAÑO":
        return tipo_m in ("DAÑO", "DAÑO_PRENSA")
    return tipo_m == filtro_mov

def _aplicar_hover(cont: ft.Container, bg_hover, borde_hover=None):
    bg_base = cont.bgcolor
    borde_base = cont.border
    cont.animate = ft.Animation(110, ft.AnimationCurve.EASE_OUT)

    def al_hover(e):
        encima = (str(e.data).lower() == "true")
        cont.bgcolor = bg_hover if encima else bg_base
        if borde_hover is not None:
            cont.border = borde_hover if encima else borde_base
        cont.update()

    cont.on_hover = al_hover
    return cont

def _crear_boton_accion(
    texto: str,
    icono,
    al_clic,
    paleta: dict,
    oscuro: bool,
    altura: int = 44,
):
    bg_normal = paleta["tarjeta"]
    bg_hover = "#2A3E57" if oscuro else "#E8EFF6"
    borde_normal = ft.Border.all(1, paleta["borde"])
    borde_hover = ft.Border.all(1, "#93C5FD" if oscuro else paleta["primario"])
    color_txt = paleta["texto"]

    cont = ft.Container(
        height=altura,
        padding=ft.Padding.symmetric(horizontal=16),
        border_radius=10,
        bgcolor=bg_normal,
        border=borde_normal,
        content=ft.Row(
            [
                ft.Icon(icono, size=18, color=color_txt),
                ft.Text(texto, size=13, weight=ft.FontWeight.W_600, color=color_txt, no_wrap=True),
            ],
            tight=True,
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )
    _aplicar_hover(cont, bg_hover, borde_hover)
    return ft.GestureDetector(
        mouse_cursor=ft.MouseCursor.CLICK,
        on_tap=al_clic,
        content=cont,
    )
def _pastilla_accion(tipo_m: str, oscuro: bool):
    if tipo_m == "AÑADIR":
        bg = "#133A2E" if oscuro else "#ECFDF5"
        fg = "#34D399" if oscuro else "#047857"
    elif tipo_m == "DAÑO_PRENSA":
        bg = "#4A3516" if oscuro else "#FEF3C7"
        fg = "#FCD34D" if oscuro else "#92400E"
    elif tipo_m == "REASIGNAR":
        bg = "#1E3A5F" if oscuro else "#EFF6FF"
        fg = "#93C5FD" if oscuro else "#1D4ED8"
    elif tipo_m == "DAÑO":
        bg = "#451A1A" if oscuro else "#FEF2F2"
        fg = "#FCA5A5" if oscuro else "#B91C1C"
    else:
        bg = "#27374D" if oscuro else "#F1F5F9"
        fg = "#CBD5E1" if oscuro else "#334155"

    etiqueta = ETIQUETAS_ACCION.get(tipo_m, tipo_m)
    return ft.Container(
        bgcolor=bg,
        border_radius=10,
        padding=ft.Padding.symmetric(horizontal=9, vertical=3),
        content=ft.Text(etiqueta, size=11, color=fg, weight=ft.FontWeight.W_600, no_wrap=True),
    )
def _leer_refiladora_mov(id_mov: int) -> str:
    conn = None
    try:
        conn = obtener_conexion()
        cur = conn.cursor()
        cur.execute(
            "ALTER TABLE movimientos_suelas "
            "ADD COLUMN IF NOT EXISTS refiladora VARCHAR(120);"
        )
        cur.execute(
            "SELECT COALESCE(refiladora, '') FROM movimientos_suelas WHERE id = %s;",
            (id_mov,),
        )
        fila = cur.fetchone()
        conn.commit()
        cur.close()
        return (fila[0] or "").strip() if fila else ""
    except Exception:
        return ""
    finally:
        if conn is not None:
            conn.close()

def _actualizar_refiladora_mov(id_mov: int, refiladora: str):
    valor = (refiladora or "").strip() or None
    conn = None
    try:
        conn = obtener_conexion()
        cur = conn.cursor()
        cur.execute(
            "UPDATE movimientos_suelas SET refiladora = %s WHERE id = %s;",
            (valor, id_mov),
        )
        conn.commit()
        cur.close()
    finally:
        if conn is not None:
            conn.close()

def _opciones_refiladora_historial() -> list:
    opciones = [
        ft.dropdown.Option("Refiladora", "Refiladora (cuenta)"),
        ft.dropdown.Option("", "Bodega (no cuenta)"),
    ]
    agregados = {"Refiladora"}
    conn = None
    try:
        conn = obtener_conexion()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT nombre
            FROM empleados
            WHERE COALESCE(activo, TRUE) = TRUE
              AND LOWER(COALESCE(cargo, '')) LIKE '%refil%'
            ORDER BY nombre ASC;
            """
        )
        for nom_emp, in cur.fetchall():
            limpio = (nom_emp or "").strip()
            if limpio and limpio not in agregados:
                agregados.add(limpio)
                opciones.insert(1, ft.dropdown.Option(limpio, limpio))
        cur.close()
    except Exception:
        pass
    finally:
        if conn is not None:
            conn.close()
    return opciones

def _opciones_prensista_historial(valor_actual: str = "") -> list:
    opciones = [ft.dropdown.Option("", "Sin asignar")]
    agregados = {""}
    conn = None
    try:
        conn = obtener_conexion()
        cur = conn.cursor()
        cur.execute(
            "SELECT nombre FROM empleados WHERE COALESCE(activo, TRUE) = TRUE ORDER BY nombre ASC;"
        )
        for nom_emp, in cur.fetchall():
            limpio = (nom_emp or "").strip()
            if limpio and limpio not in agregados:
                agregados.add(limpio)
                opciones.append(ft.dropdown.Option(limpio, limpio))
        cur.close()
    except Exception:
        pass
    finally:
        if conn is not None:
            conn.close()
    actual = (valor_actual or "").strip()
    if actual and actual not in agregados:
        opciones.append(ft.dropdown.Option(actual, actual))
    return opciones

def mostrar_historial_suelas(page: ft.Page, datos_usuario, al_volver):
    paleta = obtener_paleta(page)
    oscuro = obtener_modo_oscuro(page)
    movil = es_movil(page)

    _, nombre_usuario, rol_usuario, _ = datos_usuario
    permisos_rol = obtener_mapa_permisos(rol_usuario)
    por_defecto_admin = rol_usuario in ("admin", "desarrollador")
    es_admin = permisos_rol.get("editar_historial", por_defecto_admin)
    limite_historial = _obtener_limite_historial()

    lbl_resumen_limite = ft.Text("", size=12, color=paleta["texto_suave"])
    lbl_estado = ft.Text("", color=paleta["error"], size=12, visible=False)

    def obtener_contexto_filtros(ref_activa: str = None):
        catalogo = listar_catalogo_referencias()
        movs = listar_movimientos_suelas("", "TODAS", "TODAS", "", "", "", "", "")

        refs_set = set()
        tallas_num = list()
        tallas_por_ref = dict()
        colores_por_ref = dict()
        todas_tallas_hab = set()
        todos_colores = set()

        for _, nom_r, tallas_txt, colores_txt in catalogo:
            refs_set.add(nom_r)
            t_cat = [t.strip() for t in (tallas_txt or "").split(",") if t.strip()]
            c_cat = [c.strip() for c in (colores_txt or "").split(",") if c.strip()]
            tallas_por_ref.setdefault(nom_r, set()).update(t_cat)
            colores_por_ref.setdefault(nom_r, set()).update(c_cat)
            todas_tallas_hab.update(t_cat)
            todos_colores.update(c_cat)
            for t in t_cat:
                if t.isdigit():
                    tallas_num.append(int(t))

        for _, _, ref_m, talla_m, color_m, tipo_m, _, _, _, _, _ in movs:
            if ref_m:
                refs_set.add(str(ref_m))
            if tipo_m != "DAÑO_PRENSA" and talla_m:
                t_str = str(talla_m)
                tallas_por_ref.setdefault(str(ref_m), set()).add(t_str)
                todas_tallas_hab.add(t_str)
                if t_str.isdigit():
                    tallas_num.append(int(t_str))
            if color_m:
                c_str = str(color_m)
                colores_por_ref.setdefault(str(ref_m), set()).add(c_str)
                todos_colores.add(c_str)

        curva = (
            [str(n) for n in range(min(tallas_num), max(tallas_num) + 1)]
            if tallas_num
            else [str(n) for n in range(23, 44)]
        )
        ref_uso = ref_activa if ref_activa is not None else filtros_ui["estado"]["ref"]
        if ref_uso and ref_uso != "TODAS":
            hab = tallas_por_ref.get(ref_uso, set())
            cols = sorted(colores_por_ref.get(ref_uso, set()))
        else:
            hab = todas_tallas_hab
            cols = sorted(todos_colores)

        return {
            "referencias": sorted(refs_set),
            "tallas_curva": curva,
            "tallas_habilitadas": hab,
            "colores": cols,
        }

    filtros_ui = crear_filtros_suelas(
        page,
        obtener_contexto_filtros,
        lambda: cargar_tabla(),
        top_pc=144,
        desplazamiento_despues_talla=155,
    )
    filtro_mov = crear_selector_movimiento(
        page,
        lambda: cargar_tabla(),
        left_pc=430,
        top_pc=144,
    )

    def limpiar_filtros(ev=None):
        filtro_mov["limpiar"]()
        filtros_ui["limpiar"]()
        cargar_tabla()
    columnas = [
        ft.DataColumn(ft.Text("Producto")),
        ft.DataColumn(ft.Text("Acción")),
        ft.DataColumn(ft.Text("Cantidad")),
        ft.DataColumn(ft.Text("Prensista")),
        ft.DataColumn(ft.Text("Registrado / Nota")),
        ft.DataColumn(ft.Text("Fecha y hora")),
    ]
    if es_admin:
        columnas.append(ft.DataColumn(ft.Text("Gestionar")))

    tabla_movimientos = ft.DataTable(
        column_spacing=28,
        horizontal_margin=18,
        data_row_min_height=56,
        data_row_max_height=68,
        heading_text_style=ft.TextStyle(
            color=paleta["texto_suave"],
            size=12,
            weight=ft.FontWeight.W_600,
        ),
        columns=columnas,
        rows=list(),
    )
    lista_tarjetas_movil = ft.Column(tight=True, spacing=10)

    def mostrar_modal(dialogo):
        if dialogo not in page.overlay:
            page.overlay.append(dialogo)
        dialogo.open = True
        page.update()

    def cerrar_modal(dialogo):
        dialogo.open = False
        page.update()

    def abrir_modal_editar(mov_fila):
        id_m, _, ref_m, talla_m, _, tipo_m, cant_m, _, prensista_m, obs_m, _ = mov_fila
        es_prensa_orig = tipo_m == "DAÑO_PRENSA"
        tipo_inicial = (
            "DAÑO_PRENSA"
            if es_prensa_orig
            else (tipo_m if tipo_m in ("AÑADIR", "QUITAR", "DAÑO") else "AÑADIR")
        )
        estado_ed = {"tipo": tipo_inicial}
        obs_base = _limpiar_observacion(obs_m)
        obs_limpia = "" if obs_base == "-" else next(iter(obs_base.split(" [Editado por")), "")

        fila_tipos = ft.Row(spacing=8)
        txt_cant = ft.TextField(
            value=str(int(cant_m)),
            text_align=ft.TextAlign.CENTER,
            text_size=15,
            text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, color=paleta["texto"]),
            border=ft.InputBorder.NONE,
            dense=True,
            expand=True,
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        ancho_form = max(260, int((page.width or 390) - 32)) if movil else 420

        dd_pren_ed = ft.Dropdown(
            label="Prensista",
            expand=True,
            expanded_insets=0,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
            options=_opciones_prensista_historial(prensista_m or ""),
            value=(prensista_m or "").strip(),
        )
        dd_refilado_ed = ft.Dropdown(
            label="Refilado",
            expand=True,
            expanded_insets=0,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
            options=_opciones_refiladora_historial(),
            value=_leer_refiladora_mov(id_m),
        )

        txt_obs = ft.TextField(
            label="Observación (opcional)",
            value=obs_limpia,
            width=ancho_form,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
        )

        pill_err, fijar_err = crear_pill_error(page, paleta, oscuro)

        def sincronizar_campos():
            t_act = estado_ed["tipo"]
            dd_pren_ed.visible = t_act in ("AÑADIR", "DAÑO_PRENSA")
            dd_refilado_ed.visible = t_act == "AÑADIR"

        def pintar_tipos():
            fila_tipos.controls.clear()
            if es_prensa_orig:
                fila_tipos.controls.append(_pastilla_accion("DAÑO_PRENSA", oscuro))
                return
            opciones = [
                ("AÑADIR", "Entrada"),
                ("QUITAR", "Salida"),
                ("DAÑO", "Daño"),
            ]
            for clave, texto_op in opciones:
                activa = estado_ed["tipo"] == clave
                es_dano_op = clave == "DAÑO"
                if activa and es_dano_op:
                    bg = "#4A3516" if oscuro else "#FEF3C7"
                    borde = "#F59E0B"
                    fg = "#FCD34D" if oscuro else "#92400E"
                elif activa:
                    bg = paleta["primario"]
                    borde = paleta["primario"]
                    fg = "#FFFFFF"
                else:
                    bg = paleta["input_bg"]
                    borde = paleta["borde"]
                    fg = paleta["texto"]

                btn_op = ft.Container(
                    expand=True,
                    height=38,
                    alignment=ft.Alignment(0, 0),
                    border_radius=9,
                    bgcolor=bg,
                    border=ft.Border.all(1.5 if activa else 1, borde),
                    content=ft.Text(
                        texto_op,
                        size=13,
                        weight=ft.FontWeight.W_600 if activa else ft.FontWeight.W_500,
                        color=fg,
                    ),
                )
                fila_tipos.controls.append(
                    ft.GestureDetector(
                        expand=True,
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap=lambda ev, c=clave: elegir_tipo(c),
                        content=btn_op,
                    )
                )

        def elegir_tipo(clave: str):
            estado_ed["tipo"] = clave
            fijar_err("")
            pintar_tipos()
            sincronizar_campos()
            page.update()
        def variar_cantidad(delta: int):
            raw = (txt_cant.value or "").strip()
            base = int(raw) if raw.isdigit() else 1
            txt_cant.value = str(max(1, base + delta))
            fijar_err("")
            page.update()

        btn_menos = ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=lambda ev: variar_cantidad(-1),
            content=ft.Container(
                width=32,
                height=32,
                alignment=ft.Alignment(0, 0),
                border_radius=8,
                border=ft.Border.all(1, paleta["borde"]),
                content=ft.Icon(ft.Icons.REMOVE, size=16, color=paleta["texto"]),
            ),
        )
        btn_mas = ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=lambda ev: variar_cantidad(1),
            content=ft.Container(
                width=32,
                height=32,
                alignment=ft.Alignment(0, 0),
                border_radius=8,
                border=ft.Border.all(1, paleta["borde"]),
                content=ft.Icon(ft.Icons.ADD, size=16, color=paleta["texto"]),
            ),
        )
        caja_cantidad = ft.Container(
            width=ancho_form,
            height=44,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border=ft.Border.all(1.5, paleta["primario"]),
            padding=ft.Padding.symmetric(horizontal=6),
            content=ft.Row(
                [btn_menos, txt_cant, btn_mas],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
        )

        cerrar_hist = lambda: None

        def guardar_cambios(e):
            raw_c = (txt_cant.value or "").strip()
            if not raw_c.isdigit() or int(raw_c) <= 0:
                fijar_err("Mínimo 1 par")
                page.update()
                return
            tipo_uso = estado_ed["tipo"]
            pren_uso = (
                (dd_pren_ed.value or "").strip()
                if tipo_uso in ("AÑADIR", "DAÑO_PRENSA")
                else ""
            )
            exito, msg = editar_movimiento_admin(
                id_m,
                tipo_uso,
                int(raw_c),
                pren_uso,
                txt_obs.value.strip(),
                nombre_usuario,
            )
            if exito:
                refil_uso = dd_refilado_ed.value if tipo_uso == "AÑADIR" else ""
                _actualizar_refiladora_mov(id_m, refil_uso)
                cerrar_hist()
                lbl_estado.visible = False
                cargar_tabla()
                sub_aviso = "Lote" if es_prensa_orig else f"T. {talla_m}"
                mostrar_aviso_flotante(page, "REASIGNAR", f"{ref_m} • {sub_aviso}")
            else:
                fijar_err(msg)
                page.update()

        pintar_tipos()
        sincronizar_campos()

        subtitulo = f"{ref_m} • Lote" if es_prensa_orig else f"{ref_m} • Talla {talla_m}"
        cuerpo_hist = ft.Column(
            [
                ft.Text("Acción", size=12, color=paleta["texto_suave"]),
                fila_tipos,
                ft.Text("Cantidad (pares)", size=12, color=paleta["texto_suave"]),
                caja_cantidad,
                ft.Row([dd_pren_ed]),
                ft.Row([dd_refilado_ed]),
                txt_obs,
            ],
            tight=True,
            width=ancho_form,
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        cerrar_hist = abrir_modal_adaptativo(
            page,
            titulo_control=ft.Column(
                [
                    ft.Text(
                        "Editar movimiento",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=paleta["texto"],
                    ),
                    ft.Text(subtitulo, size=12, color=paleta["texto_suave"]),
                ],
                tight=True,
                spacing=1,
            ),
            cuerpo=cuerpo_hist,
            texto_confirmar="Guardar cambios",
            al_confirmar=guardar_cambios,
            aviso_pie=pill_err,
        )

    def abrir_modal_eliminar(mov_fila):
        id_m, _, ref_m, talla_m, _, tipo_m, cant_m, _, _, _, _ = mov_fila
        etiqueta_t = "Lote" if tipo_m == "DAÑO_PRENSA" else f"T.{talla_m}"
        texto_cant = "1 par" if int(cant_m) == 1 else f"{int(cant_m)} pares"

        def confirmar_borrado(e):
            cerrar_modal(dialogo_del)
            exito, msg = eliminar_movimiento_admin(id_m)
            if exito:
                lbl_estado.visible = False
                cargar_tabla()
                mostrar_aviso_flotante(page, "QUITAR", f"{ref_m} • {etiqueta_t} • {texto_cant}")
            else:
                lbl_estado.value = msg
                lbl_estado.visible = True
                page.update()

        dialogo_del = ft.AlertDialog(
            modal=True,
            bgcolor=paleta["tarjeta"],
            shape=ft.RoundedRectangleBorder(radius=12),
            title=ft.Text("Eliminar Movimiento"),
            content=ft.Text(
                spans=[
                    ft.TextSpan("¿Eliminar el registro de "),
                    ft.TextSpan(texto_cant, style=ft.TextStyle(weight=ft.FontWeight.BOLD)),
                    ft.TextSpan(" en "),
                    ft.TextSpan(f"{ref_m} {etiqueta_t}", style=ft.TextStyle(weight=ft.FontWeight.BOLD)),
                    ft.TextSpan("? El inventario se ajustará automáticamente."),
                ],
                color=paleta["texto"],
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dialogo_del)),
                ft.Button("Eliminar", on_click=confirmar_borrado, bgcolor=paleta["error"], color="#FFFFFF"),
            ],
        )
        mostrar_modal(dialogo_del)

    def cargar_tabla():
        tabla_movimientos.rows.clear()
        lista_tarjetas_movil.controls.clear()
        est_f = filtros_ui["estado"]
        mov_sel = filtro_mov["estado"]["valor"]
        movimientos = listar_movimientos_suelas("", "TODAS", "TODAS", "", "", "", "", "")

        if est_f["ref"] and est_f["ref"] != "TODAS":
            ref_obj = est_f["ref"].strip().lower()
            movimientos = [m for m in movimientos if str(m[2]).strip().lower() == ref_obj]

        if est_f["tallas"]:
            tallas_set = {str(t).strip() for t in est_f["tallas"]}
            movimientos = [
                m
                for m in movimientos
                if m[5] != "DAÑO_PRENSA" and str(m[3]).strip() in tallas_set
            ]

        if est_f["color"] and est_f["color"] != "TODOS":
            col_obj = est_f["color"].strip().lower()
            movimientos = [m for m in movimientos if str(m[4]).strip().lower() == col_obj]

        if mov_sel != "TODOS":
            movimientos = [m for m in movimientos if _coincide_movimiento(str(m[5]), mov_sel)]

        fd = est_f["fecha_desde"]
        fh = est_f["fecha_hasta"]
        if fd is not None:
            fin = fh if fh is not None else fd
            movimientos = [
                m
                for m in movimientos
                if m[10] is not None and fd <= a_hora_colombia(m[10]).date() <= fin
            ]

        hay_filtro = any([
            est_f["ref"] not in (None, "", "TODAS"),
            bool(est_f["tallas"]),
            est_f["color"] not in (None, "", "TODOS"),
            mov_sel != "TODOS",
            fd is not None,
        ])
        total_encontrados = len(movimientos)
        if not hay_filtro and total_encontrados > limite_historial:
            movimientos = movimientos[:limite_historial]
            lbl_resumen_limite.value = (
                f"Mostrando los {limite_historial} más recientes de {total_encontrados} movimientos"
            )
        else:
            lbl_resumen_limite.value = (
                "1 movimiento"
                if total_encontrados == 1
                else f"{total_encontrados} movimientos"
            )

        fondo_dano_prensa = "#2F2617" if oscuro else "#FFFBEB"

        for m in movimientos:
            _, _, ref_m, talla_m, color_m, tipo_m, cant_m, user_m, pren_m, obs_m, fecha_m = m
            es_prensa = (tipo_m == "DAÑO_PRENSA")
            sub_producto = f"Lote • {color_m}" if es_prensa else f"Talla {talla_m} • {color_m}"
            obs_limpia = _limpiar_observacion(obs_m)
            nota_vis = "Sin observación" if obs_limpia == "-" else obs_limpia
            fecha_txt, hora_txt = _fecha_hora_dos_lineas(fecha_m)

            celda_producto = ft.Column(
                [
                    ft.Text(ref_m, weight=ft.FontWeight.BOLD, size=13, color=paleta["texto"]),
                    ft.Text(sub_producto, size=11, color=paleta["texto_suave"]),
                ],
                tight=True,
                spacing=1,
            )
            celda_registro = ft.Column(
                [
                    ft.Text(user_m or "-", size=12, color=paleta["texto"]),
                    ft.Text(nota_vis, size=11, color=paleta["texto_suave"]),
                ],
                tight=True,
                spacing=1,
            )
            celda_fecha = ft.Column(
                [
                    ft.Text(fecha_txt, size=12, color=paleta["texto"]),
                    ft.Text(hora_txt, size=11, color=paleta["texto_suave"]),
                ],
                tight=True,
                spacing=1,
            )

            celdas = [
                ft.DataCell(celda_producto),
                ft.DataCell(_pastilla_accion(tipo_m, oscuro)),
                ft.DataCell(
                    ft.Text(
                        _formatear_cantidad(tipo_m, cant_m),
                        weight=ft.FontWeight.W_600,
                        color=paleta["texto"],
                    )
                ),
                ft.DataCell(ft.Text(pren_m or "-", color=paleta["texto"])),
                ft.DataCell(celda_registro),
                ft.DataCell(celda_fecha),
            ]
            if es_admin:
                btn_ed = ft.IconButton(
                    icon=ft.Icons.EDIT_OUTLINED,
                    icon_size=18,
                    icon_color=paleta["primario"],
                    tooltip="Editar",
                    on_click=lambda e, f=m: abrir_modal_editar(f),
                )
                btn_el = ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    icon_size=18,
                    icon_color=paleta["error"],
                    tooltip="Eliminar",
                    on_click=lambda e, f=m: abrir_modal_eliminar(f),
                )
                celdas.append(ft.DataCell(ft.Row([btn_ed, btn_el], spacing=2)))

            if movil:
                meta_centro = (
                    f"Prensista: {pren_m} • {fecha_txt} • {hora_txt}"
                    if pren_m
                    else f"{fecha_txt} • {hora_txt}"
                )
                botones_pie = (
                    [
                        ft.IconButton(
                            icon=ft.Icons.EDIT_OUTLINED,
                            icon_size=18,
                            icon_color=paleta["primario"],
                            tooltip="Editar",
                            on_click=lambda e, f=m: abrir_modal_editar(f),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_size=18,
                            icon_color=paleta["error"],
                            tooltip="Eliminar",
                            on_click=lambda e, f=m: abrir_modal_eliminar(f),
                        ),
                    ]
                    if es_admin
                    else None
                )
                lista_tarjetas_movil.controls.append(
                    crear_tarjeta_movil_registro(
                        paleta,
                        oscuro,
                        titulo=ref_m,
                        subtitulo=sub_producto,
                        valor_derecha=_formatear_cantidad(tipo_m, cant_m),
                        fila_media=[
                            _pastilla_accion(tipo_m, oscuro),
                            ft.Text(
                                meta_centro,
                                size=11,
                                color=paleta["texto_suave"],
                                text_align=ft.TextAlign.RIGHT,
                                expand=True,
                            ),
                        ],
                        pie_texto=f"{user_m or '-'} • {nota_vis}",
                        acciones_pie=botones_pie,
                        destacado_ambar=es_prensa,
                    )
                )
            else:
                tabla_movimientos.rows.append(
                    ft.DataRow(
                        color=fondo_dano_prensa if es_prensa else None,
                        cells=celdas,
                    )
                )
        page.update()

    cargar_tabla()

    btn_limpiar = ft.Container(
        margin=ft.Margin.only(top=7),
        content=_crear_boton_accion("Limpiar", ft.Icons.CLOSE, limpiar_filtros, paleta, oscuro, altura=44),
    )

    ctrl_ref, ctrl_talla, ctrl_color, ctrl_fecha = filtros_ui["controles"]
    if movil:
        for item_f in (
            ctrl_ref,
            ctrl_talla,
            filtro_mov["control"],
            ctrl_color,
            ctrl_fecha,
        ):
            item_f.expand = True
            stk_f = item_f.content
            if hasattr(stk_f, "width"):
                stk_f.width = None
            if hasattr(stk_f, "controls") and stk_f.controls:
                caja_f = stk_f.controls[0]
                caja_f.width = None
                caja_f.left = 0
                caja_f.right = 0
        btn_limpiar.expand = True
        btn_limpiar.content.content.width = None

    fila_filtros = (
        ft.Column(
            [
                ft.Row([ctrl_ref, ctrl_talla], spacing=8),
                ft.Row([filtro_mov["control"], ctrl_color], spacing=8),
                ft.Row([ctrl_fecha, btn_limpiar], spacing=8),
            ],
            tight=True,
            spacing=8,
        )
        if movil
        else ft.Row(
            [ctrl_ref, ctrl_talla, filtro_mov["control"], ctrl_color, ctrl_fecha, btn_limpiar],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
    )

    tabla_movimientos.expand = not movil
    if movil:
        bloque_tabla = lista_tarjetas_movil
    elif (page.width or 1024) < 1050:
        bloque_tabla = ft.Row([tabla_movimientos], scroll=ft.ScrollMode.AUTO)
    else:
        bloque_tabla = ft.Row([tabla_movimientos], expand=True)

    tarjeta_historial = ft.Container(
        bgcolor=paleta["tarjeta"],
        border=ft.Border.all(1, paleta["borde"]),
        border_radius=14,
        padding=16,
        content=ft.Column(
            [
                lbl_estado,
                fila_filtros,
                bloque_tabla,
                ft.Row([lbl_resumen_limite], alignment=ft.MainAxisAlignment.END),
            ],
            tight=True,
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )

    envolver_modulo(
        page,
        "Historial de Movimientos",
        al_volver,
        [tarjeta_historial],
        al_recargar=lambda: mostrar_historial_suelas(page, datos_usuario, al_volver),
        mostrar_volver=True,
    )

if __name__ == "__main__":
    def prueba_historial(page: ft.Page):
        datos_prueba = (1, "Admin Prueba", "admin", "Gerencia")
        mostrar_historial_suelas(page, datos_prueba, lambda e: print("Volver"))

    ft.run(prueba_historial)
