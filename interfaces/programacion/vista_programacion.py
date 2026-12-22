import flet as ft
from modulos.programacion.programacion import (
    inicializar_tabla_pastas_base,
    obtener_recomendaciones_suelas,
    obtener_recomendaciones_molino,
    registrar_pasta_rapida
)
from modulos.suelas.inventario_suelas import inicializar_tablas_suelas
from modulos.pedidos.pedidos import inicializar_tablas_pedidos

def mostrar_vista_programacion(page: ft.Page, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_suelas()
    inicializar_tablas_pedidos()
    inicializar_tabla_pastas_base()

    lbl_estado = ft.Text("", color=ft.Colors.GREEN)
    txt_umbral = ft.TextField(
        label="Alerta stock bajo (pares)",
        value="12",
        width=185,
        keyboard_type=ft.KeyboardType.NUMBER
    )

    tabla_urgentes = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Prioridad")),
            ft.DataColumn(ft.Text("Referencia - Color")),
            ft.DataColumn(ft.Text("Talla")),
            ft.DataColumn(ft.Text("Pendiente Pedidos")),
            ft.DataColumn(ft.Text("En Bodega")),
            ft.DataColumn(ft.Text("Producir (Mínimo)")),
        ],
        rows=[]
    )

    tabla_reposicion = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Referencia - Color")),
            ft.DataColumn(ft.Text("Talla")),
            ft.DataColumn(ft.Text("Stock Actual")),
            ft.DataColumn(ft.Text("Sugerido Prensar")),
        ],
        rows=[]
    )

    tabla_molino = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Prioridad")),
            ft.DataColumn(ft.Text("Pasta / Mezcla")),
            ft.DataColumn(ft.Text("Color")),
            ft.DataColumn(ft.Text("Kilos en Bodega")),
            ft.DataColumn(ft.Text("Mínimo (Kg)")),
            ft.DataColumn(ft.Text("Demanda Pedidos (Pares)")),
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
    def abrir_modal_pasta_rapida(e):
        txt_nom_p = ft.TextField(label="Nombre Pasta (ej. Micro Negra, Expanso Goma)", width=300)
        dd_col_p = ft.Dropdown(
            label="Color asociado",
            width=300,
            options=[
                ft.dropdown.Option("Negra", "Negra"),
                ft.dropdown.Option("Goma", "Goma"),
                ft.dropdown.Option("Salpicón", "Salpicón"),
                ft.dropdown.Option("Color", "Color"),
                ft.dropdown.Option("Multicolor", "Multicolor"),
            ],
            value="Negra"
        )
        txt_kg_disp = ft.TextField(label="Kilos disponibles hoy", width=145, keyboard_type=ft.KeyboardType.NUMBER)
        txt_kg_min = ft.TextField(label="Mínimo alerta (Kg)", value="50", width=145, keyboard_type=ft.KeyboardType.NUMBER)
        lbl_err_p = ft.Text("", color=ft.Colors.RED)

        def guardar_p(e):
            if not txt_nom_p.value.strip():
                lbl_err_p.value = "Escribe el nombre de la pasta."
                page.update()
                return
            try:
                kg_d = float(txt_kg_disp.value.strip())
                kg_m = float(txt_kg_min.value.strip() or "50")
            except Exception:
                lbl_err_p.value = "Ingresa kilos numéricos válidos."
                page.update()
                return

            exito, msg = registrar_pasta_rapida(txt_nom_p.value, dd_col_p.value, kg_d, kg_m)
            if exito:
                cerrar_modal(dlg_p)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_programacion()
            else:
                lbl_err_p.value = msg
                page.update()

        dlg_p = ft.AlertDialog(
            modal=True,
            title=ft.Text("Registrar / Actualizar Pasta en Bodega"),
            content=ft.Column([
                txt_nom_p,
                dd_col_p,
                ft.Row([txt_kg_disp, txt_kg_min]),
                lbl_err_p
            ], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dlg_p)),
                ft.Button("Guardar", on_click=guardar_p, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg_p)

    def cargar_programacion(e=None):
        umbral = int(txt_umbral.value) if txt_umbral.value and txt_umbral.value.isdigit() else 12
        urgentes, reposicion = obtener_recomendaciones_suelas(umbral)
        molino = obtener_recomendaciones_molino()

        # 1. Tabla Urgentes por Pedidos
        tabla_urgentes.rows.clear()
        for ref, col, talla, pend, stock, fabricar in urgentes:
            tabla_urgentes.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text("URGENTE (PEDIDO)", color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f"{ref} - {col}", weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(talla, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f"{pend} pares")),
                    ft.DataCell(ft.Text(f"{stock} pares")),
                    ft.DataCell(ft.Text(f"{fabricar} pares", color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)),
                ])
            )

        # 2. Tabla Reposición de Stock Bajo
        tabla_reposicion.rows.clear()
        for ref, col, talla, stock, sugerido in reposicion:
            tabla_reposicion.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(f"{ref} - {col}", weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(talla)),
                    ft.DataCell(ft.Text(f"{stock} pares", color=ft.Colors.ORANGE_800)),
                    ft.DataCell(ft.Text(f"+{sugerido} pares", color=ft.Colors.BLUE_700, weight=ft.FontWeight.BOLD)),
                ])
            )

        # 3. Tabla Molino / Pastas
        tabla_molino.rows.clear()
        for _, nom_p, col_p, kg_d, kg_m, pares_req, prio in molino:
            color_prio = ft.Colors.RED_700 if "ALTA" in prio else (ft.Colors.ORANGE_800 if "MEDIA" in prio else ft.Colors.BLUE_700)
            tabla_molino.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(prio, color=color_prio, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(nom_p, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(col_p)),
                    ft.DataCell(ft.Text(f"{kg_d:,.1f} kg")),
                    ft.DataCell(ft.Text(f"{kg_m:,.1f} kg")),
                    ft.DataCell(ft.Text(f"{pares_req} pares")),
                ])
            )
        page.update()
    cargar_programacion()

    page.add(
        ft.Row([
            ft.Text("Programación Recomendada de Planta", size=22, weight=ft.FontWeight.BOLD),
            ft.Row([
                ft.Button("Recalcular", on_click=cargar_programacion, icon=ft.Icons.REFRESH),
                ft.Button("Volver al Panel", on_click=al_volver, icon=ft.Icons.ARROW_BACK),
            ], wrap=True)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        lbl_estado,
        # --- SECCIÓN 1: PRIORIDAD PEDIDOS ---
        ft.Text("1. Prioridad Alta: Suelas Faltantes para Pedidos Activos", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_800),
        ft.Text("Ordenado por demanda pendiente de clientes que aún no está cubierta en inventario.", size=13, color=ft.Colors.GREY_700),
        ft.Row([tabla_urgentes], scroll=ft.ScrollMode.AUTO),
        ft.Divider(),
        # --- SECCIÓN 2: REPOSICIÓN STOCK BAJO ---
        ft.Row([
            ft.Text("2. Reposición Preventiva: Suelas con Pocas Existencias", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_900),
            txt_umbral,
            ft.Button("Aplicar Límite", on_click=cargar_programacion)
        ], wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        ft.Row([tabla_reposicion], scroll=ft.ScrollMode.AUTO),
        ft.Divider(),
        # --- SECCIÓN 3: MOLINO Y PASTAS ---
        ft.Row([
            ft.Text("3. Programación de Molino (Pastas Recomendadas)", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
            ft.Button("Registrar / Ajustar Pasta", on_click=abrir_modal_pasta_rapida, icon=ft.Icons.ADD),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Row([tabla_molino], scroll=ft.ScrollMode.AUTO)
    )

if __name__ == "__main__":
    def prueba_programacion(page: ft.Page):
        page.padding = 20
        mostrar_vista_programacion(page, lambda e: print("Volver al panel"))
    ft.run(prueba_programacion)
