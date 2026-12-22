import flet as ft
from interfaces.usuarios.gestion_usuarios import mostrar_gestion_usuarios
from interfaces.suelas.vista_suelas import mostrar_vista_suelas
from interfaces.clientes.vista_clientes import mostrar_vista_clientes
from interfaces.pedidos.vista_pedidos import mostrar_vista_pedidos
from interfaces.programacion.vista_programacion import mostrar_vista_programacion
from interfaces.materia_prima.vista_materia_prima import mostrar_vista_materia_prima
from interfaces.empleados.vista_empleados import mostrar_vista_empleados
from interfaces.facturacion.vista_facturacion import mostrar_vista_facturacion


def mostrar_vista_admin(page: ft.Page, datos_usuario, al_cerrar_sesion):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    _, nombre_admin, _, _ = datos_usuario

    def abrir_usuarios(e):
        mostrar_gestion_usuarios(
            page, 
            al_volver=lambda e: mostrar_vista_admin(page, datos_usuario, al_cerrar_sesion)
        )

    def abrir_suelas(e):
        mostrar_vista_suelas(
            page,
            datos_usuario,
            al_volver=lambda e: mostrar_vista_admin(page, datos_usuario, al_cerrar_sesion)
        )

    def abrir_clientes(e):
        mostrar_vista_clientes(
            page,
            al_volver=lambda e: mostrar_vista_admin(page, datos_usuario, al_cerrar_sesion)
        )

    def abrir_pedidos(e):
        mostrar_vista_pedidos(
            page,
            al_volver=lambda e: mostrar_vista_admin(page, datos_usuario, al_cerrar_sesion)
        )

    def abrir_programacion(e):
        mostrar_vista_programacion(
            page,
            al_volver=lambda e: mostrar_vista_admin(page, datos_usuario, al_cerrar_sesion)
        )
        
    def abrir_materia_prima(e):
        mostrar_vista_materia_prima(
            page,
            datos_usuario,
            al_volver=lambda e: mostrar_vista_admin(page, datos_usuario, al_cerrar_sesion)
        )

    def abrir_empleados(e):
        mostrar_vista_empleados(
            page,
            al_volver=lambda e: mostrar_vista_admin(page, datos_usuario, al_cerrar_sesion)
    )
    def abrir_facturacion(e):
        mostrar_vista_facturacion(
            page,
            al_volver=lambda e: mostrar_vista_admin(page, datos_usuario, al_cerrar_sesion)
    )



    page.add(
        ft.Row([
            ft.Text(f"Panel Administrador - Hola, {nombre_admin}", size=22, weight=ft.FontWeight.BOLD),
            ft.Button("Cerrar Sesión", on_click=al_cerrar_sesion, bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        ft.Text("Módulos de Administración", size=18, weight=ft.FontWeight.W_600),
        ft.Row([
            ft.Button("Inventario de Suelas", icon=ft.Icons.INVENTORY, on_click=abrir_suelas, height=50),
            ft.Button("Pedidos", icon=ft.Icons.ASSIGNMENT, on_click=abrir_pedidos, height=50),
            ft.Button("Programación Recomendada", icon=ft.Icons.RECOMMEND, on_click=abrir_programacion, height=50),
            ft.Button("Clientes y Precios", icon=ft.Icons.BUSINESS, on_click=abrir_clientes, height=50),
            ft.Button("Gestionar Usuarios", icon=ft.Icons.PEOPLE, on_click=abrir_usuarios, height=50),
            ft.Button("Materia Prima y Fórmulas", icon=ft.Icons.SCIENCE, on_click=abrir_materia_prima, height=50),
            ft.Button("Empleados y Pagos", icon=ft.Icons.BADGE, on_click=abrir_empleados, height=50),
            ft.Button("Facturación y Remisiones", icon=ft.Icons.RECEIPT_LONG, on_click=abrir_facturacion, height=50),
        ], wrap=True)
    )

if __name__ == "__main__":
    def prueba_admin(page: ft.Page):
        page.padding = 20
        datos_prueba = (1, "Admin Prueba", "admin", "Gerencia")
        mostrar_vista_admin(page, datos_prueba, lambda e: print("Cerrar sesión"))
    ft.run(prueba_admin)

