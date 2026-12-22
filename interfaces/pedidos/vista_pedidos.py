import flet as ft
from modulos.pedidos.pedidos import inicializar_tablas_pedidos, listar_pedidos
from modulos.clientes.clientes import inicializar_tablas_clientes, listar_clientes
from interfaces.pedidos.crear_pedido import mostrar_crear_pedido
from interfaces.pedidos.detalle_pedido import mostrar_detalle_pedido

def mostrar_vista_pedidos(page: ft.Page, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_clientes()
    inicializar_tablas_pedidos()

    opciones_cli = [ft.dropdown.Option("TODOS", "Todos los clientes")]
    for _, nom_c, _ in listar_clientes():
        opciones_cli.append(ft.dropdown.Option(nom_c, nom_c))

    dd_filtro_cliente = ft.Dropdown(
        label="Filtrar por Cliente",
        width=260,
        options=opciones_cli,
        value="TODOS",
        on_select=lambda e: cargar_tabla_pedidos()
    )

    dd_filtro_estado = ft.Dropdown(
        label="Estado del Pedido",
        width=210,
        options=[
            ft.dropdown.Option("TODOS", "Todos los estados"),
            ft.dropdown.Option("PENDIENTE", "Pendiente"),
            ft.dropdown.Option("EN PROCESO", "En proceso"),
            ft.dropdown.Option("COMPLETADO", "Completado"),
        ],
        value="TODOS",
        on_select=lambda e: cargar_tabla_pedidos()
    )

    tabla_pedidos = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Pedido #")),
            ft.DataColumn(ft.Text("Cliente")),
            ft.DataColumn(ft.Text("Estado")),
            ft.DataColumn(ft.Text("Fecha Registro")),
            ft.DataColumn(ft.Text("Entrega Est.")),
            ft.DataColumn(ft.Text("Total Est.")),
            ft.DataColumn(ft.Text("Detalle")),
        ],
        rows=[]
    )
    def abrir_detalle(pid):
        mostrar_detalle_pedido(
            page,
            pid,
            al_volver=lambda e: mostrar_vista_pedidos(page, al_volver)
        )

    def cargar_tabla_pedidos():
        tabla_pedidos.rows.clear()
        for p in listar_pedidos(dd_filtro_cliente.value, dd_filtro_estado.value):
            pid, cli_nom, est_p, f_ped, f_ent, tot_p = p
            f_ped_str = f_ped.strftime("%Y-%m-%d %H:%M") if f_ped else "-"

            if est_p == "COMPLETADO":
                color_est = ft.Colors.GREEN_700
            elif est_p == "EN PROCESO":
                color_est = ft.Colors.ORANGE_700
            else:
                color_est = ft.Colors.RED_700

            btn_ver = ft.Button(
                "Abrir Pedido",
                icon=ft.Icons.VISIBILITY,
                on_click=lambda e, id_seleccionado=pid: abrir_detalle(id_seleccionado)
            )

            tabla_pedidos.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(f"#{pid}", weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(cli_nom, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(est_p, color=color_est, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f_ped_str)),
                    ft.DataCell(ft.Text(f_ent or "-")),
                    ft.DataCell(ft.Text(f"${tot_p:,.0f}")),
                    ft.DataCell(btn_ver),
                ])
            )
        page.update()

    def ir_a_nuevo_pedido(e):
        mostrar_crear_pedido(
            page,
            al_volver=lambda e: mostrar_vista_pedidos(page, al_volver)
        )

    cargar_tabla_pedidos()

    page.add(
        ft.Row([
            ft.Text("Gestión y Control de Pedidos", size=22, weight=ft.FontWeight.BOLD),
            ft.Row([
                ft.Button("Nuevo Pedido", on_click=ir_a_nuevo_pedido, icon=ft.Icons.ADD, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
                ft.Button("Volver al Panel", on_click=al_volver, icon=ft.Icons.ARROW_BACK),
            ], wrap=True)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        ft.Row([
            dd_filtro_cliente,
            dd_filtro_estado,
            ft.TextButton("Limpiar filtros", icon=ft.Icons.CLEAR, on_click=lambda e: (setattr(dd_filtro_cliente, "value", "TODOS"), setattr(dd_filtro_estado, "value", "TODOS"), cargar_tabla_pedidos()))
        ], wrap=True),
        ft.Row([tabla_pedidos], scroll=ft.ScrollMode.AUTO)
    )

if __name__ == "__main__":
    def prueba_pedidos(page: ft.Page):
        page.padding = 20
        mostrar_vista_pedidos(page, lambda e: print("Volver al panel"))
    ft.run(prueba_pedidos)
