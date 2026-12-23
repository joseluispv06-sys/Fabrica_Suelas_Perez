import flet as ft
from interfaces.paneles.plantilla_panel import mostrar_plantilla_panel
from interfaces.usuarios.gestion_usuarios import mostrar_gestion_usuarios
from interfaces.suelas.vista_suelas import mostrar_vista_suelas
from interfaces.pastas.vista_pastas import mostrar_vista_pastas
from interfaces.clientes.vista_clientes import mostrar_vista_clientes
from interfaces.pedidos.vista_pedidos import mostrar_vista_pedidos
from interfaces.pedidos.crear_pedido import mostrar_crear_pedido
from interfaces.programacion.vista_programacion import mostrar_vista_programacion
from interfaces.materia_prima.vista_materia_prima import mostrar_vista_materia_prima
from interfaces.empleados.vista_empleados import mostrar_vista_empleados
from interfaces.facturacion.vista_facturacion import mostrar_vista_facturacion

def mostrar_vista_admin(page: ft.Page, datos_usuario, al_cerrar_sesion):
    volver = lambda e=None: mostrar_vista_admin(page, datos_usuario, al_cerrar_sesion)
    secciones = {
        "inventario": [
            ("Inventario de Suelas", "Referencias, tallas, colores y stock", ft.Icons.INVENTORY, lambda e: mostrar_vista_suelas(page, datos_usuario, volver)),
            ("Inventario de Pastas", "Existencias de molino en kilos", ft.Icons.LAYERS, lambda e: mostrar_vista_pastas(page, datos_usuario, volver)),
            ("Materia Prima y Fórmulas", "Insumos y recetas por kilo", ft.Icons.SCIENCE, lambda e: mostrar_vista_materia_prima(page, datos_usuario, volver)),
        ],
        "pedidos": [
            ("Pedidos", "Órdenes activas, entregas y estados", ft.Icons.ASSIGNMENT, lambda e: mostrar_vista_pedidos(page, volver)),
            ("Clientes y Precios", "Tarifas por referencia, color y talla", ft.Icons.BUSINESS, lambda e: mostrar_vista_clientes(page, volver)),
        ],
        "produccion": [
            ("Programación Recomendada", "Prioridades de prensas y molino", ft.Icons.RECOMMEND, lambda e: mostrar_vista_programacion(page, volver)),
            ("Empleados y Pagos", "Producción por prensista y liquidación", ft.Icons.BADGE, lambda e: mostrar_vista_empleados(page, volver)),
        ],
        "configuracion": [
            ("Facturación y Remisiones", "Documentos de cobro y abonos", ft.Icons.RECEIPT_LONG, lambda e: mostrar_vista_facturacion(page, volver)),
            ("Gestionar Usuarios", "Cuentas de acceso y roles", ft.Icons.PEOPLE, lambda e: mostrar_gestion_usuarios(page, volver)),
        ],
    }
    mostrar_plantilla_panel(
        page,
        datos_usuario,
        al_cerrar_sesion,
        secciones=secciones,
        accion_nuevo_pedido=lambda e: mostrar_crear_pedido(page, volver),
    )
