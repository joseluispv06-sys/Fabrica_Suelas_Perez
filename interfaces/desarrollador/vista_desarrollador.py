import flet as ft
from modulos.config.configuracion import (
    cambiar_clave_desarrollador,
    listar_parametros,
    guardar_parametro,
    listar_permisos_de_rol,
    obtener_mapa_permisos,
    actualizar_permiso,
    obtener_resumen_tablas,
)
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

def mostrar_vista_desarrollador(page: ft.Page, datos_usuario, al_cerrar_sesion):
    volver = lambda e=None: mostrar_vista_desarrollador(page, datos_usuario, al_cerrar_sesion)
    permisos_dev = obtener_mapa_permisos("desarrollador")
    lbl_estado = ft.Text("", size=12)
    columna_diagnostico = ft.Column()
    txt_clave_dev = ft.TextField(label="Nueva contraseña para 'dev'", password=True, can_reveal_password=True, width=250)

    def construir_switches(rol, recargar_al_cambiar=False):
        controles = list()
        for clave, hab, desc in listar_permisos_de_rol(rol):
            def al_cambiar(ev, r=rol, c=clave, rec=recargar_al_cambiar):
                ok = actualizar_permiso(r, c, ev.control.value)
                lbl_estado.value = f"Permiso '{c}' actualizado." if ok else "Error al actualizar."
                if rec:
                    volver()
                else:
                    page.update()
            controles.append(ft.Switch(label=desc or clave, value=bool(hab), on_change=al_cambiar))
        return ft.Column(controles, spacing=4)

    def construir_editor_parametros():
        filas = list()
        for clave, valor, desc in listar_parametros():
            campo = ft.TextField(label=f"{desc} ({clave})", value=valor, width=320)
            def guardar_uno(ev, c=clave, tf=campo):
                _, msg = guardar_parametro(c, tf.value)
                lbl_estado.value = msg
                page.update()
            filas.append(ft.Row([campo, ft.Button("Guardar", on_click=guardar_uno, icon=ft.Icons.SAVE)], wrap=True))
        return ft.Column(filas, spacing=8)

    def actualizar_clave(e):
        ok, msg = cambiar_clave_desarrollador(txt_clave_dev.value)
        lbl_estado.value = msg
        if ok:
            txt_clave_dev.value = ""
        page.update()

    def cargar_diagnostico(e):
        columna_diagnostico.controls.clear()
        for tabla, estado_t in obtener_resumen_tablas():
            columna_diagnostico.controls.append(ft.Text(f"• {tabla}: {estado_t}", size=12))
        page.update()

    inv = list()
    ped = list()
    prod = list()
    cfg = list()
    if permisos_dev.get("mod_suelas", False):
        inv.append(("Inventario de Suelas", "Referencias y stock", ft.Icons.INVENTORY, lambda e: mostrar_vista_suelas(page, datos_usuario, volver)))
        inv.append(("Inventario de Pastas", "Molino en kilos", ft.Icons.LAYERS, lambda e: mostrar_vista_pastas(page, datos_usuario, volver)))
    if permisos_dev.get("mod_materia_prima", False):
        inv.append(("Materia Prima y Fórmulas", "Insumos y recetas", ft.Icons.SCIENCE, lambda e: mostrar_vista_materia_prima(page, datos_usuario, volver)))
    if permisos_dev.get("mod_pedidos", False):
        ped.append(("Pedidos", "Órdenes y entregas", ft.Icons.ASSIGNMENT, lambda e: mostrar_vista_pedidos(page, volver)))
    if permisos_dev.get("mod_clientes", False):
        ped.append(("Clientes y Precios", "Tarifas acordadas", ft.Icons.BUSINESS, lambda e: mostrar_vista_clientes(page, volver)))
    if permisos_dev.get("mod_programacion", False):
        prod.append(("Programación Recomendada", "Prioridades de planta", ft.Icons.RECOMMEND, lambda e: mostrar_vista_programacion(page, volver)))
    if permisos_dev.get("mod_empleados", False):
        prod.append(("Empleados y Pagos", "Producción y nómina", ft.Icons.BADGE, lambda e: mostrar_vista_empleados(page, volver)))
    if permisos_dev.get("mod_facturacion", False):
        cfg.append(("Facturación y Remisiones", "Documentos y abonos", ft.Icons.RECEIPT_LONG, lambda e: mostrar_vista_facturacion(page, volver)))
    if permisos_dev.get("mod_usuarios", False):
        cfg.append(("Gestionar Usuarios", "Cuentas de acceso", ft.Icons.PEOPLE, lambda e: mostrar_gestion_usuarios(page, volver)))

    panel_tecnico = ft.Column(
        [
            lbl_estado,
            ft.ExpansionTile(title=ft.Text("Módulos visibles en mi panel (desarrollador)"), controls=[construir_switches("desarrollador", recargar_al_cambiar=True)]),
            ft.ExpansionTile(title=ft.Text("Permisos del perfil 'usuario'"), controls=[construir_switches("usuario")]),
            ft.ExpansionTile(title=ft.Text("Permisos críticos del perfil 'admin'"), controls=[construir_switches("admin")]),
            ft.ExpansionTile(title=ft.Text("Parámetros globales (configuracion_sistema)"), controls=[construir_editor_parametros()]),
            ft.ExpansionTile(
                title=ft.Text("Seguridad de cuenta maestra 'dev'"),
                controls=[ft.Row([txt_clave_dev, ft.Button("Cambiar contraseña", on_click=actualizar_clave, icon=ft.Icons.LOCK_RESET)], wrap=True)],
            ),
            ft.ExpansionTile(
                title=ft.Text("Diagnóstico rápido de Supabase"),
                controls=[ft.Button("Consultar conteo de tablas", on_click=cargar_diagnostico, icon=ft.Icons.REFRESH), columna_diagnostico],
            ),
        ],
        spacing=6,
    )

    mostrar_plantilla_panel(
        page,
        datos_usuario,
        al_cerrar_sesion,
        secciones={"inventario": inv, "pedidos": ped, "produccion": prod, "configuracion": cfg},
        accion_nuevo_pedido=(lambda e: mostrar_crear_pedido(page, volver)) if permisos_dev.get("mod_pedidos", False) else None,
        contenido_config_extra=panel_tecnico,
    )
