from Database.conexion import obtener_conexion

def inicializar_tabla_usuarios():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id SERIAL PRIMARY KEY,
            nombre_completo VARCHAR(100) NOT NULL,
            usuario VARCHAR(50) UNIQUE NOT NULL,
            contrasena VARCHAR(100) NOT NULL,
            rol VARCHAR(20) NOT NULL,
            cargo VARCHAR(50),
            activo BOOLEAN DEFAULT TRUE
        );
    """)
    cursor.execute("""
        ALTER TABLE usuarios DROP CONSTRAINT IF EXISTS usuarios_rol_check;
        ALTER TABLE usuarios ADD CONSTRAINT usuarios_rol_check CHECK (rol IN ('desarrollador', 'admin', 'usuario'));
        UPDATE usuarios SET rol = 'usuario' WHERE rol = 'operario';
    """)
    cursor.execute("""
        INSERT INTO usuarios (nombre_completo, usuario, contrasena, rol, cargo)
        VALUES ('Administrador Principal', 'admin', '1234', 'admin', 'Gerencia')
        ON CONFLICT (usuario) DO NOTHING;
    """)
    cursor.execute("""
        INSERT INTO usuarios (nombre_completo, usuario, contrasena, rol, cargo, activo)
        VALUES ('Desarrollador Sistema', 'dev', '1234', 'desarrollador', 'Sistemas', TRUE)
        ON CONFLICT (usuario) DO NOTHING;
    """)
    conn.commit()
    cursor.close()
    conn.close()

def validar_login(usuario, contrasena):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, nombre_completo, rol, cargo
        FROM usuarios
        WHERE usuario = %s AND contrasena = %s AND activo = TRUE;
    """, (usuario, contrasena))
    resultado = cursor.fetchone()
    cursor.close()
    conn.close()
    return resultado

def _es_cuenta_desarrollador(cursor, usuario_id):
    cursor.execute("SELECT usuario, rol FROM usuarios WHERE id = %s;", (usuario_id,))
    fila = cursor.fetchone()
    if not fila:
        return False
    nombre_u, rol_u = fila
    return nombre_u == "dev" or rol_u == "desarrollador"

def crear_usuario(nombre_completo, usuario, contrasena, rol, cargo):
    if rol == "desarrollador":
        return False, "Bloqueado: no se pueden crear cuentas con rol desarrollador desde la interfaz."
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO usuarios (nombre_completo, usuario, contrasena, rol, cargo)
            VALUES (%s, %s, %s, %s, %s);
        """, (nombre_completo, usuario, contrasena, rol, cargo))
        conn.commit()
        return True, "Usuario creado correctamente."
    except Exception as e:
        conn.rollback()
        return False, f"Error (posible usuario duplicado): {e}"
    finally:
        cursor.close()
        conn.close()

def listar_usuarios():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, nombre_completo, usuario, rol, cargo, activo
        FROM usuarios
        ORDER BY id ASC;
    """)
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def actualizar_usuario(id_usuario, nombre_completo, usuario, nueva_contrasena, rol, cargo):
    if rol == "desarrollador":
        return False, "Bloqueado: no se puede asignar el rol desarrollador desde la interfaz."
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        if _es_cuenta_desarrollador(cursor, id_usuario):
            return False, "Bloqueado: la cuenta de desarrollador está protegida y no puede modificarse."

        if nueva_contrasena:
            cursor.execute("""
                UPDATE usuarios
                SET nombre_completo = %s, usuario = %s, contrasena = %s, rol = %s, cargo = %s
                WHERE id = %s;
            """, (nombre_completo, usuario, nueva_contrasena, rol, cargo, id_usuario))
        else:
            cursor.execute("""
                UPDATE usuarios
                SET nombre_completo = %s, usuario = %s, rol = %s, cargo = %s
                WHERE id = %s;
            """, (nombre_completo, usuario, rol, cargo, id_usuario))
        conn.commit()
        return True, "Usuario actualizado correctamente."
    except Exception as e:
        conn.rollback()
        return False, f"Error al actualizar: {e}"
    finally:
        cursor.close()
        conn.close()

def eliminar_usuario(id_usuario):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        if _es_cuenta_desarrollador(cursor, id_usuario):
            return False, "Bloqueado: no se puede eliminar la cuenta de desarrollador."

        cursor.execute("DELETE FROM usuarios WHERE id = %s;", (id_usuario,))
        conn.commit()
        return True, "Usuario eliminado correctamente."
    except Exception as e:
        conn.rollback()
        return False, f"Error al eliminar (puede tener registros asociados): {e}"
    finally:
        cursor.close()
        conn.close()
