import flet as ft
from interfaces.tema import envolver_modulo
from modulos.config.configuracion import listar_parametros, obtener_mapa_permisos
from modulos.suelas.inventario_suelas import (
    inicializar_tablas_suelas,
    listar_movimientos_suelas,
    listar_referencias_unicas,
    editar_movimiento_admin,
    eliminar_movimiento_admin
)

def mostrar_historial_suelas(page: ft.Page, datos_usuario, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_suelas()

    _, nombre_usuario, rol_usuario, _ = datos_usuario
    permisos_rol = obtener_mapa_permisos(rol_usuario)
    por_defecto_admin = rol_usuario in ("admin", "desarrollador")
    es_admin = permisos_rol.get("editar_historial", por_defecto_admin)

    limite_historial = 100
    for clave_p, valor_p, _ in listar_parametros():
        if clave_p == "limite_historial" and (valor_p or "").strip().isdigit():
            limite_historial = max(1, int(valor_p.strip()))

        from interfaces.tema import obtener_paleta
    lbl_resumen_limite = ft.Text("", size=12, color=obtener_paleta(page)["texto_suave"])
    lbl_estado = ft.Text("", color=ft.Colors.GREEN)
    filtro_id = ft.TextField(label="Código Suela", width=110, on_change=lambda e: cargar_tabla())

    opciones_ref = [ft.dropdown.Option("TODAS", "Todas las referencias")]
    for r in listar_referencias_unicas():
        opciones_ref.append(ft.dropdown.Option(r, r))

    filtro_ref = ft.Dropdown(
        label="Referencia",
        width=210,
        options=opciones_ref,
        value="TODAS",
        on_select=lambda e: cargar_tabla()
    )

    txt_talla_exacta = ft.TextField(label="Talla exacta", width=115, visible=False, on_change=lambda e: cargar_tabla())
    txt_talla_min = ft.TextField(label="Desde", width=95, visible=False, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: cargar_tabla())
    txt_talla_max = ft.TextField(label="Hasta", width=95, visible=False, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: cargar_tabla())

    def cambiar_modo_talla(e):
        modo = dd_modo_talla.value
        txt_talla_exacta.visible = (modo == "EXACTA")
        txt_talla_min.visible = (modo == "RANGO")
        txt_talla_max.visible = (modo == "RANGO")
        cargar_tabla()

    dd_modo_talla = ft.Dropdown(
        label="Filtro Talla",
        width=175,
        options=[
            ft.dropdown.Option("TODAS", "Todas las tallas"),
            ft.dropdown.Option("EXACTA", "Talla específica"),
            ft.dropdown.Option("RANGO", "Rango de tallas"),
        ],
        value="TODAS",
        on_select=cambiar_modo_talla
    )

    filtro_color = ft.TextField(label="Color", width=140, on_change=lambda e: cargar_tabla())
    filtro_fecha = ft.TextField(label="Fecha (AAAA-MM-DD)", width=165, on_change=lambda e: cargar_tabla())

    def limpiar_filtros(e):
        filtro_id.value = ""
        filtro_ref.value = "TODAS"
        dd_modo_talla.value = "TODAS"
        txt_talla_exacta.value = ""
        txt_talla_min.value = ""
        txt_talla_max.value = ""
        txt_talla_exacta.visible = False
        txt_talla_min.visible = False
        txt_talla_max.visible = False
        filtro_color.value = ""
        filtro_fecha.value = ""
        cargar_tabla()

    columnas = [
        ft.DataColumn(ft.Text("ID Mov.")),
        ft.DataColumn(ft.Text("Código")),
        ft.DataColumn(ft.Text("Referencia")),
        ft.DataColumn(ft.Text("Talla")),
        ft.DataColumn(ft.Text("Color")),
        ft.DataColumn(ft.Text("Acción")),
        ft.DataColumn(ft.Text("Cantidad")),
        ft.DataColumn(ft.Text("Prensista")),
        ft.DataColumn(ft.Text("Registrado por")),
        ft.DataColumn(ft.Text("Observación")),
        ft.DataColumn(ft.Text("Fecha y Hora")),
    ]
    if es_admin:
        columnas.append(ft.DataColumn(ft.Text("Admin")))

    tabla_movimientos = ft.DataTable(columns=columnas, rows=[])
    def mostrar_modal(dialogo):
        if dialogo not in page.overlay:
            page.overlay.append(dialogo)
        dialogo.open = True
        page.update()

    def cerrar_modal(dialogo):
        dialogo.open = False
        page.update()

    def abrir_modal_editar(mov_fila):
        id_m, _, ref_m, talla_m, color_m, tipo_m, cant_m, _, prensista_m, obs_m, _ = mov_fila
        obs_limpia = next(iter((obs_m or "").split(" [Editado por")), "")

        dd_tipo = ft.Dropdown(
            label="Acción",
            width=280,
            options=[
                ft.dropdown.Option("AÑADIR", "Añadir (+)"),
                ft.dropdown.Option("QUITAR", "Quitar (-)"),
                ft.dropdown.Option("DAÑO", "Daño (-)"),
            ],
            value=tipo_m if tipo_m in ("AÑADIR", "QUITAR", "DAÑO") else "AÑADIR"
        )
        txt_cant = ft.TextField(label="Cantidad (Pares)", value=str(cant_m), width=280, keyboard_type=ft.KeyboardType.NUMBER)
        txt_pren = ft.TextField(label="Prensista", value=prensista_m or "", width=280)
        txt_obs = ft.TextField(label="Observación", value=obs_limpia, width=280)
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def guardar_cambios(e):
            if not txt_cant.value or not txt_cant.value.isdigit() or int(txt_cant.value) <= 0:
                lbl_err.value = "Cantidad inválida."
                page.update()
                return
            exito, msg = editar_movimiento_admin(id_m, dd_tipo.value, int(txt_cant.value), txt_pren.value.strip(), txt_obs.value.strip(), nombre_usuario)
            if exito:
                cerrar_modal(dialogo)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla()
            else:
                lbl_err.value = msg
                page.update()

        dialogo = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Editar Movimiento #{id_m} ({ref_m} T.{talla_m})"),
            content=ft.Column([dd_tipo, txt_cant, txt_pren, txt_obs, lbl_err], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dialogo)),
                ft.Button("Guardar", on_click=guardar_cambios, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
            ],
        )
        mostrar_modal(dialogo)

    def abrir_modal_eliminar(mov_fila):
        id_m, _, ref_m, talla_m, _, tipo_m, cant_m, _, _, _, _ = mov_fila

        def confirmar_borrado(e):
            cerrar_modal(dialogo_del)
            exito, msg = eliminar_movimiento_admin(id_m)
            lbl_estado.value = msg
            lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
            cargar_tabla()

        dialogo_del = ft.AlertDialog(
            modal=True,
            title=ft.Text("Eliminar Movimiento"),
            content=ft.Text(f"¿Eliminar el registro #{id_m} ({tipo_m} de {cant_m} pares en {ref_m} T.{talla_m})? El inventario se ajustará automáticamente."),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dialogo_del)),
                ft.Button("Eliminar", on_click=confirmar_borrado, bgcolor=ft.Colors.RED_600, color=ft.Colors.WHITE),
            ],
        )
        mostrar_modal(dialogo_del)

    def cargar_tabla():
        tabla_movimientos.rows.clear()
        movimientos = listar_movimientos_suelas(
            
            filtro_id.value,
            filtro_ref.value,
            dd_modo_talla.value,
            txt_talla_exacta.value,
            txt_talla_min.value,
            txt_talla_max.value,
            filtro_color.value,
            filtro_fecha.value
        )
        hay_filtro = any([
            (filtro_id.value or "").strip(),
            filtro_ref.value not in (None, "", "TODAS"),
            dd_modo_talla.value not in (None, "", "TODAS"),
            (txt_talla_exacta.value or "").strip(),
            (txt_talla_min.value or "").strip(),
            (txt_talla_max.value or "").strip(),
            (filtro_color.value or "").strip(),
            (filtro_fecha.value or "").strip(),
        ])
        total_encontrados = len(movimientos)
        if not hay_filtro and total_encontrados > limite_historial:
            movimientos = movimientos[:limite_historial]
            lbl_resumen_limite.value = (
                f"Mostrando los {limite_historial} movimientos más recientes de {total_encontrados}. "
                "Usa cualquier filtro para buscar en todo el historial."
            )
        else:
            lbl_resumen_limite.value = f"Mostrando {total_encontrados} movimientos."

        for m in movimientos:
            id_m, id_suela, ref_m, talla_m, color_m, tipo_m, cant_m, user_m, pren_m, obs_m, fecha_m = m
            fecha_str = fecha_m.strftime("%Y-%m-%d %H:%M") if fecha_m else "-"
            color_tipo = ft.Colors.GREEN_700 if tipo_m == "AÑADIR" else (ft.Colors.BLUE_700 if tipo_m == "REASIGNAR" else ft.Colors.RED_700)

            celdas = [
                ft.DataCell(ft.Text(str(id_m))),
                ft.DataCell(ft.Text(str(id_suela))),
                ft.DataCell(ft.Text(ref_m, weight=ft.FontWeight.BOLD)),
                ft.DataCell(ft.Text(talla_m)),
                ft.DataCell(ft.Text(color_m)),
                ft.DataCell(ft.Text(tipo_m, color=color_tipo, weight=ft.FontWeight.BOLD)),
                ft.DataCell(ft.Text(f"{cant_m} pares")),
                ft.DataCell(ft.Text(pren_m or "-")),
                ft.DataCell(ft.Text(user_m or "-")),
                ft.DataCell(ft.Text(obs_m or "-")),
                ft.DataCell(ft.Text(fecha_str)),
            ]
            if es_admin:
                btn_ed = ft.IconButton(icon=ft.Icons.EDIT, icon_color=ft.Colors.BLUE_700, tooltip="Editar", on_click=lambda e, f=m: abrir_modal_editar(f))
                btn_el = ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED_600, tooltip="Eliminar", on_click=lambda e, f=m: abrir_modal_eliminar(f))
                celdas.append(ft.DataCell(ft.Row([btn_ed, btn_el], spacing=2)))

            tabla_movimientos.rows.append(ft.DataRow(cells=celdas))
        page.update()

    cargar_tabla()

    envolver_modulo(
        page,
        "Historial de Movimientos",
        al_volver,
        [
            lbl_estado,
            lbl_resumen_limite,
            ft.Row(
                [
                    filtro_id,
                    filtro_ref,
                    dd_modo_talla,
                    txt_talla_exacta,
                    txt_talla_min,
                    txt_talla_max,
                    filtro_color,
                    filtro_fecha,
                    ft.Button("Limpiar", on_click=limpiar_filtros, icon=ft.Icons.CLEAR),
                ],
                wrap=True,
            ),
            ft.Row([tabla_movimientos], scroll=ft.ScrollMode.AUTO),
        ],
        al_recargar=lambda: mostrar_historial_suelas(page, datos_usuario, al_volver),
    )


if __name__ == "__main__":
    def prueba_historial(page: ft.Page):
        page.padding = 20
        datos_prueba = (1, "Admin Prueba", "admin", "Gerencia")
        mostrar_historial_suelas(page, datos_prueba, lambda e: print("Volver"))
    ft.run(prueba_historial)
