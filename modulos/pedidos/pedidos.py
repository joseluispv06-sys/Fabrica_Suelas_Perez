from Database.conexion import obtener_conexion

def inicializar_tablas_pedidos():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id SERIAL PRIMARY KEY,
            cliente_id INTEGER REFERENCES clientes(id) ON DELETE RESTRICT,
            cliente_nombre VARCHAR(120) NOT NULL,
            estado VARCHAR(20) NOT NULL DEFAULT 'PENDIENTE',
            fecha_pedido TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            fecha_entrega VARCHAR(30),
            observacion TEXT,
            total_estimado NUMERIC(14, 2) NOT NULL DEFAULT 0
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detalle_pedidos (
            id SERIAL PRIMARY KEY,
            pedido_id INTEGER REFERENCES pedidos(id) ON DELETE CASCADE,
            referencia VARCHAR(80) NOT NULL,
            color VARCHAR(40) NOT NULL,
            talla VARCHAR(20) NOT NULL,
            cantidad_pedida INTEGER NOT NULL,
            cantidad_lista INTEGER NOT NULL DEFAULT 0,
            precio_unitario NUMERIC(12, 2) NOT NULL DEFAULT 0
        );
    """)
    conn.commit()
    cursor.close()
    conn.close()

def consultar_stock_actual_suela(referencia, color, talla):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COALESCE(SUM(cantidad_pares), 0)
        FROM inventario_suelas
        WHERE referencia = %s AND color = %s AND talla = %s;
    """, (referencia, color, str(talla)))
    fila = cursor.fetchone()
    stock, = fila
    cursor.close()
    conn.close()
    return int(stock)

def obtener_precio_aplicable_cliente(cliente_id, referencia, color, talla):
    """
    Busca la tarifa más específica para ese cliente (color + rango de talla -> color -> general).
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT color, talla_desde, talla_hasta, precio
        FROM precios_clientes
        WHERE cliente_id = %s AND categoria = 'Suela' AND producto_nombre = %s;
    """, (cliente_id, referencia))
    reglas = cursor.fetchall()
    cursor.close()
    conn.close()

    talla_num = int(talla) if str(talla).isdigit() else None
    mejor_precio = 0.0
    mejor_puntaje = -1

    for col_r, td_r, th_r, precio_r in reglas:
        coincide_color = (col_r == color) or (col_r == "TODOS")
        if not coincide_color:
            continue

        coincide_talla = False
        if td_r is not None and th_r is not None and talla_num is not None:
            if td_r <= talla_num <= th_r:
                coincide_talla = True
        elif td_r is None and th_r is None:
            coincide_talla = True

        if coincide_talla:
            puntaje = (2 if col_r == color else 1) + (2 if td_r is not None else 0)
            if puntaje > mejor_puntaje:
                mejor_puntaje = puntaje
                mejor_precio = float(precio_r)

    return mejor_precio
