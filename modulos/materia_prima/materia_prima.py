from Database.conexion import obtener_conexion

def inicializar_tablas_materia_prima():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS materia_prima (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(100) UNIQUE NOT NULL,
            unidad VARCHAR(20) NOT NULL DEFAULT 'kg',
            cantidad_disponible NUMERIC(12, 3) NOT NULL DEFAULT 0,
            stock_minimo NUMERIC(12, 3) NOT NULL DEFAULT 20,
            ultima_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movimientos_materia_prima (
            id SERIAL PRIMARY KEY,
            insumo_id INTEGER REFERENCES materia_prima(id) ON DELETE CASCADE,
            tipo_movimiento VARCHAR(20) NOT NULL,
            cantidad NUMERIC(12, 3) NOT NULL,
            usuario_nombre VARCHAR(100),
            observacion TEXT,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS formulas_pastas (
            id SERIAL PRIMARY KEY,
            pasta_id INTEGER REFERENCES inventario_pastas(id) ON DELETE CASCADE,
            insumo_id INTEGER REFERENCES materia_prima(id) ON DELETE CASCADE,
            cantidad_por_kg NUMERIC(12, 4) NOT NULL,
            UNIQUE(pasta_id, insumo_id)
        );
    """)
    conn.commit()
    cursor.close()
    conn.close()

def crear_insumo(nombre, unidad="kg", cantidad_inicial=0, stock_minimo=20, usuario_nombre="Sistema"):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO materia_prima (nombre, unidad, cantidad_disponible, stock_minimo, ultima_actualizacion)
            VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
            RETURNING id;
        """, (nombre.strip(), unidad, float(cantidad_inicial), float(stock_minimo)))
        fila = cursor.fetchone()
        insumo_id, = fila

        if float(cantidad_inicial) > 0:
            cursor.execute("""
                INSERT INTO movimientos_materia_prima (insumo_id, tipo_movimiento, cantidad, usuario_nombre, observacion)
                VALUES (%s, 'AÑADIR', %s, %s, 'Inventario inicial');
            """, (insumo_id, float(cantidad_inicial), usuario_nombre))

        conn.commit()
        return True, f"Insumo '{nombre}' registrado correctamente."
    except Exception as e:
        conn.rollback()
        return False, f"Error (posible insumo duplicado): {e}"
    finally:
        cursor.close()
        conn.close()

def registrar_movimiento_insumo(insumo_id, tipo_movimiento, cantidad, usuario_nombre, observacion=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT cantidad_disponible, unidad FROM materia_prima WHERE id = %s;", (insumo_id,))
        fila = cursor.fetchone()
        if not fila:
            return False, "Insumo no encontrado."
        actual_raw, unidad = fila
        actual = float(actual_raw)
        cant = float(cantidad)

        if tipo_movimiento == "AÑADIR":
            nuevo = actual + cant
        elif tipo_movimiento == "QUITAR":
            if actual < cant:
                return False, f"Existencia insuficiente. Solo hay {actual:,.2f} {unidad}."
            nuevo = actual - cant
        else:
            nuevo = cant

        cursor.execute("""
            UPDATE materia_prima
            SET cantidad_disponible = %s, ultima_actualizacion = CURRENT_TIMESTAMP
            WHERE id = %s;
        """, (nuevo, insumo_id))
        cursor.execute("""
            INSERT INTO movimientos_materia_prima (insumo_id, tipo_movimiento, cantidad, usuario_nombre, observacion)
            VALUES (%s, %s, %s, %s, %s);
        """, (insumo_id, tipo_movimiento, cant, usuario_nombre, observacion))

        conn.commit()
        return True, f"Saldo actualizado: {nuevo:,.2f} {unidad}."
    except Exception as e:
        conn.rollback()
        return False, f"Error al mover insumo: {e}"
    finally:
        cursor.close()
        conn.close()

def listar_insumos(filtro_texto=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    if filtro_texto and filtro_texto.strip():
        cursor.execute("""
            SELECT id, nombre, unidad, cantidad_disponible, stock_minimo, ultima_actualizacion
            FROM materia_prima
            WHERE nombre ILIKE %s
            ORDER BY ultima_actualizacion DESC, id DESC;
        """, (f"%{filtro_texto.strip()}%",))
    else:
        cursor.execute("""
            SELECT id, nombre, unidad, cantidad_disponible, stock_minimo, ultima_actualizacion
            FROM materia_prima
            ORDER BY ultima_actualizacion DESC, id DESC;
        """)
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos
def guardar_ingrediente_formula(pasta_id, insumo_id, cantidad_por_kg):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO formulas_pastas (pasta_id, insumo_id, cantidad_por_kg)
            VALUES (%s, %s, %s)
            ON CONFLICT (pasta_id, insumo_id)
            DO UPDATE SET cantidad_por_kg = EXCLUDED.cantidad_por_kg;
        """, (pasta_id, insumo_id, float(cantidad_por_kg)))
        conn.commit()
        return True, "Ingrediente guardado en la fórmula."
    except Exception as e:
        conn.rollback()
        return False, f"Error al guardar ingrediente: {e}"
    finally:
        cursor.close()
        conn.close()

def eliminar_ingrediente_formula(formula_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM formulas_pastas WHERE id = %s;", (formula_id,))
        conn.commit()
        return True, "Ingrediente quitado de la fórmula."
    except Exception as e:
        conn.rollback()
        return False, f"Error al eliminar ingrediente: {e}"
    finally:
        cursor.close()
        conn.close()

def listar_formula_de_pasta(pasta_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT f.id, f.insumo_id, m.nombre, m.unidad, f.cantidad_por_kg, m.cantidad_disponible
        FROM formulas_pastas f
        JOIN materia_prima m ON f.insumo_id = m.id
        WHERE f.pasta_id = %s
        ORDER BY m.nombre ASC;
    """, (pasta_id,))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def producir_pasta_con_formula(pasta_id, kilos_producidos, usuario_nombre, observacion=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        kilos = float(kilos_producidos)
        if kilos <= 0:
            return False, "Los kilos producidos deben ser mayores a 0."

        cursor.execute("SELECT nombre_pasta FROM inventario_pastas WHERE id = %s;", (pasta_id,))
        fila_pasta = cursor.fetchone()
        if not fila_pasta:
            return False, "Pasta no encontrada."
        nombre_pasta, = fila_pasta

        cursor.execute("""
            SELECT f.insumo_id, m.nombre, m.unidad, f.cantidad_por_kg, m.cantidad_disponible
            FROM formulas_pastas f
            JOIN materia_prima m ON f.insumo_id = m.id
            WHERE f.pasta_id = %s;
        """, (pasta_id,))
        ingredientes = cursor.fetchall()
        if not ingredientes:
            return False, "Esta pasta aún no tiene ingredientes configurados en su fórmula."

        for _, nom_i, uni_i, cant_kg, disp_i in ingredientes:
            requerido = float(cant_kg) * kilos
            if float(disp_i) < requerido:
                return False, f"Falta '{nom_i}': requiere {requerido:,.2f} {uni_i} y solo hay {float(disp_i):,.2f} {uni_i}."

        for ins_id, _, _, cant_kg, _ in ingredientes:
            requerido = float(cant_kg) * kilos
            cursor.execute("""
                UPDATE materia_prima
                SET cantidad_disponible = cantidad_disponible - %s, ultima_actualizacion = CURRENT_TIMESTAMP
                WHERE id = %s;
            """, (requerido, ins_id))
            cursor.execute("""
                INSERT INTO movimientos_materia_prima (insumo_id, tipo_movimiento, cantidad, usuario_nombre, observacion)
                VALUES (%s, 'QUITAR', %s, %s, %s);
            """, (ins_id, requerido, usuario_nombre, f"Producción de {kilos:,.1f} kg de {nombre_pasta}"))

        cursor.execute("""
            UPDATE inventario_pastas
            SET kilos_disponibles = kilos_disponibles + %s, ultima_actualizacion = CURRENT_TIMESTAMP
            WHERE id = %s;
        """, (kilos, pasta_id))
        cursor.execute("""
            INSERT INTO movimientos_pastas (pasta_id, tipo_movimiento, kilos, usuario_nombre, observacion)
            VALUES (%s, 'AÑADIR', %s, %s, %s);
        """, (pasta_id, kilos, usuario_nombre, observacion or "Producción con fórmula (descuento automático)"))

        conn.commit()
        return True, f"Se produjeron {kilos:,.1f} kg de '{nombre_pasta}' y se descontó la materia prima."
    except Exception as e:
        conn.rollback()
        return False, f"Error al registrar producción: {e}"
    finally:
        cursor.close()
        conn.close()
