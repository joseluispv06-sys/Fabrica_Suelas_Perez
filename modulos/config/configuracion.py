from Database.conexion import obtener_conexion

PARAMETROS_DEFECTO = [
    ("colores_base", "Negra,Goma,Salpicón,Color,Multicolor", "Colores base de subreferencias (separados por coma)"),
    ("umbral_suelas_pares", "12", "Alerta stock bajo de suelas (pares)"),
    ("umbral_pastas_kg", "50", "Alerta stock bajo de pastas (kg)"),
    ("umbral_insumos", "20", "Alerta stock bajo de materia prima"),
    ("cargos_empleados", "Prensista,Molinero,Mezclador,Empaque / Bodega,Otro", "Cargos disponibles para empleados"),
    ("unidades_insumos", "kg,litros,unidades", "Unidades disponibles para materia prima"),
    ("limite_historial", "100", "Máximo de filas en consultas de historial"),
]

PERMISOS_DEFECTO = [
    ("usuario", "ver_suelas", True, "Mostrar Inventario de Suelas"),
    ("usuario", "ver_pedidos", True, "Mostrar Pedidos"),
    ("usuario", "ver_programacion", True, "Mostrar Programación Recomendada"),
    ("usuario", "ver_materia_prima", True, "Mostrar Materia Prima"),
    ("usuario", "ver_clientes", False, "Mostrar Clientes y Precios"),
    ("usuario", "ver_formulas", False, "Permitir ver y editar fórmulas de pastas"),
    ("admin", "gestionar_referencias", True, "Crear, editar y eliminar referencias"),
    ("admin", "editar_historial", True, "Editar y eliminar movimientos históricos"),
    ("admin", "crear_pastas", True, "Crear nuevas pastas de molino"),
    ("admin", "editar_formulas", True, "Crear, editar y quitar fórmulas"),
    ("desarrollador", "mod_suelas", False, "Ver botón Inventario de Suelas"),
    ("desarrollador", "mod_pedidos", False, "Ver botón Pedidos"),
    ("desarrollador", "mod_programacion", False, "Ver botón Programación Recomendada"),
    ("desarrollador", "mod_materia_prima", False, "Ver botón Materia Prima y Fórmulas"),
    ("desarrollador", "mod_clientes", False, "Ver botón Clientes y Precios"),
    ("desarrollador", "mod_empleados", False, "Ver botón Empleados y Pagos"),
    ("desarrollador", "mod_facturacion", False, "Ver botón Facturación y Remisiones"),
    ("desarrollador", "mod_usuarios", False, "Ver botón Gestionar Usuarios"),
]

def asegurar_usuario_desarrollador():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO usuarios (nombre_completo, usuario, contrasena, rol, cargo, activo)
        VALUES ('Desarrollador Sistema', 'dev', '1234', 'desarrollador', 'Sistemas', TRUE)
        ON CONFLICT (usuario) DO NOTHING;
    """)
    conn.commit()
    cursor.close()
    conn.close()

def inicializar_tablas_configuracion():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS configuracion_sistema (
            clave VARCHAR(60) PRIMARY KEY,
            valor TEXT NOT NULL,
            descripcion VARCHAR(180)
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS permisos_rol (
            rol VARCHAR(30) NOT NULL,
            clave VARCHAR(60) NOT NULL,
            habilitado BOOLEAN NOT NULL DEFAULT TRUE,
            descripcion VARCHAR(180),
            PRIMARY KEY (rol, clave)
        );
    """)
    for clave, valor, desc in PARAMETROS_DEFECTO:
        cursor.execute("""
            INSERT INTO configuracion_sistema (clave, valor, descripcion)
            VALUES (%s, %s, %s)
            ON CONFLICT (clave) DO NOTHING;
        """, (clave, valor, desc))
    for rol, clave, hab, desc in PERMISOS_DEFECTO:
        cursor.execute("""
            INSERT INTO permisos_rol (rol, clave, habilitado, descripcion)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (rol, clave) DO NOTHING;
        """, (rol, clave, hab, desc))
    conn.commit()
    cursor.close()
    conn.close()
    asegurar_usuario_desarrollador()
def cambiar_clave_desarrollador(nueva_clave):
    clave_limpia = (nueva_clave or "").strip()
    if len(clave_limpia) < 4:
        return False, "La nueva contraseña debe tener al menos 4 caracteres."
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE usuarios
            SET contrasena = %s
            WHERE usuario = 'dev' OR rol = 'desarrollador';
        """, (clave_limpia,))
        conn.commit()
        return True, "Contraseña de desarrollador actualizada."
    except Exception as e:
        conn.rollback()
        return False, f"Error al cambiar contraseña: {e}"
    finally:
        cursor.close()
        conn.close()

def listar_parametros():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT clave, valor, descripcion FROM configuracion_sistema ORDER BY clave ASC;")
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def guardar_parametro(clave, valor):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE configuracion_sistema
            SET valor = %s
            WHERE clave = %s;
        """, (str(valor).strip(), clave))
        conn.commit()
        return True, f"Parámetro '{clave}' actualizado."
    except Exception as e:
        conn.rollback()
        return False, f"Error al guardar parámetro: {e}"
    finally:
        cursor.close()
        conn.close()

def obtener_parametro(clave, defecto=""):
    inicializar_tablas_configuracion()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT valor FROM configuracion_sistema WHERE clave = %s;", (clave,))
    fila = cursor.fetchone()
    cursor.close()
    conn.close()
    if not fila:
        return defecto
    val, = fila
    return val
def listar_permisos_de_rol(rol):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT clave, habilitado, descripcion
        FROM permisos_rol
        WHERE rol = %s
        ORDER BY clave ASC;
    """, (rol,))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def obtener_mapa_permisos(rol):
    inicializar_tablas_configuracion()
    mapa = {}
    for clave, hab, _ in listar_permisos_de_rol(rol):
        mapa[clave] = bool(hab)
    return mapa

def actualizar_permiso(rol, clave, habilitado):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE permisos_rol
            SET habilitado = %s
            WHERE rol = %s AND clave = %s;
        """, (bool(habilitado), rol, clave))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def obtener_resumen_tablas():
    tablas = [
        "usuarios", "catalogo_referencias", "inventario_suelas", "movimientos_suelas",
        "clientes", "precios_clientes", "pedidos", "detalle_pedidos",
        "inventario_pastas", "materia_prima", "formulas_pastas",
        "empleados", "pagos_empleados", "facturas", "abonos_facturas",
        "configuracion_sistema", "permisos_rol",
    ]
    conn = obtener_conexion()
    cursor = conn.cursor()
    resumen = []
    for tabla in tablas:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {tabla};")
            fila = cursor.fetchone()
            conteo, = fila
            resumen.append((tabla, f"{int(conteo)} filas"))
        except Exception:
            conn.rollback()
            resumen.append((tabla, "No creada aún"))
    cursor.close()
    conn.close()
    return resumen
