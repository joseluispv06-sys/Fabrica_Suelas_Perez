import flet as ft
from modulos.clientes.clientes import (
    inicializar_tablas_clientes,
    listar_clientes,
    obtener_precios_cliente,
    agregar_precio_cliente,
    eliminar_precio_cliente
)
from modulos.suelas.inventario_suelas import listar_catalogo_referencias
from interfaces.clientes.crear_cliente import mostrar_crear_cliente

def mostrar_vista_clientes(page: ft.Page, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_clientes()

    lbl_estado = ft.Text("", color=ft.Colors.GREEN)

    txt_buscar = ft.TextField(
        label="Buscar cliente por nombre...",
        width=280,
        prefix_icon=ft.Icons.SEARCH,
        on_change=lambda e: cargar_tabla_clientes()
    )

    dd_filtro_tipo = ft.Dropdown(
        label="Filtrar por Línea",
        width=220,
        options=[
            ft.dropdown.Option("TODOS", "Todos los clientes"),
            ft.dropdown.Option("Suelas", "Suelas"),
            ft.dropdown.Option("Pastas", "Pastas"),
            ft.dropdown.Option("Ambos", "Solo Ambos"),
        ],
        value="TODOS",
        on_select=lambda e: cargar_tabla_clientes()
    )

    tabla_clientes = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("ID")),
            ft.DataColumn(ft.Text("Cliente / Empresa")),
            ft.DataColumn(ft.Text("Línea de Negocio")),
            ft.DataColumn(ft.Text("Tabla de Precios")),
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
    def abrir_modal_precios(cliente_fila):
        id_c, nombre_c, tipo_c = cliente_fila
        catalogo = listar_catalogo_referencias()
        mapa_catalogo = {}
        for _, nombre_ref, tallas_txt, colores_txt in catalogo:
            mapa_catalogo[nombre_ref] = {
                "tallas": [t.strip() for t in tallas_txt.split(",")],
                "colores": [c.strip() for c in colores_txt.split(",")]
            }

        dd_cat = ft.Dropdown(
            label="Categoría",
            width=130,
            options=[
                ft.dropdown.Option("Suela", "Suela"),
                ft.dropdown.Option("Pasta", "Pasta"),
            ],
            value="Suela" if tipo_c != "Pastas" else "Pasta"
        )
        dd_ref = ft.Dropdown(
            label="Referencia",
            width=175,
            options=[ft.dropdown.Option(r, r) for r in mapa_catalogo.keys()],
            visible=(dd_cat.value == "Suela" and len(mapa_catalogo) > 0)
        )
        txt_prod = ft.TextField(
            label="Nombre Pasta",
            width=175,
            visible=not dd_ref.visible
        )
        dd_col = ft.Dropdown(
            label="Color",
            width=155,
            options=[ft.dropdown.Option("TODOS", "Todos")],
            value="TODOS",
            visible=(dd_cat.value == "Suela")
        )
        txt_td = ft.TextField(label="Talla Desde", width=115, keyboard_type=ft.KeyboardType.NUMBER, visible=(dd_cat.value == "Suela"))
        txt_th = ft.TextField(label="Talla Hasta", width=115, keyboard_type=ft.KeyboardType.NUMBER, visible=(dd_cat.value == "Suela"))

        def al_elegir_ref_modal(e):
            info = mapa_catalogo.get(dd_ref.value)
            if not info:
                return
            opts_c = [ft.dropdown.Option("TODOS", "Todos")]
            for c in info["colores"]:
                opts_c.append(ft.dropdown.Option(c, c))
            dd_col.options = opts_c
            dd_col.value = "TODOS"
            page.update()

        dd_ref.on_select = al_elegir_ref_modal

        def al_cambiar_cat(e):
            es_suela = (dd_cat.value == "Suela")
            dd_ref.visible = es_suela and (len(mapa_catalogo) > 0)
            txt_prod.visible = not dd_ref.visible
            dd_col.visible = es_suela
            txt_td.visible = es_suela
            txt_th.visible = es_suela
            page.update()

        dd_cat.on_select = al_cambiar_cat
        txt_valor = ft.TextField(label="Precio ($)", width=125, keyboard_type=ft.KeyboardType.NUMBER)
        lbl_err_modal = ft.Text("", color=ft.Colors.RED)

        tabla_modal = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Cat.")),
                ft.DataColumn(ft.Text("Producto / Ref.")),
                ft.DataColumn(ft.Text("Color")),
                ft.DataColumn(ft.Text("Tallas")),
                ft.DataColumn(ft.Text("Precio")),
                ft.DataColumn(ft.Text("Borrar")),
            ],
            rows=[]
        )
        def recargar_precios_modal():
            tabla_modal.rows.clear()
            for p_id, cat_p, prod_p, col_p, td_p, th_p, val_p in obtener_precios_cliente(id_c):
                if cat_p == "Pasta":
                    col_str, rango_str = "-", "-"
                else:
                    col_str = "Todos" if col_p == "TODOS" else col_p
                    if td_p is not None and th_p is not None:
                        rango_str = f"{td_p} al {th_p}" if td_p != th_p else f"T.{td_p}"
                    else:
                        rango_str = "Todas"

                btn_del = ft.IconButton(
                    icon=ft.Icons.DELETE,
                    icon_color=ft.Colors.RED_600,
                    on_click=lambda e, pid=p_id: borrar_precio(pid)
                )
                tabla_modal.rows.append(
                    ft.DataRow(cells=[
                        ft.DataCell(ft.Text(cat_p)),
                        ft.DataCell(ft.Text(prod_p, weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(col_str)),
                        ft.DataCell(ft.Text(rango_str)),
                        ft.DataCell(ft.Text(f"${val_p:,.0f}")),
                        ft.DataCell(btn_del),
                    ])
                )
            page.update()

        def borrar_precio(pid):
            eliminar_precio_cliente(pid)
            recargar_precios_modal()

        def agregar_tarifa(e):
            prod = dd_ref.value if dd_ref.visible else txt_prod.value.strip()
            if not prod:
                lbl_err_modal.value = "Elige o escribe el producto."
                page.update()
                return
            try:
                val = float(txt_valor.value.strip())
            except Exception:
                lbl_err_modal.value = "Precio inválido."
                page.update()
                return

            td_v, th_v, col_v = None, None, "TODOS"
            if dd_cat.value == "Suela":
                col_v = dd_col.value or "TODOS"
                if txt_td.value.strip() or txt_th.value.strip():
                    if not txt_td.value.strip().isdigit() or not txt_th.value.strip().isdigit():
                        lbl_err_modal.value = "Rango de tallas numérico inválido."
                        page.update()
                        return
                    n1, n2 = int(txt_td.value.strip()), int(txt_th.value.strip())
                    td_v, th_v = min(n1, n2), max(n1, n2)

            exito, msg = agregar_precio_cliente(id_c, dd_cat.value, prod, col_v, td_v, th_v, val)
            if exito:
                txt_prod.value = ""
                txt_td.value = ""
                txt_th.value = ""
                txt_valor.value = ""
                lbl_err_modal.value = ""
                recargar_precios_modal()
            else:
                lbl_err_modal.value = msg
                page.update()

        recargar_precios_modal()

        dlg_precios = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Lista de Precios: {nombre_c}"),
            content=ft.Column([
                ft.Row([dd_cat, dd_ref, txt_prod, dd_col, txt_td, txt_th, txt_valor], wrap=True),
                ft.Row([
                    ft.Button("Añadir Tarifa", on_click=agregar_tarifa, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
                    lbl_err_modal
                ]),
                ft.Divider(),
                ft.Column([tabla_modal], scroll=ft.ScrollMode.AUTO, height=250)
            ], tight=True, width=640),
            actions=[
                ft.TextButton("Cerrar", on_click=lambda e: cerrar_modal(dlg_precios))
            ]
        )
        mostrar_modal(dlg_precios)

    def cargar_tabla_clientes():
        tabla_clientes.rows.clear()
        for c in listar_clientes(txt_buscar.value, dd_filtro_tipo.value):
            id_c, nom_c, tipo_c = c
            btn_precios = ft.Button(
                "Ver / Editar Precios",
                icon=ft.Icons.ATTACH_MONEY,
                on_click=lambda e, fila=c: abrir_modal_precios(fila)
            )
            tabla_clientes.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(id_c))),
                    ft.DataCell(ft.Text(nom_c, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(tipo_c)),
                    ft.DataCell(btn_precios),
                ])
            )
        page.update()

    def ir_a_crear(e):
        mostrar_crear_cliente(
            page,
            al_volver=lambda e: mostrar_vista_clientes(page, al_volver)
        )

    cargar_tabla_clientes()

    page.add(
        ft.Row([
            ft.Text("Gestión de Clientes y Precios", size=22, weight=ft.FontWeight.BOLD),
            ft.Row([
                ft.Button("Crear Cliente", on_click=ir_a_crear, icon=ft.Icons.PERSON_ADD, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
                ft.Button("Volver al Panel", on_click=al_volver, icon=ft.Icons.ARROW_BACK),
            ], wrap=True)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        ft.Row([
            txt_buscar,
            dd_filtro_tipo,
            ft.TextButton("Limpiar", icon=ft.Icons.CLEAR, on_click=lambda e: (setattr(txt_buscar, "value", ""), setattr(dd_filtro_tipo, "value", "TODOS"), cargar_tabla_clientes()))
        ], wrap=True),
        lbl_estado,
        ft.Row([tabla_clientes], scroll=ft.ScrollMode.AUTO)
    )

if __name__ == "__main__":
    def prueba_clientes(page: ft.Page):
        page.padding = 20
        mostrar_vista_clientes(page, lambda e: print("Volver al panel"))
    ft.run(prueba_clientes)