def crear_pedido_completo(cliente_id, cliente_nombre, fecha_entrega, observacion, items_pedido, exigir_precio=True):
    """
    items_pedido: lista de dicts con keys:
      'referencia', 'color', 'talla', 'cantidad_pedida', 'precio_unitario'
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        if not items_pedido:
            return False, "El pedido debe tener al menos un ítem."

        if exigir_precio:
            sin_precio = []
            for it in items_pedido:
                if float(it["precio_unitario"]) <= 0:
                    sin_precio.append(f"{it['referencia']} ({it['color']}) T.{it['talla']}")
            if sin_precio:
                resumen = ", ".join(sin_precio)
                return False, f"Bloqueado: el cliente '{cliente_nombre}' no tiene tarifa registrada para: {resumen}."

        total_pedido = sum(it["cantidad_pedida"] * it["precio_unitario"] for it in items_pedido)

        cursor.execute("""
            INSERT INTO pedidos (cliente_id, cliente_nombre, estado, fecha_entrega, observacion, total_estimado)
            VALUES (%s, %s, 'PENDIENTE', %s, %s, %s)
            RETURNING id;
        """, (cliente_id, cliente_nombre, fecha_entrega.strip() or None, observacion.strip() or None, total_pedido))
        fila_p = cursor.fetchone()
        pedido_id, = fila_p

        for it in items_pedido:
            cursor.execute("""
                INSERT INTO detalle_pedidos (pedido_id, referencia, color, talla, cantidad_pedida, cantidad_lista, precio_unitario)
                VALUES (%s, %s, %s, %s, %s, 0, %s);
            """, (
                pedido_id,
                it["referencia"],
                it["color"],
                str(it["talla"]),
                int(it["cantidad_pedida"]),
                float(it["precio_unitario"])
            ))

        conn.commit()
        return True, f"Pedido #{pedido_id} creado exitosamente para {cliente_nombre}."
    except Exception as e:
        conn.rollback()
        return False, f"Error al guardar pedido: {e}"
    finally:
        cursor.close()
        conn.close()
def recalcular_precios_pedido(pedido_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT cliente_id FROM pedidos WHERE id = %s;", (pedido_id,))
        fila_p = cursor.fetchone()
        if not fila_p:
            return False, "Pedido no encontrado."
        cliente_id, = fila_p

        cursor.execute("SELECT id FROM facturas WHERE pedido_id = %s;", (pedido_id,))
        if cursor.fetchone():
            return False, "Bloqueado: este pedido ya tiene una factura o remisión emitida."

        cursor.execute("""
            SELECT id, referencia, color, talla, cantidad_pedida
            FROM detalle_pedidos
            WHERE pedido_id = %s;
        """, (pedido_id,))
        lineas = cursor.fetchall()
        if not lineas:
            return False, "El pedido no tiene ítems."

        nuevo_total = 0.0
        sin_precio = []
        for det_id, ref_i, col_i, talla_i, cant_i in lineas:
            precio_actual = obtener_precio_aplicable_cliente(cliente_id, ref_i, col_i, talla_i)
            if precio_actual <= 0:
                sin_precio.append(f"{ref_i} ({col_i}) T.{talla_i}")
            cursor.execute("""
                UPDATE detalle_pedidos
                SET precio_unitario = %s
                WHERE id = %s;
            """, (float(precio_actual), det_id))
            nuevo_total += int(cant_i) * float(precio_actual)

        cursor.execute("""
            UPDATE pedidos
            SET total_estimado = %s
            WHERE id = %s;
        """, (nuevo_total, pedido_id))
        conn.commit()

        if sin_precio:
            return True, f"Precios actualizados (Total: ${nuevo_total:,.0f}). Aún sin tarifa: {', '.join(sin_precio)}."
        return True, f"Precios actualizados según tarifa vigente. Nuevo total: ${nuevo_total:,.0f}."
    except Exception as e:
        conn.rollback()
        return False, f"Error al recalcular precios: {e}"
    finally:
        cursor.close()
        conn.close()

def listar_pedidos(filtro_cliente="TODOS", filtro_estado="TODOS"):
    conn = obtener_conexion()
    cursor = conn.cursor()
    condiciones, parametros = [], []

    if filtro_cliente and filtro_cliente != "TODOS":
        condiciones.append("cliente_nombre = %s")
        parametros.append(filtro_cliente)
    if filtro_estado and filtro_estado != "TODOS":
        condiciones.append("estado = %s")
        parametros.append(filtro_estado)

    where_sql = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    cursor.execute(f"""
        SELECT id, cliente_nombre, estado, fecha_pedido, fecha_entrega, total_estimado
        FROM pedidos
        {where_sql}
        ORDER BY 
            CASE estado WHEN 'PENDIENTE' THEN 1 WHEN 'EN PROCESO' THEN 2 ELSE 3 END,
            id DESC;
    """, tuple(parametros))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def obtener_detalle_pedido_completo(pedido_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, cliente_id, cliente_nombre, estado, fecha_pedido, fecha_entrega, observacion, total_estimado
        FROM pedidos WHERE id = %s;
    """, (pedido_id,))
    encabezado = cursor.fetchone()

    cursor.execute("""
        SELECT d.id, d.referencia, d.color, d.talla, d.cantidad_pedida, d.cantidad_lista, d.precio_unitario,
               COALESCE((
                   SELECT SUM(i.cantidad_pares) 
                   FROM inventario_suelas i 
                   WHERE i.referencia = d.referencia AND i.color = d.color AND i.talla = d.talla
               ), 0) AS stock_bodega
        FROM detalle_pedidos d
        WHERE d.pedido_id = %s
        ORDER BY d.referencia ASC, d.color ASC, d.talla ASC;
    """, (pedido_id,))
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return encabezado, items
def _descontar_bodega_por_delta(cursor, referencia, color, talla, delta, pedido_id, usuario_nombre):
    cursor.execute("""
        SELECT id, cantidad_pares
        FROM inventario_suelas
        WHERE referencia = %s AND color = %s AND talla = %s AND cantidad_pares > 0
        ORDER BY cantidad_pares DESC, id ASC;
    """, (referencia, color, str(talla)))
    filas_stock = cursor.fetchall()
    restante = int(delta)

    for suela_id, cant_disp in filas_stock:
        if restante <= 0:
            break
        tomar = min(int(cant_disp), restante)
        nueva_cant = int(cant_disp) - tomar
        cursor.execute("""
            UPDATE inventario_suelas
            SET cantidad_pares = %s, ultima_actualizacion = CURRENT_TIMESTAMP
            WHERE id = %s;
        """, (nueva_cant, suela_id))
        cursor.execute("""
            INSERT INTO movimientos_suelas (suela_id, tipo_movimiento, cantidad_pares, usuario_nombre, observacion)
            VALUES (%s, 'QUITAR', %s, %s, %s);
        """, (suela_id, tomar, usuario_nombre, f"Despacho automático Pedido #{pedido_id}"))
        restante -= tomar

