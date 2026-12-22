import flet as ft
from modulos.pedidos.pedidos import (
    inicializar_tablas_pedidos,
    consultar_stock_actual_suela,
    obtener_precio_aplicable_cliente,
    crear_pedido_completo
)
from modulos.clientes.clientes import inicializar_tablas_clientes, listar_clientes
from modulos.suelas.inventario_suelas import inicializar_tablas_suelas, listar_catalogo_referencias

def mostrar_crear_pedido(page: ft.Page, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_clientes()
    inicializar_tablas_suelas()
    inicializar_tablas_pedidos()

    lbl_estado = ft.Text("", color=ft.Colors.GREEN)

    clientes_lista = listar_clientes()
    mapa_clientes = {nom: cid for cid, nom, _ in clientes_lista}

    dd_cliente = ft.Dropdown(
        label="Seleccionar Cliente",
        width=280,
        options=[ft.dropdown.Option(nom, nom) for nom in mapa_clientes.keys()]
    )
    txt_fecha_entrega = ft.TextField(label="Fecha Entrega Estimada (opcional)", width=230)
    txt_obs_pedido = ft.TextField(label="Observaciones del pedido (opcional)", width=340)

    catalogo = listar_catalogo_referencias()
    mapa_catalogo = {}
    for _, nombre_ref, tallas_txt, colores_txt in catalogo:
        mapa_catalogo[nombre_ref] = {
            "tallas": [t.strip() for t in tallas_txt.split(",")],
            "colores": [c.strip() for c in colores_txt.split(",")]
        }

    dd_ref = ft.Dropdown(
        label="Referencia",
        width=210,
        options=[ft.dropdown.Option(r, r) for r in mapa_catalogo.keys()]
    )
    dd_color = ft.Dropdown(label="Subreferencia (Color)", width=190, options=[])
    lbl_rango_ref = ft.Text("", size=12, color=ft.Colors.BLUE_700)

    # Modo Talla Específica vs Curva
    txt_talla_esp = ft.TextField(label="Talla", width=105, keyboard_type=ft.KeyboardType.NUMBER)
    txt_cant_esp = ft.TextField(label="Pares pedidos", width=130, keyboard_type=ft.KeyboardType.NUMBER)
    fila_esp = ft.Row([txt_talla_esp, txt_cant_esp], visible=True)

    cajas_curva = {}
    contenedor_curva = ft.Row([], wrap=True)

    def generar_cajas_curva(e=None):
        contenedor_curva.controls.clear()
        cajas_curva.clear()
        if not dd_ref.value:
            return
        t_validas = mapa_catalogo[dd_ref.value]["tallas"]
        d_txt = txt_desde.value.strip()
        h_txt = txt_hasta.value.strip()
        if d_txt in t_validas and h_txt in t_validas:
            i1, i2 = t_validas.index(d_txt), t_validas.index(h_txt)
            for t in t_validas[min(i1, i2):max(i1, i2) + 1]:
                tf = ft.TextField(label=f"T.{t}", width=75, keyboard_type=ft.KeyboardType.NUMBER)
                cajas_curva[t] = tf
                contenedor_curva.controls.append(tf)
        page.update()

    txt_desde = ft.TextField(label="Desde", width=95, keyboard_type=ft.KeyboardType.NUMBER, on_change=generar_cajas_curva)
    txt_hasta = ft.TextField(label="Hasta", width=95, keyboard_type=ft.KeyboardType.NUMBER, on_change=generar_cajas_curva)
    bloque_curva = ft.Column([
        ft.Row([txt_desde, txt_hasta]),
        contenedor_curva
    ], visible=False)
    def cambiar_modo_talla(e):
        es_curva = (dd_modo_talla.value == "CURVA")
        fila_esp.visible = not es_curva
        bloque_curva.visible = es_curva
        if es_curva:
            generar_cajas_curva()
        page.update()

    dd_modo_talla = ft.Dropdown(
        label="Modo de Tallas",
        width=210,
        options=[
            ft.dropdown.Option("ESPECIFICA", "Talla específica"),
            ft.dropdown.Option("CURVA", "Rango / Curva por talla"),
        ],
        value="ESPECIFICA",
        on_select=cambiar_modo_talla
    )

    def al_elegir_ref(e):
        info = mapa_catalogo.get(dd_ref.value)
        if not info:
            return
        t_list = info["tallas"]
        c_list = info["colores"]
        t_min = next(iter(t_list), "")
        t_max = t_list[-1] if t_list else ""
        lbl_rango_ref.value = f"Rango permitido: del {t_min} al {t_max}"
        dd_color.options = [ft.dropdown.Option(c, c) for c in c_list]
        dd_color.value = next(iter(c_list), None)
        txt_desde.value = t_min
        txt_hasta.value = t_max
        if dd_modo_talla.value == "CURVA":
            generar_cajas_curva()
        page.update()

    dd_ref.on_select = al_elegir_ref

    items_carrito = []
    lbl_resumen_stock = ft.Text("", weight=ft.FontWeight.W_600)
    lbl_total_pedido = ft.Text("Total Estimado: $0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800)

    tabla_items = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Referencia")),
            ft.DataColumn(ft.Text("Color")),
            ft.DataColumn(ft.Text("Talla")),
            ft.DataColumn(ft.Text("Pedidos")),
            ft.DataColumn(ft.Text("En Bodega")),
            ft.DataColumn(ft.Text("Disponibilidad")),
            ft.DataColumn(ft.Text("Precio Unit.")),
            ft.DataColumn(ft.Text("Subtotal")),
            ft.DataColumn(ft.Text("Quitar")),
        ],
        rows=[]
    )

    def refrescar_tabla_items():
        tabla_items.rows.clear()
        total_dinero = 0.0
        faltantes_lista = []

        for idx, it in enumerate(items_carrito):
            stock_disp = consultar_stock_actual_suela(it["referencia"], it["color"], it["talla"])
            ped = it["cantidad_pedida"]
            faltan = max(0, ped - stock_disp)

            if faltan == 0:
                estado_txt = ft.Text("DISPONIBLE", color=ft.Colors.GREEN_700, weight=ft.FontWeight.BOLD)
            else:
                estado_txt = ft.Text(f"FALTAN {faltan} PARES", color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)
                faltantes_lista.append(f"{it['referencia']} ({it['color']}) T.{it['talla']}: faltan {faltan}")

            sub = ped * it["precio_unitario"]
            total_dinero += sub

            btn_del = ft.IconButton(
                icon=ft.Icons.DELETE,
                icon_color=ft.Colors.RED_600,
                on_click=lambda e, i=idx: quitar_item(i)
            )

            tabla_items.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(it["referencia"], weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(it["color"])),
                    ft.DataCell(ft.Text(str(it["talla"]))),
                    ft.DataCell(ft.Text(f"{ped} pares")),
                    ft.DataCell(ft.Text(f"{stock_disp} pares")),
                    ft.DataCell(estado_txt),
                    ft.DataCell(ft.Text(f"${it['precio_unitario']:,.0f}")),
                    ft.DataCell(ft.Text(f"${sub:,.0f}")),
                    ft.DataCell(btn_del),
                ])
            )

        lbl_total_pedido.value = f"Total Estimado: ${total_dinero:,.0f}"
        if not items_carrito:
            lbl_resumen_stock.value = ""
        elif not faltantes_lista:
            lbl_resumen_stock.value = "Inventario completo: Hay existencias suficientes para cubrir todo el pedido."
            lbl_resumen_stock.color = ft.Colors.GREEN_700
        else:
            lbl_resumen_stock.value = "Alerta de producción — Faltantes detectados: " + " | ".join(faltantes_lista)
            lbl_resumen_stock.color = ft.Colors.RED_700
        page.update()

    def quitar_item(indice):
        items_carrito.pop(indice)
        refrescar_tabla_items()
    def agregar_al_pedido(e):
        if not dd_cliente.value:
            lbl_estado.value = "Primero selecciona un cliente para calcular sus precios."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return
        if not dd_ref.value or not dd_color.value:
            lbl_estado.value = "Selecciona una referencia y un color."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        cliente_id = mapa_clientes[dd_cliente.value]
        tallas_validas = mapa_catalogo[dd_ref.value]["tallas"]
        t_min_r = next(iter(tallas_validas), "")
        t_max_r = tallas_validas[-1] if tallas_validas else ""

        pares_a_agregar = {}
        if dd_modo_talla.value == "ESPECIFICA":
            t_val = txt_talla_esp.value.strip()
            if t_val not in tallas_validas:
                lbl_estado.value = f"Talla inválida. Permitidas: del {t_min_r} al {t_max_r}."
                lbl_estado.color = ft.Colors.RED
                page.update()
                return
            if not txt_cant_esp.value or not txt_cant_esp.value.isdigit() or int(txt_cant_esp.value) <= 0:
                lbl_estado.value = "Ingresa una cantidad válida mayor a 0."
                lbl_estado.color = ft.Colors.RED
                page.update()
                return
            pares_a_agregar[t_val] = int(txt_cant_esp.value)
        else:
            for t, campo in cajas_curva.items():
                if campo.value and campo.value.strip().isdigit() and int(campo.value.strip()) > 0:
                    pares_a_agregar[t] = int(campo.value.strip())
            if not pares_a_agregar:
                lbl_estado.value = "Ingresa cantidad mayor a 0 en al menos una talla."
                lbl_estado.color = ft.Colors.RED
                page.update()
                return

        sin_tarifa = []
        precios_validados = {}
        for t_item in pares_a_agregar.keys():
            precio_u = obtener_precio_aplicable_cliente(cliente_id, dd_ref.value, dd_color.value, t_item)
            if precio_u <= 0:
                sin_tarifa.append(f"T.{t_item}")
            precios_validados[t_item] = precio_u

        if sin_tarifa:
            lbl_estado.value = (
                f"Bloqueado: '{dd_cliente.value}' no tiene tarifa para "
                f"{dd_ref.value} ({dd_color.value}) en {', '.join(sin_tarifa)}. Regístrala en Clientes y Precios."
            )
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        for t_item, cant_item in pares_a_agregar.items():
            precio_u = precios_validados[t_item]
            for existente in items_carrito:
                if (existente["referencia"] == dd_ref.value and
                    existente["color"] == dd_color.value and
                    existente["talla"] == str(t_item)):
                    existente["cantidad_pedida"] += cant_item
                    existente["precio_unitario"] = precio_u
                    break
            else:
                items_carrito.append({
                    "referencia": dd_ref.value,
                    "color": dd_color.value,
                    "talla": str(t_item),
                    "cantidad_pedida": cant_item,
                    "precio_unitario": precio_u
                })

        txt_talla_esp.value = ""
        txt_cant_esp.value = ""
        for campo in cajas_curva.values():
            campo.value = ""
        lbl_estado.value = ""
        refrescar_tabla_items()

    def guardar_pedido_final(e):
        if not dd_cliente.value:
            lbl_estado.value = "Selecciona un cliente."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return
        if not items_carrito:
            lbl_estado.value = "Añade al menos una referencia/talla al pedido."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        exito, msg = crear_pedido_completo(
            mapa_clientes[dd_cliente.value],
            dd_cliente.value,
            txt_fecha_entrega.value,
            txt_obs_pedido.value,
            items_carrito
        )
        lbl_estado.value = msg
        lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
        if exito:
            items_carrito.clear()
            txt_fecha_entrega.value = ""
            txt_obs_pedido.value = ""
            refrescar_tabla_items()
        page.update()

    page.add(
        ft.Row([
            ft.Text("Registrar Nuevo Pedido", size=22, weight=ft.FontWeight.BOLD),
            ft.Button("Volver a Pedidos", on_click=al_volver, icon=ft.Icons.ARROW_BACK),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        ft.Text("1. Datos del Cliente y Entrega", size=16, weight=ft.FontWeight.W_600),
        ft.Row([dd_cliente, txt_fecha_entrega, txt_obs_pedido], wrap=True),
        ft.Divider(),
        ft.Text("2. Agregar Referencias y Tallas al Pedido", size=16, weight=ft.FontWeight.W_600),
        ft.Row([dd_ref, dd_color, dd_modo_talla], wrap=True),
        lbl_rango_ref,
        fila_esp,
        bloque_curva,
        ft.Button("Agregar al Pedido", on_click=agregar_al_pedido, icon=ft.Icons.ADD_SHOPPING_CART),
        ft.Divider(),
        lbl_resumen_stock,
        ft.Row([tabla_items], scroll=ft.ScrollMode.AUTO),
        ft.Divider(),
        ft.Row([
            lbl_total_pedido,
            ft.Button("Confirmar y Guardar Pedido", on_click=guardar_pedido_final, icon=ft.Icons.CHECK_CIRCLE, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE, height=45),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        lbl_estado
    )

if __name__ == "__main__":
    def prueba_crear_pedido(page: ft.Page):
        page.padding = 20
        mostrar_crear_pedido(page, lambda e: print("Volver"))
    ft.run(prueba_crear_pedido)
