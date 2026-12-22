from Database.conexion import obtener_conexion

def inicializar_tablas_pastas():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventario_pastas (
            id SERIAL PRIMARY KEY,
            nombre_pasta VARCHAR(80) UNIQUE NOT NULL,
            color VARCHAR(40) NOT NULL,
            kilos_disponibles NUMERIC(10, 2) NOT NULL DEFAULT 0,
            stock_minimo_kg NUMERIC(10, 2) NOT NULL DEFAULT 50,
            ultima_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cursor.execute("ALTER TABLE inventario_pastas ADD COLUMN IF NOT EXISTS ultima_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP;")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movimientos_pastas (
            id SERIAL PRIMARY KEY,
            pasta_id INTEGER REFERENCES inventario_pastas(id) ON DELETE CASCADE,
            tipo_movimiento VARCHAR(20) NOT NULL,
            kilos NUMERIC(10, 2) NOT NULL,
            usuario_nombre VARCHAR(100),
            observacion TEXT,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    cursor.close()
    conn.close()

def crear_pasta(nombre_pasta, color, kilos_iniciales=0, stock_minimo=50, usuario_nombre="Sistema"):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO inventario_pastas (nombre_pasta, color, kilos_disponibles, stock_minimo_kg, ultima_actualizacion)
            VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
            RETURNING id;
        """, (nombre_pasta.strip(), color, float(kilos_iniciales), float(stock_minimo)))
        fila = cursor.fetchone()
        pasta_id, = fila

        if float(kilos_iniciales) > 0:
            cursor.execute("""
                INSERT INTO movimientos_pastas (pasta_id, tipo_movimiento, kilos, usuario_nombre, observacion)
                VALUES (%s, 'AÑADIR', %s, %s, 'Stock inicial');
            """, (pasta_id, float(kilos_iniciales), usuario_nombre))

        conn.commit()
        return True, f"Pasta '{nombre_pasta}' registrada correctamente."
    except Exception as e:
        conn.rollback()
        return False, f"Error (posible pasta duplicada): {e}"
    finally:
        cursor.close()
        conn.close()
def registrar_movimiento_pasta(pasta_id, tipo_movimiento, kilos, usuario_nombre, observacion=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT kilos_disponibles FROM inventario_pastas WHERE id = %s;", (pasta_id,))
        fila = cursor.fetchone()
        if not fila:
            return False, "Pasta no encontrada."
        actual_raw, = fila
        actual = float(actual_raw)
        kilos = float(kilos)

        if tipo_movimiento == "AÑADIR":
            nuevo = actual + kilos
        elif tipo_movimiento == "QUITAR":
            if actual < kilos:
                return False, f"Kilos insuficientes. Solo hay {actual:,.1f} kg."
            nuevo = actual - kilos
        else:
            nuevo = kilos

        cursor.execute("""
            UPDATE inventario_pastas 
            SET kilos_disponibles = %s, ultima_actualizacion = CURRENT_TIMESTAMP 
            WHERE id = %s;
        """, (nuevo, pasta_id))

        cursor.execute("""
            INSERT INTO movimientos_pastas (pasta_id, tipo_movimiento, kilos, usuario_nombre, observacion)
            VALUES (%s, %s, %s, %s, %s);
        """, (pasta_id, tipo_movimiento, kilos, usuario_nombre, observacion))

        conn.commit()
        return True, f"Movimiento guardado. Nuevo saldo: {nuevo:,.1f} kg."
    except Exception as e:
        conn.rollback()
        return False, f"Error al registrar movimiento: {e}"
    finally:
        cursor.close()
        conn.close()

def listar_inventario_pastas(filtro_nombre="", filtro_color="TODOS"):
    conn = obtener_conexion()
    cursor = conn.cursor()
    condiciones, parametros = [], []

    if filtro_nombre and filtro_nombre.strip():
        condiciones.append("nombre_pasta ILIKE %s")
        parametros.append(f"%{filtro_nombre.strip()}%")
    if filtro_color and filtro_color != "TODOS":
        condiciones.append("color = %s")
        parametros.append(filtro_color)

    where_sql = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    cursor.execute(f"""
        SELECT id, nombre_pasta, color, kilos_disponibles, stock_minimo_kg, ultima_actualizacion
        FROM inventario_pastas {where_sql}
        ORDER BY ultima_actualizacion DESC, id DESC;
    """, tuple(parametros))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos
