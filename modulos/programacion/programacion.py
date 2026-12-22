from Database.conexion import obtener_conexion

def inicializar_tabla_pastas_base():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventario_pastas (
            id SERIAL PRIMARY KEY,
            nombre_pasta VARCHAR(80) UNIQUE NOT NULL,
            color VARCHAR(40) NOT NULL,
            kilos_disponibles NUMERIC(10, 2) NOT NULL DEFAULT 0,
            stock_minimo_kg NUMERIC(10, 2) NOT NULL DEFAULT 50
        );
    """)
    conn.commit()
    cursor.close()
    conn.close()

def obtener_recomendaciones_suelas(umbral_bajo_stock=12):
    """
    Devuelve dos listas:
      1. urgentes_pedidos: (referencia, color, talla, faltan_pedidos, stock_actual, pares_a_fabricar)
      2. reposicion_stock: (referencia, color, talla, stock_actual, sugerido_reponer)
    """
    conn = obtener_conexion()
    cursor = conn.cursor()

    # 1. Demanda pendiente en pedidos activos (PENDIENTE o EN PROCESO)
    cursor.execute("""
        SELECT d.referencia, d.color, d.talla,
               SUM(d.cantidad_pedida - d.cantidad_lista) AS pendiente_entrega,
               COALESCE((
                   SELECT SUM(i.cantidad_pares)
                   FROM inventario_suelas i
                   WHERE i.referencia = d.referencia AND i.color = d.color AND i.talla = d.talla
               ), 0) AS stock_bodega
        FROM detalle_pedidos d
        JOIN pedidos p ON d.pedido_id = p.id
        WHERE p.estado IN ('PENDIENTE', 'EN PROCESO')
          AND (d.cantidad_pedida - d.cantidad_lista) > 0
        GROUP BY d.referencia, d.color, d.talla
        ORDER BY pendiente_entrega DESC, d.referencia ASC, d.talla ASC;
    """)
    filas_pedidos = cursor.fetchall()

    urgentes_pedidos = []
    claves_en_pedidos = set()

    for ref, col, talla, pend, stock in filas_pedidos:
        pend = int(pend)
        stock = int(stock)
        claves_en_pedidos.add((ref, col, str(talla)))
        if pend > stock:
            faltante_real = pend - stock
            urgentes_pedidos.append((ref, col, str(talla), pend, stock, faltante_real))

    # 2. Inventario con pocas unidades (Reposición preventiva)
    cursor.execute("""
        SELECT referencia, color, talla, cantidad_pares
        FROM inventario_suelas
        WHERE cantidad_pares <= %s
        ORDER BY cantidad_pares ASC, referencia ASC, talla ASC;
    """, (int(umbral_bajo_stock),))
    filas_bajas = cursor.fetchall()

    reposicion_stock = []
    for ref, col, talla, cant in filas_bajas:
        cant = int(cant)
        if (ref, col, str(talla)) not in claves_en_pedidos:
            sugerido = max(12, int(umbral_bajo_stock) * 2 - cant)
            reposicion_stock.append((ref, col, str(talla), cant, sugerido))

    cursor.close()
    conn.close()
    return urgentes_pedidos, reposicion_stock
def obtener_recomendaciones_molino():
    """
    Cruza las pastas en inventario con la demanda de colores de suelas urgentes.
    """
    inicializar_tabla_pastas_base()
    conn = obtener_conexion()
    cursor = conn.cursor()

    # Pares urgentes agrupados por color de suela
    cursor.execute("""
        SELECT d.color, SUM(d.cantidad_pedida - d.cantidad_lista) AS pares_pendientes
        FROM detalle_pedidos d
        JOIN pedidos p ON d.pedido_id = p.id
        WHERE p.estado IN ('PENDIENTE', 'EN PROCESO')
          AND (d.cantidad_pedida - d.cantidad_lista) > 0
        GROUP BY d.color;
    """)
    demanda_colores = {col: int(pares) for col, pares in cursor.fetchall()}

    cursor.execute("""
        SELECT id, nombre_pasta, color, kilos_disponibles, stock_minimo_kg
        FROM inventario_pastas
        ORDER BY kilos_disponibles ASC;
    """)
    pastas = cursor.fetchall()
    cursor.close()
    conn.close()

    recomendaciones_molino = []
    for pid, nom_p, col_p, kg_disp, kg_min in pastas:
        kg_disp = float(kg_disp)
        kg_min = float(kg_min)
        pares_req = demanda_colores.get(col_p, 0)

        if kg_disp <= kg_min or pares_req > 0:
            prioridad = "ALTA (Pedido + Bajo Stock)" if (kg_disp <= kg_min and pares_req > 0) else (
                "MEDIA (Stock Bajo)" if kg_disp <= kg_min else "NORMAL (Demanda Pedidos)"
            )
            recomendaciones_molino.append((pid, nom_p, col_p, kg_disp, kg_min, pares_req, prioridad))

    return recomendaciones_molino

def registrar_pasta_rapida(nombre_pasta, color, kilos, stock_minimo=50):
    inicializar_tabla_pastas_base()
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO inventario_pastas (nombre_pasta, color, kilos_disponibles, stock_minimo_kg)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (nombre_pasta)
            DO UPDATE SET kilos_disponibles = EXCLUDED.kilos_disponibles, color = EXCLUDED.color, stock_minimo_kg = EXCLUDED.stock_minimo_kg;
        """, (nombre_pasta.strip(), color.strip(), float(kilos), float(stock_minimo)))
        conn.commit()
        return True, f"Pasta '{nombre_pasta}' actualizada ({kilos} kg)."
    except Exception as e:
        conn.rollback()
        return False, f"Error al guardar pasta: {e}"
    finally:
        cursor.close()
        conn.close()
