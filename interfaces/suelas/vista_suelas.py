import flet as ft
from modulos.suelas.inventario_suelas import (
    listar_catalogo_referencias,
    anadir_stock_detallado,
    registrar_movimiento_suela,
    listar_inventario_suelas,
    listar_referencias_unicas
)
from modulos.usuarios.usuarios import listar_usuarios
from interfaces.suelas.historial_suelas import mostrar_historial_suelas
from interfaces.suelas.gestion_referencias import mostrar_gestion_referencias
from interfaces.pastas.vista_pastas import mostrar_vista_pastas
from interfaces.tema import envolver_modulo
from modulos.config.configuracion import obtener_mapa_permisos
from Database.conexion import obtener_conexion

def mostrar_vista_suelas(page: ft.Page, datos_usuario, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    
    _, nombre_usuario, rol_usuario, _ = datos_usuario
    permisos_rol = obtener_mapa_permisos(rol_usuario)
    por_defecto_admin = rol_usuario in ("admin", "desarrollador")
    puede_gestionar_refs = permisos_rol.get("gestionar_referencias", por_defecto_admin)
    lbl_estado = ft.Text("", color=ft.Colors.GREEN)

    filtro_codigo = ft.TextField(label="Código", width=100, on_change=lambda e: cargar_tabla_inventario())
    filtro_ref = ft.Dropdown(
        label="Referencia",
        width=210,
        options=[ft.dropdown.Option("TODAS", "Todas las referencias")],
        value="TODAS",
        on_select=lambda e: cargar_tabla_inventario()
    )
    filtro_talla = ft.TextField(label="Talla", width=110, on_change=lambda e: cargar_tabla_inventario())
    filtro_color = ft.TextField(label="Color", width=140, on_change=lambda e: cargar_tabla_inventario())
    filtro_fecha = ft.TextField(label="Fecha (AAAA-MM-DD)", width=165, on_change=lambda e: cargar_tabla_inventario())

    def actualizar_opciones_referencias():
        sel = filtro_ref.value or "TODAS"
        refs = listar_referencias_unicas()
        filtro_ref.options = [ft.dropdown.Option("TODAS", "Todas las referencias")]
        for r in refs:
            filtro_ref.options.append(ft.dropdown.Option(r, r))
        filtro_ref.value = sel if sel in refs else "TODAS"

    def limpiar_filtros(e):
        filtro_codigo.value = ""
        filtro_ref.value = "TODAS"
        filtro_talla.value = ""
        filtro_color.value = ""
        filtro_fecha.value = ""
        cargar_tabla_inventario()

    tabla_suelas = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Código")),
            ft.DataColumn(ft.Text("Referencia")),
            ft.DataColumn(ft.Text("Talla")),
            ft.DataColumn(ft.Text("Color")),
            ft.DataColumn(ft.Text("Cantidad")),
            ft.DataColumn(ft.Text("Último Movimiento")),
            ft.DataColumn(ft.Text("Movimientos")),
        ],
        rows=[]
    )

    def mostrar_modal(dialogo):
        if dialogo not in page.overlay:
            page.overlay.append(dialogo)
        dialogo.open = True
        page.update()

    def cerrar_modal(dialogo):
        dialogo.open = False
        page.update()
    def abrir_modal_anadir_nuevo(e):
        catalogo = listar_catalogo_referencias()
        if not catalogo:
            lbl_estado.value = "Primero debes crear al menos una referencia en 'Gestionar Referencias'."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        mapa_catalogo = {}
        for _, nombre_ref, tallas_txt, colores_txt in catalogo:
            mapa_catalogo[nombre_ref] = {
                "tallas": [t.strip() for t in tallas_txt.split(",")],
                "colores": [c.strip() for c in colores_txt.split(",")]
            }

        dd_ref_add = ft.Dropdown(
            label="Seleccionar Referencia",
            width=330,
            options=[ft.dropdown.Option(r, r) for r in mapa_catalogo.keys()]
        )
        dd_color_add = ft.Dropdown(label="Subreferencia (Color)", width=330, options=[])
        lbl_rango_info = ft.Text("", size=12, color=ft.Colors.BLUE_700)

        txt_talla_unica = ft.TextField(label="Escribir Talla", width=155, keyboard_type=ft.KeyboardType.NUMBER)
        txt_cant_unica = ft.TextField(label="Cantidad (Pares)", width=165, keyboard_type=ft.KeyboardType.NUMBER)
        fila_especifica = ft.Row([txt_talla_unica, txt_cant_unica], visible=True)

        campos_por_talla = {}
        contenedor_curva = ft.Row([], wrap=True, width=340)

        def generar_cajas_curva(e=None):
            contenedor_curva.controls.clear()
            campos_por_talla.clear()
            if not dd_ref_add.value:
                return
            tallas_validas = mapa_catalogo[dd_ref_add.value]["tallas"]
            d_txt = txt_rango_desde.value.strip()
            h_txt = txt_rango_hasta.value.strip()
            if d_txt in tallas_validas and h_txt in tallas_validas:
                i1, i2 = tallas_validas.index(d_txt), tallas_validas.index(h_txt)
                sub_tallas = tallas_validas[min(i1, i2):max(i1, i2) + 1]
                for t in sub_tallas:
                    tf = ft.TextField(label=f"T.{t}", width=78, keyboard_type=ft.KeyboardType.NUMBER)
                    campos_por_talla[t] = tf
                    contenedor_curva.controls.append(tf)
            page.update()

        txt_rango_desde = ft.TextField(label="Desde talla", width=155, keyboard_type=ft.KeyboardType.NUMBER, on_change=generar_cajas_curva)
        txt_rango_hasta = ft.TextField(label="Hasta talla", width=155, keyboard_type=ft.KeyboardType.NUMBER, on_change=generar_cajas_curva)
        bloque_rango = ft.Column([
            ft.Row([txt_rango_desde, txt_rango_hasta]),
            ft.Text("Ingresa los pares por cada talla:", size=12, color=ft.Colors.GREY_700),
            contenedor_curva
        ], visible=False)

        def al_cambiar_modo_talla(e):
            es_rango = (dd_modo_talla_add.value == "RANGO")
            fila_especifica.visible = not es_rango
            bloque_rango.visible = es_rango
            if es_rango:
                generar_cajas_curva()
            page.update()

        dd_modo_talla_add = ft.Dropdown(
            label="Selección de Tallas",
            width=330,
            options=[
                ft.dropdown.Option("ESPECIFICA", "Talla específica"),
                ft.dropdown.Option("RANGO", "Rango de tallas (Cantidad por talla)"),
            ],
            value="ESPECIFICA",
            on_select=al_cambiar_modo_talla
        )

        def al_elegir_referencia(e):
            info = mapa_catalogo.get(dd_ref_add.value)
            if not info:
                return
            t_list = info["tallas"]
            c_list = info["colores"]
            primera_talla = next(iter(t_list), "")
            ultima_talla = t_list[-1] if t_list else ""
            primer_color = next(iter(c_list), None)

            lbl_rango_info.value = f"Tallas permitidas: del {primera_talla} al {ultima_talla}"
            dd_color_add.options = [ft.dropdown.Option(c, c) for c in c_list]
            dd_color_add.value = primer_color
            txt_rango_desde.value = primera_talla
            txt_rango_hasta.value = ultima_talla
            if dd_modo_talla_add.value == "RANGO":
                generar_cajas_curva()
            page.update()

        dd_ref_add.on_select = al_elegir_referencia

        opciones_prensista = [ft.dropdown.Option("", "Sin especificar / Escribir abajo")]
        nombres_agregados = set()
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
                    if limpio and limpio not in nombres_agregados:
                        nombres_agregados.add(limpio)
                        opciones_prensista.append(ft.dropdown.Option(limpio, limpio))
            cur.close()
            conn.close()
        except Exception as err_emp:
            print("Error leyendo empleados:", err_emp)

        if not nombres_agregados:
            for _, nombre_u, _, _, _, _ in listar_usuarios():
                limpio = (nombre_u or "").strip()
                if limpio and limpio not in nombres_agregados:
                    nombres_agregados.add(limpio)
                    opciones_prensista.append(ft.dropdown.Option(limpio, limpio))

        dd_prensista = ft.Dropdown(
            label="Prensista (Lista)",
            width=330,
            options=opciones_prensista,
            value="",
            on_select=lambda e: setattr(txt_prensista, "value", dd_prensista.value) or page.update()
        )
        txt_prensista = ft.TextField(label="Nombre del Prensista", width=330)
        txt_obs_add = ft.TextField(label="Observación (opcional)", width=330)
        lbl_err_add = ft.Text("", color=ft.Colors.RED)
        def confirmar_anadir(e):
            if not dd_ref_add.value or not dd_color_add.value:
                lbl_err_add.value = "Selecciona referencia y color."
                page.update()
                return

            tallas_validas = mapa_catalogo[dd_ref_add.value]["tallas"]
            talla_min_ref = next(iter(tallas_validas), "")
            talla_max_ref = tallas_validas[-1]
            tallas_cantidades = {}

            if dd_modo_talla_add.value == "ESPECIFICA":
                t_esp = txt_talla_unica.value.strip()
                if not t_esp or t_esp not in tallas_validas:
                    lbl_err_add.value = f"Talla inválida. Permitidas: del {talla_min_ref} al {talla_max_ref}."
                    page.update()
                    return
                if not txt_cant_unica.value or not txt_cant_unica.value.isdigit() or int(txt_cant_unica.value) <= 0:
                    lbl_err_add.value = "Ingresa una cantidad válida mayor a 0."
                    page.update()
                    return
                tallas_cantidades[t_esp] = int(txt_cant_unica.value)
            else:
                if not campos_por_talla:
                    lbl_err_add.value = f"Rango inválido. Usa tallas del {talla_min_ref} al {talla_max_ref}."
                    page.update()
                    return
                for t, campo in campos_por_talla.items():
                    if campo.value and campo.value.strip().isdigit() and int(campo.value.strip()) > 0:
                        tallas_cantidades[t] = int(campo.value.strip())
                if not tallas_cantidades:
                    lbl_err_add.value = "Ingresa cantidad mayor a 0 en al menos una talla."
                    page.update()
                    return

            exito, msg = anadir_stock_detallado(
                dd_ref_add.value,
                dd_color_add.value,
                tallas_cantidades,
                nombre_usuario,
                txt_prensista.value.strip(),
                txt_obs_add.value.strip()
            )
            if exito:
                cerrar_modal(dlg_add)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla_inventario()
            else:
                lbl_err_add.value = msg
                page.update()

        dlg_add = ft.AlertDialog(
            modal=True,
            title=ft.Text("Añadir Producción de Suelas"),
            content=ft.Column([
                dd_ref_add,
                dd_color_add,
                dd_modo_talla_add,
                lbl_rango_info,
                fila_especifica,
                bloque_rango,
                dd_prensista,
                txt_prensista,
                txt_obs_add,
                lbl_err_add
            ], tight=True, scroll=ft.ScrollMode.AUTO, height=430),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dlg_add)),
                ft.Button("Añadir al Inventario", on_click=confirmar_anadir, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg_add)

    def abrir_modal_movimiento_fila(suela_fila, tipo_defecto="QUITAR"):
        id_s, ref_s, talla_s, color_s, cant_s, _ = suela_fila

        dd_tipo = ft.Dropdown(
            label="Tipo de Movimiento",
            width=300,
            options=[
                ft.dropdown.Option("AÑADIR", "Añadir (+)"),
                ft.dropdown.Option("QUITAR", "Quitar (-)"),
                ft.dropdown.Option("DAÑO", "Daño (-)"),
                ft.dropdown.Option("REASIGNAR", "Reasignar (Fijar cantidad exacta)"),
            ],
            value=tipo_defecto
        )
        txt_pren_fila = ft.TextField(label="Prensista (si aplica)", width=300)
        txt_cant = ft.TextField(label="Cantidad (Pares)", width=300, keyboard_type=ft.KeyboardType.NUMBER)
        txt_obs = ft.TextField(label="Observación (opcional)", width=300)
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def confirmar(e):
            if not txt_cant.value or not txt_cant.value.isdigit():
                lbl_err.value = "Ingresa un número válido."
                page.update()
                return
            val = int(txt_cant.value)
            if dd_tipo.value != "REASIGNAR" and val <= 0:
                lbl_err.value = "Debe ser mayor a 0."
                page.update()
                return

            exito, msg = registrar_movimiento_suela(id_s, dd_tipo.value, val, nombre_usuario, txt_pren_fila.value.strip(), txt_obs.value.strip())
            if exito:
                cerrar_modal(dlg_mov)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla_inventario()
            else:
                lbl_err.value = msg
                page.update()

        dlg_mov = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Código #{id_s} | {ref_s} T.{talla_s} ({color_s})"),
            content=ft.Column([
                ft.Text(f"Cantidad actual: {cant_s} pares", weight=ft.FontWeight.BOLD),
                dd_tipo, txt_pren_fila, txt_cant, txt_obs, lbl_err
            ], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dlg_mov)),
                ft.Button("Guardar", on_click=confirmar, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg_mov)

    def cargar_tabla_inventario():
        tabla_suelas.rows.clear()
        resultados = listar_inventario_suelas(
            filtro_codigo.value,
            filtro_ref.value,
            filtro_talla.value,
            filtro_color.value,
            filtro_fecha.value
        )
        for s in resultados:
            id_s, ref_s, talla_s, color_s, cant_s, fecha_act = s
            fecha_str = fecha_act.strftime("%Y-%m-%d %H:%M") if fecha_act else "-"
            btn_add = ft.IconButton(icon=ft.Icons.ADD_CIRCLE, icon_color=ft.Colors.GREEN_700, tooltip="Añadir", on_click=lambda e, f=s: abrir_modal_movimiento_fila(f, "AÑADIR"))
            btn_sub = ft.IconButton(icon=ft.Icons.REMOVE_CIRCLE, icon_color=ft.Colors.ORANGE_700, tooltip="Quitar / Daño / Reasignar", on_click=lambda e, f=s: abrir_modal_movimiento_fila(f, "QUITAR"))

            tabla_suelas.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(id_s))),
                    ft.DataCell(ft.Text(ref_s, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(talla_s)),
                    ft.DataCell(ft.Text(color_s)),
                    ft.DataCell(ft.Text(f"{cant_s} pares", weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(fecha_str)),
                    ft.DataCell(ft.Row([btn_add, btn_sub], spacing=5)),
                ])
            )
        page.update()

    def abrir_gestion_refs(e):
        mostrar_gestion_referencias(
            page,
            al_volver=lambda e: mostrar_vista_suelas(page, datos_usuario, al_volver)
        )

    def abrir_historial(e):
        mostrar_historial_suelas(
            page,
            datos_usuario,
            al_volver=lambda e: mostrar_vista_suelas(page, datos_usuario, al_volver)
        )

    actualizar_opciones_referencias()
    cargar_tabla_inventario()
    
    def abrir_pastas(e):
        mostrar_vista_pastas(
            page,
            datos_usuario,
            al_volver=lambda e: mostrar_vista_suelas(page, datos_usuario, al_volver)
        )

    botones_derecha = [
        ft.Button("Añadir", on_click=abrir_modal_anadir_nuevo, icon=ft.Icons.ADD, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
    ]
    if puede_gestionar_refs:
        botones_derecha.append(
            ft.Button("Gestionar Referencias", on_click=abrir_gestion_refs, icon=ft.Icons.CATEGORY)
        )
    botones_derecha.extend([
        ft.Button("Historial de Movimientos", on_click=abrir_historial, icon=ft.Icons.HISTORY),
        ft.Button("Inventario de Pastas", on_click=abrir_pastas, icon=ft.Icons.LAYERS),  
    ])

    envolver_modulo(
        page,
        "Inventario de Suelas",
        al_volver,
        [
            lbl_estado,
            ft.Row(
                [
                    filtro_codigo,
                    filtro_ref,
                    filtro_talla,
                    filtro_color,
                    filtro_fecha,
                    ft.Button("Limpiar", on_click=limpiar_filtros, icon=ft.Icons.CLEAR),
                ],
                wrap=True,
            ),
            ft.Row([tabla_suelas], scroll=ft.ScrollMode.AUTO),
        ],
        acciones_extra=botones_derecha,
        al_recargar=lambda: mostrar_vista_suelas(page, datos_usuario, al_volver),
    )

if __name__ == "__main__":
    def prueba_suelas(page: ft.Page):
        page.padding = 20
        datos_prueba = (1, "Admin Prueba", "admin", "Gerencia")
        mostrar_vista_suelas(page, datos_prueba, lambda e: print("Volver"))
    ft.run(prueba_suelas)
