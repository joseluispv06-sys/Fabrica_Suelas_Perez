import flet as ft
from modulos.config.configuracion import (
    inicializar_tablas_configuracion,
    cambiar_clave_desarrollador,
    listar_parametros,
    guardar_parametro,
    listar_permisos_de_rol,
    obtener_mapa_permisos,
    actualizar_permiso,
    obtener_resumen_tablas
)
from interfaces.usuarios.gestion_usuarios import mostrar_gestion_usuarios
from interfaces.suelas.vista_suelas import mostrar_vista_suelas
from interfaces.clientes.vista_clientes import mostrar_vista_clientes
from interfaces.pedidos.vista_pedidos import mostrar_vista_pedidos
from interfaces.programacion.vista_programacion import mostrar_vista_programacion
from interfaces.materia_prima.vista_materia_prima import mostrar_vista_materia_prima
from interfaces.empleados.vista_empleados import mostrar_vista_empleados
from interfaces.facturacion.vista_facturacion import mostrar_vista_facturacion

def mostrar_vista_desarrollador(page: ft.Page, datos_usuario, al_cerrar_sesion):
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    inicializar_tablas_configuracion()

    _, nombre_dev, _, _ = datos_usuario
    lbl_estado = ft.Text("", color=ft.Colors.GREEN)
    fila_modulos_activos = ft.Row([], wrap=True)
    columna_diagnostico = ft.Column([])
    txt_nueva_clave_dev = ft.TextField(
        label="Nueva contraseña para 'dev'",
        password=True,
        can_reveal_password=True,
        width=260,
    )

    def volver_aqui(e=None):
        mostrar_vista_desarrollador(page, datos_usuario, al_cerrar_sesion)

    definicion_modulos = [
        ("mod_suelas", "Inventario de Suelas", ft.Icons.INVENTORY, lambda e: mostrar_vista_suelas(page, datos_usuario, volver_aqui)),
        ("mod_pedidos", "Pedidos", ft.Icons.ASSIGNMENT, lambda e: mostrar_vista_pedidos(page, volver_aqui)),
        ("mod_programacion", "Programación Recomendada", ft.Icons.RECOMMEND, lambda e: mostrar_vista_programacion(page, volver_aqui)),
        ("mod_materia_prima", "Materia Prima y Fórmulas", ft.Icons.SCIENCE, lambda e: mostrar_vista_materia_prima(page, datos_usuario, volver_aqui)),
        ("mod_clientes", "Clientes y Precios", ft.Icons.BUSINESS, lambda e: mostrar_vista_clientes(page, volver_aqui)),
        ("mod_empleados", "Empleados y Pagos", ft.Icons.BADGE, lambda e: mostrar_vista_empleados(page, volver_aqui)),
        ("mod_facturacion", "Facturación y Remisiones", ft.Icons.RECEIPT_LONG, lambda e: mostrar_vista_facturacion(page, volver_aqui)),
        ("mod_usuarios", "Gestionar Usuarios", ft.Icons.PEOPLE, lambda e: mostrar_gestion_usuarios(page, volver_aqui)),
    ]

    def refrescar_barra_modulos():
        permisos_dev = obtener_mapa_permisos("desarrollador")
        fila_modulos_activos.controls.clear()
        for clave, titulo, icono, accion in definicion_modulos:
            if permisos_dev.get(clave, False):
                fila_modulos_activos.controls.append(
                    ft.Button(titulo, icon=icono, on_click=accion, height=46)
                )
        if not fila_modulos_activos.controls:
            fila_modulos_activos.controls.append(
                ft.Text("Ningún módulo operativo visible. Actívalos abajo cuando necesites usarlos.", color=ft.Colors.GREY_700)
            )
    def construir_switches(rol, refrescar_barra=False):
        controles_sw = []
        for clave, hab, desc in listar_permisos_de_rol(rol):
            def al_cambiar(ev, r=rol, c=clave, rb=refrescar_barra):
                ok = actualizar_permiso(r, c, ev.control.value)
                lbl_estado.value = f"Permiso '{c}' ({r}) actualizado." if ok else "Error al actualizar permiso."
                lbl_estado.color = ft.Colors.GREEN if ok else ft.Colors.RED
                if rb:
                    refrescar_barra_modulos()
                page.update()

            controles_sw.append(
                ft.Switch(label=f"{desc or clave}", value=bool(hab), on_change=al_cambiar)
            )
        return ft.Column(controles_sw, spacing=4)

    def construir_editor_parametros():
        filas = []
        for clave, valor, desc in listar_parametros():
            campo = ft.TextField(label=f"{desc} ({clave})", value=valor, width=420)

            def guardar_uno(ev, c=clave, tf=campo):
                ok, msg = guardar_parametro(c, tf.value)
                lbl_estado.value = msg
                lbl_estado.color = ft.Colors.GREEN if ok else ft.Colors.RED
                page.update()

            filas.append(
                ft.Row([
                    campo,
                    ft.Button("Guardar", on_click=guardar_uno, icon=ft.Icons.SAVE),
                ], wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER)
            )
        return ft.Column(filas, spacing=8)

    def actualizar_clave_dev(e):
        ok, msg = cambiar_clave_desarrollador(txt_nueva_clave_dev.value)
        lbl_estado.value = msg
        lbl_estado.color = ft.Colors.GREEN if ok else ft.Colors.RED
        if ok:
            txt_nueva_clave_dev.value = ""
        page.update()

    def cargar_diagnostico(e=None):
        columna_diagnostico.controls.clear()
        for nombre_t, estado_t in obtener_resumen_tablas():
            columna_diagnostico.controls.append(ft.Text(f"• {nombre_t}: {estado_t}", size=13))
        page.update()
    refrescar_barra_modulos()

    page.add(
        ft.Row([
            ft.Text(f"Consola Desarrollador - {nombre_dev}", size=22, weight=ft.FontWeight.BOLD),
            ft.Button("Cerrar Sesión", on_click=al_cerrar_sesion, bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
        ft.Divider(),
        lbl_estado,
        ft.Text("Módulos Operativos Activos (Bajo Demanda)", size=17, weight=ft.FontWeight.W_600),
        fila_modulos_activos,
        ft.Divider(),
        ft.ExpansionTile(
            title=ft.Text("Módulos visibles en mi panel (desarrollador)", weight=ft.FontWeight.BOLD),
            controls=[construir_switches("desarrollador", refrescar_barra=True)],
        ),
        ft.ExpansionTile(
            title=ft.Text("Permisos del perfil 'usuario'", weight=ft.FontWeight.BOLD),
            controls=[construir_switches("usuario")],
        ),
        ft.ExpansionTile(
            title=ft.Text("Permisos críticos del perfil 'admin'", weight=ft.FontWeight.BOLD),
            controls=[construir_switches("admin")],
        ),
        ft.ExpansionTile(
            title=ft.Text("Parámetros globales (configuracion_sistema)", weight=ft.FontWeight.BOLD),
            controls=[construir_editor_parametros()],
        ),
        ft.ExpansionTile(
            title=ft.Text("Seguridad de cuenta maestra 'dev'", weight=ft.FontWeight.BOLD),
            controls=[
                ft.Row([
                    txt_nueva_clave_dev,
                    ft.Button("Cambiar contraseña", on_click=actualizar_clave_dev, icon=ft.Icons.LOCK_RESET),
                ], wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ],
        ),
        ft.ExpansionTile(
            title=ft.Text("Diagnóstico rápido de Supabase", weight=ft.FontWeight.BOLD),
            controls=[
                ft.Button("Consultar conteo de tablas", on_click=cargar_diagnostico, icon=ft.Icons.REFRESH),
                columna_diagnostico,
            ],
        ),
    )

if __name__ == "__main__":
    def prueba_dev(page: ft.Page):
        page.padding = 20
        datos_prueba = (99, "Dev Prueba", "desarrollador", "Sistemas")
        mostrar_vista_desarrollador(page, datos_prueba, lambda e: print("Cerrar sesión"))
    ft.run(prueba_dev)
