from Database.conexion import obtener_conexion

def inicializar_tablas_clientes():
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(120) UNIQUE NOT NULL,
            tipo_cliente VARCHAR(30) NOT NULL DEFAULT 'Suelas',
            activo BOOLEAN DEFAULT TRUE
        );
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS precios_clientes (
            id SERIAL PRIMARY KEY,
            cliente_id INTEGER REFERENCES clientes(id) ON DELETE CASCADE,
            categoria VARCHAR(20) NOT NULL,
            producto_nombre VARCHAR(100) NOT NULL,
            color VARCHAR(40) NOT NULL DEFAULT 'TODOS',
            talla_desde INTEGER,
            talla_hasta INTEGER,
            precio NUMERIC(12, 2) NOT NULL DEFAULT 0
        );
    """)
    conn.commit()
    cursor.close()
    conn.close()

def crear_cliente_con_precios(nombre, tipo_cliente, lista_precios):
    """
    lista_precios: lista de tuplas (categoria, producto_nombre, color, talla_desde, talla_hasta, precio)
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO clientes (nombre, tipo_cliente)
            VALUES (%s, %s)
            RETURNING id;
        """, (nombre.strip(), tipo_cliente))
        fila = cursor.fetchone()
        cliente_id, = fila

        for cat, prod, col, t_desde, t_hasta, valor in lista_precios:
            cursor.execute("""
                INSERT INTO precios_clientes (cliente_id, categoria, producto_nombre, color, talla_desde, talla_hasta, precio)
                VALUES (%s, %s, %s, %s, %s, %s, %s);
            """, (cliente_id, cat, prod.strip(), col, t_desde, t_hasta, float(valor)))

        conn.commit()
        return True, f"Cliente '{nombre}' registrado con {len(lista_precios)} regla(s) de precio."
    except Exception as e:
        conn.rollback()
        return False, f"Error (posible cliente duplicado): {e}"
    finally:
        cursor.close()
        conn.close()

def listar_clientes(filtro_nombre="", filtro_tipo="TODOS"):
    conn = obtener_conexion()
    cursor = conn.cursor()
    condiciones, parametros = ["activo = TRUE"], []

    if filtro_nombre and filtro_nombre.strip():
        condiciones.append("nombre ILIKE %s")
        parametros.append(f"%{filtro_nombre.strip()}%")
    if filtro_tipo and filtro_tipo != "TODOS":
        if filtro_tipo == "Suelas":
            condiciones.append("tipo_cliente IN ('Suelas', 'Ambos')")
        elif filtro_tipo == "Pastas":
            condiciones.append("tipo_cliente IN ('Pastas', 'Ambos')")
        else:
            condiciones.append("tipo_cliente = %s")
            parametros.append(filtro_tipo)

    where_sql = f"WHERE {' AND '.join(condiciones)}"
    cursor.execute(f"""
        SELECT id, nombre, tipo_cliente
        FROM clientes
        {where_sql}
        ORDER BY nombre ASC;
    """, tuple(parametros))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos
def obtener_precios_cliente(cliente_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, categoria, producto_nombre, color, talla_desde, talla_hasta, precio
        FROM precios_clientes
        WHERE cliente_id = %s
        ORDER BY categoria ASC, producto_nombre ASC, color ASC, talla_desde ASC;
    """, (cliente_id,))
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos

def agregar_precio_cliente(cliente_id, categoria, producto_nombre, color, talla_desde, talla_hasta, precio):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO precios_clientes (cliente_id, categoria, producto_nombre, color, talla_desde, talla_hasta, precio)
            VALUES (%s, %s, %s, %s, %s, %s, %s);
        """, (cliente_id, categoria, producto_nombre.strip(), color, talla_desde, talla_hasta, float(precio)))
        conn.commit()
        return True, "Tarifa agregada correctamente."
    except Exception as e:
        conn.rollback()
        return False, f"Error al guardar tarifa: {e}"
    finally:
        cursor.close()
        conn.close()

def eliminar_precio_cliente(precio_id):
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM precios_clientes WHERE id = %s;", (precio_id,))
        conn.commit()
        return True, "Tarifa eliminada."
    except Exception as e:
        conn.rollback()
        return False, f"Error al eliminar: {e}"
    finally:
        cursor.close()
        conn.close()
