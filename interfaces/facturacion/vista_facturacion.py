import flet as ft
from modulos.clientes.clientes import inicializar_tablas_clientes
from modulos.pedidos.pedidos import inicializar_tablas_pedidos
from modulos.facturacion.facturacion import (
    inicializar_tablas_facturacion,
    listar_pedidos_por_facturar,
    generar_factura_desde_pedido,
    listar_facturas,
    obtener_factura_completa,
    registrar_abono_factura,
    exportar_factura_txt
)

def mostrar_vista_facturacion(page: ft.Page, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_clientes()
    inicializar_tablas_pedidos()
    inicializar_tablas_facturacion()

    lbl_estado = ft.Text("", color=ft.Colors.GREEN)

    mapa_pendientes = {}
    dd_pedido_listo = ft.Dropdown(label="Pedido COMPLETADO sin facturar", width=310, options=[])
    dd_tipo_doc = ft.Dropdown(
        label="Tipo de documento",
        width=170,
        options=[
            ft.dropdown.Option("REMISION", "Remisión"),
            ft.dropdown.Option("FACTURA", "Factura"),
        ],
        value="REMISION"
    )
    txt_obs_doc = ft.TextField(label="Observación (opcional)", width=240)

    txt_buscar_cli = ft.TextField(
        label="Buscar cliente...",
        width=230,
        prefix_icon=ft.Icons.SEARCH,
        on_change=lambda e: cargar_tabla_facturas()
    )
    dd_estado_pago = ft.Dropdown(
        label="Estado de pago",
        width=185,
        options=[
            ft.dropdown.Option("TODOS", "Todos"),
            ft.dropdown.Option("PENDIENTE", "Pendiente"),
            ft.dropdown.Option("PARCIAL", "Pago parcial"),
            ft.dropdown.Option("PAGADA", "Pagada"),
        ],
        value="TODOS",
        on_select=lambda e: cargar_tabla_facturas()
    )

    tabla_facturas = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Doc. #")),
            ft.DataColumn(ft.Text("Tipo")),
            ft.DataColumn(ft.Text("Pedido #")),
            ft.DataColumn(ft.Text("Cliente")),
            ft.DataColumn(ft.Text("Total")),
            ft.DataColumn(ft.Text("Saldo")),
            ft.DataColumn(ft.Text("Estado")),
            ft.DataColumn(ft.Text("Fecha")),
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
    def recargar_pedidos_disponibles():
        mapa_pendientes.clear()
        opciones = []
        for pid, cli_nom, _, tot_p in listar_pedidos_por_facturar():
            etiqueta = f"Pedido #{pid} - {cli_nom} (${float(tot_p):,.0f})"
            mapa_pendientes[etiqueta] = pid
            opciones.append(ft.dropdown.Option(etiqueta, etiqueta))
        dd_pedido_listo.options = opciones
        dd_pedido_listo.value = next(iter(mapa_pendientes.keys()), None)

    def emitir_documento(e):
        pedido_id = mapa_pendientes.get(dd_pedido_listo.value)
        if not pedido_id:
            lbl_estado.value = "No hay un pedido COMPLETADO seleccionado."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return
        exito, msg = generar_factura_desde_pedido(pedido_id, dd_tipo_doc.value, txt_obs_doc.value)
        lbl_estado.value = msg
        lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
        if exito:
            txt_obs_doc.value = ""
            recargar_pedidos_disponibles()
            cargar_tabla_facturas()
        page.update()

    def abrir_modal_detalle(factura_id):
        lbl_resumen = ft.Text("", weight=ft.FontWeight.BOLD)
        lbl_msg_m = ft.Text("", color=ft.Colors.GREEN)
        txt_abono = ft.TextField(label="Valor abono ($)", width=155, keyboard_type=ft.KeyboardType.NUMBER)
        dd_metodo = ft.Dropdown(
            label="Método",
            width=155,
            options=[
                ft.dropdown.Option("Efectivo", "Efectivo"),
                ft.dropdown.Option("Transferencia", "Transferencia"),
                ft.dropdown.Option("Nequi / Daviplata", "Nequi / Daviplata"),
                ft.dropdown.Option("Otro", "Otro"),
            ],
            value="Transferencia"
        )
        txt_obs_ab = ft.TextField(label="Nota abono (opc.)", width=185)

        tabla_lineas = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Ref.")),
                ft.DataColumn(ft.Text("Color")),
                ft.DataColumn(ft.Text("Talla")),
                ft.DataColumn(ft.Text("Cant.")),
                ft.DataColumn(ft.Text("P. Unit.")),
                ft.DataColumn(ft.Text("Subtotal")),
            ],
            rows=[]
        )
        tabla_abonos = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Fecha")),
                ft.DataColumn(ft.Text("Método")),
                ft.DataColumn(ft.Text("Monto")),
                ft.DataColumn(ft.Text("Nota")),
            ],
            rows=[]
        )

        def recargar_modal():
            encabezado, lineas, abonos = obtener_factura_completa(factura_id)
            if not encabezado:
                return
            fid, pid, cli_nom, tipo_doc, tot_f, pag_f, est_f, _, _ = encabezado
            saldo = float(tot_f) - float(pag_f)
            lbl_resumen.value = (
                f"{tipo_doc} #{fid} (Pedido #{pid}) - {cli_nom} | "
                f"Total: ${float(tot_f):,.0f} | Abonado: ${float(pag_f):,.0f} | Saldo: ${saldo:,.0f} ({est_f})"
            )
            txt_abono.value = str(int(saldo)) if saldo > 0 else ""

            tabla_lineas.rows.clear()
            for ref_i, col_i, talla_i, cant_i, precio_i, sub_i in lineas:
                tabla_lineas.rows.append(
                    ft.DataRow(cells=[
                        ft.DataCell(ft.Text(ref_i)),
                        ft.DataCell(ft.Text(col_i)),
                        ft.DataCell(ft.Text(str(talla_i))),
                        ft.DataCell(ft.Text(str(cant_i))),
                        ft.DataCell(ft.Text(f"${float(precio_i):,.0f}")),
                        ft.DataCell(ft.Text(f"${float(sub_i):,.0f}")),
                    ])
                )

            tabla_abonos.rows.clear()
            for _, m_ab, met_ab, obs_ab, f_ab in abonos:
                fa_str = f_ab.strftime("%Y-%m-%d %H:%M") if f_ab else "-"
                tabla_abonos.rows.append(
                    ft.DataRow(cells=[
                        ft.DataCell(ft.Text(fa_str)),
                        ft.DataCell(ft.Text(met_ab)),
                        ft.DataCell(ft.Text(f"${float(m_ab):,.0f}", weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(obs_ab or "-")),
                    ])
                )
            page.update()

        def guardar_abono(ev):
            try:
                val = float(txt_abono.value.strip())
            except Exception:
                lbl_msg_m.value = "Ingresa un monto numérico válido."
                lbl_msg_m.color = ft.Colors.RED
                page.update()
                return
            exito, msg = registrar_abono_factura(factura_id, val, dd_metodo.value, txt_obs_ab.value)
            lbl_msg_m.value = msg
            lbl_msg_m.color = ft.Colors.GREEN if exito else ft.Colors.RED
            if exito:
                txt_obs_ab.value = ""
                recargar_modal()
                cargar_tabla_facturas()
            page.update()

        def exportar_txt(ev):
            exito, msg = exportar_factura_txt(factura_id)
            lbl_msg_m.value = msg
            lbl_msg_m.color = ft.Colors.GREEN if exito else ft.Colors.RED
            page.update()

        recargar_modal()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Documento #{factura_id}"),
            content=ft.Column([
                lbl_resumen,
                ft.Column([tabla_lineas], scroll=ft.ScrollMode.AUTO, height=150),
                ft.Divider(),
                ft.Text("Registrar Abono / Pago", weight=ft.FontWeight.BOLD),
                ft.Row([txt_abono, dd_metodo, txt_obs_ab], wrap=True),
                ft.Row([
                    ft.Button("Guardar Abono", on_click=guardar_abono, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
                    ft.Button("Exportar TXT", on_click=exportar_txt, icon=ft.Icons.DOWNLOAD),
                    lbl_msg_m
                ], wrap=True),
                ft.Text("Historial de Abonos", weight=ft.FontWeight.BOLD),
                ft.Column([tabla_abonos], scroll=ft.ScrollMode.AUTO, height=120),
            ], tight=True, width=640, scroll=ft.ScrollMode.AUTO),
            actions=[ft.TextButton("Cerrar", on_click=lambda ev: cerrar_modal(dlg))]
        )
        mostrar_modal(dlg)
    def cargar_tabla_facturas():
        tabla_facturas.rows.clear()
        for fila in listar_facturas(txt_buscar_cli.value, dd_estado_pago.value):
            fid, pid, cli_nom, tipo_doc, tot_f, pag_f, est_f, f_emi = fila
            saldo = float(tot_f) - float(pag_f)
            f_str = f_emi.strftime("%Y-%m-%d") if f_emi else "-"
            color_est = (
                ft.Colors.GREEN_700 if est_f == "PAGADA"
                else (ft.Colors.ORANGE_700 if est_f == "PARCIAL" else ft.Colors.RED_700)
            )
            btn_ver = ft.Button(
                "Detalle / Abonos",
                icon=ft.Icons.RECEIPT_LONG,
                on_click=lambda ev, id_f=fid: abrir_modal_detalle(id_f)
            )
            tabla_facturas.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(f"#{fid}", weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(tipo_doc)),
                    ft.DataCell(ft.Text(f"#{pid}")),
                    ft.DataCell(ft.Text(cli_nom, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f"${float(tot_f):,.0f}")),
                    ft.DataCell(ft.Text(f"${saldo:,.0f}")),
                    ft.DataCell(ft.Text(est_f, color=color_est, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f_str)),
                    ft.DataCell(btn_ver),
                ])
            )
        page.update()

    recargar_pedidos_disponibles()
    cargar_tabla_facturas()

    page.add(
        ft.Row([
            ft.Text("Facturación y Remisiones", size=22, weight=ft.FontWeight.BOLD),
            ft.Button("Volver al Panel", on_click=al_volver, icon=ft.Icons.ARROW_BACK),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        ft.Text("Emitir Documento desde Pedido Completado", size=16, weight=ft.FontWeight.W_600),
        ft.Row([
            dd_pedido_listo,
            dd_tipo_doc,
            txt_obs_doc,
            ft.Button("Generar Documento", on_click=emitir_documento, icon=ft.Icons.ADD_CARD, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
        ], wrap=True),
        lbl_estado,
        ft.Divider(),
        ft.Row([txt_buscar_cli, dd_estado_pago], wrap=True),
        ft.Row([tabla_facturas], scroll=ft.ScrollMode.AUTO),
    )

if __name__ == "__main__":
    def prueba_facturacion(page: ft.Page):
        page.padding = 20
        mostrar_vista_facturacion(page, lambda e: print("Volver al panel"))
    ft.run(prueba_facturacion)
