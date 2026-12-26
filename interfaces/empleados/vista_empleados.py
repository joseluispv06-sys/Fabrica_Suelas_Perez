import flet as ft
from modulos.suelas.inventario_suelas import inicializar_tablas_suelas
from interfaces.tema import envolver_modulo
from modulos.empleados.empleados import (
    inicializar_tablas_empleados,
    crear_empleado,
    actualizar_tarifa_empleado,
    listar_empleados,
    consultar_produccion_prensista,
    consultar_danadas_prensista,
    registrar_pago_empleado,
    listar_pagos_empleado,
)
from modulos.empleados.empleados import consultar_refilado_empleado

def mostrar_vista_empleados(page: ft.Page, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_suelas()
    inicializar_tablas_empleados()

    lbl_estado = ft.Text("", color=ft.Colors.GREEN)
    txt_buscar = ft.TextField(
        label="Buscar empleado...",
        width=240,
        prefix_icon=ft.Icons.SEARCH,
        on_change=lambda e: cargar_tabla_empleados()
    )

    tabla_empleados = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("ID")),
            ft.DataColumn(ft.Text("Nombre (igual a Prensista)")),
            ft.DataColumn(ft.Text("Cargo")),
            ft.DataColumn(ft.Text("Teléfono")),
            ft.DataColumn(ft.Text("Tarifa / Par")),
            ft.DataColumn(ft.Text("Acciones")),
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
    def abrir_modal_nuevo(e):
        txt_nom = ft.TextField(label="Nombre completo (igual que en Prensista)", width=320)
        dd_cargo = ft.Dropdown(
            label="Cargo",
            width=200,
            options=[
                ft.dropdown.Option("Prensista", "Prensista"),
                ft.dropdown.Option("Molinero", "Molinero"),
                ft.dropdown.Option("Mezclador", "Mezclador"),
                ft.dropdown.Option("Empaque / Bodega", "Empaque / Bodega"),
                ft.dropdown.Option("Otro", "Otro"),
            ],
            value="Prensista"
        )
        txt_tel = ft.TextField(label="Teléfono (opcional)", width=180)
        txt_tarifa = ft.TextField(label="Tarifa por par ($)", value="0", width=180, keyboard_type=ft.KeyboardType.NUMBER)
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def guardar(ev):
            if not txt_nom.value.strip():
                lbl_err.value = "El nombre es obligatorio."
                page.update()
                return
            try:
                tarifa = float(txt_tarifa.value.strip() or "0")
            except Exception:
                lbl_err.value = "Ingresa una tarifa numérica válida."
                page.update()
                return
            exito, msg = crear_empleado(txt_nom.value, dd_cargo.value, txt_tel.value, tarifa)
            if exito:
                cerrar_modal(dlg)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla_empleados()
            else:
                lbl_err.value = msg
                page.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Registrar Empleado"),
            content=ft.Column([txt_nom, dd_cargo, ft.Row([txt_tel, txt_tarifa]), lbl_err], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda ev: cerrar_modal(dlg)),
                ft.Button("Guardar", on_click=guardar, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
            ]
        )
        mostrar_modal(dlg)

    def abrir_modal_editar(emp_fila):
        eid, nom_e, cargo_e, tel_e, tarifa_e = emp_fila
        txt_cargo = ft.TextField(label="Cargo", value=cargo_e, width=260)
        txt_tel = ft.TextField(label="Teléfono", value=tel_e or "", width=260)
        txt_tarifa = ft.TextField(label="Tarifa por par ($)", value=str(float(tarifa_e)), width=260, keyboard_type=ft.KeyboardType.NUMBER)
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def guardar(ev):
            try:
                tarifa = float(txt_tarifa.value.strip() or "0")
            except Exception:
                lbl_err.value = "Tarifa inválida."
                page.update()
                return
            exito, msg = actualizar_tarifa_empleado(eid, txt_cargo.value, txt_tel.value, tarifa)
            if exito:
                cerrar_modal(dlg_ed)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla_empleados()
            else:
                lbl_err.value = msg
                page.update()

        dlg_ed = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Editar: {nom_e}"),
            content=ft.Column([txt_cargo, txt_tel, txt_tarifa, lbl_err], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda ev: cerrar_modal(dlg_ed)),
                ft.Button("Actualizar", on_click=guardar, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
            ]
        )
        mostrar_modal(dlg_ed)
    def abrir_modal_produccion_y_pagos(emp_fila):
        eid, nom_e, _, _, tarifa_e = emp_fila
        tarifa_num = float(tarifa_e)

        txt_desde = ft.TextField(label="Desde (AAAA-MM-DD)", width=165)
        txt_hasta = ft.TextField(label="Hasta (AAAA-MM-DD)", width=165)
        lbl_resumen = ft.Text("", weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800)
        txt_monto_pago = ft.TextField(label="Valor a pagar ($)", width=160, keyboard_type=ft.KeyboardType.NUMBER)
        txt_periodo = ft.TextField(label="Periodo (ej. Sem 1 Dic)", width=180)
        txt_obs_pago = ft.TextField(label="Observación (opcional)", width=210)
        lbl_msg_modal = ft.Text("", color=ft.Colors.GREEN)

        tabla_prod = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Ref.")),
                ft.DataColumn(ft.Text("Color")),
                ft.DataColumn(ft.Text("Talla")),
                ft.DataColumn(ft.Text("Pares")),
                ft.DataColumn(ft.Text("Fecha")),
            ],
            rows=[]
        )

        tabla_pagos = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Fecha")),
                ft.DataColumn(ft.Text("Periodo")),
                ft.DataColumn(ft.Text("Pares")),
                ft.DataColumn(ft.Text("Monto")),
                ft.DataColumn(ft.Text("Obs.")),
            ],
            rows=[]
        )

        pares_actuales = {"total": 0}

        def recargar_detalle(ev=None):
            tot_pares, filas_p = consultar_produccion_prensista(nom_e, txt_desde.value, txt_hasta.value)
            tot_danadas = consultar_danadas_prensista(nom_e, txt_desde.value, txt_hasta.value)
            tot_refilados = consultar_refilado_empleado(nom_e, txt_desde.value, txt_hasta.value)
            pares_actuales["total"] = tot_pares
            sugerido = tot_pares * tarifa_num
            lbl_resumen.value = (
                f"Pares prensados: {tot_pares}  |  "
                f"Suelas dañadas: {tot_danadas}  |  "
                f"Sugerido (${tarifa_num:,.0f}/par): ${sugerido:,.0f}"
            )
            txt_monto_pago.value = str(int(sugerido))

            tabla_prod.rows.clear()
            for _, ref_s, col_s, talla_s, cant_s, fecha_s in filas_p:
                f_str = fecha_s.strftime("%Y-%m-%d") if fecha_s else "-"
                tabla_prod.rows.append(
                    ft.DataRow(cells=[
                        ft.DataCell(ft.Text(ref_s)),
                        ft.DataCell(ft.Text(col_s)),
                        ft.DataCell(ft.Text(str(talla_s))),
                        ft.DataCell(ft.Text(str(cant_s))),
                        ft.DataCell(ft.Text(f_str)),
                    ])
                )

            tabla_pagos.rows.clear()
            for _, monto_p, pares_p, per_p, obs_p, f_pago in listar_pagos_empleado(eid):
                fp_str = f_pago.strftime("%Y-%m-%d") if f_pago else "-"
                tabla_pagos.rows.append(
                    ft.DataRow(cells=[
                        ft.DataCell(ft.Text(fp_str)),
                        ft.DataCell(ft.Text(per_p or "-")),
                        ft.DataCell(ft.Text(str(pares_p))),
                        ft.DataCell(ft.Text(f"${float(monto_p):,.0f}", weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(obs_p or "-")),
                    ])
                )
            page.update()

        def guardar_pago(ev):
            try:
                val = float(txt_monto_pago.value.strip())
                if val <= 0:
                    raise ValueError()
            except Exception:
                lbl_msg_modal.value = "Ingresa un monto válido mayor a 0."
                lbl_msg_modal.color = ft.Colors.RED
                page.update()
                return
            exito, msg = registrar_pago_empleado(
                eid,
                val,
                pares_actuales["total"],
                txt_periodo.value,
                txt_obs_pago.value
            )
            lbl_msg_modal.value = msg
            lbl_msg_modal.color = ft.Colors.GREEN if exito else ft.Colors.RED
            if exito:
                txt_periodo.value = ""
                txt_obs_pago.value = ""
                recargar_detalle()
            page.update()

        recargar_detalle()

        dlg_prod = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Producción y Pagos: {nom_e}"),
            content=ft.Column([
                ft.Row([txt_desde, txt_hasta, ft.Button("Filtrar", on_click=recargar_detalle)], wrap=True),
                lbl_resumen,
                ft.Column([tabla_prod], scroll=ft.ScrollMode.AUTO, height=150),
                ft.Divider(),
                ft.Text("Registrar Pago", weight=ft.FontWeight.BOLD),
                ft.Row([txt_monto_pago, txt_periodo, txt_obs_pago], wrap=True),
                ft.Row([
                    ft.Button("Guardar Pago", on_click=guardar_pago, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
                    lbl_msg_modal
                ], wrap=True),
                ft.Text("Historial de Pagos", weight=ft.FontWeight.BOLD),
                ft.Column([tabla_pagos], scroll=ft.ScrollMode.AUTO, height=140),
            ], tight=True, width=620, scroll=ft.ScrollMode.AUTO),
            actions=[ft.TextButton("Cerrar", on_click=lambda ev: cerrar_modal(dlg_prod))]
        )
        mostrar_modal(dlg_prod)

    def cargar_tabla_empleados():
        tabla_empleados.rows.clear()
        for emp in listar_empleados(txt_buscar.value):
            eid, nom_e, cargo_e, tel_e, tarifa_e = emp
            btn_ed = ft.IconButton(icon=ft.Icons.EDIT, icon_color=ft.Colors.BLUE_700, on_click=lambda ev, f=emp: abrir_modal_editar(f))
            btn_pay = ft.Button("Producción y Pagos", icon=ft.Icons.PAYMENTS, on_click=lambda ev, f=emp: abrir_modal_produccion_y_pagos(f))
            tabla_empleados.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(eid))),
                    ft.DataCell(ft.Text(nom_e, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(cargo_e)),
                    ft.DataCell(ft.Text(tel_e or "-")),
                    ft.DataCell(ft.Text(f"${float(tarifa_e):,.0f}")),
                    ft.DataCell(ft.Row([btn_pay, btn_ed], spacing=4)),
                ])
            )
        page.update()

    cargar_tabla_empleados()

    envolver_modulo(
        page,
        "Empleados y Pagos",
        al_volver,
        [
        lbl_estado,
        txt_buscar,
        ft.Row([tabla_empleados], scroll=ft.ScrollMode.AUTO)
        ],
        al_recargar=lambda: mostrar_vista_empleados(page, al_volver),
    )

if __name__ == "__main__":
    def prueba_empleados(page: ft.Page):
        page.padding = 20
        mostrar_vista_empleados(page, lambda e: print("Volver al panel"))
    ft.run(prueba_empleados)
