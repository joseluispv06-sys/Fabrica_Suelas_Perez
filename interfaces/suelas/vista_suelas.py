import asyncio
import flet as ft
from Database.conexion import obtener_conexion
from modulos.config.configuracion import listar_parametros, obtener_mapa_permisos
from modulos.suelas.inventario_suelas import (
    listar_catalogo_referencias,
    anadir_stock_detallado,
    registrar_movimiento_suela,
    listar_inventario_suelas,
    listar_referencias_unicas,
)
from modulos.usuarios.usuarios import listar_usuarios
from interfaces.suelas.historial_suelas import mostrar_historial_suelas
from interfaces.suelas.gestion_referencias import mostrar_gestion_referencias
from interfaces.tema import envolver_modulo, obtener_paleta, obtener_modo_oscuro, mostrar_aviso_flotante
from interfaces.suelas.filtros_suelas import crear_filtros_suelas
from interfaces.tema import (
    envolver_modulo,
    obtener_paleta,
    obtener_modo_oscuro,
    mostrar_aviso_flotante,
    a_hora_colombia,
    formatear_fecha_colombia,
    es_movil,
    abrir_modal_adaptativo,
    crear_tarjeta_movil_registro,
)

def _obtener_umbral_suelas() -> int:
    for clave_p, valor_p, _ in listar_parametros():
        if clave_p == "umbral_suelas_pares" and (valor_p or "").strip().isdigit():
            return max(1, int(valor_p.strip()))
    return 30

def _crear_boton_accion(
    texto: str,
    icono,
    al_clic,
    paleta: dict,
    oscuro: bool,
    primario: bool = False,
    altura: int = 44,
):
    bg_normal = paleta["primario"] if primario else paleta["tarjeta"]
    bg_hover = "#4F94FF" if (primario and oscuro) else (
        "#326A99" if primario else ("#2A3E57" if oscuro else "#E8EFF6")
    )
    borde_normal = ft.Border.all(1, paleta["primario"] if primario else paleta["borde"])
    borde_hover = ft.Border.all(1, "#93C5FD" if oscuro else paleta["primario"])
    color_txt = "#FFFFFF" if primario else paleta["texto"]

    cont = ft.Container(
        height=altura,
        padding=ft.Padding.symmetric(horizontal=18),
        border_radius=10,
        bgcolor=bg_normal,
        border=borde_normal,
        animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
        on_click=al_clic,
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

    def al_hover(e):
        encima = (str(e.data).lower() == "true")
        cont.bgcolor = bg_hover if encima else bg_normal
        cont.border = borde_hover if encima else borde_normal
        cont.update()

    cont.on_hover = al_hover
    return ft.GestureDetector(mouse_cursor=ft.MouseCursor.CLICK, content=cont)
def _crear_pill_error(
    page: ft.Page,
    paleta: dict,
    oscuro: bool,
    duracion_seg: int = 4,
):
    bg = "#451A1A" if oscuro else "#FEF2F2"
    borde = "#991B1B" if oscuro else "#FECACA"
    fg = "#FCA5A5" if oscuro else "#B91C1C"

    estado = {"v": 0}
    txt = ft.Text("", size=11, weight=ft.FontWeight.W_600, color=fg, no_wrap=True)
    pill = ft.Container(
        width=176,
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
                ft.Text(
                    "",
                    size=11,
                    weight=ft.FontWeight.W_600,
                    color=fg,
                    no_wrap=True,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    expand=True,
                ),
            ],
            spacing=5,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )
    txt = pill.content.controls[1]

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

