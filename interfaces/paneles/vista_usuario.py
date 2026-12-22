import flet as ft
from interfaces.suelas.vista_suelas import mostrar_vista_suelas
from interfaces.pedidos.vista_pedidos import mostrar_vista_pedidos
from interfaces.programacion.vista_programacion import mostrar_vista_programacion
from interfaces.materia_prima.vista_materia_prima import mostrar_vista_materia_prima
from modulos.config.configuracion import obtener_mapa_permisos
from interfaces.clientes.vista_clientes import mostrar_vista_clientes


def mostrar_vista_usuario(page: ft.Page, datos_usuario, al_cerrar_sesion):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    _, nombre_usuario, _, cargo_usuario = datos_usuario

    def abrir_suelas(e):
        mostrar_vista_suelas(
            page,
            datos_usuario,
            al_volver=lambda e: mostrar_vista_usuario(page, datos_usuario, al_cerrar_sesion)
        )

    def abrir_pedidos(e):
        mostrar_vista_pedidos(
            page,
            al_volver=lambda e: mostrar_vista_usuario(page, datos_usuario, al_cerrar_sesion)
        )

    def abrir_programacion(e):
        mostrar_vista_programacion(
            page,
            al_volver=lambda e: mostrar_vista_usuario(page, datos_usuario, al_cerrar_sesion)
        )
        
    def abrir_materia_prima(e):
        mostrar_vista_materia_prima(
            page,
            datos_usuario,
            al_volver=lambda e: mostrar_vista_usuario(page, datos_usuario, al_cerrar_sesion)
        )

    permisos = obtener_mapa_permisos("usuario")
    botones_u = []
    if permisos.get("ver_suelas", True):
        botones_u.append(ft.Button("Inventario de Suelas", icon=ft.Icons.INVENTORY, on_click=abrir_suelas, height=50))
    if permisos.get("ver_pedidos", True):
        botones_u.append(ft.Button("Pedidos", icon=ft.Icons.ASSIGNMENT, on_click=abrir_pedidos, height=50))
    if permisos.get("ver_programacion", True):
        botones_u.append(ft.Button("Programación Recomendada", icon=ft.Icons.RECOMMEND, on_click=abrir_programacion, height=50))
    if permisos.get("ver_materia_prima", True):
        botones_u.append(ft.Button("Materia Prima", icon=ft.Icons.SCIENCE, on_click=abrir_materia_prima, height=50))
    if permisos.get("ver_clientes", False):
        botones_u.append(ft.Button(
            "Clientes y Precios",
            icon=ft.Icons.BUSINESS,
            on_click=lambda e: mostrar_vista_clientes(
                page,
                al_volver=lambda ev: mostrar_vista_usuario(page, datos_usuario, al_cerrar_sesion)
            ),
            height=50,
        ))

    page.add(
        ft.Row([
            ft.Text(f"Planta - {nombre_usuario} ({cargo_usuario or 'Usuario'})", size=20, weight=ft.FontWeight.BOLD),
            ft.Button("Cerrar Sesión", on_click=al_cerrar_sesion, bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        ft.Text("Módulos Disponibles", size=18, weight=ft.FontWeight.W_600),
        ft.Row(botones_u, wrap=True)
    )


if __name__ == "__main__":
    def prueba_usuario(page: ft.Page):
        page.padding = 20
        datos_prueba = (2, "Juan Pérez", "usuario", "Mezclado")
        mostrar_vista_usuario(page, datos_prueba, lambda e: print("Cerrar sesión"))
    ft.run(prueba_usuario)
