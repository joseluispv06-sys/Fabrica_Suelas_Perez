import calendar
from datetime import date, datetime, timedelta, timezone
import flet as ft
from interfaces.tema import obtener_paleta, obtener_modo_oscuro, es_movil

MESES_ES = (
    "",
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
)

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

def _caja_selector(etiqueta: str, texto_inicial: str, color_inicial: str, icono, ancho: int, paleta: dict, al_abrir):
    slot_valor = ft.Container(
        expand=True,
        content=ft.Text(texto_inicial, size=13, color=color_inicial, no_wrap=True),
    )
    caja = ft.Container(
        width=ancho,
        height=44,
        margin=ft.Margin.only(top=7),
        bgcolor=paleta["input_bg"],
        border=ft.Border.all(1, paleta["borde"]),
        border_radius=10,
        padding=ft.Padding.symmetric(horizontal=12),
        on_click=al_abrir,
        content=ft.Row(
            [
                slot_valor,
                ft.Icon(icono, size=18, color=paleta["texto_suave"]),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=6,
        ),
    )
    _aplicar_hover(
        caja,
        "#1A2A3F" if paleta["modo"] == "oscuro" else "#F1F5F9",
        ft.Border.all(1, paleta["primario"]),
    )
    etiqueta_borde = ft.Container(
        left=10,
        top=0,
        bgcolor=paleta["tarjeta"],
        padding=ft.Padding.symmetric(horizontal=4),
        content=ft.Text(etiqueta, size=11, color=paleta["texto_suave"]),
    )
    exterior = ft.GestureDetector(
        mouse_cursor=ft.MouseCursor.CLICK,
        content=ft.Stack([caja, etiqueta_borde], width=ancho, height=51),
    )
    return exterior, slot_valor
def crear_filtros_suelas(
    page: ft.Page,
    obtener_contexto,
    al_cambiar,
    top_pc: int = 200,
    desplazamiento_despues_talla: int = 0,
):
    estado = {
        "ref": "TODAS",
        "tallas": list(),
        "color": "TODOS",
        "fecha_desde": None,
        "fecha_hasta": None,
        "modo_rango": False,
        "esperando_fin": False,
        "mes": date.today().month,
        "anio": date.today().year,
    }

    paleta = obtener_paleta(page)
    ext_ref, slot_ref = _caja_selector(
        "Referencia", "Todas", paleta["texto"], ft.Icons.KEYBOARD_ARROW_DOWN, 195, paleta, lambda e: abrir_referencia(e)
    )
    ext_talla, slot_talla = _caja_selector(
        "Talla", "Todas", paleta["texto"], ft.Icons.KEYBOARD_ARROW_DOWN, 115, paleta, lambda e: abrir_talla(e)
    )
    ext_color, slot_color = _caja_selector(
        "Color", "Todos", paleta["texto"], ft.Icons.KEYBOARD_ARROW_DOWN, 155, paleta, lambda e: abrir_color(e)
    )
    ext_fecha, slot_fecha = _caja_selector(
        "Fecha", "AAAA-MM-DD", paleta["texto_suave"], ft.Icons.CALENDAR_TODAY_OUTLINED, 215, paleta, lambda e: abrir_fecha(e)
    )

    def _fijar_slot(slot: ft.Container, texto: str, color: str):
        slot.content = ft.Text(texto, size=13, color=color, no_wrap=True)
        try:
            slot.update()
        except Exception:
            pass

    def refrescar_etiquetas():
        pal = obtener_paleta(page)
        _fijar_slot(slot_ref, "Todas" if estado["ref"] == "TODAS" else str(estado["ref"]), pal["texto"])
        tallas_sel = sorted(
            estado["tallas"],
            key=lambda x: (0, int(x)) if str(x).isdigit() else (1, str(x)),
        )
        _fijar_slot(slot_talla, ", ".join(tallas_sel) if tallas_sel else "Todas", pal["texto"])
        _fijar_slot(slot_color, "Todos" if estado["color"] == "TODOS" else str(estado["color"]), pal["texto"])

        fd = estado["fecha_desde"]
        fh = estado["fecha_hasta"]
        if fd and fh and fd != fh:
            _fijar_slot(slot_fecha, f"{fd.strftime('%Y-%m-%d')} → {fh.strftime('%Y-%m-%d')}", pal["texto"])
        elif fd:
            _fijar_slot(slot_fecha, fd.strftime("%Y-%m-%d"), pal["texto"])
        else:
            _fijar_slot(slot_fecha, "AAAA-MM-DD", pal["texto_suave"])
        page.update()

    def abrir_panel(contenido: ft.Control, left_pc: int, ancho_pc: int, top_movil: int = None):
        paleta = obtener_paleta(page)
        oscuro = obtener_modo_oscuro(page)
        movil = es_movil(page)
        top_fila1_movil = 140 if desplazamiento_despues_talla > 0 else 196
        top_uso = (top_movil if top_movil is not None else top_fila1_movil) if movil else top_pc


        previo = getattr(page, "_popover_filtro_suelas", None)
        if previo is not None and previo in page.overlay:
            page.overlay.remove(previo)

        capa = {"ctrl": None}

        def cerrar(ev=None):
            actual = capa["ctrl"]
            if actual is not None and actual in page.overlay:
                page.overlay.remove(actual)
                page.update()

        tarjeta_flotante = ft.Container(
            left=14 if movil else left_pc,
            right=14 if movil else None,
            top=top_uso,
            width=None if movil else ancho_pc,
            bgcolor=paleta["tarjeta"],
            border=ft.Border.all(1, paleta["borde"]),
            border_radius=12,
            padding=10,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=18,
                color="#55000000" if oscuro else "#240F172A",
                offset=ft.Offset(0, 8),
            ),
            content=contenido,
        )

        fondo_transparente = ft.Container(
            left=0,
            right=0,
            top=0,
            bottom=0,
            bgcolor="transparent",
            on_click=cerrar,
        )

        contenedor = ft.Stack([fondo_transparente, tarjeta_flotante], expand=True)
        capa["ctrl"] = contenedor
        setattr(page, "_popover_filtro_suelas", contenedor)
        page.overlay.append(contenedor)
        page.update()
        return cerrar
    def abrir_referencia(e):
        pal = obtener_paleta(page)
        oscuro = obtener_modo_oscuro(page)
        ctx = obtener_contexto()
        opciones = ["TODAS"] + list(ctx["referencias"])
        filas = list()
        cerrar_ref = {"fn": None}

        for op in opciones:
            activa = (estado["ref"] == op)
            texto_op = "Todas" if op == "TODAS" else op

            def elegir(ev, val=op):
                estado["ref"] = val
                nuevo_ctx = obtener_contexto(val)
                estado["tallas"] = [
                    t for t in estado["tallas"] if t in nuevo_ctx["tallas_habilitadas"]
                ]
                if estado["color"] != "TODOS" and estado["color"] not in nuevo_ctx["colores"]:
                    estado["color"] = "TODOS"
                if cerrar_ref["fn"]:
                    cerrar_ref["fn"]()
                refrescar_etiquetas()
                al_cambiar()

            fila_op = ft.Container(
                bgcolor=("#243750" if oscuro else "#EEF3F8") if activa else None,
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=12, vertical=9),
                on_click=elegir,
                content=ft.Row(
                    [
                        ft.Text(
                            texto_op,
                            size=13,
                            weight=ft.FontWeight.W_600 if activa else None,
                            color=pal["texto"],
                            expand=True,
                        ),
                        ft.Icon(ft.Icons.CHECK, size=16, color=pal["primario"], visible=activa),
                    ]
                ),
            )
            if not activa:
                _aplicar_hover(fila_op, "#243750" if oscuro else "#E8EFF6")
            filas.append(ft.GestureDetector(mouse_cursor=ft.MouseCursor.CLICK, content=fila_op))

        cerrar_ref["fn"] = abrir_panel(
            ft.Column(filas, tight=True, spacing=3, scroll=ft.ScrollMode.AUTO),
            left_pc=100,
            ancho_pc=230,
        )

    def abrir_talla(e):
        pal = obtener_paleta(page)
        oscuro = obtener_modo_oscuro(page)
        ctx = obtener_contexto(estado["ref"])
        curva = list(ctx["tallas_curva"])
        habilitadas = set(ctx["tallas_habilitadas"])
        borrador = list(estado["tallas"])
        modo_sel = {"valor": "RANGO" if len(borrador) > 1 else "TODAS"}
        cerrar_t = {"fn": None}
        cuerpo_talla = ft.Column(tight=True, spacing=10)

        def pintar_talla():
            cuerpo_talla.controls.clear()
            es_todas = modo_sel["valor"] == "TODAS"

            def elegir_modo(nuevo_modo: str):
                modo_sel["valor"] = nuevo_modo
                if nuevo_modo == "TODAS":
                    borrador.clear()
                    borrador.extend([t for t in curva if t in habilitadas])
                pintar_talla()
                page.update()

            riel_modo = ft.Container(
                bgcolor=pal["input_bg"],
                border=ft.Border.all(1, pal["borde"]),
                border_radius=10,
                padding=3,
                content=ft.Row(
                    [
                        ft.GestureDetector(
                            expand=True,
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=lambda ev: elegir_modo("TODAS"),
                            content=ft.Container(
                                height=32,
                                alignment=ft.Alignment(0, 0),
                                border_radius=8,
                                bgcolor=pal["primario"] if es_todas else "transparent",
                                content=ft.Text(
                                    "Todas",
                                    size=12,
                                    weight=ft.FontWeight.W_600,
                                    color="#FFFFFF" if es_todas else pal["texto"],
                                ),
                            ),
                        ),
                        ft.GestureDetector(
                            expand=True,
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=lambda ev: elegir_modo("RANGO"),
                            content=ft.Container(
                                height=32,
                                alignment=ft.Alignment(0, 0),
                                border_radius=8,
                                bgcolor=pal["primario"] if not es_todas else "transparent",
                                content=ft.Text(
                                    "Rango",
                                    size=12,
                                    weight=ft.FontWeight.W_600,
                                    color="#FFFFFF" if not es_todas else pal["texto"],
                                ),
                            ),
                        ),
                    ],
                    spacing=4,
                ),
            )
            cuerpo_talla.controls.append(riel_modo)

            fila_celdas = list()
            for t in curva:
                hab = t in habilitadas
                sel = t in borrador

                def tocar_t(ev, tv=t, activa=hab):
                    if not activa:
                        return
                    if modo_sel["valor"] == "RANGO" and len(borrador) == 1:
                        t0 = next(iter(borrador))
                        if t0.isdigit() and tv.isdigit():
                            ini, fin = sorted([int(t0), int(tv)])
                            borrador.clear()
                            borrador.extend(
                                [str(n) for n in range(ini, fin + 1) if str(n) in habilitadas]
                            )
                        elif tv in borrador:
                            borrador.remove(tv)
                        else:
                            borrador.append(tv)
                    elif tv in borrador:
                        borrador.remove(tv)
                    else:
                        borrador.append(tv)
                    pintar_talla()
                    page.update()

                celda = ft.Container(
                    height=34,
                    alignment=ft.Alignment(0, 0),
                    border_radius=8,
                    opacity=1.0 if hab else 0.35,
                    bgcolor=pal["primario"] if sel else pal["input_bg"],
                    border=ft.Border.all(1, pal["primario"] if sel else pal["borde"]),
                    content=ft.Text(
                        t,
                        size=12,
                        weight=ft.FontWeight.W_600 if sel else ft.FontWeight.W_500,
                        color="#FFFFFF" if sel else pal["texto"],
                    ),
                )
                fila_celdas.append(
                    ft.GestureDetector(
                        expand=True,
                        mouse_cursor=ft.MouseCursor.CLICK if hab else ft.MouseCursor.BASIC,
                        on_tap=tocar_t,
                        content=celda,
                    )
                )
                if len(fila_celdas) == 7:
                    cuerpo_talla.controls.append(ft.Row(fila_celdas, spacing=5))
                    fila_celdas = list()

            if fila_celdas:
                while len(fila_celdas) < 7:
                    fila_celdas.append(ft.Container(expand=True, height=34))
                cuerpo_talla.controls.append(ft.Row(fila_celdas, spacing=5))

            def limpiar_tallas(ev):
                borrador.clear()
                estado["tallas"] = list()
                refrescar_etiquetas()
                al_cambiar()
                pintar_talla()
                page.update()

            def aplicar_tallas(ev):
                estado["tallas"] = sorted(
                    borrador,
                    key=lambda x: (0, int(x)) if str(x).isdigit() else (1, str(x)),
                )
                if cerrar_t["fn"]:
                    cerrar_t["fn"]()
                refrescar_etiquetas()
                al_cambiar()

            btn_limpiar_t = ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=limpiar_tallas,
                content=ft.Container(
                    height=38,
                    padding=ft.Padding.symmetric(horizontal=14),
                    alignment=ft.Alignment(0, 0),
                    border_radius=9,
                    bgcolor=pal["input_bg"],
                    border=ft.Border.all(1, pal["borde"]),
                    content=ft.Text(
                        "Limpiar",
                        size=12,
                        weight=ft.FontWeight.W_600,
                        color=pal["texto"],
                    ),
                ),
            )
            btn_aplicar_t = ft.GestureDetector(
                expand=True,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=aplicar_tallas,
                content=ft.Container(
                    height=38,
                    alignment=ft.Alignment(0, 0),
                    border_radius=9,
                    bgcolor=pal["primario"],
                    content=ft.Text(
                        "Aplicar",
                        size=12,
                        weight=ft.FontWeight.W_600,
                        color="#FFFFFF",
                    ),
                ),
            )
            cuerpo_talla.controls.append(
                ft.Row([btn_limpiar_t, btn_aplicar_t], spacing=8)
            )

        pintar_talla()
        cerrar_t["fn"] = abrir_panel(
            cuerpo_talla,
            left_pc=305,
            ancho_pc=312,
        )

    def abrir_color(e):
        pal = obtener_paleta(page)
        oscuro = obtener_modo_oscuro(page)
        ctx = obtener_contexto(estado["ref"])
        opciones = ["TODOS"] + list(ctx["colores"])
        filas = list()
        cerrar_c = {"fn": None}

        for op in opciones:
            activa = (estado["color"] == op)
            texto_op = "Todos" if op == "TODOS" else op

            def elegir_col(ev, val=op):
                estado["color"] = val
                if cerrar_c["fn"]:
                    cerrar_c["fn"]()
                refrescar_etiquetas()
                al_cambiar()

            fila_op = ft.Container(
                bgcolor=("#243750" if oscuro else "#EEF3F8") if activa else None,
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=12, vertical=9),
                on_click=elegir_col,
                content=ft.Row(
                    [
                        ft.Text(
                            texto_op,
                            size=13,
                            weight=ft.FontWeight.W_600 if activa else None,
                            color=pal["texto"],
                            expand=True,
                        ),
                        ft.Icon(ft.Icons.CHECK, size=16, color=pal["primario"], visible=activa),
                    ]
                ),
            )
            if not activa:
                _aplicar_hover(fila_op, "#243750" if oscuro else "#E8EFF6")
            filas.append(ft.GestureDetector(mouse_cursor=ft.MouseCursor.CLICK, content=fila_op))

        cerrar_c["fn"] = abrir_panel(
            ft.Column(filas, tight=True, spacing=3, scroll=ft.ScrollMode.AUTO),
            left_pc=430 + desplazamiento_despues_talla,
            ancho_pc=220,
            top_movil=203 if desplazamiento_despues_talla > 0 else 255,
        )

    def abrir_fecha(e):
        pal = obtener_paleta(page)
        oscuro = obtener_modo_oscuro(page)
        hoy = datetime.now(timezone(timedelta(hours=-5))).date()
        base_ini = estado["fecha_desde"] or hoy
        borrador_f = {
            "desde": estado["fecha_desde"],
            "hasta": estado["fecha_hasta"],
            "anio": base_ini.year,
            "mes": base_ini.month,
            "atajo": (
                "RANGO"
                if (
                    estado["fecha_desde"]
                    and estado["fecha_hasta"]
                    and estado["fecha_desde"] != estado["fecha_hasta"]
                )
                else ""
            ),
        }
        cerrar_f = {"fn": None}
        contenedor_cal = ft.Column(tight=True, spacing=10)

        nombres_mes = [
            "",
            "Enero",
            "Febrero",
            "Marzo",
            "Abril",
            "Mayo",
            "Junio",
            "Julio",
            "Agosto",
            "Septiembre",
            "Octubre",
            "Noviembre",
            "Diciembre",
        ]

        def pintar_calendario():
            contenedor_cal.controls.clear()

            def elegir_atajo(clave: str):
                borrador_f["atajo"] = clave
                if clave == "HOY":
                    borrador_f["desde"] = hoy
                    borrador_f["hasta"] = hoy
                    borrador_f["anio"] = hoy.year
                    borrador_f["mes"] = hoy.month
                elif clave == "7D":
                    borrador_f["desde"] = hoy - timedelta(days=6)
                    borrador_f["hasta"] = hoy
                    borrador_f["anio"] = hoy.year
                    borrador_f["mes"] = hoy.month
                elif clave == "MES":
                    borrador_f["desde"] = hoy.replace(day=1)
                    borrador_f["hasta"] = hoy
                    borrador_f["anio"] = hoy.year
                    borrador_f["mes"] = hoy.month
                pintar_calendario()
                page.update()

            btns_atajo = list()
            for clave_a, txt_a in [
                ("HOY", "Hoy"),
                ("7D", "7 días"),
                ("MES", "Este mes"),
                ("RANGO", "Rango"),
            ]:
                activo_a = borrador_f["atajo"] == clave_a
                btns_atajo.append(
                    ft.GestureDetector(
                        expand=True,
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap=lambda ev, ca=clave_a: elegir_atajo(ca),
                        content=ft.Container(
                            height=30,
                            alignment=ft.Alignment(0, 0),
                            border_radius=7,
                            bgcolor=pal["tarjeta"] if activo_a else "transparent",
                            border=ft.Border.all(1, pal["borde"]) if activo_a else None,
                            content=ft.Text(
                                txt_a,
                                size=11,
                                weight=ft.FontWeight.W_600 if activo_a else ft.FontWeight.W_500,
                                color=pal["texto"] if activo_a else pal["texto_suave"],
                                no_wrap=True,
                            ),
                        ),
                    )
                )

            contenedor_cal.controls.append(
                ft.Container(
                    bgcolor=pal["input_bg"],
                    border=ft.Border.all(1, pal["borde"]),
                    border_radius=10,
                    padding=3,
                    content=ft.Row(btns_atajo, spacing=2),
                )
            )

            def mover_mes(delta: int):
                m_nuevo = borrador_f["mes"] + delta
                a_nuevo = borrador_f["anio"]
                if m_nuevo < 1:
                    m_nuevo = 12
                    a_nuevo -= 1
                elif m_nuevo > 12:
                    m_nuevo = 1
                    a_nuevo += 1
                borrador_f["mes"] = m_nuevo
                borrador_f["anio"] = a_nuevo
                pintar_calendario()
                page.update()

            contenedor_cal.controls.append(
                ft.Row(
                    [
                        ft.Text(
                            f"{nombres_mes[borrador_f['mes']]} {borrador_f['anio']}",
                            size=13,
                            weight=ft.FontWeight.BOLD,
                            color=pal["texto"],
                            expand=True,
                        ),
                        ft.GestureDetector(
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=lambda ev: mover_mes(-1),
                            content=ft.Container(
                                width=28,
                                height=28,
                                alignment=ft.Alignment(0, 0),
                                border_radius=8,
                                border=ft.Border.all(1, pal["borde"]),
                                content=ft.Icon(ft.Icons.CHEVRON_LEFT, size=16, color=pal["texto"]),
                            ),
                        ),
                        ft.GestureDetector(
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=lambda ev: mover_mes(1),
                            content=ft.Container(
                                width=28,
                                height=28,
                                alignment=ft.Alignment(0, 0),
                                border_radius=8,
                                border=ft.Border.all(1, pal["borde"]),
                                content=ft.Icon(ft.Icons.CHEVRON_RIGHT, size=16, color=pal["texto"]),
                            ),
                        ),
                    ],
                    spacing=6,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            )
            contenedor_cal.controls.append(
                ft.Row(
                    [
                        ft.Container(
                            expand=True,
                            alignment=ft.Alignment(0, 0),
                            content=ft.Text(d_lbl, size=11, color=pal["texto_suave"]),
                        )
                        for d_lbl in ["L", "M", "M", "J", "V", "S", "D"]
                    ],
                    spacing=2,
                )
            )

            cal_obj = calendar.Calendar(firstweekday=0)
            semanas = cal_obj.monthdatescalendar(borrador_f["anio"], borrador_f["mes"])
            d_ini = borrador_f["desde"]
            d_fin = borrador_f["hasta"] or d_ini

            for sem in semanas:
                celdas_sem = list()
                for f_dia in sem:
                    del_mes = f_dia.month == borrador_f["mes"]
                    es_extremo = d_ini is not None and (f_dia == d_ini or f_dia == d_fin)
                    en_rango = (
                        d_ini is not None
                        and d_fin is not None
                        and d_ini < f_dia < d_fin
                    )

                    def tocar_dia(ev, fd=f_dia):
                        if borrador_f["atajo"] == "RANGO":
                            if borrador_f["desde"] is None or (
                                borrador_f["desde"] is not None
                                and borrador_f["hasta"] is not None
                            ):
                                borrador_f["desde"] = fd
                                borrador_f["hasta"] = None
                            else:
                                ini, fin = sorted([borrador_f["desde"], fd])
                                borrador_f["desde"] = ini
                                borrador_f["hasta"] = fin
                        else:
                            borrador_f["atajo"] = ""
                            borrador_f["desde"] = fd
                            borrador_f["hasta"] = fd
                        borrador_f["anio"] = fd.year
                        borrador_f["mes"] = fd.month
                        pintar_calendario()
                        page.update()

                    bg_dia = (
                        pal["primario"]
                        if es_extremo
                        else (
                            ("#1E3A5F" if oscuro else "#E8EFF6")
                            if en_rango
                            else "transparent"
                        )
                    )
                    fg_dia = (
                        "#FFFFFF"
                        if es_extremo
                        else (pal["texto"] if del_mes else pal["texto_suave"])
                    )
                    celdas_sem.append(
                        ft.GestureDetector(
                            expand=True,
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=tocar_dia,
                            content=ft.Container(
                                height=32,
                                alignment=ft.Alignment(0, 0),
                                border_radius=8,
                                opacity=1.0 if del_mes else 0.4,
                                bgcolor=bg_dia,
                                content=ft.Text(
                                    str(f_dia.day),
                                    size=12,
                                    weight=ft.FontWeight.W_600 if es_extremo else None,
                                    color=fg_dia,
                                ),
                            ),
                        )
                    )
                contenedor_cal.controls.append(ft.Row(celdas_sem, spacing=2))

            def limpiar_fecha(ev):
                borrador_f["desde"] = None
                borrador_f["hasta"] = None
                borrador_f["atajo"] = ""
                estado["fecha_desde"] = None
                estado["fecha_hasta"] = None
                refrescar_etiquetas()
                al_cambiar()
                pintar_calendario()
                page.update()

            def aplicar_fecha(ev):
                estado["fecha_desde"] = borrador_f["desde"]
                estado["fecha_hasta"] = borrador_f["hasta"] or borrador_f["desde"]
                if cerrar_f["fn"]:
                    cerrar_f["fn"]()
                refrescar_etiquetas()
                al_cambiar()

            contenedor_cal.controls.append(
                ft.Row(
                    [
                        ft.GestureDetector(
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=limpiar_fecha,
                            content=ft.Container(
                                height=38,
                                padding=ft.Padding.symmetric(horizontal=14),
                                alignment=ft.Alignment(0, 0),
                                border_radius=9,
                                bgcolor=pal["input_bg"],
                                border=ft.Border.all(1, pal["borde"]),
                                content=ft.Text(
                                    "Limpiar",
                                    size=12,
                                    weight=ft.FontWeight.W_600,
                                    color=pal["texto"],
                                ),
                            ),
                        ),
                        ft.GestureDetector(
                            expand=True,
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=aplicar_fecha,
                            content=ft.Container(
                                height=38,
                                alignment=ft.Alignment(0, 0),
                                border_radius=9,
                                bgcolor=pal["primario"],
                                content=ft.Text(
                                    "Aplicar",
                                    size=12,
                                    weight=ft.FontWeight.W_600,
                                    color="#FFFFFF",
                                ),
                            ),
                        ),
                    ],
                    spacing=8,
                )
            )

        pintar_calendario()
        cerrar_f["fn"] = abrir_panel(
            contenedor_cal,
            left_pc=595 + desplazamiento_despues_talla,
            ancho_pc=290,
            top_movil=262 if desplazamiento_despues_talla > 0 else 255,
        )

    def limpiar():
        estado["ref"] = "TODAS"
        estado["tallas"] = list()
        estado["color"] = "TODOS"
        estado["fecha_desde"] = None
        estado["fecha_hasta"] = None
        estado["modo_rango"] = False
        estado["esperando_fin"] = False
        refrescar_etiquetas()

    return {"controles": [ext_ref, ext_talla, ext_color, ext_fecha], "estado": estado, "limpiar": limpiar}
OPCIONES_MOVIMIENTO = [
    ("TODOS", "Todos"),
    ("AÑADIR", "Añadir"),
    ("QUITAR", "Quitar"),
    ("DAÑO", "Daño"),
    ("REASIGNAR", "Reasignar"),
]

def crear_selector_movimiento(
    page: ft.Page,
    al_cambiar,
    opciones: list = None,
    etiqueta: str = "Movimiento",
    ancho: int = 145,
    left_pc: int = 430,
    top_pc: int = 188,
):
    lista_ops = opciones if opciones is not None else OPCIONES_MOVIMIENTO
    clave_def, texto_def = next(iter(lista_ops), ("TODOS", "Todos"))
    estado = {"valor": clave_def}
    paleta = obtener_paleta(page)
    slot_valor = ft.Container(
        expand=True,
        content=ft.Text(texto_def, size=13, color=paleta["texto"], no_wrap=True),
    )

    def _fijar_texto(texto: str):
        pal = obtener_paleta(page)
        slot_valor.content = ft.Text(texto, size=13, color=pal["texto"], no_wrap=True)
        try:
            slot_valor.update()
        except Exception:
            pass

    def abrir_menu(ev=None):
        pal = obtener_paleta(page)
        osc = obtener_modo_oscuro(page)
        mov = es_movil(page)

        previo = getattr(page, "_popover_filtro_suelas", None)
        if previo is not None and previo in page.overlay:
            page.overlay.remove(previo)

        capa = {"ctrl": None}

        def cerrar(e=None):
            actual = capa["ctrl"]
            if actual is not None and actual in page.overlay:
                page.overlay.remove(actual)
                page.update()

        filas = list()
        for clave, texto_op in lista_ops:
            activa = (estado["valor"] == clave)

            def elegir(e, val=clave, txt=texto_op):
                estado["valor"] = val
                cerrar()
                _fijar_texto(txt)
                al_cambiar()

            fila_op = ft.Container(
                bgcolor=("#243750" if osc else "#EEF3F8") if activa else None,
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=12, vertical=9),
                on_click=elegir,
                content=ft.Row(
                    [
                        ft.Text(
                            texto_op,
                            size=13,
                            weight=ft.FontWeight.W_600 if activa else None,
                            color=pal["texto"],
                            expand=True,
                        ),
                        ft.Icon(ft.Icons.CHECK, size=16, color=pal["primario"], visible=activa),
                    ]
                ),
            )
            if not activa:
                _aplicar_hover(fila_op, "#243750" if osc else "#E8EFF6")
            filas.append(ft.GestureDetector(mouse_cursor=ft.MouseCursor.CLICK, content=fila_op))

        tarjeta_flotante = ft.Container(
            left=14 if mov else left_pc,
            right=14 if mov else None,
            top=203 if mov else top_pc,
            width=None if mov else 190,
            bgcolor=pal["tarjeta"],
            border=ft.Border.all(1, pal["borde"]),
            border_radius=12,
            padding=10,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=18,
                color="#55000000" if osc else "#240F172A",
                offset=ft.Offset(0, 8),
            ),
            content=ft.Column(filas, tight=True, spacing=3),
        )
        fondo = ft.Container(
            left=0,
            right=0,
            top=0,
            bottom=0,
            bgcolor="transparent",
            on_click=cerrar,
        )
        cont = ft.Stack([fondo, tarjeta_flotante], expand=True)
        capa["ctrl"] = cont
        setattr(page, "_popover_filtro_suelas", cont)
        page.overlay.append(cont)
        page.update()

    caja = ft.Container(
        width=ancho,
        height=44,
        margin=ft.Margin.only(top=7),
        bgcolor=paleta["input_bg"],
        border=ft.Border.all(1, paleta["borde"]),
        border_radius=10,
        padding=ft.Padding.symmetric(horizontal=12),
        on_click=abrir_menu,
        content=ft.Row(
            [slot_valor, ft.Icon(ft.Icons.KEYBOARD_ARROW_DOWN, size=18, color=paleta["texto_suave"])],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=6,
        ),
    )
    _aplicar_hover(
        caja,
        "#1A2A3F" if paleta["modo"] == "oscuro" else "#F1F5F9",
        ft.Border.all(1, paleta["primario"]),
    )
    etiqueta_borde = ft.Container(
        left=10,
        top=0,
        bgcolor=paleta["tarjeta"],
        padding=ft.Padding.symmetric(horizontal=4),
        content=ft.Text(etiqueta, size=11, color=paleta["texto_suave"]),
    )
    control = ft.GestureDetector(
        mouse_cursor=ft.MouseCursor.CLICK,
        content=ft.Stack([caja, etiqueta_borde], width=ancho, height=51),
    )

    def limpiar():
        estado["valor"] = clave_def
        _fijar_texto(texto_def)

    return {"control": control, "estado": estado, "limpiar": limpiar}