def mostrar_vista_suelas(page: ft.Page, datos_usuario, al_volver):
    paleta = obtener_paleta(page)
    oscuro = obtener_modo_oscuro(page)

    _, nombre_usuario, rol_usuario, _ = datos_usuario
    permisos_rol = obtener_mapa_permisos(rol_usuario)
    por_defecto_admin = rol_usuario in ("admin", "desarrollador")
    puede_gestionar_refs = permisos_rol.get("gestionar_referencias", por_defecto_admin)
    umbral_bajo = _obtener_umbral_suelas()

    estado_vista = {"solo_bajo": False, "orden_talla": None}
    lbl_estado = ft.Text("", color=paleta["exito"], size=13, visible=False)
    lbl_resumen = ft.Text("", color=paleta["texto_suave"], size=12)

    def obtener_contexto_filtros(ref_activa: str = None):
        catalogo = listar_catalogo_referencias()
        inventario = listar_inventario_suelas("", "TODAS", "", "", "")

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

        for _, ref_i, talla_i, color_i, _, _ in inventario:
            refs_set.add(ref_i)
            tallas_por_ref.setdefault(ref_i, set()).add(str(talla_i))
            colores_por_ref.setdefault(ref_i, set()).add(str(color_i))
            todas_tallas_hab.add(str(talla_i))
            todos_colores.add(str(color_i))
            if str(talla_i).isdigit():
                tallas_num.append(int(str(talla_i)))

        if tallas_num:
            curva = [str(n) for n in range(min(tallas_num), max(tallas_num) + 1)]
        else:
            curva = [str(n) for n in range(23, 44)]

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
        lambda: cargar_tabla_inventario(),
    )

    def actualizar_opciones_referencias():
        pass

    lbl_btn_bajo = ft.Text("0 con stock bajo", size=12, weight=ft.FontWeight.W_600, no_wrap=True)
    ico_btn_bajo = ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, size=16)
    cont_btn_bajo = ft.Container(
        height=44,
        padding=ft.Padding.symmetric(horizontal=14),
        border_radius=22,
        animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
        content=ft.Row(
            [ico_btn_bajo, lbl_btn_bajo],
            tight=True,
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    def pintar_boton_bajo(cantidad_bajos: int, encima: bool = False):
        activo = estado_vista["solo_bajo"]
        lbl_btn_bajo.value = f"Stock bajo ({cantidad_bajos})"
        if activo:
            bg = "#D97706" if encima else "#B45309"
            borde = "#FBBF24" if oscuro else "#92400E"
            color = "#FFFFFF"
        elif cantidad_bajos > 0:
            bg = ("#4A3516" if encima else "#382811") if oscuro else ("#FDE68A" if encima else "#FEF3C7")
            borde = "#F59E0B"
            color = "#FCD34D" if oscuro else "#92400E"
        else:
            bg = ("#2A3E57" if encima else paleta["tarjeta"]) if oscuro else ("#E8EFF6" if encima else paleta["tarjeta"])
            borde = paleta["borde"]
            color = paleta["texto_suave"]
        cont_btn_bajo.bgcolor = bg
        cont_btn_bajo.border = ft.Border.all(1, borde)
        lbl_btn_bajo.color = color
        ico_btn_bajo.color = color

    estado_bajo_conteo = {"n": 0}

    def alternar_filtro_bajo(e):
        estado_vista["solo_bajo"] = not estado_vista["solo_bajo"]
        cargar_tabla_inventario()

    def hover_btn_bajo(e):
        encima = (str(e.data).lower() == "true")
        pintar_boton_bajo(estado_bajo_conteo["n"], encima=encima)
        cont_btn_bajo.update()

    cont_btn_bajo.on_click = alternar_filtro_bajo
    cont_btn_bajo.on_hover = hover_btn_bajo
    btn_filtro_bajo = ft.GestureDetector(mouse_cursor=ft.MouseCursor.CLICK, content=cont_btn_bajo)

    def limpiar_filtros(e):
        filtros_ui["limpiar"]()
        estado_vista["solo_bajo"] = False
        cargar_tabla_inventario()
    
    lbl_col_talla = ft.Text("Talla")

    def alternar_orden_talla(e):
        actual = estado_vista["orden_talla"]
        if actual is None:
            estado_vista["orden_talla"] = "ASC"
            lbl_col_talla.value = "Talla ↑"
        elif actual == "ASC":
            estado_vista["orden_talla"] = "DESC"
            lbl_col_talla.value = "Talla ↓"
        else:
            estado_vista["orden_talla"] = None
            lbl_col_talla.value = "Talla"
        cargar_tabla_inventario()

    tabla_suelas = ft.DataTable(
        heading_text_style=ft.TextStyle(color=paleta["texto_suave"], size=12, weight=ft.FontWeight.W_600),
        columns=[
            ft.DataColumn(ft.Text("Referencia")),
            ft.DataColumn(lbl_col_talla, on_sort=alternar_orden_talla),
            ft.DataColumn(ft.Text("Color")),
            ft.DataColumn(ft.Text("Cantidad")),
            ft.DataColumn(ft.Text("Último Movimiento")),
            ft.DataColumn(ft.Text("Movimientos")),
        ],
        rows=list(),
    )
    lista_suelas_movil = ft.Column(tight=True, spacing=10)

    def mostrar_modal(dialogo):
        if dialogo not in page.overlay:
            page.overlay.append(dialogo)
        dialogo.open = True
        page.update()

    def cerrar_modal(dialogo):
        dialogo.open = False
        page.update()

    def _registrar_dano_prensa(ref_lote: str, color_lote: str, cant_danada: int, prensista: str, obs: str):
        if cant_danada <= 0:
            return
        conn = None
        try:
            conn = obtener_conexion()
            cur = conn.cursor()
            cur.execute(
                """
                SELECT id FROM inventario_suelas
                WHERE referencia = %s AND color = %s
                ORDER BY ultima_actualizacion DESC
                LIMIT 1;
                """,
                (ref_lote, color_lote),
            )
            fila_s = cur.fetchone()
            suela_id = fila_s[0] if fila_s else None
            nota = f"[Merma prensa • {ref_lote} • {color_lote}]"
            obs_final = f"{nota} {obs}".strip() if obs else nota
            cur.execute(
                """
                INSERT INTO movimientos_suelas
                    (suela_id, tipo_movimiento, cantidad_pares, usuario_nombre, prensista, observacion)
                VALUES (%s, 'DAÑO_PRENSA', %s, %s, %s, %s);
                """,
                (suela_id, cant_danada, nombre_usuario, prensista, obs_final),
            )
            conn.commit()
            cur.close()
        except Exception as err_dano:
            print("Error registrando DAÑO_PRENSA:", err_dano)
        finally:
            if conn is not None:
                conn.close()
    def _cargar_opciones_refilado():
        opciones = [
            ft.dropdown.Option("Refilado", "Por refiladora"),
            ft.dropdown.Option("", "Por bodega"),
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
        except Exception as err_ref:
            print("Error leyendo refiladoras:", err_ref)
        finally:
            if conn is not None:
                conn.close()
        return opciones

    def _guardar_refiladora_lote(
        ref_lote: str,
        color_lote: str,
        prensista: str,
        refiladora: str,
        cantidad_tallas: int,
    ):
        valor_ref = (refiladora or "").strip() or None
        if valor_ref is None:
            return
        conn = None
        try:
            conn = obtener_conexion()
            cur = conn.cursor()
            cur.execute(
                "ALTER TABLE movimientos_suelas "
                "ADD COLUMN IF NOT EXISTS refiladora VARCHAR(120);"
            )
            cur.execute(
                """
                UPDATE movimientos_suelas
                SET refiladora = %s
                WHERE id IN (
                    SELECT m.id
                    FROM movimientos_suelas m
                    JOIN inventario_suelas s ON m.suela_id = s.id
                    WHERE m.tipo_movimiento = 'AÑADIR'
                      AND s.referencia = %s
                      AND s.color = %s
                      AND COALESCE(m.prensista, '') = %s
                    ORDER BY m.id DESC
                    LIMIT %s
                );
                """,
                (valor_ref, ref_lote, color_lote, prensista, max(1, cantidad_tallas)),
            )
            conn.commit()
            cur.close()
        except Exception as err_ref:
            print("Error guardando refiladora:", err_ref)
        finally:
            if conn is not None:
                conn.close()
    
    def _cargar_opciones_prensista():
        opciones = [ft.dropdown.Option("", "Sin asignar")]
        nombres = set()
        try:
            conn = obtener_conexion()
            cur = conn.cursor()
            cur.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'empleados';
            """)
            cols_emp = {c for c, in cur.fetchall()}
            col_nombre = "nombre_completo" if "nombre_completo" in cols_emp else "nombre"
            if col_nombre in cols_emp:
                if "activo" in cols_emp:
                    cur.execute(
                        f"SELECT {col_nombre} FROM empleados "
                        f"WHERE COALESCE(activo, TRUE) = TRUE ORDER BY {col_nombre} ASC;"
                    )
                else:
                    cur.execute(f"SELECT {col_nombre} FROM empleados ORDER BY {col_nombre} ASC;")
                for nom_emp, in cur.fetchall():
                    limpio = (nom_emp or "").strip()
                    if limpio and limpio not in nombres:
                        nombres.add(limpio)
                        opciones.append(ft.dropdown.Option(limpio, limpio))
            cur.close()
            conn.close()
        except Exception as err_emp:
            print("Error leyendo empleados:", err_emp)

        if not nombres:
            for _, nombre_u, _, _, _, _ in listar_usuarios():
                limpio = (nombre_u or "").strip()
                if limpio and limpio not in nombres:
                    nombres.add(limpio)
                    opciones.append(ft.dropdown.Option(limpio, limpio))
        return opciones
   
    def abrir_modal_anadir_nuevo(e):
        catalogo = listar_catalogo_referencias()
        if not catalogo:
            lbl_estado.value = "Primero debes crear al menos una referencia en 'Gestionar Referencias'."
            lbl_estado.color = paleta["error"]
            lbl_estado.visible = True
            page.update()
            return

        mapa_catalogo = dict()
        for _, nombre_ref, tallas_txt, colores_txt in catalogo:
            mapa_catalogo[nombre_ref] = {
                "tallas": [t.strip() for t in (tallas_txt or "").split(",") if t.strip()],
                "colores": [c.strip() for c in (colores_txt or "").split(",") if c.strip()],
            }

        estado_add = {
            "panel_abierto": True,
            "modo_rango": False,
            "inicio_rango": None,
            "borrador_tallas": list(),
            "tallas_aplicadas": list(),
            "valores_talla": dict(),
            "lotes": list(),
        }

        txt_prensista = ft.TextField(label="Nombre del Prensista", width=360)
        dd_prensista = ft.Dropdown(
            label="Prensista",
            width=198,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
            options=_cargar_opciones_prensista(),
            value="",
        )
        dd_refilado = ft.Dropdown(
            label="Refilado",
            width=198,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
            options=_cargar_opciones_refilado(),
            value="Refiladora",
        )

     
        txt_obs_add = ft.TextField(
            label="Observación (opcional)",
            width=406,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
        )

        dd_ref_add = ft.Dropdown(
            label="Referencia",
            width=198,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
            options=[ft.dropdown.Option(r, r) for r in mapa_catalogo.keys()],
        )
        dd_color_add = ft.Dropdown(
            label="Color",
            width=198,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
            options=list(),
        )
        lbl_rango_info = ft.Text("", size=11, color=paleta["texto_suave"])
        txt_danadas = ft.TextField(
            label="Suelas dañadas en este lote (opcional)",
            value="0",
            width=406,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
            keyboard_type=ft.KeyboardType.NUMBER,
        )

        nota_danadas = ft.Text(
            "Se anota en la cuenta del prensista y no suma al inventario disponible.",
            size=11,
            color=paleta["alerta"],
            visible=False,
        )

        bloque_selector = ft.Column(tight=True, spacing=6)
        bloque_cantidades = ft.Column(tight=True, spacing=6)
        bloque_lotes = ft.Column(tight=True, spacing=6)
        pill_err_add, fijar_err_add = _crear_pill_error(page, paleta, oscuro)
        btn_guardar_modal = ft.Button(
            "Añadir al Inventario",
            bgcolor=paleta["primario"],
            color="#FFFFFF",
        )
        def ordenar_tallas(lista_t: list) -> list:
            return sorted(
                lista_t,
                key=lambda x: (0, int(x)) if str(x).isdigit() else (1, str(x)),
            )

        def resumir_tallas(lista_t: list) -> str:
            if not lista_t:
                return "Sin tallas seleccionadas"
            ord_t = ordenar_tallas(lista_t)
            primera = next(iter(ord_t), "")
            ultima = next(reversed(ord_t), "")
            if len(ord_t) == 1:
                return f"Talla {primera} (1 talla)"
            return f"{primera} – {ultima} ({len(ord_t)} tallas)"

        movil_modal = es_movil(page)
        ancho_in = (
            min(432, max(268, int((page.width or 390) - 64)))
            if movil_modal
            else 432
        )
        ancho_mitad = (ancho_in - 10) // 2 if movil_modal else 211
        ancho_ext = (ancho_in + 4) if movil_modal else 436

        def pintar_selector_tallas():
            bloque_selector.controls.clear()
            ref_sel = dd_ref_add.value
            tallas_ref = (
                mapa_catalogo[ref_sel]["tallas"]
                if (ref_sel and ref_sel in mapa_catalogo)
                else list()
            )
            caja_cab = ft.Container(
                width=ancho_in,
                height=44,
                margin=ft.Margin.only(top=7),
                bgcolor=paleta["input_bg"],
                border=ft.Border.all(1, paleta["borde"]),
                border_radius=10,
                padding=ft.Padding.symmetric(horizontal=12),
                content=ft.Row(
                    [
                        ft.Text(
                            resumir_tallas(estado_add["tallas_aplicadas"])
                            if tallas_ref
                            else "Primero elige una referencia",
                            size=13,
                            weight=ft.FontWeight.W_600 if tallas_ref else None,
                            color=paleta["texto"] if tallas_ref else paleta["texto_suave"],
                            expand=True,
                        ),
                        ft.Icon(
                            ft.Icons.ARROW_DROP_UP
                            if estado_add["panel_abierto"]
                            else ft.Icons.ARROW_DROP_DOWN,
                            size=20,
                            color=paleta["texto_suave"],
                        ),
                    ],
                    spacing=4,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            )
            etiqueta_cab = ft.Container(
                left=10,
                top=0,
                bgcolor=paleta["tarjeta"],
                padding=ft.Padding.symmetric(horizontal=4),
                content=ft.Text("Tallas seleccionadas", size=11, color=paleta["texto_suave"]),
            )
            bloque_selector.controls.append(
                ft.GestureDetector(
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_tap=alternar_panel_tallas if tallas_ref else None,
                    content=ft.Stack([caja_cab, etiqueta_cab], width=ancho_in, height=51),
                )
            )
            if not tallas_ref or not estado_add["panel_abierto"]:
                return

            todas_act = (
                len(estado_add["borrador_tallas"]) == len(tallas_ref) and len(tallas_ref) > 0
            )
            rango_act = estado_add["modo_rango"]
            btn_todas = ft.Container(
                expand=True,
                height=34,
                alignment=ft.Alignment(0, 0),
                border_radius=8,
                bgcolor=paleta["primario"] if todas_act else paleta["input_bg"],
                border=ft.Border.all(1, paleta["primario"] if todas_act else paleta["borde"]),
                on_click=lambda ev: tocar_todas(tallas_ref),
                content=ft.Text(
                    "Todas",
                    size=12,
                    weight=ft.FontWeight.W_600,
                    color="#FFFFFF" if todas_act else paleta["texto"],
                ),
            )
            btn_rango = ft.Container(
                expand=True,
                height=34,
                alignment=ft.Alignment(0, 0),
                border_radius=8,
                bgcolor=paleta["primario"] if rango_act else paleta["input_bg"],
                border=ft.Border.all(1, paleta["primario"] if rango_act else paleta["borde"]),
                on_click=lambda ev: alternar_rango(),
                content=ft.Text(
                    "Rango",
                    size=12,
                    weight=ft.FontWeight.W_600,
                    color="#FFFFFF" if rango_act else paleta["texto"],
                ),
            )
            bloque_selector.controls.append(
                ft.Container(
                    width=ancho_in,
                    content=ft.Row([btn_todas, btn_rango], spacing=6),
                )
            )
            if rango_act:
                aviso = (
                    "Elige la talla final"
                    if estado_add["inicio_rango"] is not None
                    else "Elige la talla inicial"
                )
                bloque_selector.controls.append(
                    ft.Text(aviso, size=11, color=paleta["primario"], weight=ft.FontWeight.W_600)
                )

            fila_celdas = list()
            for t in tallas_ref:
                sel = t in estado_add["borrador_tallas"]
                celda = ft.Container(
                    height=34,
                    alignment=ft.Alignment(0, 0),
                    border_radius=8,
                    bgcolor=paleta["primario"] if sel else paleta["input_bg"],
                    border=ft.Border.all(1, paleta["primario"] if sel else paleta["borde"]),
                    on_click=lambda ev, tv=t, tr=tallas_ref: tocar_talla_modal(tv, tr),
                    content=ft.Text(
                        t,
                        size=12,
                        weight=ft.FontWeight.W_600,
                        color="#FFFFFF" if sel else paleta["texto"],
                    ),
                )
                fila_celdas.append(
                    ft.GestureDetector(
                        expand=True,
                        mouse_cursor=ft.MouseCursor.CLICK,
                        content=celda,
                    )
                )
                if len(fila_celdas) == 6:
                    bloque_selector.controls.append(
                        ft.Container(width=ancho_in, content=ft.Row(fila_celdas, spacing=5))
                    )
                    fila_celdas = list()
            if fila_celdas:
                while len(fila_celdas) < 6:
                    fila_celdas.append(ft.Container(expand=True, height=34))
                bloque_selector.controls.append(
                    ft.Container(width=ancho_in, content=ft.Row(fila_celdas, spacing=5))
                )

            n_borr = len(estado_add["borrador_tallas"])
            btn_aplicar = ft.Container(
                width=ancho_in,
                height=36,
                alignment=ft.Alignment(0, 0),
                border_radius=8,
                bgcolor=paleta["primario"],
                content=ft.Text(
                    f"Aplicar ({n_borr} {'talla' if n_borr == 1 else 'tallas'})",
                    size=12,
                    weight=ft.FontWeight.W_600,
                    color="#FFFFFF",
                ),
            )
            bloque_selector.controls.append(
                ft.GestureDetector(
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_tap=aplicar_tallas,
                    content=btn_aplicar,
                )
            )

        def pintar_cantidades():
            bloque_cantidades.controls.clear()
            aplicadas = ordenar_tallas(estado_add["tallas_aplicadas"])
            if not aplicadas:
                return

            lbl_total = ft.Text("", size=12, weight=ft.FontWeight.W_600, color=paleta["texto"])

            def refrescar_total():
                suma = 0
                for t in aplicadas:
                    val_t = (estado_add["valores_talla"].get(t) or "").strip()
                    if val_t.isdigit():
                        suma += int(val_t)
                lbl_total.value = f"Total pares buenos: {suma}"

            compacto = len(aplicadas) > 6
            por_fila = 4 if compacto else 3
            ancho_tf = 84 if compacto else 112
            fila_tf = list()

            for t in aplicadas:
                def al_cambiar_cant(ev, tv=t):
                    estado_add["valores_talla"][tv] = ev.control.value or ""
                    refrescar_total()
                    page.update()

                tf = ft.TextField(
                    label=f"T.{t}" if compacto else f"Talla {t}",
                    value=estado_add["valores_talla"].get(t, ""),
                    width=ancho_tf,
                    dense=compacto,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=al_cambiar_cant,
                )
                fila_tf.append(tf)
                if len(fila_tf) == por_fila:
                    bloque_cantidades.controls.append(ft.Row(fila_tf, spacing=8))
                    fila_tf = list()
            if fila_tf:
                bloque_cantidades.controls.append(ft.Row(fila_tf, spacing=8))

            refrescar_total()
            bloque_cantidades.controls.append(
                ft.Row([lbl_total], alignment=ft.MainAxisAlignment.END)
            )

        def pintar_lotes():
            bloque_lotes.controls.clear()
            lotes = estado_add["lotes"]
            n_lotes = len(lotes)

            if not lotes:
                return

            total_buenos = sum(sum(lt["tallas_cantidades"].values()) for lt in lotes)
            total_danados = sum(lt["danadas"] for lt in lotes)
            resumen_top = f"{n_lotes} {'lote' if n_lotes == 1 else 'lotes'} • {total_buenos} buenos"
            if total_danados > 0:
                resumen_top = f"{resumen_top} • {total_danados} dañados"

            bloque_lotes.controls.append(
                ft.Row(
                    [
                        ft.Text(resumen_top, size=12, weight=ft.FontWeight.BOLD, color=paleta["texto"]),
                        ft.Text("Toca un lote para editar", size=10, color=paleta["texto_suave"]),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            )

            bg_hover = "#243750" if oscuro else "#EEF3F8"
            filas_resumen = list()
            for idx, lote in enumerate(lotes):
                suma_buenos = sum(lote["tallas_cantidades"].values())
                dano_txt = f" • {lote['danadas']} dañadas" if lote["danadas"] > 0 else ""
                texto_fila = (
                    f"{lote['ref']} • {lote['color']} • "
                    f"{len(lote['tallas_cantidades'])} tallas • {suma_buenos} buenos{dano_txt}"
                )
                fila_cont = ft.Container(
                    bgcolor=paleta["input_bg"],
                    border=ft.Border.all(1, paleta["borde"]),
                    border_radius=10,
                    padding=ft.Padding.only(left=10, right=2, top=4, bottom=4),
                    animate=ft.Animation(110, ft.AnimationCurve.EASE_OUT),
                    on_click=lambda ev, i=idx: cargar_lote_para_editar(i),
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.EDIT_OUTLINED, size=14, color=paleta["primario"]),
                            ft.Text(texto_fila, size=11, color=paleta["texto"], expand=True),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_size=15,
                                icon_color=paleta["error"],
                                tooltip="Quitar lote",
                                on_click=lambda ev, i=idx: quitar_lote(i),
                            ),
                        ],
                        spacing=6,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )

                def al_hover_lote(ev, cont=fila_cont):
                    encima = (str(ev.data).lower() == "true")
                    cont.bgcolor = bg_hover if encima else paleta["input_bg"]
                    cont.border = ft.Border.all(1, paleta["primario"] if encima else paleta["borde"])
                    cont.update()

                fila_cont.on_hover = al_hover_lote
                filas_resumen.append(
                    ft.GestureDetector(mouse_cursor=ft.MouseCursor.CLICK, content=fila_cont)
                )

            bloque_lotes.controls.append(
                ft.Container(
                    height=136 if n_lotes > 3 else None,
                    content=ft.Column(
                        filas_resumen,
                        tight=True,
                        spacing=5,
                        scroll=ft.ScrollMode.AUTO if n_lotes > 3 else None,
                    ),
                )
            )

        def alternar_panel_tallas(ev=None):
            if not dd_ref_add.value or dd_ref_add.value not in mapa_catalogo:
                return
            estado_add["panel_abierto"] = not estado_add["panel_abierto"]
            if estado_add["panel_abierto"]:
                estado_add["borrador_tallas"] = list(estado_add["tallas_aplicadas"])
            pintar_selector_tallas()
            try:
                bloque_selector.update()
            except Exception:
                pass
            page.update()

        def alternar_rango():
            estado_add["modo_rango"] = not estado_add["modo_rango"]
            estado_add["inicio_rango"] = None
            pintar_selector_tallas()
            page.update()

        def tocar_todas(tallas_ref: list):
            if len(estado_add["borrador_tallas"]) == len(tallas_ref):
                estado_add["borrador_tallas"] = list()
            else:
                estado_add["borrador_tallas"] = list(tallas_ref)
            estado_add["inicio_rango"] = None
            pintar_selector_tallas()
            page.update()

        def tocar_talla_modal(tv: str, tallas_ref: list):
            if estado_add["modo_rango"]:
                if estado_add["inicio_rango"] is None:
                    estado_add["inicio_rango"] = tv
                    estado_add["borrador_tallas"] = [tv]
                else:
                    i1 = tallas_ref.index(estado_add["inicio_rango"])
                    i2 = tallas_ref.index(tv)
                    estado_add["borrador_tallas"] = tallas_ref[min(i1, i2):max(i1, i2) + 1]
                    estado_add["inicio_rango"] = None
            elif tv in estado_add["borrador_tallas"]:
                estado_add["borrador_tallas"].remove(tv)
            else:
                estado_add["borrador_tallas"].append(tv)
            pintar_selector_tallas()
            page.update()

        def aplicar_tallas(ev=None):
            estado_add["tallas_aplicadas"] = list(estado_add["borrador_tallas"])
            estado_add["panel_abierto"] = False
            estado_add["modo_rango"] = False
            estado_add["inicio_rango"] = None
            pintar_selector_tallas()
            pintar_cantidades()
            try:
                bloque_selector.update()
                bloque_cantidades.update()
            except Exception:
                pass
            page.update()

        def al_elegir_referencia(ev):
            info = mapa_catalogo.get(dd_ref_add.value)
            if not info:
                return
            t_list = info["tallas"]
            c_list = info["colores"]
            lbl_rango_info.value = (
                f"Tallas permitidas: del {next(iter(t_list), '')} al {next(reversed(t_list), '')}"
            )
            dd_color_add.options = [ft.dropdown.Option(c, c) for c in c_list]
            dd_color_add.value = next(iter(c_list), None)
            estado_add["panel_abierto"] = True
            estado_add["modo_rango"] = False
            estado_add["inicio_rango"] = None
            estado_add["borrador_tallas"] = list()
            estado_add["tallas_aplicadas"] = list()
            estado_add["valores_talla"] = dict()
            pintar_selector_tallas()
            pintar_cantidades()
            page.update()

        dd_ref_add.on_select = al_elegir_referencia

        def construir_lote_actual():
            if not dd_ref_add.value:
                return None, "Elige referencia"
            if not dd_color_add.value:
                return None, "Elige un color"
            raw_d = (txt_danadas.value or "0").strip()
            if not raw_d.isdigit():
                return None, "Dañadas inválidas"
            cant_dan = int(raw_d)
            tallas_cant = dict()
            for t in ordenar_tallas(estado_add["tallas_aplicadas"]):
                txt_v = (estado_add["valores_talla"].get(t) or "").strip()
                if txt_v.isdigit() and int(txt_v) > 0:
                    tallas_cant[t] = int(txt_v)
            if not tallas_cant and cant_dan <= 0:
                if not estado_add["tallas_aplicadas"]:
                    return None, "Elige 1 talla"
                return None, "Mínimo 1 par"
            return {
                "ref": dd_ref_add.value,
                "color": dd_color_add.value,
                "tallas_cantidades": tallas_cant,
                "danadas": cant_dan,
            }, ""


        def agregar_otro_lote(ev):
            lote, err = construir_lote_actual()
            if err:
                fijar_err_add(err)
                page.update()
                return
            fijar_err_add("")
            estado_add["lotes"].append(lote)
            estado_add["tallas_aplicadas"] = list()
            estado_add["borrador_tallas"] = list()
            estado_add["valores_talla"] = dict()
            estado_add["panel_abierto"] = True
            txt_danadas.value = "0"
            nota_danadas.visible = False
            pintar_selector_tallas()
            pintar_cantidades()
            pintar_lotes()
            page.update()

        def actualizar_estilo_danadas(ev=None):
            raw = (txt_danadas.value or "0").strip()
            con_dano = raw.isdigit() and int(raw) > 0
            nota_danadas.visible = con_dano
            txt_danadas.border_color = "#F59E0B" if con_dano else paleta["borde"]
            dd_prensista.border_color = (
                "#F59E0B"
                if (con_dano and not (dd_prensista.value or "").strip())
                else paleta["borde"]
            )
            page.update()

        txt_danadas.on_change = actualizar_estilo_danadas
        dd_prensista.on_select = actualizar_estilo_danadas

        def cargar_lote_para_editar(idx: int):
            if not (0 <= idx < len(estado_add["lotes"])):
                return
            lote = estado_add["lotes"].pop(idx)
            ref_l = lote["ref"]
            dd_ref_add.value = ref_l
            info = mapa_catalogo.get(ref_l, {"tallas": list(), "colores": list()})
            t_list = info["tallas"]
            c_list = list(info["colores"])
            if lote["color"] not in c_list:
                c_list.append(lote["color"])
            lbl_rango_info.value = (
                f"Tallas permitidas: del {next(iter(t_list), '')} al {next(reversed(t_list), '')}"
            )
            dd_color_add.options = [ft.dropdown.Option(c, c) for c in c_list]
            dd_color_add.value = lote["color"]
            tallas_l = ordenar_tallas(list(lote["tallas_cantidades"].keys()))
            estado_add["tallas_aplicadas"] = tallas_l
            estado_add["borrador_tallas"] = list(tallas_l)
            estado_add["valores_talla"] = {
                t: str(c) for t, c in lote["tallas_cantidades"].items()
            }
            estado_add["panel_abierto"] = False
            estado_add["modo_rango"] = False
            estado_add["inicio_rango"] = None
            txt_danadas.value = str(lote["danadas"])
            fijar_err_add("")
            pintar_selector_tallas()
            pintar_cantidades()
            pintar_lotes()
            actualizar_estilo_danadas()

        def quitar_lote(idx: int):
            if 0 <= idx < len(estado_add["lotes"]):
                estado_add["lotes"].pop(idx)
            pintar_lotes()
            page.update()

        def confirmar_anadir(ev):
            lotes_finales = list(estado_add["lotes"])
            hay_borrador_activo = bool(estado_add["tallas_aplicadas"])
            if hay_borrador_activo or not lotes_finales:
                lote_act, err = construir_lote_actual()
                if err:
                    fijar_err_add(err)
                    page.update()
                    return
                lotes_finales.append(lote_act)

            prensista_txt = (dd_prensista.value or "").strip()
            total_danadas = sum(lt["danadas"] for lt in lotes_finales)
            if total_danadas > 0 and not prensista_txt:
                fijar_err_add("Falta prensista")
                page.update()
                return

            obs_txt = (txt_obs_add.value or "").strip()
            for lt in lotes_finales:
                if lt["tallas_cantidades"]:
                    exito, msg = anadir_stock_detallado(
                        lt["ref"],
                        lt["color"],
                        lt["tallas_cantidades"],
                        nombre_usuario,
                        prensista_txt,
                        obs_txt,
                    )
                    if not exito:
                        fijar_err_add(msg)
                        page.update()
                        return
                    refiladora_txt = (dd_refilado.value or "").strip()
                    if refiladora_txt:
                        _guardar_refiladora_lote(
                            lt["ref"],
                            lt["color"],
                            prensista_txt,
                            refiladora_txt,
                            len(lt["tallas_cantidades"]),
                        )
                if lt["danadas"] > 0:
                    _registrar_dano_prensa(
                        lt["ref"],
                        lt["color"],
                        lt["danadas"],
                        prensista_txt,
                        obs_txt,
                    )

            cerrar_add()
            actualizar_opciones_referencias()
            cargar_tabla_inventario()
            if len(lotes_finales) == 1:
                lt0 = next(iter(lotes_finales))
                t_map = lt0["tallas_cantidades"]
                if len(t_map) == 0:
                    detalle = f"{lt0['ref']} • {lt0['color']} • {lt0['danadas']} dañadas"
                if len(t_map) == 1:
                    detalle = f"{lt0['ref']} • T. {next(iter(t_map.keys()))} • {lt0['color']}"
                else:
                    detalle = f"{lt0['ref']} • {lt0['color']} • {len(t_map)} tallas"
                filas_ref = listar_inventario_suelas("", lt0["ref"], "", lt0["color"], "")
                quedo_bajo = any(
                    t_r in t_map and int(c_r) <= umbral_bajo
                    for _, _, t_r, _, c_r, _ in filas_ref
                )
            else:
                detalle = f"{len(lotes_finales)} lotes registrados"
                quedo_bajo = False
            mostrar_aviso_flotante(page, "AÑADIR", detalle, es_stock_bajo=quedo_bajo)

        btn_guardar_modal.on_click = confirmar_anadir
        btn_otro_lote = ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            content=ft.Container(
                width=406,
                height=40,
                alignment=ft.Alignment(0, 0),
                bgcolor=paleta["input_bg"],
                border=ft.Border.all(1, paleta["borde"]),
                border_radius=10,
                on_click=agregar_otro_lote,
                content=ft.Text(
                    "+ Agregar otro lote",
                    size=13,
                    weight=ft.FontWeight.W_600,
                    color=paleta["primario"],
                ),
            ),
        )
        pintar_selector_tallas()

        dd_prensista.width = ancho_mitad
        dd_refilado.width = ancho_mitad
        dd_ref_add.width = ancho_mitad
        dd_color_add.width = ancho_mitad
        txt_danadas.width = ancho_in
        txt_obs_add.width = ancho_in
        btn_otro_lote.content.width = ancho_in
        if movil_modal:
            pill_err_add.width = ancho_in
            pill_err_add.alignment = ft.Alignment(0, 0)

        cuerpo_add = ft.Container(
            width=None if movil_modal else ancho_ext,
            height=420 if movil_modal else 500,
            content=ft.Column(
                [
                    ft.Container(height=4),
                    ft.Container(
                        width=ancho_in,
                        content=ft.Row([dd_prensista, dd_refilado], spacing=10),
                    ),
                    ft.Divider(color=paleta["borde"], height=6),
                    ft.Container(
                        width=ancho_in,
                        content=ft.Row([dd_ref_add, dd_color_add], spacing=10),
                    ),
                    ft.Container(width=ancho_in, content=lbl_rango_info),
                    ft.Container(width=ancho_in, content=bloque_selector),
                    ft.Container(width=ancho_in, content=bloque_cantidades),
                    txt_danadas,
                    ft.Container(width=ancho_in, content=nota_danadas),
                    btn_otro_lote,
                    ft.Container(width=ancho_in, content=bloque_lotes),
                    txt_obs_add,
                ],
                tight=True,
                spacing=8,
                scroll=ft.ScrollMode.AUTO,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
        cerrar_add = abrir_modal_adaptativo(
            page,
            titulo_control=ft.Text(
                "Añadir Producción de Suelas",
                size=15 if movil_modal else 16,
                weight=ft.FontWeight.BOLD,
                color=paleta["texto"],
            ),
            cuerpo=cuerpo_add,
            texto_confirmar="Añadir al Inventario",
            al_confirmar=confirmar_anadir,
            aviso_pie=pill_err_add,
            title_padding=ft.Padding.only(left=14, right=8, top=12, bottom=2),
            content_padding=ft.Padding.symmetric(horizontal=10, vertical=2),
            actions_padding=ft.Padding.only(left=12, right=12, top=6, bottom=12),
        )

    def abrir_modal_movimiento_fila(suela_fila, tipo_defecto="QUITAR"):
        id_s, ref_s, talla_s, color_s, cant_s, _ = suela_fila
        actual_num = int(cant_s)
        tipo_inicial = (
            tipo_defecto
            if tipo_defecto in ("QUITAR", "DAÑO", "REASIGNAR")
            else "QUITAR"
        )
        estado_mov = {"tipo": tipo_inicial}

        def _fmt_pares(n: int) -> str:
            return "1 par" if n == 1 else f"{n:,} pares"

        lbl_nuevo_stock = ft.Text(
            _fmt_pares(max(0, actual_num - 1)),
            size=15,
            weight=ft.FontWeight.BOLD,
            color=paleta["texto"],
        )
        txt_cant = ft.TextField(
            value="1",
            text_align=ft.TextAlign.CENTER,
            text_size=15,
            text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, color=paleta["texto"]),
            border=ft.InputBorder.NONE,
            dense=True,
            expand=True,
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        nota_dano = ft.Text(
            "Descuenta del inventario disponible por daño en bodega.",
            size=11,
            color=paleta["alerta"],
            visible=(tipo_inicial == "DAÑO"),
        )
        txt_obs = ft.TextField(
            label="Observación (opcional)",
            width=360,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border_color=paleta["borde"],
            color=paleta["texto"],
        )
        estado_err = {"activo": False}
        pill_err, fijar_err = _crear_pill_error(page, paleta, oscuro)

        fila_tipos = ft.Row(spacing=8)
        caja_cantidad = ft.Container(
            width=360,
            height=44,
            border_radius=10,
            bgcolor=paleta["input_bg"],
            border=ft.Border.all(1.5, paleta["primario"]),
            padding=ft.Padding.symmetric(horizontal=6),
        )

        def _calcular_nuevo():
            raw = (txt_cant.value or "").strip()
            val = int(raw) if raw.isdigit() else 0
            if estado_mov["tipo"] == "REASIGNAR":
                return val
            return actual_num - val

        def refrescar_vista():
            es_dano = (estado_mov["tipo"] == "DAÑO")
            nuevo = _calcular_nuevo()
            lbl_nuevo_stock.value = _fmt_pares(nuevo)
            lbl_nuevo_stock.color = paleta["error"] if nuevo < 0 else paleta["texto"]
            nota_dano.visible = es_dano
            if estado_err["activo"]:
                caja_cantidad.bgcolor = "#451A1A" if oscuro else "#FEF2F2"
                caja_cantidad.border = ft.Border.all(1.5, paleta["error"])
            else:
                caja_cantidad.bgcolor = paleta["input_bg"]
                caja_cantidad.border = ft.Border.all(
                    1.5,
                    "#F59E0B" if es_dano else paleta["primario"],
                )

            pintar_tipos()
            page.update()

        def pintar_tipos():
            fila_tipos.controls.clear()
            opciones = [
                ("QUITAR", "Quitar"),
                ("DAÑO", "Daño"),
                ("REASIGNAR", "Reasignar"),
            ]
            for clave, texto_op in opciones:
                activa = (estado_mov["tipo"] == clave)
                es_dano_op = (clave == "DAÑO")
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

        def limpiar_err():
            estado_err["activo"] = False
            fijar_err("")

        def elegir_tipo(clave: str):
            estado_mov["tipo"] = clave
            if clave == "REASIGNAR":
                txt_cant.value = str(actual_num)
            elif (txt_cant.value or "").strip() in ("", "0"):
                txt_cant.value = "1"
            limpiar_err()
            refrescar_vista()

        def variar_cantidad(delta: int):
            raw = (txt_cant.value or "").strip()
            base = int(raw) if raw.isdigit() else 0
            minimo = 0 if estado_mov["tipo"] == "REASIGNAR" else 1
            txt_cant.value = str(max(minimo, base + delta))
            limpiar_err()
            refrescar_vista()

        txt_cant.on_change = lambda ev: (limpiar_err(), refrescar_vista())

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
        caja_cantidad.content = ft.Row(
            [btn_menos, txt_cant, btn_mas],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=6,
        )

        tarjeta_resumen = ft.Container(
            width=360,
            bgcolor=paleta["input_bg"],
            border=ft.Border.all(1, paleta["borde"]),
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("Disponible actual", size=11, color=paleta["texto_suave"]),
                            ft.Text(
                                _fmt_pares(actual_num),
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=paleta["texto"],
                            ),
                        ],
                        tight=True,
                        spacing=1,
                    ),
                    ft.Icon(ft.Icons.ARROW_FORWARD, size=18, color=paleta["texto_suave"]),
                    ft.Column(
                        [
                            ft.Text("Nuevo stock", size=11, color=paleta["texto_suave"]),
                            lbl_nuevo_stock,
                        ],
                        tight=True,
                        spacing=1,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

        def confirmar(e):
            if not txt_cant.value or not txt_cant.value.strip().isdigit():
                estado_err["activo"] = True
                fijar_err("Número inválido")
                refrescar_vista()
                return
            val = int(txt_cant.value.strip())
            tipo_sel = estado_mov["tipo"]
            if tipo_sel != "REASIGNAR" and val <= 0:
                estado_err["activo"] = True
                fijar_err("Mínimo 1 par")
                refrescar_vista()
                return
            if tipo_sel != "REASIGNAR" and val > actual_num:
                estado_err["activo"] = True
                fijar_err("Supera disponible")
                refrescar_vista()
                return

            exito, msg = registrar_movimiento_suela(
                id_s,
                tipo_sel,
                val,
                nombre_usuario,
                "",
                txt_obs.value.strip(),
            )
            if exito:
                cerrar_mov()
                cargar_tabla_inventario()
                filas_item = listar_inventario_suelas(str(id_s), "", "", "", "")
                quedo_bajo = any(int(c_r) <= umbral_bajo for _, _, _, _, c_r, _ in filas_item)
                mostrar_aviso_flotante(
                    page,
                    tipo_sel,
                    f"{ref_s} • T. {talla_s} • {color_s}",
                    es_stock_bajo=quedo_bajo,
                )
            else:
                estado_err["activo"] = True
                fijar_err(msg)
                refrescar_vista()

        pintar_tipos()
        movil_mov = es_movil(page)
        cuerpo_mov = ft.Column(
            [
                tarjeta_resumen,
                ft.Text("Tipo de movimiento", size=12, color=paleta["texto_suave"]),
                fila_tipos,
                ft.Text("Cantidad (pares)", size=12, color=paleta["texto_suave"]),
                caja_cantidad,
                nota_dano,
                txt_obs,
            ],
            tight=True,
            width=None if movil_mov else 360,
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        titulo_mov = ft.Column(
            [
                ft.Text("Ajustar stock", size=16, weight=ft.FontWeight.BOLD, color=paleta["texto"]),
                ft.Text(f"{ref_s} • Talla {talla_s} • {color_s}", size=12, color=paleta["texto_suave"]),
            ],
            tight=True,
            spacing=1,
        )
        cerrar_mov = abrir_modal_adaptativo(
            page,
            titulo_control=titulo_mov,
            cuerpo=cuerpo_mov,
            texto_confirmar="Guardar ajuste",
            al_confirmar=confirmar,
            aviso_pie=pill_err,
        )

    def cargar_tabla_inventario():
        tabla_suelas.rows.clear()
        lista_suelas_movil.controls.clear()
        est_f = filtros_ui["estado"]
        resultados = listar_inventario_suelas("", "TODAS", "", "", "")

        if est_f["ref"] and est_f["ref"] != "TODAS":
            ref_obj = est_f["ref"].strip().lower()
            resultados = [s for s in resultados if str(s[1]).strip().lower() == ref_obj]

        if est_f["tallas"]:
            tallas_set = {str(t).strip() for t in est_f["tallas"]}
            resultados = [s for s in resultados if str(s[2]).strip() in tallas_set]

        if est_f["color"] and est_f["color"] != "TODOS":
            col_obj = est_f["color"].strip().lower()
            resultados = [s for s in resultados if str(s[3]).strip().lower() == col_obj]

        fd = est_f["fecha_desde"]
        fh = est_f["fecha_hasta"]
        if fd is not None:
            fin = fh if fh is not None else fd
            resultados = [
                s
                for s in resultados
                if s[5] is not None and fd <= a_hora_colombia(s[5]).date() <= fin
            ]

        bajos_totales = sum(1 for _, _, _, _, cant_s, _ in resultados if int(cant_s) <= umbral_bajo)
        estado_bajo_conteo["n"] = bajos_totales
        pintar_boton_bajo(bajos_totales)

        visibles = (
            [s for s in resultados if int(s[4]) <= umbral_bajo]
            if estado_vista["solo_bajo"]
            else resultados
        )
        if estado_vista["orden_talla"] in ("ASC", "DESC"):
            def clave_talla(fila):
                t_txt = str(fila[2]).strip()
                return (0, int(t_txt)) if t_txt.isdigit() else (1, t_txt)

            visibles = sorted(
                visibles,
                key=clave_talla,
                reverse=(estado_vista["orden_talla"] == "DESC"),
            )

        total_pares = sum(int(cant_s) for _, _, _, _, cant_s, _ in visibles)
        lbl_resumen.value = f"{len(visibles)} registros • {total_pares:,} pares"

        fondo_fila_baja = "#2F2617" if oscuro else "#FFFBEB"
        bg_etiqueta_baja = "#4A3516" if oscuro else "#FEF3C7"
        color_etiqueta_baja = "#FCD34D" if oscuro else "#92400E"

        for s in visibles:
            _, ref_s, talla_s, color_s, cant_s, fecha_act = s
            es_bajo = int(cant_s) <= umbral_bajo
            fecha_str = formatear_fecha_colombia(fecha_act)
            texto_cant = "1 par" if int(cant_s) == 1 else f"{int(cant_s):,} pares"

            celda_cantidad = (
                ft.Column(
                    [
                        ft.Text(texto_cant, weight=ft.FontWeight.BOLD, color=paleta["texto"]),
                        ft.Container(
                            bgcolor=bg_etiqueta_baja,
                            border_radius=10,
                            padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                            content=ft.Text("Stock bajo", size=10, color=color_etiqueta_baja, weight=ft.FontWeight.W_600),
                        ),
                    ],
                    tight=True,
                    spacing=2,
                )
                if es_bajo
                else ft.Text(texto_cant, weight=ft.FontWeight.BOLD, color=paleta["texto"])
            )

            btn_ajustar = _crear_boton_accion(
                "Ajustar",
                ft.Icons.SWAP_HORIZ,
                lambda e, f=s: abrir_modal_movimiento_fila(f, "QUITAR"),
                paleta,
                oscuro,
                primario=False,
                altura=34,
            )
            if es_movil(page):
                id_s, ref_s, talla_s, color_s, cant_s, fecha_s = s
                cant_num = int(cant_s)
                es_bajo = cant_num <= umbral_bajo
                texto_pares = "1 par" if cant_num == 1 else f"{cant_num:,} pares"
                fila_media_mov = (
                    [
                        ft.Container(
                            bgcolor="#4A3516" if oscuro else "#FEF3C7",
                            border=ft.Border.all(1, "#F59E0B" if oscuro else "#FCD34D"),
                            border_radius=8,
                            padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                            content=ft.Text(
                                "Stock bajo",
                                size=11,
                                weight=ft.FontWeight.W_600,
                                color="#FCD34D" if oscuro else "#92400E",
                            ),
                        )
                    ]
                    if es_bajo
                    else None
                )
                btn_ajustar_mov = ft.GestureDetector(
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_tap=lambda ev, f=s: abrir_modal_movimiento_fila(f),
                    content=ft.Container(
                        height=32,
                        padding=ft.Padding.symmetric(horizontal=12),
                        alignment=ft.Alignment(0, 0),
                        border_radius=8,
                        bgcolor=paleta["tarjeta"],
                        border=ft.Border.all(1, paleta["borde"]),
                        content=ft.Text(
                            "Ajustar",
                            size=12,
                            weight=ft.FontWeight.W_600,
                            color=paleta["texto"],
                        ),
                    ),
                )
                fecha_txt = formatear_fecha_colombia(fecha_s) if fecha_s else "-"
                lista_suelas_movil.controls.append(
                    crear_tarjeta_movil_registro(
                        paleta,
                        oscuro,
                        titulo=str(ref_s),
                        subtitulo=f"Talla {talla_s} • {color_s}",
                        valor_derecha=texto_pares,
                        fila_media=fila_media_mov,
                        pie_texto=f"Actualizado: {fecha_txt}",
                        acciones_pie=[btn_ajustar_mov],
                        destacado_ambar=es_bajo,
                    )
                )
            else:
                tabla_suelas.rows.append(
                    ft.DataRow(
                        color=fondo_fila_baja if es_bajo else None,
                        cells=[
                            ft.DataCell(ft.Text(ref_s, weight=ft.FontWeight.BOLD, color=paleta["texto"])),
                            ft.DataCell(ft.Text(talla_s, color=paleta["texto"])),
                            ft.DataCell(ft.Text(color_s, color=paleta["texto"])),
                            ft.DataCell(celda_cantidad),
                            ft.DataCell(ft.Text(fecha_str, color=paleta["texto_suave"])),
                            ft.DataCell(btn_ajustar),
                        ],
                    )
                )
        page.update()

    def abrir_gestion_refs(e):
        mostrar_gestion_referencias(
            page,
            al_volver=lambda e: mostrar_vista_suelas(page, datos_usuario, al_volver),
        )

    def abrir_historial(e):
        mostrar_historial_suelas(
            page,
            datos_usuario,
            al_volver=lambda e: mostrar_vista_suelas(page, datos_usuario, al_volver),
        )

    actualizar_opciones_referencias()
    cargar_tabla_inventario()

    movil = es_movil(page)
    btn_anadir = _crear_boton_accion(
        "Añadir",
        ft.Icons.ADD,
        abrir_modal_anadir_nuevo,
        paleta,
        oscuro,
        primario=True,
    )
    fila_botones = [btn_anadir]
    if puede_gestionar_refs:
        fila_botones.append(
            _crear_boton_accion(
                "Referencias" if movil else "Gestionar Referencias",
                ft.Icons.CATEGORY_OUTLINED,
                abrir_gestion_refs,
                paleta,
                oscuro,
            )
        )
    fila_botones.append(
        _crear_boton_accion(
            "Historial" if movil else "Historial de Movimientos",
            ft.Icons.HISTORY,
            abrir_historial,
            paleta,
            oscuro,
        )
    )

    btn_limpiar = _crear_boton_accion("Limpiar", ft.Icons.CLOSE, limpiar_filtros, paleta, oscuro, altura=44)
    btn_limpiar_alineado = ft.Container(margin=ft.Margin.only(top=7), content=btn_limpiar)
    btn_bajo_alineado = ft.Container(margin=ft.Margin.only(top=7), content=btn_filtro_bajo)

    ctrl_ref, ctrl_talla, ctrl_color, ctrl_fecha = filtros_ui["controles"]
    if movil:
        for item_f in (ctrl_ref, ctrl_talla, ctrl_color, ctrl_fecha):
            item_f.expand = True
            stk_f = item_f.content
            if hasattr(stk_f, "width"):
                stk_f.width = None
            if hasattr(stk_f, "controls") and stk_f.controls:
                caja_f = stk_f.controls[0]
                caja_f.width = None
                caja_f.left = 0
                caja_f.right = 0
        btn_limpiar_alineado.expand = True
        btn_bajo_alineado.expand = True
    
    bloque_filtros = (
        ft.Column(
            [
                ft.Row([ctrl_ref, ctrl_talla], spacing=8),
                ft.Row([ctrl_color, ctrl_fecha], spacing=8),
                ft.Row(
                    [btn_limpiar_alineado, btn_bajo_alineado],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            tight=True,
            spacing=8,
        )
        if movil
        else ft.Row(
            [
                ft.Row(
                    list(filtros_ui["controles"]) + [btn_limpiar_alineado],
                    wrap=True,
                    spacing=10,
                    run_spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    expand=True,
                ),
                btn_bajo_alineado,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        )
    )

    tabla_suelas.expand = not movil
    if movil:
        bloque_tabla = lista_suelas_movil
    elif (page.width or 1024) < 900:
        bloque_tabla = ft.Row([tabla_suelas], scroll=ft.ScrollMode.AUTO)
    else:
        bloque_tabla = ft.Row([tabla_suelas], expand=True)

    if movil:
        for gd in fila_botones:
            cont_btn = gd.content
            cont_btn.padding = ft.Padding.symmetric(horizontal=8)
            cont_btn.alignment = ft.Alignment(0, 0)
            cont_btn.content.spacing = 4
            gd.expand = True

    fila_superior_acciones = (
        ft.Row(
            fila_botones,
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        if movil
        else ft.Row(
            [
                ft.Row(fila_botones, wrap=True, spacing=10, run_spacing=10),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            wrap=True,
            run_spacing=8,
        )
    )

    pie_tabla = ft.Row(
        [lbl_resumen],
        alignment=ft.MainAxisAlignment.END,
    )

    tarjeta_inventario = ft.Container(
        bgcolor=paleta["tarjeta"],
        border=ft.Border.all(1, paleta["borde"]),
        border_radius=14,
        padding=12 if movil else 16,
        content=ft.Column(
            [
                bloque_filtros,
                bloque_tabla,
                pie_tabla,
            ],
            tight=True,
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )

    tarjeta_inventario = ft.Container(
        bgcolor=paleta["tarjeta"],
        border=ft.Border.all(1, paleta["borde"]),
        border_radius=14,
        padding=12 if movil else 16,
        content=ft.Column(
            [
                bloque_filtros,
                bloque_tabla,
                pie_tabla,
            ],
            tight=True,
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )

    envolver_modulo(
        page,
        "Inventario de Suelas",
        al_volver,
        [
            fila_superior_acciones,
            tarjeta_inventario,
        ],
        al_recargar=lambda: mostrar_vista_suelas(page, datos_usuario, al_volver),
    )

if __name__ == "__main__":
    def prueba_suelas(page: ft.Page):
        datos_prueba = (1, "Admin Prueba", "admin", "Gerencia")
        mostrar_vista_suelas(page, datos_prueba, lambda e: print("Volver"))
    ft.run(prueba_suelas)