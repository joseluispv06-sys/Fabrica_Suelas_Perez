import flet as ft
from modulos.pedidos.pedidos import (
    obtener_detalle_pedido_completo,
    actualizar_avance_item_pedido,
    cambiar_estado_pedido_manual,
    recalcular_precios_pedido
)


def mostrar_detalle_pedido(page: ft.Page, pedido_id, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO

    lbl_estado_msg = ft.Text("", color=ft.Colors.GREEN)
    lbl_titulo = ft.Text("", size=22, weight=ft.FontWeight.BOLD)
    lbl_info = ft.Text("", size=14)
    lbl_badge_estado = ft.Text("", size=16, weight=ft.FontWeight.BOLD)

    tabla_detalle = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Referencia")),
            ft.DataColumn(ft.Text("Color")),
            ft.DataColumn(ft.Text("Talla")),
            ft.DataColumn(ft.Text("Pedidas")),
            ft.DataColumn(ft.Text("Listas / Apartadas")),
            ft.DataColumn(ft.Text("Faltantes")),
            ft.DataColumn(ft.Text("Stock Bodega")),
            ft.DataColumn(ft.Text("Subtotal")),
            ft.DataColumn(ft.Text("Actualizar Avance")),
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
    def abrir_modal_avance(item_fila):
        det_id, ref_i, col_i, talla_i, ped_i, lista_i, _, stock_i = item_fila

        txt_nueva_lista = ft.TextField(
            label=f"Cantidad lista (Máx. {ped_i})",
            value=str(lista_i),
            width=260,
            keyboard_type=ft.KeyboardType.NUMBER
        )
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def guardar_avance(e):
            if not txt_nueva_lista.value or not txt_nueva_lista.value.isdigit():
                lbl_err.value = "Ingresa un número válido."
                page.update()
                return
            exito, msg = actualizar_avance_item_pedido(det_id, pedido_id, int(txt_nueva_lista.value))
            if exito:
                cerrar_modal(dlg)
                lbl_estado_msg.value = msg
                lbl_estado_msg.color = ft.Colors.GREEN
                cargar_datos_pedido()
            else:
                lbl_err.value = msg
                page.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"{ref_i} ({col_i}) - Talla {talla_i}"),
            content=ft.Column([
                ft.Text(f"Pedidos: {ped_i} pares | En bodega ahora: {stock_i} pares"),
                txt_nueva_lista,
                lbl_err
            ], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dlg)),
                ft.Button("Guardar Avance", on_click=guardar_avance, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg)

    def marcar_todo_completado(e):
        exito, msg = cambiar_estado_pedido_manual(pedido_id, "COMPLETADO")
        lbl_estado_msg.value = msg
        lbl_estado_msg.color = ft.Colors.GREEN if exito else ft.Colors.RED
        cargar_datos_pedido()
    
    def actualizar_precios_desde_cliente(e):
        exito, msg = recalcular_precios_pedido(pedido_id)
        lbl_estado_msg.value = msg
        lbl_estado_msg.color = ft.Colors.GREEN if exito else ft.Colors.RED
        cargar_datos_pedido()   

    def cargar_datos_pedido():
        encabezado, items = obtener_detalle_pedido_completo(pedido_id)
        if not encabezado:
            lbl_titulo.value = "Pedido no encontrado"
            page.update()
            return

        _, _, cli_nom, estado_p, f_ped, f_ent, obs_p, tot_p = encabezado
        f_ped_str = f_ped.strftime("%Y-%m-%d %H:%M") if f_ped else "-"

        lbl_titulo.value = f"Detalle del Pedido #{pedido_id} — {cli_nom}"
        lbl_info.value = f"Fecha pedido: {f_ped_str}  |  Entrega est.: {f_ent or 'Sin definir'}  |  Total: ${tot_p:,.0f}\nObservación: {obs_p or 'Ninguna'}"

        lbl_badge_estado.value = f"Estado actual: {estado_p}"
        if estado_p == "COMPLETADO":
            lbl_badge_estado.color = ft.Colors.GREEN_700
        elif estado_p == "EN PROCESO":
            lbl_badge_estado.color = ft.Colors.ORANGE_700
        else:
            lbl_badge_estado.color = ft.Colors.RED_700

        tabla_detalle.rows.clear()
        for it in items:
            det_id, ref_i, col_i, talla_i, ped_i, lista_i, precio_i, stock_i = it
            faltan = max(0, ped_i - lista_i)
            sub = ped_i * float(precio_i)

            btn_edit = ft.IconButton(
                icon=ft.Icons.EDIT_NOTE,
                icon_color=ft.Colors.BLUE_700,
                tooltip="Actualizar cantidad lista",
                on_click=lambda e, f=it: abrir_modal_avance(f)
            )

            tabla_detalle.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(ref_i, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(col_i)),
                    ft.DataCell(ft.Text(talla_i)),
                    ft.DataCell(ft.Text(f"{ped_i} pares")),
                    ft.DataCell(ft.Text(f"{lista_i} pares", color=ft.Colors.GREEN_700 if lista_i == ped_i else ft.Colors.BLACK)),
                    ft.DataCell(ft.Text(f"{faltan} pares", color=ft.Colors.RED_700 if faltan > 0 else ft.Colors.GREEN_700, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f"{stock_i} pares")),
                    ft.DataCell(ft.Text(f"${sub:,.0f}")),
                    ft.DataCell(btn_edit),
                ])
            )
        page.update()

    cargar_datos_pedido()

    page.add(
        ft.Row([
            lbl_titulo,
            ft.Row([
                ft.Button("Marcar Pedido Completado", on_click=marcar_todo_completado, icon=ft.Icons.DONE_ALL, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
                ft.Button("Recalcular Precios", on_click=actualizar_precios_desde_cliente, icon=ft.Icons.PRICE_CHANGE),                
                ft.Button("Volver a Pedidos", on_click=al_volver, icon=ft.Icons.ARROW_BACK),
            ], wrap=True)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        lbl_badge_estado,
        lbl_info,
        ft.Divider(),
        lbl_estado_msg,
        ft.Row([tabla_detalle], scroll=ft.ScrollMode.AUTO)
    )
