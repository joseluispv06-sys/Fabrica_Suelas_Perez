import flet as ft
from modulos.suelas.inventario_suelas import (
    inicializar_tablas_suelas,
    guardar_catalogo_referencia,
    editar_catalogo_referencia,
    eliminar_catalogo_referencia,
    listar_catalogo_referencias
)

COLORES_BASE = ["Negra", "Goma", "Salpicón", "Color", "Multicolor"]

def generar_lista_rango(desde_txt, hasta_txt):
    if not desde_txt.strip().isdigit() or not hasta_txt.strip().isdigit():
        return None
    inicio = int(desde_txt.strip())
    fin = int(hasta_txt.strip())
    if inicio > fin:
        inicio, fin = fin, inicio
    return [str(t) for t in range(inicio, fin + 1)]

def mostrar_gestion_referencias(page: ft.Page, al_volver):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_suelas()

    lbl_estado = ft.Text("", color=ft.Colors.GREEN)
    txt_ref = ft.TextField(label="Nombre de Referencia", width=240)
    txt_talla_desde = ft.TextField(label="Talla Desde (ej. 23)", width=155, keyboard_type=ft.KeyboardType.NUMBER)
    txt_talla_hasta = ft.TextField(label="Talla Hasta (ej. 43)", width=155, keyboard_type=ft.KeyboardType.NUMBER)
    
    checks_colores = [ft.Checkbox(label=c, value=(c == "Negra")) for c in COLORES_BASE]
    txt_color_extra = ft.TextField(label="Otro color (opcional)", width=180)

    tabla_refs = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Código")),
            ft.DataColumn(ft.Text("Referencia")),
            ft.DataColumn(ft.Text("Rango de Tallas")),
            ft.DataColumn(ft.Text("Subreferencias (Colores)")),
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

    def abrir_modal_editar(fila):
        id_r, nom_r, tallas_r, colores_r = fila
        lista_t_act = [t.strip() for t in tallas_r.split(",") if t.strip()]
        t_ini_act = next(iter(lista_t_act), "")
        t_fin_act = lista_t_act[-1] if lista_t_act else ""
        colores_act = [c.strip() for c in colores_r.split(",")]

        ed_nom = ft.TextField(label="Referencia", value=nom_r, width=320)
        ed_desde = ft.TextField(label="Talla Desde", value=t_ini_act, width=155, keyboard_type=ft.KeyboardType.NUMBER)
        ed_hasta = ft.TextField(label="Talla Hasta", value=t_fin_act, width=155, keyboard_type=ft.KeyboardType.NUMBER)
        ed_checks = [ft.Checkbox(label=c, value=(c in colores_act)) for c in COLORES_BASE]
        extras_act = [c for c in colores_act if c not in COLORES_BASE]
        ed_extra = ft.TextField(label="Otros colores (separados por coma)", value=",".join(extras_act), width=320)
        lbl_err = ft.Text("", color=ft.Colors.RED)

        def guardar_ed(e):
            lista_t = generar_lista_rango(ed_desde.value, ed_hasta.value)
            if not ed_nom.value or not lista_t:
                lbl_err.value = "Nombre y rango numérico de tallas son obligatorios."
                page.update()
                return
            sel_colores = [chk.label for chk in ed_checks if chk.value]
            if ed_extra.value.strip():
                sel_colores.extend([x.strip() for x in ed_extra.value.split(",") if x.strip()])

            exito, msg = editar_catalogo_referencia(id_r, ed_nom.value.strip(), lista_t, sel_colores)
            if exito:
                cerrar_modal(dlg_ed)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla()
            else:
                lbl_err.value = msg
                page.update()

        dlg_ed = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Editar Referencia Código #{id_r}"),
            content=ft.Column([
                ed_nom,
                ft.Row([ed_desde, ed_hasta]),
                ft.Text("Subreferencias por Color:", weight=ft.FontWeight.BOLD),
                ft.Row(ed_checks, wrap=True, width=330),
                ed_extra,
                lbl_err
            ], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dlg_ed)),
                ft.Button("Guardar Cambios", on_click=guardar_ed, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg_ed)
    def abrir_modal_eliminar(fila):
        id_r, nom_r, _, _ = fila
        def confirmar(e):
            cerrar_modal(dlg_del)
            exito, msg = eliminar_catalogo_referencia(id_r)
            lbl_estado.value = msg
            lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
            cargar_tabla()

        dlg_del = ft.AlertDialog(
            modal=True,
            title=ft.Text("Eliminar Referencia"),
            content=ft.Text(f"¿Eliminar '{nom_r}' (Código #{id_r}) y todas sus existencias asociadas?"),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dlg_del)),
                ft.Button("Eliminar", on_click=confirmar, bgcolor=ft.Colors.RED_600, color=ft.Colors.WHITE)
            ]
        )
        mostrar_modal(dlg_del)

    def cargar_tabla():
        tabla_refs.rows.clear()
        for r in listar_catalogo_referencias():
            id_r, nom_r, tallas_r, colores_r = r
            lista_t = [t.strip() for t in tallas_r.split(",") if t.strip()]
            primera_t = next(iter(lista_t), "")
            ultima_t = lista_t[-1] if lista_t else ""
            rango_visual = f"Del {primera_t} al {ultima_t}" if len(lista_t) > 1 else tallas_r


            btn_ed = ft.IconButton(icon=ft.Icons.EDIT, icon_color=ft.Colors.BLUE_700, on_click=lambda e, f=r: abrir_modal_editar(f))
            btn_el = ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED_600, on_click=lambda e, f=r: abrir_modal_eliminar(f))
            tabla_refs.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(id_r))),
                    ft.DataCell(ft.Text(nom_r, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(rango_visual)),
                    ft.DataCell(ft.Text(colores_r)),
                    ft.DataCell(ft.Row([btn_ed, btn_el], spacing=5)),
                ])
            )
        page.update()

    def crear_nueva(e):
        lista_t = generar_lista_rango(txt_talla_desde.value, txt_talla_hasta.value)
        if not txt_ref.value or not lista_t:
            lbl_estado.value = "Ingresa el nombre de la referencia y un rango numérico válido (Desde - Hasta)."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        sel_colores = [chk.label for chk in checks_colores if chk.value]
        if txt_color_extra.value.strip():
            sel_colores.extend([x.strip() for x in txt_color_extra.value.split(",") if x.strip()])

        exito, msg = guardar_catalogo_referencia(txt_ref.value.strip(), lista_t, sel_colores)
        lbl_estado.value = msg
        lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
        if exito:
            txt_ref.value = ""
            txt_talla_desde.value = ""
            txt_talla_hasta.value = ""
            txt_color_extra.value = ""
            cargar_tabla()
        page.update()

    cargar_tabla()

    page.add(
        ft.Row([
            ft.Text("Gestionar Referencias y Subreferencias", size=22, weight=ft.FontWeight.BOLD),
            ft.Button("Volver al Inventario", on_click=al_volver, icon=ft.Icons.ARROW_BACK),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        ft.Text("Nueva Referencia de Suela", size=16, weight=ft.FontWeight.W_600),
        ft.Row([txt_ref, txt_talla_desde, txt_talla_hasta], wrap=True),
        ft.Row([
            ft.Text("Subreferencias:", weight=ft.FontWeight.W_600),
            *checks_colores,
            txt_color_extra
        ], wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        ft.Row([
            ft.Button("Crear Referencia", on_click=crear_nueva, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
            lbl_estado
        ]),
        ft.Divider(),
        ft.Text("Catálogo de Referencias Registradas", size=16, weight=ft.FontWeight.W_600),
        ft.Row([tabla_refs], scroll=ft.ScrollMode.AUTO)
    )

if __name__ == "__main__":
    def prueba_refs(page: ft.Page):
        page.padding = 20
        mostrar_gestion_referencias(page, lambda e: print("Volver"))
    ft.run(prueba_refs)
