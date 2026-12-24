import flet as ft
from interfaces.tema import envolver_modulo
from modulos.materia_prima.materia_prima import (
    crear_insumo,
    registrar_movimiento_insumo,
    listar_insumos,
    guardar_ingrediente_formula,
    eliminar_ingrediente_formula,
    listar_formula_de_pasta,
    producir_pasta_con_formula
)
from modulos.pastas.inventario_pastas import listar_inventario_pastas
from modulos.config.configuracion import listar_parametros, obtener_mapa_permisos

def mostrar_vista_materia_prima(page: ft.Page, datos_usuario, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO

    _, nombre_usuario, rol_usuario, _ = datos_usuario
    permisos_rol = obtener_mapa_permisos(rol_usuario)
    por_defecto_admin = rol_usuario in ("admin", "desarrollador")
    puede_ver_formulas = permisos_rol.get("ver_formulas", por_defecto_admin)
    puede_editar_formulas = permisos_rol.get("editar_formulas", por_defecto_admin)
    es_admin = puede_editar_formulas

    unidades_disponibles = ["kg", "litros", "unidades"]
    umbral_insumos_default = "20"
    for clave_p, valor_p, _ in listar_parametros():
        if clave_p == "unidades_insumos" and (valor_p or "").strip():
            lista_u = [u.strip() for u in valor_p.split(",") if u.strip()]
            if lista_u:
                unidades_disponibles = lista_u
        elif clave_p == "umbral_insumos" and (valor_p or "").strip():
            umbral_insumos_default = valor_p.strip()

    lbl_estado = ft.Text("", color=ft.Colors.GREEN)

    txt_buscar = ft.TextField(
        label="Buscar insumo...",
        width=240,
        prefix_icon=ft.Icons.SEARCH,
        on_change=lambda e: cargar_tabla_insumos()
    )

    tabla_insumos = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Código")),
            ft.DataColumn(ft.Text("Insumo")),
            ft.DataColumn(ft.Text("Disponible")),
            ft.DataColumn(ft.Text("Estado")),
            ft.DataColumn(ft.Text("Movimientos")),
        ],
        rows=[]
    )

    tabla_formula = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Insumo")),
            ft.DataColumn(ft.Text("Por cada 1 kg de pasta")),
            ft.DataColumn(ft.Text("Stock actual")),
            ft.DataColumn(ft.Text("Quitar")),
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
    mapa_pastas = {}
    mapa_insumos = {}

    dd_pasta_formula = ft.Dropdown(label="Seleccionar Pasta", width=260, options=[])
    dd_insumo_formula = ft.Dropdown(label="Insumo", width=220, options=[])
    txt_cant_por_kg = ft.TextField(label="Cantidad por 1 kg pasta", width=180, keyboard_type=ft.KeyboardType.NUMBER)
    txt_kilos_producir = ft.TextField(label="Kilos de pasta a mezclar", width=190, keyboard_type=ft.KeyboardType.NUMBER)
    txt_obs_prod = ft.TextField(label="Observación (opcional)", width=230)

    def recargar_desplegables():
        pastas = listar_inventario_pastas()
        mapa_pastas.clear()
        opts_p = []
        for pid, nom_p, col_p, _, _, _ in pastas:
            etiqueta = f"{nom_p} ({col_p})"
            mapa_pastas[etiqueta] = pid
            opts_p.append(ft.dropdown.Option(etiqueta, etiqueta))
        dd_pasta_formula.options = opts_p
        if dd_pasta_formula.value not in mapa_pastas:
            dd_pasta_formula.value = next(iter(mapa_pastas.keys()), None)

        insumos = listar_insumos()
        mapa_insumos.clear()
        opts_i = []
        for iid, nom_i, uni_i, _, _, _ in insumos:
            etiqueta_i = f"{nom_i} ({uni_i})"
            mapa_insumos[etiqueta_i] = iid
            opts_i.append(ft.dropdown.Option(etiqueta_i, etiqueta_i))
        dd_insumo_formula.options = opts_i
        if dd_insumo_formula.value not in mapa_insumos:
            dd_insumo_formula.value = next(iter(mapa_insumos.keys()), None)

    def cargar_tabla_formula(e=None):
        tabla_formula.rows.clear()
        pasta_id = mapa_pastas.get(dd_pasta_formula.value)
        if not pasta_id:
            page.update()
            return
        for fid, _, nom_i, uni_i, cant_kg, disp_i in listar_formula_de_pasta(pasta_id):
            btn_del = ft.IconButton(
                icon=ft.Icons.DELETE,
                icon_color=ft.Colors.RED_600,
                visible=es_admin,
                on_click=lambda ev, id_f=fid: quitar_ingrediente(id_f)
            )
            tabla_formula.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(nom_i, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f"{float(cant_kg):,.3f} {uni_i}")),
                    ft.DataCell(ft.Text(f"{float(disp_i):,.2f} {uni_i}")),
                    ft.DataCell(btn_del),
                ])
            )
        page.update()

    dd_pasta_formula.on_select = cargar_tabla_formula

    def quitar_ingrediente(formula_id):
        exito, msg = eliminar_ingrediente_formula(formula_id)
        lbl_estado.value = msg
        lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
        cargar_tabla_formula()

    def agregar_ingrediente(e):
        pasta_id = mapa_pastas.get(dd_pasta_formula.value)
        insumo_id = mapa_insumos.get(dd_insumo_formula.value)
        if not pasta_id or not insumo_id:
            lbl_estado.value = "Crea y selecciona primero una pasta y un insumo."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return
        try:
            cant = float(txt_cant_por_kg.value.strip())
            if cant <= 0:
                raise ValueError()
        except Exception:
            lbl_estado.value = "Ingresa una cantidad por kilo mayor a 0."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return
        exito, msg = guardar_ingrediente_formula(pasta_id, insumo_id, cant)
        lbl_estado.value = msg
        lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
        if exito:
            txt_cant_por_kg.value = ""
            cargar_tabla_formula()
        page.update()

    def ejecutar_produccion_pasta(e):
        pasta_id = mapa_pastas.get(dd_pasta_formula.value)
        if not pasta_id:
            lbl_estado.value = "Selecciona una pasta."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return
        try:
            kg = float(txt_kilos_producir.value.strip())
        except Exception:
            lbl_estado.value = "Ingresa los kilos de pasta a producir."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return
        exito, msg = producir_pasta_con_formula(pasta_id, kg, nombre_usuario, txt_obs_prod.value.strip())
        lbl_estado.value = msg
        lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
        if exito:
            txt_kilos_producir.value = ""
            txt_obs_prod.value = ""
            cargar_tabla_insumos()
            cargar_tabla_formula()
        page.update()
    def abrir_modal_nuevo_insumo(e):
        txt_nom = ft.TextField(label="Nombre (ej. Caucho SBR, Carbonato, Azufre)", width=300)
        dd_uni = ft.Dropdown(
            label="Unidad",
            width=145,
            options=[ft.dropdown.Option(u, u) for u in unidades_disponibles],
            value=next(iter(unidades_disponibles), "kg"),
        )
        txt_ini = ft.TextField(label="Cantidad inicial", value="0", width=145, keyboard_type=ft.KeyboardType.NUMBER)
        txt_min = ft.TextField(label="Stock mínimo", value=umbral_insumos_default, width=145, keyboard_type=ft.KeyboardType.NUMBER)
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def guardar(ev):
            if not txt_nom.value.strip():
                lbl_err.value = "El nombre es obligatorio."
                page.update()
                return
            try:
                c_ini = float(txt_ini.value.strip() or "0")
                c_min = float(txt_min.value.strip() or "20")
            except Exception:
                lbl_err.value = "Ingresa valores numéricos válidos."
                page.update()
                return
            exito, msg = crear_insumo(txt_nom.value, dd_uni.value, c_ini, c_min, nombre_usuario)
            if exito:
                cerrar_modal(dlg)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                recargar_desplegables()
                cargar_tabla_insumos()
            else:
                lbl_err.value = msg
                page.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Nuevo Insumo de Materia Prima"),
            content=ft.Column([txt_nom, ft.Row([dd_uni, txt_ini]), txt_min, lbl_err], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda ev: cerrar_modal(dlg)),
                ft.Button("Crear", on_click=guardar, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg)

    def abrir_modal_mov_insumo(fila, tipo_def="AÑADIR"):
        iid, nom_i, uni_i, disp_i, _, _ = fila
        dd_tipo = ft.Dropdown(
            label="Acción",
            width=280,
            options=[
                ft.dropdown.Option("AÑADIR", "Añadir (+ Compra / Ingreso)"),
                ft.dropdown.Option("QUITAR", "Descontar (- Consumo / Merma)"),
                ft.dropdown.Option("REASIGNAR", "Ajustar saldo exacto"),
            ],
            value=tipo_def
        )
        txt_cant = ft.TextField(label=f"Cantidad ({uni_i})", width=280, keyboard_type=ft.KeyboardType.NUMBER)
        txt_obs = ft.TextField(label="Observación (opcional)", width=280)
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def guardar_mov(ev):
            try:
                val = float(txt_cant.value.strip())
                if dd_tipo.value != "REASIGNAR" and val <= 0:
                    raise ValueError()
            except Exception:
                lbl_err.value = "Ingresa una cantidad válida."
                page.update()
                return
            exito, msg = registrar_movimiento_insumo(iid, dd_tipo.value, val, nombre_usuario, txt_obs.value.strip())
            if exito:
                cerrar_modal(dlg_m)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla_insumos()
                cargar_tabla_formula()
            else:
                lbl_err.value = msg
                page.update()

        dlg_m = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"{nom_i} ({uni_i})"),
            content=ft.Column([
                ft.Text(f"Disponible: {float(disp_i):,.2f} {uni_i}", weight=ft.FontWeight.BOLD),
                dd_tipo, txt_cant, txt_obs, lbl_err
            ], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda ev: cerrar_modal(dlg_m)),
                ft.Button("Guardar", on_click=guardar_mov, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg_m)

    def cargar_tabla_insumos():
        tabla_insumos.rows.clear()
        for fila in listar_insumos(txt_buscar.value):
            iid, nom_i, uni_i, disp_i, min_i, _ = fila
            bajo = float(disp_i) <= float(min_i)
            btn_add = ft.IconButton(icon=ft.Icons.ADD_CIRCLE, icon_color=ft.Colors.GREEN_700, on_click=lambda ev, f=fila: abrir_modal_mov_insumo(f, "AÑADIR"))
            btn_sub = ft.IconButton(icon=ft.Icons.REMOVE_CIRCLE, icon_color=ft.Colors.ORANGE_700, on_click=lambda ev, f=fila: abrir_modal_mov_insumo(f, "QUITAR"))
            tabla_insumos.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(iid))),
                    ft.DataCell(ft.Text(nom_i, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f"{float(disp_i):,.2f} {uni_i}", weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text("BAJO", color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD) if bajo else ft.Text("OK", color=ft.Colors.GREEN_700)),
                    ft.DataCell(ft.Row([btn_add, btn_sub], spacing=5)),
                ])
            )
        page.update()

    recargar_desplegables()
    cargar_tabla_insumos()
    cargar_tabla_formula()

    controles = [
        lbl_estado,
        txt_buscar,
        ft.Row([tabla_insumos], scroll=ft.ScrollMode.AUTO),
        ft.Divider(),
    ]

    if puede_ver_formulas:
        controles.extend([
            ft.Text("Fórmula por Pasta (por cada 1 kg producido)", size=18, weight=ft.FontWeight.BOLD),
            dd_pasta_formula,
            ft.Row([
                dd_insumo_formula,
                txt_cant_por_kg,
                ft.Button("Guardar en Fórmula", on_click=agregar_ingrediente, icon=ft.Icons.SAVE)
            ], wrap=True),
            ft.Row([tabla_formula], scroll=ft.ScrollMode.AUTO),
            ft.Divider(),
        ])
    else:
        controles.append(dd_pasta_formula)

    controles.extend([
        ft.Text("Registrar Producción de Pasta (Descuenta Insumos Automáticamente)", size=16, weight=ft.FontWeight.W_600),
        ft.Row([
            txt_kilos_producir,
            txt_obs_prod,
            ft.Button("Registrar Bache", on_click=ejecutar_produccion_pasta, icon=ft.Icons.FACTORY, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
        ], wrap=True),
    ])

    envolver_modulo(
        page,
        "Materia Prima y Fórmulas",
        al_volver,
        controles,
        acciones_extra=[
            ft.Button(
                "Nuevo Insumo",
                on_click=abrir_modal_nuevo_insumo,
                icon=ft.Icons.ADD,
                bgcolor=ft.Colors.GREEN_700,
                color=ft.Colors.WHITE,
            )
        ],
        al_recargar=lambda: mostrar_vista_materia_prima(page, datos_usuario, al_volver),
    )

if __name__ == "__main__":
    def prueba_mp(page: ft.Page):
        page.padding = 20
        datos_prueba = (1, "Admin Prueba", "admin", "Gerencia")
        mostrar_vista_materia_prima(page, datos_prueba, lambda e: print("Volver"))
    ft.run(prueba_mp)
