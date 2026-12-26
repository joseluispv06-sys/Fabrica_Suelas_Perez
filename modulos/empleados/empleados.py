from Database.conexion import obtener_conexion

def inicializar_tablas_empleados():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS empleados (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(120) UNIQUE NOT NULL,
            cargo VARCHAR(60) NOT NULL DEFAULT 'Prensista',
            telefono VARCHAR(40),
            tarifa_por_par NUMERIC(12, 2) NOT NULL DEFAULT 0,
            activo BOOLEAN DEFAULT TRUE
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pagos_empleados (
            id SERIAL PRIMARY KEY,
            empleado_id INTEGER REFERENCES empleados(id) ON DELETE CASCADE,
            monto NUMERIC(14, 2) NOT NULL,
            pares_liquidados INTEGER NOT NULL DEFAULT 0,
            periodo VARCHAR(60),
            observacion TEXT,
            fecha_pago TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    cursor.close()
    conn.close()

def crear_empleado(nombre, cargo="Prensista", telefono="", tarifa_por_par=0):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO empleados (nombre, cargo, telefono, tarifa_por_par)
            VALUES (%s, %s, %s, %s);
        """, (nombre.strip(), cargo.strip() or "Prensista", telefono.strip() or None, float(tarifa_por_par)))
        conn.commit()
        return True, f"Empleado '{nombre}' registrado correctamente."
    except Exception as e:
        conn.rollback()
        return False, f"Error (posible empleado duplicado): {e}"
    finally:
        cursor.close()
        conn.close()

def actualizar_tarifa_empleado(empleado_id, cargo, telefono, tarifa_por_par):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE empleados
            SET cargo = %s, telefono = %s, tarifa_por_par = %s
            WHERE id = %s;
        """, (cargo.strip() or "Prensista", telefono.strip() or None, float(tarifa_por_par), empleado_id))
        conn.commit()
        return True, "Datos del empleado actualizados."
    except Exception as e:
        conn.rollback()
        return False, f"Error al actualizar empleado: {e}"
    finally:
        cursor.close()
        conn.close()

def listar_empleados(filtro_nombre=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    if filtro_nombre and filtro_nombre.strip():
        cursor.execute("""
            SELECT id, nombre, cargo, telefono, tarifa_por_par
            FROM empleados
            WHERE activo = TRUE AND nombre ILIKE %s
            ORDER BY nombre ASC;
        """, (f"%{filtro_nombre.strip()}%",))
    else:
        cursor.execute("""
            SELECT id, nombre, cargo, telefono, tarifa_por_par
            FROM empleados
            WHERE activo = TRUE
            ORDER BY nombre ASC;
        """)
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos
def consultar_produccion_prensista(nombre_empleado, fecha_desde="", fecha_hasta=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    condiciones = ["m.tipo_movimiento = 'AÑADIR'", "m.prensista ILIKE %s"]
    parametros = [nombre_empleado.strip()]

    if fecha_desde and fecha_desde.strip():
        condiciones.append("TO_CHAR(m.fecha, 'YYYY-MM-DD') >= %s")
        parametros.append(fecha_desde.strip())
    if fecha_hasta and fecha_hasta.strip():
        condiciones.append("TO_CHAR(m.fecha, 'YYYY-MM-DD') <= %s")
        parametros.append(fecha_hasta.strip())

    where_sql = f"WHERE {' AND '.join(condiciones)}"
    cursor.execute(f"""
        SELECT m.id, s.referencia, s.color, s.talla, m.cantidad_pares, m.fecha
        FROM movimientos_suelas m
        JOIN inventario_suelas s ON m.suela_id = s.id
        {where_sql}
        ORDER BY m.fecha DESC, m.id DESC;
    """, tuple(parametros))
    filas = cursor.fetchall()
    cursor.close()
    conn.close()
    total_pares = sum(int(cant) for _, _, _, _, cant, _ in filas)
    return total_pares, filas

def registrar_pago_empleado(empleado_id, monto, pares_liquidados=0, periodo="", observacion=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO pagos_empleados (empleado_id, monto, pares_liquidados, periodo, observacion)
            VALUES (%s, %s, %s, %s, %s);
        """, (empleado_id, float(monto), int(pares_liquidados), periodo.strip() or None, observacion.strip() or None))
        conn.commit()
        return True, f"Pago de ${float(monto):,.0f} registrado correctamente."
    except Exception as e:
        conn.rollback()
        return False, f"Error al registrar pago: {e}"
    finally:
        cursor.close()
        conn.close()

def listar_pagos_empleado(empleado_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, monto, pares_liquidados, periodo, observacion, fecha_pago
        FROM pagos_empleados
        WHERE empleado_id = %s
        ORDER BY fecha_pago DESC, id DESC;
    """, (empleado_id,))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def consultar_danadas_prensista(nombre_empleado, fecha_desde="", fecha_hasta=""):
    limpio = (nombre_empleado or "").strip()
    if not limpio:
        return 0

    desde_txt = (fecha_desde or "").strip()
    hasta_txt = (fecha_hasta or "").strip()
    conn = obtener_conexion()
    cursor = conn.cursor()
    condiciones = [
        "tipo_movimiento = 'DAÑO_PRENSA'",
        "LOWER(TRIM(COALESCE(prensista, ''))) = LOWER(%s)",
    ]
    parametros = [limpio]

    if desde_txt:
        condiciones.append("TO_CHAR(fecha - INTERVAL '5 hours', 'YYYY-MM-DD') >= %s")
        parametros.append(desde_txt)
    if hasta_txt:
        condiciones.append("TO_CHAR(fecha - INTERVAL '5 hours', 'YYYY-MM-DD') <= %s")
        parametros.append(hasta_txt)

    where_sql = f"WHERE {' AND '.join(condiciones)}"
    cursor.execute(
        f"""
        SELECT COALESCE(SUM(cantidad_pares), 0)
        FROM movimientos_suelas
        {where_sql};
        """,
        tuple(parametros),
    )
    total_danadas, = cursor.fetchone()
    cursor.close()
    conn.close()
    return int(total_danadas or 0)
def consultar_refilado_empleado(nombre_empleado, fecha_desde="", fecha_hasta=""):
    limpio = (nombre_empleado or "").strip()
    if not limpio:
        return 0

    desde_txt = (fecha_desde or "").strip()
    hasta_txt = (fecha_hasta or "").strip()
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute(
        "ALTER TABLE movimientos_suelas "
        "ADD COLUMN IF NOT EXISTS refiladora VARCHAR(120);"
    )
    condiciones = [
        "tipo_movimiento = 'AÑADIR'",
        "LOWER(TRIM(COALESCE(refiladora, ''))) = LOWER(%s)",
    ]
    parametros = [limpio]

    if desde_txt:
        condiciones.append("TO_CHAR(fecha - INTERVAL '5 hours', 'YYYY-MM-DD') >= %s")
        parametros.append(desde_txt)
    if hasta_txt:
        condiciones.append("TO_CHAR(fecha - INTERVAL '5 hours', 'YYYY-MM-DD') <= %s")
        parametros.append(hasta_txt)

    where_sql = f"WHERE {' AND '.join(condiciones)}"
    cursor.execute(
        f"""
        SELECT COALESCE(SUM(cantidad_pares), 0)
        FROM movimientos_suelas
        {where_sql};
        """,
        tuple(parametros),
    )
    total_refilados, = cursor.fetchone()
    conn.commit()
    cursor.close()
    conn.close()
    return int(total_refilados or 0)