def actualizar_avance_item_pedido(detalle_id, pedido_id, nueva_cant_lista, usuario_nombre="Sistema", bloquear_sin_stock=True):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT referencia, color, talla, cantidad_pedida, cantidad_lista
            FROM detalle_pedidos
            WHERE id = %s AND pedido_id = %s;
        """, (detalle_id, pedido_id))
        fila = cursor.fetchone()
        if not fila:
            return False, "Ítem no encontrado."
        ref_i, col_i, talla_i, pedida, lista_actual = fila

        if nueva_cant_lista < 0 or nueva_cant_lista > pedida:
            return False, f"La cantidad lista debe estar entre 0 y {pedida} pares."

        delta = int(nueva_cant_lista) - int(lista_actual)
        aviso_stock = ""

        if delta > 0:
            cursor.execute("""
                SELECT COALESCE(SUM(cantidad_pares), 0)
                FROM inventario_suelas
                WHERE referencia = %s AND color = %s AND talla = %s;
            """, (ref_i, col_i, str(talla_i)))
            fila_st = cursor.fetchone()
            stock_disp, = fila_st
            stock_disp = int(stock_disp)

            if stock_disp < delta:
                if bloquear_sin_stock:
                    return False, f"Stock insuficiente en bodega para {ref_i} ({col_i}) T.{talla_i}: hay {stock_disp} y necesitas descontar {delta}."
                aviso_stock = f" (Advertencia: faltaban {delta - stock_disp} pares en bodega)"

            _descontar_bodega_por_delta(cursor, ref_i, col_i, talla_i, delta, pedido_id, usuario_nombre)

        cursor.execute("UPDATE detalle_pedidos SET cantidad_lista = %s WHERE id = %s;", (nueva_cant_lista, detalle_id))

        cursor.execute("SELECT SUM(cantidad_pedida), SUM(cantidad_lista) FROM detalle_pedidos WHERE pedido_id = %s;", (pedido_id,))
        totales = cursor.fetchone()
        tot_pedida, tot_lista = totales

        if tot_lista == 0:
            nuevo_estado = "PENDIENTE"
        elif tot_lista < tot_pedida:
            nuevo_estado = "EN PROCESO"
        else:
            nuevo_estado = "COMPLETADO"

        cursor.execute("UPDATE pedidos SET estado = %s WHERE id = %s;", (nuevo_estado, pedido_id))
        conn.commit()
        return True, f"Avance actualizado. Estado del pedido: {nuevo_estado}.{aviso_stock}"
    except Exception as e:
        conn.rollback()
        return False, f"Error al actualizar avance: {e}"
    finally:
        cursor.close()
        conn.close()
def cambiar_estado_pedido_manual(pedido_id, nuevo_estado, usuario_nombre="Sistema", bloquear_sin_stock=True):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        aviso_stock = ""
        if nuevo_estado == "COMPLETADO":
            cursor.execute("""
                SELECT id, referencia, color, talla, cantidad_pedida, cantidad_lista
                FROM detalle_pedidos
                WHERE pedido_id = %s AND cantidad_lista < cantidad_pedida
                ORDER BY id ASC;
            """, (pedido_id,))
            pendientes = cursor.fetchall()

            for _, ref_i, col_i, talla_i, ped_i, lista_i in pendientes:
                delta = int(ped_i) - int(lista_i)
                cursor.execute("""
                    SELECT COALESCE(SUM(cantidad_pares), 0)
                    FROM inventario_suelas
                    WHERE referencia = %s AND color = %s AND talla = %s;
                """, (ref_i, col_i, str(talla_i)))
                fila_st = cursor.fetchone()
                stock_disp, = fila_st
                stock_disp = int(stock_disp)
                if stock_disp < delta:
                    if bloquear_sin_stock:
                        conn.rollback()
                        return False, f"Bloqueado: en {ref_i} ({col_i}) T.{talla_i} hay {stock_disp} pares y faltan {delta} por descontar."
                    aviso_stock = " (Advertencia: hubo líneas sin stock suficiente en bodega)"

            for det_id, ref_i, col_i, talla_i, ped_i, lista_i in pendientes:
                delta = int(ped_i) - int(lista_i)
                _descontar_bodega_por_delta(cursor, ref_i, col_i, talla_i, delta, pedido_id, usuario_nombre)
                cursor.execute("UPDATE detalle_pedidos SET cantidad_lista = %s WHERE id = %s;", (ped_i, det_id))

        cursor.execute("UPDATE pedidos SET estado = %s WHERE id = %s;", (nuevo_estado, pedido_id))
        conn.commit()
        return True, f"Pedido #{pedido_id} marcado como {nuevo_estado}.{aviso_stock}"
    except Exception as e:
        conn.rollback()
        return False, f"Error al cambiar estado: {e}"
    finally:
        cursor.close()
        conn.close()
