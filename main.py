import flet as ft
import os
from modulos.usuarios.usuarios import inicializar_tabla_usuarios
from interfaces.login.login import mostrar_login
from interfaces.paneles.vista_admin import mostrar_vista_admin
from interfaces.paneles.vista_usuario import mostrar_vista_usuario
from modulos.config.configuracion import inicializar_tablas_configuracion
from interfaces.desarrollador.vista_desarrollador import mostrar_vista_desarrollador


def main(page: ft.Page):
    page.title = "Fábrica de Suelas Pérez - Gestión"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 20

    inicializar_tabla_usuarios()

    def ir_al_login(e=None):
        mostrar_login(page, al_iniciar_sesion_exitosa=redirigir_por_rol)

    def redirigir_por_rol(user_data):
        rol = user_data[2]
        if rol == "desarrollador":
            mostrar_vista_desarrollador(page, user_data, ir_al_login)
        elif rol == "admin":
            mostrar_vista_admin(page, user_data, ir_al_login)
        else:
            mostrar_vista_usuario(page, user_data, ir_al_login)

        
    ir_al_login()

if __name__ == "__main__":
    puerto_env = os.environ.get("PORT")
    if puerto_env or os.environ.get("MODO_WEB") == "1":
        ft.run(
            main,
            view=ft.AppView.WEB_BROWSER,
            host="0.0.0.0",
            port=int(puerto_env or 8550),
            assets_dir="assets",
        )
    else:
        ft.run(main, assets_dir="assets")

