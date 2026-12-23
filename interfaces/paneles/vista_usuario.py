import flet as ft
from modulos.config.configuracion import obtener_mapa_permisos
from interfaces.paneles.plantilla_panel import mostrar_plantilla_panel
from interfaces.suelas.vista_suelas import mostrar_vista_suelas
from interfaces.pastas.vista_pastas import mostrar_vista_pastas
from interfaces.materia_prima.vista_materia_prima import mostrar_vista_materia_prima
from interfaces.pedidos.vista_pedidos import mostrar_vista_pedidos
from interfaces.pedidos.crear_pedido import mostrar_crear_pedido
from interfaces.clientes.vista_clientes import mostrar_vista_clientes
from interfaces.programacion.vista_programacion import mostrar_vista_programacion

def mostrar_vista_usuario(page: ft.Page, datos_usuario, al_cerrar_sesion):
    volver = lambda e=None: mostrar_vista_usuario(page, datos_usuario, al_cerrar_sesion)
    permisos = obtener_mapa_permisos("usuario")

    inv = list()
    if permisos.get("ver_suelas", True):
        inv.append(("Inventario de Suelas", "Existencias y movimientos", ft.Icons.INVENTORY, lambda e: mostrar_vista_suelas(page, datos_usuario, volver)))
        inv.append(("Inventario de Pastas", "Existencias de molino en kilos", ft.Icons.LAYERS, lambda e: mostrar_vista_pastas(page, datos_usuario, volver)))
    if permisos.get("ver_materia_prima", True):
        inv.append(("Materia Prima", "Insumos y registro de baches", ft.Icons.SCIENCE, lambda e: mostrar_vista_materia_prima(page, datos_usuario, volver)))

    ped = list()
    if permisos.get("ver_pedidos", True):
        ped.append(("Pedidos", "Órdenes y avances de entrega", ft.Icons.ASSIGNMENT, lambda e: mostrar_vista_pedidos(page, volver)))
    if permisos.get("ver_clientes", False):
        ped.append(("Clientes y Precios", "Consulta de clientes y tarifas", ft.Icons.BUSINESS, lambda e: mostrar_vista_clientes(page, volver)))

    prod = list()
    if permisos.get("ver_programacion", True):
        prod.append(("Programación Recomendada", "Prioridades de prensas y molino", ft.Icons.RECOMMEND, lambda e: mostrar_vista_programacion(page, volver)))

    mostrar_plantilla_panel(
        page,
        datos_usuario,
        al_cerrar_sesion,
        secciones={"inventario": inv, "pedidos": ped, "produccion": prod},
        accion_nuevo_pedido=(lambda e: mostrar_crear_pedido(page, volver)) if permisos.get("ver_pedidos", True) else None,
    )
