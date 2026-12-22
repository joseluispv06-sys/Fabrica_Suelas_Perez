import flet as ft
from modulos.usuarios.usuarios import validar_login

def mostrar_login(page: ft.Page, al_iniciar_sesion_exitosa):
    page.clean()
    
    txt_usuario = ft.TextField(label="Usuario", width=300, autofocus=True)
    txt_contrasena = ft.TextField(label="Contraseña", password=True, can_reveal_password=True, width=300)
    lbl_error = ft.Text("", color=ft.Colors.RED)

    def intentar_ingresar(e):
        if not txt_usuario.value or not txt_contrasena.value:
            lbl_error.value = "Ingresa usuario y contraseña."
            page.update()
            return

        user_data = validar_login(txt_usuario.value.strip(), txt_contrasena.value.strip())
        if user_data:
            al_iniciar_sesion_exitosa(user_data)
        else:
            lbl_error.value = "Usuario o contraseña incorrectos."
            page.update()

    txt_contrasena.on_submit = intentar_ingresar

    page.add(
        ft.Column([
            ft.Icon(ft.Icons.FACTORY, size=60, color=ft.Colors.BLUE_700),
            ft.Text("Fábrica de Suelas Pérez", size=26, weight=ft.FontWeight.BOLD),
            ft.Text("Control de Inventario y Producción", size=14, color=ft.Colors.GREY_700),
            ft.Container(height=15),
            txt_usuario,
            txt_contrasena,
            ft.Button("Ingresar", on_click=intentar_ingresar, width=300, height=45, bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
            lbl_error
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER, expand=True)
    )

if __name__ == "__main__":
    def prueba_login(page: ft.Page):
        mostrar_login(page, lambda datos: print("Login exitoso:", datos))
    ft.run(prueba_login)
