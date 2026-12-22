import flet as ft
from modulos.usuarios.usuarios import (
    crear_usuario,
    listar_usuarios,
    actualizar_usuario,
    eliminar_usuario
)

def mostrar_gestion_usuarios(page: ft.Page, al_volver):
    page.clean()

    txt_nombre = ft.TextField(label="Nombre completo", width=230)
    txt_user = ft.TextField(label="Usuario de acceso", width=180)
    txt_pass = ft.TextField(label="Contraseña", password=True, can_reveal_password=True, width=180)
    dd_rol = ft.Dropdown(
        label="Rol",
        width=160,
        options=[
            ft.dropdown.Option("usuario", "Usuario"),
            ft.dropdown.Option("admin", "Administrador"),
        ],
        value="usuario"
    )
    txt_cargo = ft.TextField(label="Cargo / Área", width=210)
    lbl_estado = ft.Text("", color=ft.Colors.GREEN)

    tabla_usuarios = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("ID")),
            ft.DataColumn(ft.Text("Nombre")),
            ft.DataColumn(ft.Text("Usuario")),
            ft.DataColumn(ft.Text("Rol")),
            ft.DataColumn(ft.Text("Cargo")),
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

    def abrir_dialogo_editar(u):
        id_u, nom_actual, user_actual, rol_actual, cargo_actual, _ = u
        if user_actual == "dev" or rol_actual == "desarrollador":
            lbl_estado.value = "Bloqueado: la cuenta de desarrollador está protegida."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        edit_nombre = ft.TextField(label="Nombre completo", value=nom_actual, width=300)
        edit_user = ft.TextField(label="Usuario de acceso", value=user_actual, width=300)
        edit_pass = ft.TextField(
            label="Nueva contraseña (dejar vacío para no cambiar)",
            password=True,
            can_reveal_password=True,
            width=300
        )
        edit_rol = ft.Dropdown(
            label="Rol",
            width=300,
            options=[
                ft.dropdown.Option("usuario", "Usuario"),
                ft.dropdown.Option("admin", "Administrador"),
            ],
            value=rol_actual
        )
        edit_cargo = ft.TextField(label="Cargo / Área", value=cargo_actual or "", width=300)
        lbl_error_edit = ft.Text("", color=ft.Colors.RED)

        def guardar_edicion(e):
            if not edit_nombre.value or not edit_user.value:
                lbl_error_edit.value = "Nombre y usuario son obligatorios."
                page.update()
                return

            exito, msg = actualizar_usuario(
                id_u,
                edit_nombre.value.strip(),
                edit_user.value.strip(),
                edit_pass.value.strip(),
                edit_rol.value,
                edit_cargo.value.strip()
            )
            if exito:
                cerrar_modal(dialogo_edit)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN
                cargar_tabla()
            else:
                lbl_error_edit.value = msg
                page.update()

        dialogo_edit = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Editar Usuario #{id_u}"),
            content=ft.Column([
                edit_nombre,
                edit_user,
                edit_pass,
                edit_rol,
                edit_cargo,
                lbl_error_edit
            ], tight=True),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dialogo_edit)),
                ft.Button("Guardar Cambios", on_click=guardar_edicion, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
            ],
        )
        mostrar_modal(dialogo_edit)
    def abrir_dialogo_eliminar(u):
        id_u, nom_actual, user_actual, _, _, _ = u

        def confirmar_borrado(e):
            cerrar_modal(dialogo_del)
            exito, msg = eliminar_usuario(id_u)
            lbl_estado.value = msg
            lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
            if exito:
                cargar_tabla()
            else:
                page.update()

        dialogo_del = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text(f"¿Estás seguro de eliminar a '{nom_actual}' (usuario: {user_actual})?"),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_modal(dialogo_del)),
                ft.Button("Eliminar", on_click=confirmar_borrado, bgcolor=ft.Colors.RED_600, color=ft.Colors.WHITE),
            ],
        )
        mostrar_modal(dialogo_del)

    def cargar_tabla():
        tabla_usuarios.rows.clear()
        for u in listar_usuarios():
            id_u, nombre_u, user_u, rol_u, cargo_u, _ = u
            es_dev_protegido = (user_u == "dev" or rol_u == "desarrollador")

            boton_editar = ft.IconButton(
                icon=ft.Icons.EDIT,
                icon_color=ft.Colors.GREY_400 if es_dev_protegido else ft.Colors.BLUE_700,
                tooltip="Desarrollador protegido" if es_dev_protegido else "Editar usuario",
                disabled=es_dev_protegido,
                on_click=lambda e, usuario_fila=u: abrir_dialogo_editar(usuario_fila)
            )
            boton_eliminar = ft.IconButton(
                icon=ft.Icons.DELETE,
                icon_color=ft.Colors.GREY_400 if es_dev_protegido else ft.Colors.RED_600,
                tooltip="Desarrollador protegido" if es_dev_protegido else "Eliminar usuario",
                disabled=es_dev_protegido,
                on_click=lambda e, usuario_fila=u: abrir_dialogo_eliminar(usuario_fila)
            )

            tabla_usuarios.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(id_u))),
                    ft.DataCell(ft.Text(nombre_u)),
                    ft.DataCell(ft.Text(user_u)),
                    ft.DataCell(ft.Text(rol_u.upper())),
                    ft.DataCell(ft.Text(cargo_u or "-")),
                    ft.DataCell(ft.Row([boton_editar, boton_eliminar], spacing=5)),
                ])
            )
        page.update()

    def guardar_nuevo_usuario(e):
        if not txt_nombre.value or not txt_user.value or not txt_pass.value:
            lbl_estado.value = "Completa nombre, usuario y contraseña."
            lbl_estado.color = ft.Colors.RED
            page.update()
            return

        exito, mensaje = crear_usuario(
            txt_nombre.value.strip(),
            txt_user.value.strip(),
            txt_pass.value.strip(),
            dd_rol.value,
            txt_cargo.value.strip()
        )
        lbl_estado.value = mensaje
        lbl_estado.color = ft.Colors.GREEN if exito else ft.Colors.RED
        if exito:
            txt_nombre.value = ""
            txt_user.value = ""
            txt_pass.value = ""
            txt_cargo.value = ""
            cargar_tabla()
        page.update()

    cargar_tabla()

    page.add(
        ft.Row([
            ft.Text("Gestión de Usuarios del Sistema", size=22, weight=ft.FontWeight.BOLD),
            ft.Button("Volver al Panel", on_click=al_volver, icon=ft.Icons.ARROW_BACK)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ft.Divider(),
        ft.Text("Registrar Nuevo Usuario", size=18, weight=ft.FontWeight.W_600),
        ft.Row([txt_nombre, txt_user, txt_pass, dd_rol, txt_cargo], wrap=True),
        ft.Row([
            ft.Button("Guardar Usuario", on_click=guardar_nuevo_usuario, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
            lbl_estado
        ]),
        ft.Divider(),
        ft.Text("Usuarios Registrados", size=18, weight=ft.FontWeight.W_600),
        ft.Column([tabla_usuarios], scroll=ft.ScrollMode.AUTO, height=320)
    )

if __name__ == "__main__":
    def prueba_usuarios(page: ft.Page):
        page.padding = 20
        mostrar_gestion_usuarios(page, lambda e: print("Botón volver presionado"))
    ft.run(prueba_usuarios)
