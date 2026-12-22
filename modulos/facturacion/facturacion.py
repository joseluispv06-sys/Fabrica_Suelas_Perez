import os
from Database.conexion import obtener_conexion

def inicializar_tablas_facturacion():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS facturas (
            id SERIAL PRIMARY KEY,
            pedido_id INTEGER UNIQUE REFERENCES pedidos(id) ON DELETE RESTRICT,
            cliente_id INTEGER REFERENCES clientes(id) ON DELETE RESTRICT,
            cliente_nombre VARCHAR(120) NOT NULL,
            tipo_documento VARCHAR(20) NOT NULL DEFAULT 'REMISION',
            total NUMERIC(14, 2) NOT NULL DEFAULT 0,
            total_pagado NUMERIC(14, 2) NOT NULL DEFAULT 0,
            estado_pago VARCHAR(20) NOT NULL DEFAULT 'PENDIENTE',
            observacion TEXT,
            fecha_emision TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detalle_facturas (
            id SERIAL PRIMARY KEY,
            factura_id INTEGER REFERENCES facturas(id) ON DELETE CASCADE,
            referencia VARCHAR(80) NOT NULL,
            color VARCHAR(40) NOT NULL,
            talla VARCHAR(20) NOT NULL,
            cantidad INTEGER NOT NULL,
            precio_unitario NUMERIC(12, 2) NOT NULL DEFAULT 0,
            subtotal NUMERIC(14, 2) NOT NULL DEFAULT 0
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS abonos_facturas (
            id SERIAL PRIMARY KEY,
            factura_id INTEGER REFERENCES facturas(id) ON DELETE CASCADE,
            monto NUMERIC(14, 2) NOT NULL,
            metodo_pago VARCHAR(40) NOT NULL DEFAULT 'Efectivo',
            observacion TEXT,
            fecha_abono TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    cursor.close()
    conn.close()

def listar_pedidos_por_facturar():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.id, p.cliente_nombre, p.fecha_pedido, p.total_estimado
        FROM pedidos p
        LEFT JOIN facturas f ON f.pedido_id = p.id
        WHERE p.estado = 'COMPLETADO' AND f.id IS NULL
        ORDER BY p.id DESC;
    """)
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def generar_factura_desde_pedido(pedido_id, tipo_documento="REMISION", observacion=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, cliente_id, cliente_nombre, estado
            FROM pedidos
            WHERE id = %s;
        """, (pedido_id,))
        pedido = cursor.fetchone()
        if not pedido:
            return False, "Pedido no encontrado."
        _, cliente_id, cliente_nombre, estado_p = pedido
        if estado_p != "COMPLETADO":
            return False, "Solo se pueden facturar pedidos en estado COMPLETADO."

        cursor.execute("""
            SELECT referencia, color, talla, cantidad_pedida, precio_unitario
            FROM detalle_pedidos
            WHERE pedido_id = %s
            ORDER BY referencia ASC, color ASC, talla ASC;
        """, (pedido_id,))
        lineas = cursor.fetchall()
        if not lineas:
            return False, "El pedido no tiene líneas para facturar."

        total_calc = sum(int(cant) * float(precio) for _, _, _, cant, precio in lineas)
        estado_inicial = "PAGADA" if total_calc == 0 else "PENDIENTE"

        cursor.execute("""
            INSERT INTO facturas (pedido_id, cliente_id, cliente_nombre, tipo_documento, total, total_pagado, estado_pago, observacion)
            VALUES (%s, %s, %s, %s, %s, 0, %s, %s)
            RETURNING id;
        """, (pedido_id, cliente_id, cliente_nombre, tipo_documento, total_calc, estado_inicial, observacion.strip() or None))
        fila_f = cursor.fetchone()
        factura_id, = fila_f

        for ref_i, col_i, talla_i, cant_i, precio_i in lineas:
            subtotal = int(cant_i) * float(precio_i)
            cursor.execute("""
                INSERT INTO detalle_facturas (factura_id, referencia, color, talla, cantidad, precio_unitario, subtotal)
                VALUES (%s, %s, %s, %s, %s, %s, %s);
            """, (factura_id, ref_i, col_i, str(talla_i), int(cant_i), float(precio_i), subtotal))

        conn.commit()
        return True, f"{tipo_documento} #{factura_id} generada por ${total_calc:,.0f}."
    except Exception as e:
        conn.rollback()
        return False, f"Error al generar documento (posible pedido ya facturado): {e}"
    finally:
        cursor.close()
        conn.close()
def listar_facturas(filtro_cliente="", filtro_estado="TODOS"):
    conn = obtener_conexion()
    cursor = conn.cursor()
    condiciones, parametros = [], []

    if filtro_cliente and filtro_cliente.strip():
        condiciones.append("cliente_nombre ILIKE %s")
        parametros.append(f"%{filtro_cliente.strip()}%")
    if filtro_estado and filtro_estado != "TODOS":
        condiciones.append("estado_pago = %s")
        parametros.append(filtro_estado)

    where_sql = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    cursor.execute(f"""
        SELECT id, pedido_id, cliente_nombre, tipo_documento, total, total_pagado, estado_pago, fecha_emision
        FROM facturas
        {where_sql}
        ORDER BY id DESC;
    """, tuple(parametros))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def obtener_factura_completa(factura_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, pedido_id, cliente_nombre, tipo_documento, total, total_pagado, estado_pago, observacion, fecha_emision
        FROM facturas
        WHERE id = %s;
    """, (factura_id,))
    encabezado = cursor.fetchone()

    cursor.execute("""
        SELECT referencia, color, talla, cantidad, precio_unitario, subtotal
        FROM detalle_facturas
        WHERE factura_id = %s
        ORDER BY referencia ASC, color ASC, talla ASC;
    """, (factura_id,))
    lineas = cursor.fetchall()

    cursor.execute("""
        SELECT id, monto, metodo_pago, observacion, fecha_abono
        FROM abonos_facturas
        WHERE factura_id = %s
        ORDER BY fecha_abono DESC, id DESC;
    """, (factura_id,))
    abonos = cursor.fetchall()

    cursor.close()
    conn.close()
    return encabezado, lineas, abonos

def registrar_abono_factura(factura_id, monto, metodo_pago="Efectivo", observacion=""):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        val = float(monto)
        if val <= 0:
            return False, "El abono debe ser mayor a 0."

        cursor.execute("SELECT total, total_pagado FROM facturas WHERE id = %s;", (factura_id,))
        fila = cursor.fetchone()
        if not fila:
            return False, "Factura no encontrada."
        total_raw, pagado_raw = fila
        total_f = float(total_raw)
        pagado_f = float(pagado_raw)
        saldo = total_f - pagado_f

        if val > saldo + 0.01:
            return False, f"El abono supera el saldo pendiente (${saldo:,.0f})."

        nuevo_pagado = min(total_f, pagado_f + val)
        nuevo_estado = "PAGADA" if (total_f - nuevo_pagado) <= 0.01 else "PARCIAL"

        cursor.execute("""
            INSERT INTO abonos_facturas (factura_id, monto, metodo_pago, observacion)
            VALUES (%s, %s, %s, %s);
        """, (factura_id, val, metodo_pago, observacion.strip() or None))
        cursor.execute("""
            UPDATE facturas
            SET total_pagado = %s, estado_pago = %s
            WHERE id = %s;
        """, (nuevo_pagado, nuevo_estado, factura_id))

        conn.commit()
        return True, f"Abono registrado. Estado actual: {nuevo_estado}."
    except Exception as e:
        conn.rollback()
        return False, f"Error al registrar abono: {e}"
    finally:
        cursor.close()
        conn.close()

def exportar_factura_txt(factura_id, carpeta="comprobantes"):
    encabezado, lineas, abonos = obtener_factura_completa(factura_id)
    if not encabezado:
        return False, "Documento no encontrado."

    fid, pid, cli_nom, tipo_doc, tot_f, pag_f, est_f, obs_f, f_emi = encabezado
    f_str = f_emi.strftime("%Y-%m-%d %H:%M") if f_emi else "-"
    saldo = float(tot_f) - float(pag_f)

    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, f"{tipo_doc.lower()}_{fid}.txt")

    renglones = [
        "FABRICA DE SUELAS PEREZ",
        f"{tipo_doc} #{fid}  (Pedido #{pid})",
        f"Fecha: {f_str}",
        f"Cliente: {cli_nom}",
        f"Estado de pago: {est_f}",
        "-" * 60,
        "Referencia | Color | Talla | Cant. | Precio Unit. | Subtotal",
    ]
    for ref_i, col_i, talla_i, cant_i, precio_i, sub_i in lineas:
        renglones.append(
            f"{ref_i} | {col_i} | {talla_i} | {cant_i} | ${float(precio_i):,.0f} | ${float(sub_i):,.0f}"
        )
    renglones.extend([
        "-" * 60,
        f"TOTAL: ${float(tot_f):,.0f}",
        f"ABONADO: ${float(pag_f):,.0f}",
        f"SALDO PENDIENTE: ${saldo:,.0f}",
    ])
    if obs_f:
        renglones.append(f"Observacion: {obs_f}")
    if abonos:
        renglones.append("Abonos registrados:")
        for _, m_ab, met_ab, _, f_ab in abonos:
            fa_str = f_ab.strftime("%Y-%m-%d") if f_ab else "-"
            renglones.append(f"  - {fa_str} | {met_ab}: ${float(m_ab):,.0f}")

    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(renglones) + "\n")

    return True, f"Comprobante guardado en: {ruta}"
