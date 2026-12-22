from Database.conexion import obtener_conexion

def inicializar_tablas_suelas():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS catalogo_referencias (
            id SERIAL PRIMARY KEY,
            referencia VARCHAR(80) UNIQUE NOT NULL,
            tallas_permitidas TEXT NOT NULL,
            colores_permitidos TEXT NOT NULL
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventario_suelas (
            id SERIAL PRIMARY KEY,
            referencia VARCHAR(80) NOT NULL,
            talla VARCHAR(20) NOT NULL,
            color VARCHAR(40) NOT NULL,
            cantidad_pares INTEGER NOT NULL DEFAULT 0,
            ubicacion VARCHAR(30) NOT NULL DEFAULT 'General',
            UNIQUE(referencia, talla, color, ubicacion)
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movimientos_suelas (
            id SERIAL PRIMARY KEY,
            suela_id INTEGER REFERENCES inventario_suelas(id) ON DELETE CASCADE,
            tipo_movimiento VARCHAR(30) NOT NULL,
            cantidad_pares INTEGER NOT NULL,
            usuario_nombre VARCHAR(100),
            prensista VARCHAR(100),
            observacion TEXT,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cursor.execute("ALTER TABLE movimientos_suelas ADD COLUMN IF NOT EXISTS prensista VARCHAR(100);")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventario_suelas (
            id SERIAL PRIMARY KEY,
            referencia VARCHAR(80) NOT NULL,
            talla VARCHAR(20) NOT NULL,
            color VARCHAR(40) NOT NULL,
            cantidad_pares INTEGER NOT NULL DEFAULT 0,
            ubicacion VARCHAR(30) NOT NULL DEFAULT 'General',
            ultima_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(referencia, talla, color, ubicacion)
        );
    """)
    cursor.execute("ALTER TABLE inventario_suelas ADD COLUMN IF NOT EXISTS ultima_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP;")

    conn.commit()
    cursor.close()
    conn.close()

def guardar_catalogo_referencia(referencia, lista_tallas, lista_colores):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        tallas_str = ",".join([str(t).strip() for t in lista_tallas if str(t).strip()])
        colores_str = ",".join([c.strip() for c in lista_colores if c.strip()])
        if not tallas_str or not colores_str:
            return False, "Debes definir un rango de tallas válido y al menos un color."

        cursor.execute("""
            INSERT INTO catalogo_referencias (referencia, tallas_permitidas, colores_permitidos)
            VALUES (%s, %s, %s);
        """, (referencia.strip(), tallas_str, colores_str))
        conn.commit()
        primera_t = next(iter(lista_tallas), "")
        ultima_t = lista_tallas[-1] if lista_tallas else ""
        return True, f"Referencia '{referencia}' creada (Del {primera_t} al {ultima_t})."
    except Exception as e:
        conn.rollback()
        return False, f"Error (posible referencia duplicada): {e}"
    finally:
        cursor.close()
        conn.close()

def editar_catalogo_referencia(ref_id, nueva_referencia, lista_tallas, lista_colores):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT referencia FROM catalogo_referencias WHERE id = %s;", (ref_id,))
        fila = cursor.fetchone()
        if not fila:
            return False, "Referencia no encontrada."
        ref_anterior, = fila

        tallas_str = ",".join([str(t).strip() for t in lista_tallas if str(t).strip()])
        colores_str = ",".join([c.strip() for c in lista_colores if c.strip()])
        if not tallas_str or not colores_str:
            return False, "Debes definir un rango de tallas válido y al menos un color."

        cursor.execute("""
            UPDATE catalogo_referencias 
            SET referencia = %s, tallas_permitidas = %s, colores_permitidos = %s
            WHERE id = %s;
        """, (nueva_referencia.strip(), tallas_str, colores_str, ref_id))

        if ref_anterior != nueva_referencia.strip():
            cursor.execute("UPDATE inventario_suelas SET referencia = %s WHERE referencia = %s;", (nueva_referencia.strip(), ref_anterior))

        conn.commit()
        return True, "Referencia actualizada correctamente."
    except Exception as e:
        conn.rollback()
        return False, f"Error al actualizar: {e}"
    finally:
        cursor.close()
        conn.close()

def eliminar_catalogo_referencia(ref_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT referencia FROM catalogo_referencias WHERE id = %s;", (ref_id,))
        fila = cursor.fetchone()
        if not fila:
            return False, "Referencia no encontrada."
        nombre_ref, = fila

        cursor.execute("DELETE FROM inventario_suelas WHERE referencia = %s;", (nombre_ref,))
        cursor.execute("DELETE FROM catalogo_referencias WHERE id = %s;", (ref_id,))
        conn.commit()
        return True, f"Referencia '{nombre_ref}' eliminada."
    except Exception as e:
        conn.rollback()
        return False, f"Error al eliminar: {e}"
    finally:
        cursor.close()
        conn.close()

def listar_catalogo_referencias():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT id, referencia, tallas_permitidas, colores_permitidos FROM catalogo_referencias ORDER BY id ASC;")
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos
def anadir_stock_detallado(referencia, color, tallas_cantidades, usuario_nombre, prensista="", observacion=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT tallas_permitidas, colores_permitidos FROM catalogo_referencias WHERE referencia = %s;", (referencia,))
        cat = cursor.fetchone()
        if not cat:
            return False, "La referencia no existe en el catálogo."

        tallas_txt, colores_txt = cat
        tallas_validas = [t.strip() for t in tallas_txt.split(",")]
        colores_validos = [c.strip() for c in colores_txt.split(",")]
        talla_min_txt = next(iter(tallas_validas), "")
        talla_max_txt = tallas_validas[-1]

        if color not in colores_validos:
            return False, f"El color '{color}' no está permitido para esta referencia."

        for t in tallas_cantidades.keys():
            if str(t) not in tallas_validas:
                return False, f"La talla '{t}' no está dentro del rango permitido (del {talla_min_txt} al {talla_max_txt})."

        total_pares = 0
        for t, cant in tallas_cantidades.items():
            if cant <= 0:
                continue
            cursor.execute("""
                INSERT INTO inventario_suelas (referencia, talla, color, cantidad_pares, ultima_actualizacion)
                VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (referencia, talla, color, ubicacion)
                DO UPDATE SET 
                    cantidad_pares = inventario_suelas.cantidad_pares + EXCLUDED.cantidad_pares,
                    ultima_actualizacion = CURRENT_TIMESTAMP
                RETURNING id;
            """, (referencia, str(t), color, cant))

            fila_id = cursor.fetchone()
            suela_id, = fila_id

            cursor.execute("""
                INSERT INTO movimientos_suelas (suela_id, tipo_movimiento, cantidad_pares, usuario_nombre, prensista, observacion)
                VALUES (%s, 'AÑADIR', %s, %s, %s, %s);
            """, (suela_id, cant, usuario_nombre, prensista.strip() or None, observacion or "Ingreso de producción"))
            total_pares += cant

        if total_pares == 0:
            conn.rollback()
            return False, "Debes ingresar al menos una cantidad mayor a 0."

        conn.commit()
        return True, f"Se ingresaron {total_pares} pares en total para {referencia} ({color})."
    except Exception as e:
        conn.rollback()
        return False, f"Error al añadir stock: {e}"
    finally:
        cursor.close()
        conn.close()

def registrar_movimiento_suela(suela_id, tipo_movimiento, cantidad, usuario_nombre, prensista="", observacion=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT cantidad_pares FROM inventario_suelas WHERE id = %s;", (suela_id,))
        fila = cursor.fetchone()
        if not fila:
            return False, "No se encontró el registro."
        
        cantidad_actual, = fila
        if tipo_movimiento == "AÑADIR":
            nueva_cantidad = cantidad_actual + cantidad
        elif tipo_movimiento in ("QUITAR", "DAÑO"):
            if cantidad_actual < cantidad:
                return False, f"Cantidad insuficiente. Solo hay {cantidad_actual} pares."
            nueva_cantidad = cantidad_actual - cantidad
        elif tipo_movimiento == "REASIGNAR":
            nueva_cantidad = cantidad
        else:
            return False, "Movimiento no válido."

        cursor.execute("""
            UPDATE inventario_suelas 
            SET cantidad_pares = %s, ultima_actualizacion = CURRENT_TIMESTAMP 
            WHERE id = %s;
        """, (nueva_cantidad, suela_id))

        cursor.execute("""
            INSERT INTO movimientos_suelas (suela_id, tipo_movimiento, cantidad_pares, usuario_nombre, prensista, observacion)
            VALUES (%s, %s, %s, %s, %s, %s);
        """, (suela_id, tipo_movimiento, cantidad, usuario_nombre, prensista.strip() or None, observacion))

        conn.commit()
        return True, f"Movimiento ({tipo_movimiento}) guardado. Cantidad actual: {nueva_cantidad} pares."
    except Exception as e:
        conn.rollback()
        return False, f"Error al registrar movimiento: {e}"
    finally:
        cursor.close()
        conn.close()

def listar_referencias_unicas():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT referencia FROM catalogo_referencias ORDER BY referencia ASC;")
    datos = [ref for (ref,) in cursor.fetchall()]
    cursor.close()
    conn.close()
    return datos
def listar_inventario_suelas(filtro_codigo="", filtro_ref="TODAS", filtro_talla="", filtro_color="", filtro_fecha=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    condiciones, parametros = [], []

    if filtro_codigo and filtro_codigo.strip():
        condiciones.append("CAST(id AS TEXT) ILIKE %s")
        parametros.append(f"%{filtro_codigo.strip()}%")
    if filtro_ref and filtro_ref != "TODAS":
        condiciones.append("referencia = %s")
        parametros.append(filtro_ref)
    if filtro_talla and filtro_talla.strip():
        condiciones.append("talla ILIKE %s")
        parametros.append(f"%{filtro_talla.strip()}%")
    if filtro_color and filtro_color.strip():
        condiciones.append("color ILIKE %s")
        parametros.append(f"%{filtro_color.strip()}%")
    if filtro_fecha and filtro_fecha.strip():
        condiciones.append("TO_CHAR(ultima_actualizacion, 'YYYY-MM-DD') ILIKE %s")
        parametros.append(f"%{filtro_fecha.strip()}%")

    where_sql = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    cursor.execute(f"""
        SELECT id, referencia, talla, color, cantidad_pares, ultima_actualizacion
        FROM inventario_suelas {where_sql} 
        ORDER BY ultima_actualizacion DESC, id DESC;
    """, tuple(parametros))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def listar_movimientos_suelas(
    filtro_id="", filtro_ref="TODAS", modo_talla="TODAS",
    talla_exacta="", talla_min="", talla_max="",
    filtro_color="", filtro_fecha="", limite=100
):
    conn = obtener_conexion()
    cursor = conn.cursor()
    condiciones, parametros = [], []

    if filtro_id and filtro_id.strip():
        condiciones.append("CAST(s.id AS TEXT) ILIKE %s")
        parametros.append(f"%{filtro_id.strip()}%")
    if filtro_ref and filtro_ref != "TODAS":
        condiciones.append("s.referencia = %s")
        parametros.append(filtro_ref)
    if modo_talla == "EXACTA" and talla_exacta.strip():
        condiciones.append("s.talla = %s")
        parametros.append(talla_exacta.strip())
    elif modo_talla == "RANGO":
        if talla_min.strip().isdigit():
            condiciones.append("s.talla ~ '^[0-9]+$' AND CAST(s.talla AS INTEGER) >= %s")
            parametros.append(int(talla_min.strip()))
        if talla_max.strip().isdigit():
            condiciones.append("s.talla ~ '^[0-9]+$' AND CAST(s.talla AS INTEGER) <= %s")
            parametros.append(int(talla_max.strip()))
    if filtro_color and filtro_color.strip():
        condiciones.append("s.color ILIKE %s")
        parametros.append(f"%{filtro_color.strip()}%")
    if filtro_fecha and filtro_fecha.strip():
        condiciones.append("TO_CHAR(m.fecha, 'YYYY-MM-DD') ILIKE %s")
        parametros.append(f"%{filtro_fecha.strip()}%")

    where_sql = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    parametros.append(limite)

    cursor.execute(f"""
        SELECT m.id, s.id, s.referencia, s.talla, s.color, 
               m.tipo_movimiento, m.cantidad_pares, m.usuario_nombre, 
               m.prensista, m.observacion, m.fecha
        FROM movimientos_suelas m
        JOIN inventario_suelas s ON m.suela_id = s.id
        {where_sql}
        ORDER BY m.fecha DESC, m.id DESC
        LIMIT %s;
    """, tuple(parametros))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def editar_movimiento_admin(movimiento_id, nuevo_tipo, nueva_cantidad, nuevo_prensista, nueva_observacion, admin_nombre):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT m.suela_id, m.tipo_movimiento, m.cantidad_pares, s.cantidad_pares
            FROM movimientos_suelas m
            JOIN inventario_suelas s ON m.suela_id = s.id
            WHERE m.id = %s;
        """, (movimiento_id,))
        fila = cursor.fetchone()
        if not fila:
            return False, "Movimiento no encontrado."

        suela_id, tipo_viejo, cant_vieja, stock_actual = fila
        if tipo_viejo == "REASIGNAR" or nuevo_tipo == "REASIGNAR":
            return False, "Los registros de tipo REASIGNAR no se pueden recalcular; haz una nueva reasignación."

        stock_base = stock_actual - cant_vieja if tipo_viejo == "AÑADIR" else stock_actual + cant_vieja
        if nuevo_tipo in ("QUITAR", "DAÑO") and stock_base < nueva_cantidad:
            return False, f"Inventario insuficiente. Stock base disponible: {stock_base} pares."

        stock_final = stock_base + nueva_cantidad if nuevo_tipo == "AÑADIR" else stock_base - nueva_cantidad
        obs_limpia = (nueva_observacion or "").split(" [Editado por")
        obs_final = f"{obs_limpia} [Editado por {admin_nombre}]".strip()

        cursor.execute("UPDATE inventario_suelas SET cantidad_pares = %s WHERE id = %s;", (stock_final, suela_id))
        cursor.execute("""
            UPDATE movimientos_suelas 
            SET tipo_movimiento = %s, cantidad_pares = %s, prensista = %s, observacion = %s
            WHERE id = %s;
        """, (nuevo_tipo, nueva_cantidad, nuevo_prensista.strip() or None, obs_final, movimiento_id))

        conn.commit()
        return True, f"Movimiento #{movimiento_id} actualizado. Stock ajustado a {stock_final} pares."
    except Exception as e:
        conn.rollback()
        return False, f"Error al editar: {e}"
    finally:
        cursor.close()
        conn.close()

def eliminar_movimiento_admin(movimiento_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT m.suela_id, m.tipo_movimiento, m.cantidad_pares, s.cantidad_pares
            FROM movimientos_suelas m
            JOIN inventario_suelas s ON m.suela_id = s.id
            WHERE m.id = %s;
        """, (movimiento_id,))
        fila = cursor.fetchone()
        if not fila:
            return False, "Movimiento no encontrado."

        suela_id, tipo_mov, cant_mov, stock_actual = fila
        if tipo_mov == "AÑADIR":
            if stock_actual < cant_mov:
                return False, f"No se puede eliminar: ya se consumieron pares de este ingreso (Stock actual: {stock_actual})."
            stock_final = stock_actual - cant_mov
        elif tipo_mov in ("QUITAR", "DAÑO"):
            stock_final = stock_actual + cant_mov
        else:
            stock_final = stock_actual

        cursor.execute("UPDATE inventario_suelas SET cantidad_pares = %s WHERE id = %s;", (stock_final, suela_id))
        cursor.execute("DELETE FROM movimientos_suelas WHERE id = %s;", (movimiento_id,))
        conn.commit()
        return True, f"Movimiento #{movimiento_id} eliminado. Stock restaurado a {stock_final} pares."
    except Exception as e:
        conn.rollback()
        return False, f"Error al eliminar: {e}"
    finally:
        cursor.close()
        conn.close()
