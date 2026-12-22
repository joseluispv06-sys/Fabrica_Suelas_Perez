import flet as ft
from modulos.clientes.clientes import inicializar_tablas_clientes, crear_cliente_con_precios
from modulos.suelas.inventario_suelas import listar_catalogo_referencias

def mostrar_crear_cliente(page: ft.Page, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_clientes()

    lbl_estado = ft.Text("", color=ft.Colors.GREEN)
    txt_nombre = ft.TextField(label="Nombre del Cliente / Empresa", width=320, autofocus=True)

    dd_tipo_cliente = ft.Dropdown(
        label="Línea de Negocio",
        width=240,
        options=[
            ft.dropdown.Option("Suelas", "Suelas"),
            ft.dropdown.Option("Pastas", "Pastas"),
            ft.dropdown.Option("Ambos", "Ambos (Suelas y Pastas)"),
        ],
        value="Suelas"
    )

    catalogo = listar_catalogo_referencias()
    mapa_catalogo = {}
    for _, nombre_ref, tallas_txt, colores_txt in catalogo:
        mapa_catalogo[nombre_ref] = {
            "tallas": [t.strip() for t in tallas_txt.split(",")],
            "colores": [c.strip() for c in colores_txt.split(",")]
        }

    precios_temporales = []

    dd_cat_precio = ft.Dropdown(
        label="Categoría",
        width=145,
        options=[
            ft.dropdown.Option("Suela", "Suela"),
            ft.dropdown.Option("Pasta", "Pasta"),
        ],
        value="Suela"
    )

    dd_ref_suela = ft.Dropdown(
        label="Referencia Suela",
        width=200,
        options=[ft.dropdown.Option(r, r) for r in mapa_catalogo.keys()],
        visible=(len(mapa_catalogo) > 0)
    )
    txt_prod_manual = ft.TextField(
        label="Nombre Pasta / Producto",
        width=200,
        visible=(len(mapa_catalogo) == 0)
    )

    dd_color_precio = ft.Dropdown(
        label="Color (Subreferencia)",
        width=180,
        options=[ft.dropdown.Option("TODOS", "Todos los colores")],
        value="TODOS",
        visible=True
    )
    txt_talla_desde = ft.TextField(
        label="Talla Desde (opc.)",
        width=145,
        keyboard_type=ft.KeyboardType.NUMBER,
        visible=True
    )
    txt_talla_hasta = ft.TextField(
        label="Talla Hasta (opc.)",
        width=145,
        keyboard_type=ft.KeyboardType.NUMBER,
        visible=True
    )
    lbl_ayuda_tallas = ft.Text("", size=12, color=ft.Colors.BLUE_700)
    def al_elegir_ref_suela(e):
        info = mapa_catalogo.get(dd_ref_suela.value)
        if not info:
            return
        t_list = info["tallas"]
        c_list = info["colores"]
        t_min = next(iter(t_list), "")
        t_max = t_list[-1] if t_list else ""
        lbl_ayuda_tallas.value = f"Rango de la referencia: del {t_min} al {t_max} (deja vacío para aplicar a todas)"

        opts_col = [ft.dropdown.Option("TODOS", "Todos los colores")]
        for c in c_list:
            opts_col.append(ft.dropdown.Option(c, c))
        dd_color_precio.options = opts_col
        dd_color_precio.value = "TODOS"
        page.update()

    dd_ref_suela.on_select = al_elegir_ref_suela

    def cambiar_cat_precio(e):
        es_suela = (dd_cat_precio.value == "Suela")
        dd_ref_suela.visible = es_suela and (len(mapa_catalogo) > 0)
        txt_prod_manual.visible = not dd_ref_suela.visible
        dd_color_precio.visible = es_suela
        txt_talla_desde.visible = es_suela
        txt_talla_hasta.visible = es_suela
        lbl_ayuda_tallas.visible = es_suela
        page.update()

    dd_cat_precio.on_select = cambiar_cat_precio

    txt_precio_valor = ft.TextField(
        label="Precio Unitario ($)",
        width=155,
        keyboard_type=ft.KeyboardType.NUMBER
    )

    tabla_precios_previa = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Categoría")),
            ft.DataColumn(ft.Text("Referencia / Pasta")),
            ft.DataColumn(ft.Text("Color")),
            ft.DataColumn(ft.Text("Rango Tallas")),
            ft.DataColumn(ft.Text("Precio Acordado")),
            ft.DataColumn(ft.Text("Quitar")),
        ],
        rows=[]
    )

    def refrescar_tabla_previa():
        tabla_precios_previa.rows.clear()
        for idx, (cat, prod, col, t_d, t_h, val) in enumerate(precios_temporales):
            if cat == "Pasta":
                rango_txt = "-"
                col_txt = "-"
            else:
                col_txt = "Todos" if col == "TODOS" else col
                if t_d is not None and t_h is not None:
                    rango_txt = f"Del {t_d} al {t_h}" if t_d != t_h else f"Talla {t_d}"
                else:
                    rango_txt = "Todas"

            btn_quitar = ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                icon_color=ft.Colors.RED_600,
                on_click=lambda e, i=idx: eliminar_fila_temp(i)
            )
            tabla_precios_previa.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(cat)),
                    ft.DataCell(ft.Text(prod, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(col_txt)),
                    ft.DataCell(ft.Text(rango_txt)),
                    ft.DataCell(ft.Text(f"${val:,.0f}")),
                    ft.DataCell(btn_quitar),
                ])
            )
        page.update()
    def eliminar_fila_temp(indice):
        precios_temporales.pop(indice)
        refrescar_tabla_previa()

    def agregar_precio_lista(e):
        prod_elegido = dd_ref_suela.value if dd_ref_suela.visible else txt_prod_manual.value.strip()
        if not prod_elegido:
            lbl_estado.value = "Selecciona o escribe una referencia o pasta."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        try:
            valor_num = float(txt_precio_valor.value.strip())
            if valor_num < 0:
                raise ValueError()
        except Exception:
            lbl_estado.value = "Ingresa un precio numérico válido."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        t_desde_val = None
        t_hasta_val = None
        color_val = "TODOS"

        if dd_cat_precio.value == "Suela":
            color_val = dd_color_precio.value or "TODOS"
            d_txt = txt_talla_desde.value.strip()
            h_txt = txt_talla_hasta.value.strip()
            if d_txt or h_txt:
                if not d_txt.isdigit() or not h_txt.isdigit():
                    lbl_estado.value = "Si usas rango de tallas, escribe números válidos en Desde y Hasta."
                    lbl_estado.color = ft.Colors.RED
                    page.update()
                    return
                n1, n2 = int(d_txt), int(h_txt)
                t_desde_val, t_hasta_val = min(n1, n2), max(n1, n2)

        precios_temporales.append((
            dd_cat_precio.value,
            prod_elegido,
            color_val,
            t_desde_val,
            t_hasta_val,
            valor_num
        ))

        txt_prod_manual.value = ""
        txt_talla_desde.value = ""
        txt_talla_hasta.value = ""
        txt_precio_valor.value = ""
        lbl_estado.value = ""
        refrescar_tabla_previa()

    def guardar_cliente_final(e):
        if not txt_nombre.value or not txt_nombre.value.strip():
            lbl_estado.value = "El nombre del cliente es obligatorio."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        exito, msg = crear_cliente_con_precios(
            txt_nombre.value.strip(),
            dd_tipo_cliente.value,
            precios_temporales
        )
        lbl_estado.value = msg
        lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
        if exito:
            txt_nombre.value = ""
            precios_temporales.clear()
            refrescar_tabla_previa()
        page.update()

    page.add(
        ft.Row([
            ft.Text("Registrar Nuevo Cliente", size=22, weight=ft.FontWeight.BOLD),
            ft.Button("Volver a Clientes", on_click=al_volver, icon=ft.Icons.ARROW_BACK),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        ft.Text("1. Datos Básicos", size=16, weight=ft.FontWeight.W_600),
        ft.Row([txt_nombre, dd_tipo_cliente], wrap=True),
        ft.Divider(),
        ft.Text("2. Tabla de Precios del Cliente (Por Referencia, Rango de Tallas y/o Color)", size=16, weight=ft.FontWeight.W_600),
        ft.Row([
            dd_cat_precio,
            dd_ref_suela,
            txt_prod_manual,
            dd_color_precio,
            txt_talla_desde,
            txt_talla_hasta,
            txt_precio_valor,
            ft.Button("Añadir Tarifa", on_click=agregar_precio_lista, icon=ft.Icons.ADD)
        ], wrap=True),
        lbl_ayuda_tallas,
        ft.Row([tabla_precios_previa], scroll=ft.ScrollMode.AUTO),
        ft.Divider(),
        ft.Row([
            ft.Button("Guardar Cliente", on_click=guardar_cliente_final, icon=ft.Icons.SAVE, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE, height=45),
            lbl_estado
        ], wrap=True)
    )

if __name__ == "__main__":
    def prueba_crear_cliente(page: ft.Page):
        page.padding = 20
        mostrar_crear_cliente(page, lambda e: print("Volver a clientes"))
    ft.run(prueba_crear_cliente)
