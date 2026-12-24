import flet as ft
from interfaces.tema import envolver_modulo
from modulos.pastas.inventario_pastas import (
    crear_pasta,
    registrar_movimiento_pasta,
    listar_inventario_pastas
)
from modulos.config.configuracion import listar_parametros, obtener_mapa_permisos

def mostrar_vista_pastas(page: ft.Page, datos_usuario, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    
    _, nombre_usuario, rol_usuario, _ = datos_usuario
    permisos_rol = obtener_mapa_permisos(rol_usuario)
    por_defecto_admin = rol_usuario in ("admin", "desarrollador")
    es_admin = permisos_rol.get("crear_pastas", por_defecto_admin)

    colores_pastas = ["Negra", "Goma", "Salpicón", "Color", "Multicolor"]
    umbral_pastas_default = "50"
    for clave_p, valor_p, _ in listar_parametros():
        if clave_p == "colores_base" and (valor_p or "").strip():
            lista_c = [c.strip() for c in valor_p.split(",") if c.strip()]
            if lista_c:
                colores_pastas = lista_c
        elif clave_p == "umbral_pastas_kg" and (valor_p or "").strip():
            umbral_pastas_default = valor_p.strip()

    lbl_estado = ft.Text("", color=ft.Colors.GREEN)

    txt_buscar = ft.TextField(label="Buscar pasta...", width=230, on_change=lambda e: cargar_tabla())
    dd_color = ft.Dropdown(
        label="Color",
        width=180,
        options=[
            ft.dropdown.Option("TODOS", "Todos los colores"),
            ft.dropdown.Option("Negra", "Negra"),
            ft.dropdown.Option("Goma", "Goma"),
            ft.dropdown.Option("Salpicón", "Salpicón"),
            ft.dropdown.Option("Color", "Color"),
            ft.dropdown.Option("Multicolor", "Multicolor"),
        ],
        value="TODOS",
        on_select=lambda e: cargar_tabla()
    )

    tabla_pastas = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Código")),
            ft.DataColumn(ft.Text("Nombre de Pasta / Mezcla")),
            ft.DataColumn(ft.Text("Color")),
            ft.DataColumn(ft.Text("Kilos Disponibles")),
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
    def abrir_modal_nueva_pasta(e):
        txt_nom = ft.TextField(label="Nombre de Pasta (ej. Micro Negra, Expanso Goma)", width=300)
        dd_col = ft.Dropdown(
            label="Color",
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
        txt_kg = ft.TextField(label="Kilos iniciales", value="0", width=145, keyboard_type=ft.KeyboardType.NUMBER)
        txt_min = ft.TextField(label="Mínimo alerta (Kg)", value="50", width=145, keyboard_type=ft.KeyboardType.NUMBER)
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def guardar(e):
            if not txt_nom.value.strip():
                lbl_err.value = "El nombre es obligatorio."
                page.update()
                return
            try:
                k_ini = float(txt_kg.value.strip() or "0")
                k_min = float(txt_min.value.strip() or "50")
            except Exception:
                lbl_err.value = "Ingresa kilos numéricos válidos."
                page.update()
                return

            exito, msg = crear_pasta(txt_nom.value, dd_col.value, k_ini, k_min, nombre_usuario)
            if exito:
                cerrar_modal(dlg)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla()
            else:
                lbl_err.value = msg
                page.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Nueva Pasta / Mezcla"),
            content=ft.Column([txt_nom, dd_col, ft.Row([txt_kg, txt_min]), lbl_err], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dlg)),
                ft.Button("Crear", on_click=guardar, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg)

    def abrir_modal_mov_pasta(fila, tipo_def="AÑADIR"):
        pid, nom_p, col_p, kg_act, _, _ = fila
        dd_tipo = ft.Dropdown(
            label="Acción",
            width=280,
            options=[
                ft.dropdown.Option("AÑADIR", "Añadir Kilos (+ Molino)"),
                ft.dropdown.Option("QUITAR", "Descontar Kilos (- Prensa / Venta)"),
                ft.dropdown.Option("REASIGNAR", "Ajustar Saldo Exacto (Kg)"),
            ],
            value=tipo_def
        )
        txt_kg = ft.TextField(label="Cantidad (Kg)", width=280, keyboard_type=ft.KeyboardType.NUMBER)
        txt_obs = ft.TextField(label="Observación (opcional)", width=280)
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def guardar_mov(e):
            try:
                val = float(txt_kg.value.strip())
                if dd_tipo.value != "REASIGNAR" and val <= 0:
                    raise ValueError()
            except Exception:
                lbl_err.value = "Ingresa una cantidad en kilos válida."
                page.update()
                return

            exito, msg = registrar_movimiento_pasta(pid, dd_tipo.value, val, nombre_usuario, txt_obs.value.strip())
            if exito:
                cerrar_modal(dlg_m)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla()
            else:
                lbl_err.value = msg
                page.update()

        dlg_m = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"{nom_p} ({col_p})"),
            content=ft.Column([
                ft.Text(f"Disponible actual: {kg_act:,.1f} kg", weight=ft.FontWeight.BOLD),
                dd_tipo, txt_kg, txt_obs, lbl_err
            ], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dlg_m)),
                ft.Button("Guardar", on_click=guardar_mov, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg_m)

    def cargar_tabla():
        tabla_pastas.rows.clear()
        for p in listar_inventario_pastas(txt_buscar.value, dd_color.value):
            pid, nom_p, col_p, kg_act, _, f_act = p
            f_str = f_act.strftime("%Y-%m-%d %H:%M") if f_act else "-"
            btn_add = ft.IconButton(icon=ft.Icons.ADD_CIRCLE, icon_color=ft.Colors.GREEN_700, tooltip="Añadir Kg", on_click=lambda e, f=p: abrir_modal_mov_pasta(f, "AÑADIR"))
            btn_sub = ft.IconButton(icon=ft.Icons.REMOVE_CIRCLE, icon_color=ft.Colors.ORANGE_700, tooltip="Descontar / Ajustar Kg", on_click=lambda e, f=p: abrir_modal_mov_pasta(f, "QUITAR"))

            tabla_pastas.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(pid))),
                    ft.DataCell(ft.Text(nom_p, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(col_p)),
                    ft.DataCell(ft.Text(f"{kg_act:,.1f} kg", weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f_str)),
                    ft.DataCell(ft.Row([btn_add, btn_sub], spacing=5)),
                ])
            )
        page.update()

    cargar_tabla()

    acciones_barra = list()
    if es_admin:
        acciones_barra.append(
            ft.Button(
                "Nueva Pasta",
                on_click=abrir_modal_nueva_pasta,
                icon=ft.Icons.ADD,
                bgcolor=ft.Colors.GREEN_700,
                color=ft.Colors.WHITE,
            )
        )

    envolver_modulo(
        page,
        "Inventario de Pastas",
        al_volver,
        [
            lbl_estado,
            ft.Row([txt_buscar, dd_color], wrap=True),
            ft.Row([tabla_pastas], scroll=ft.ScrollMode.AUTO),
        ],
        acciones_extra=acciones_barra,
        al_recargar=lambda: mostrar_vista_pastas(page, al_volver),
    )

if __name__ == "__main__":
    def prueba_pastas(page: ft.Page):
        page.padding = 20
        datos_prueba = (1, "Admin Prueba", "admin", "Gerencia")
        mostrar_vista_pastas(page, datos_prueba, lambda e: print("Volver"))
    ft.run(prueba_pastas)
