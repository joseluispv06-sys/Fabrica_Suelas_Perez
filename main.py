import asyncio
import os
import flet as ft
from modulos.usuarios.usuarios import inicializar_tabla_usuarios
from modulos.config.configuracion import inicializar_tablas_configuracion
from interfaces.tema import RUTA_ASSETS, aplicar_tema_pagina
from interfaces.login.login import mostrar_login
from interfaces.paneles.vista_admin import mostrar_vista_admin
from interfaces.paneles.vista_usuario import mostrar_vista_usuario
from interfaces.desarrollador.vista_desarrollador import mostrar_vista_desarrollador
from modulos.suelas.inventario_suelas import inicializar_tablas_suelas
from modulos.pastas.inventario_pastas import inicializar_tablas_pastas
from modulos.materia_prima.materia_prima import inicializar_tablas_materia_prima

def _preparar_base_datos():
    inicializar_tabla_usuarios()
    inicializar_tablas_configuracion()
    inicializar_tablas_suelas()
    inicializar_tablas_pastas()
    inicializar_tablas_materia_prima()

async def main(page: ft.Page):
    aplicar_tema_pagina(page, "Fábrica de Suelas PEREZ")

    def cerrar_sesion(e=None):
        mostrar_login(page, redirigir_por_rol)

    def redirigir_por_rol(user_data):
        _, _, rol, _ = user_data
        if rol == "desarrollador":
            mostrar_vista_desarrollador(page, user_data, cerrar_sesion)
        elif rol == "admin":
            mostrar_vista_admin(page, user_data, cerrar_sesion)
        else:
            mostrar_vista_usuario(page, user_data, cerrar_sesion)

    mostrar_login(page, redirigir_por_rol)
    setattr(page, "_tarea_inicio_db", asyncio.create_task(asyncio.to_thread(_preparar_base_datos)))

import sys
from asyncio import proactor_events

if sys.platform == "win32":
    _call_conn_lost_orig = proactor_events._ProactorBasePipeTransport._call_connection_lost

    def _call_conn_lost_limpio(self, exc):
        try:
            _call_conn_lost_orig(self, exc)
        except ConnectionResetError as err:
            if getattr(err, "winerror", None) != 10054:
                raise

    proactor_events._ProactorBasePipeTransport._call_connection_lost = _call_conn_lost_limpio

if __name__ == "__main__":
    puerto_env = os.environ.get("PORT")
    if puerto_env or os.environ.get("MODO_WEB") == "1":
        ft.run(
            main,
            view=ft.AppView.WEB_BROWSER,
            host="0.0.0.0",
            port=int(puerto_env or 8550),
            assets_dir=RUTA_ASSETS,
        )
    else:
        ft.run(main, assets_dir=RUTA_ASSETS)
