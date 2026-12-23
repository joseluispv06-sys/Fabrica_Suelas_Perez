from datetime import date, timedelta
from Database.conexion import obtener_conexion

def obtener_resumen_panel(filtro_busqueda: str = "") -> dict:
    resumen = {
        "produccion_hoy": 0,
        "pedidos_activos": 0,
        "inventario_pares": 0,
        "pendientes_facturar": 0,
        "ordenes_recientes": list(),
        "rendimiento_semana": [
            ("Lun", 0),
            ("Mar", 0),
            ("Mié", 0),
            ("Jue", 0),
            ("Vie", 0),
        ],
    }

    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        try:
            cursor.execute("""
                SELECT COALESCE(SUM(cantidad_pares), 0)
                FROM movimientos_suelas
                WHERE tipo_movimiento = 'AÑADIR'
                  AND fecha::date = CURRENT_DATE;
            """)
            prod_hoy, = cursor.fetchone()
            resumen["produccion_hoy"] = int(prod_hoy or 0)
        except Exception:
            conn.rollback()

        try:
            cursor.execute("""
                SELECT COUNT(*)
                FROM pedidos
                WHERE estado IN ('PENDIENTE', 'EN PROCESO');
            """)
            ped_act, = cursor.fetchone()
            resumen["pedidos_activos"] = int(ped_act or 0)
        except Exception:
            conn.rollback()

        try:
            cursor.execute("""
                SELECT COALESCE(SUM(cantidad_pares), 0)
                FROM inventario_suelas;
            """)
            inv_tot, = cursor.fetchone()
            resumen["inventario_pares"] = int(inv_tot or 0)
        except Exception:
            conn.rollback()

        try:
            cursor.execute("""
                SELECT COUNT(*)
                FROM pedidos p
                LEFT JOIN facturas f ON f.pedido_id = p.id
                WHERE p.estado = 'COMPLETADO' AND f.id IS NULL;
            """)
            pend_fac, = cursor.fetchone()
            resumen["pendientes_facturar"] = int(pend_fac or 0)
        except Exception:
            conn.rollback()

        try:
            termino = (filtro_busqueda or "").strip()
            if termino:
                patron = f"%{termino}%"
                cursor.execute("""
                    SELECT d.referencia, d.talla, d.color, d.cantidad_pedida, p.estado, p.cliente_nombre
                    FROM detalle_pedidos d
                    JOIN pedidos p ON p.id = d.pedido_id
                    WHERE d.referencia ILIKE %s
                       OR d.color ILIKE %s
                       OR p.cliente_nombre ILIKE %s
                    ORDER BY p.id DESC, d.id DESC
                    LIMIT 6;
                """, (patron, patron, patron))
            else:
                cursor.execute("""
                    SELECT d.referencia, d.talla, d.color, d.cantidad_pedida, p.estado, p.cliente_nombre
                    FROM detalle_pedidos d
                    JOIN pedidos p ON p.id = d.pedido_id
                    ORDER BY p.id DESC, d.id DESC
                    LIMIT 6;
                """)
            resumen["ordenes_recientes"] = cursor.fetchall()
        except Exception:
            conn.rollback()

        try:
            hoy = date.today()
            lunes = hoy - timedelta(days=hoy.weekday())
            viernes = lunes + timedelta(days=4)
            cursor.execute("""
                SELECT fecha::date, COALESCE(SUM(cantidad_pares), 0)
                FROM movimientos_suelas
                WHERE tipo_movimiento = 'AÑADIR'
                  AND fecha::date BETWEEN %s AND %s
                GROUP BY fecha::date;
            """, (lunes, viernes))
            por_fecha = dict()
            for dia_f, total_d in cursor.fetchall():
                por_fecha[dia_f] = int(total_d or 0)
            etiquetas = ("Lun", "Mar", "Mié", "Jue", "Vie")
            semana = list()
            for idx, nombre_dia in enumerate(etiquetas):
                fecha_dia = lunes + timedelta(days=idx)
                semana.append((nombre_dia, por_fecha.get(fecha_dia, 0)))
            resumen["rendimiento_semana"] = semana
        except Exception:
            conn.rollback()
    finally:
        cursor.close()
        conn.close()

    return resumen
