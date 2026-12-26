# DOCUMENTO MAESTRO DE CONTEXTO: FÁBRICA DE SUELAS PÉREZ

## 1. STACK TECNOLÓGICO, DESPLIEGUE Y COMPATIBILIDAD ESTRICTA
- Lenguaje y Framework UI: Python + Flet (versión 0.80+ / 1.0).
- Reglas obligatorias de sintaxis Flet 1.0:
  - Arranque con ft.run(...) (nunca ft.app()).
  - En ft.Dropdown usar siempre on_select=... (nunca on_change, genera TypeError).
  - En ft.TextField y ft.Switch usar on_change=...
  - Los ft.AlertDialog se abren con page.overlay.append(dialogo), dialogo.open = True y page.update() (nunca page.open() ni page.close()).
  - Las pantallas largas usan page.scroll = ft.ScrollMode.AUTO.
- Base de Datos: PostgreSQL en Supabase, conectado con psycopg2-binary en Database/conexion.py mediante variable de entorno DATABASE_URL (cadena Session pooler, host *.pooler.supabase.com:5432, usuario postgres.<project_ref>), con respaldo por variables DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD y sslmode="require".
- Hosting y Repositorio (YA DESPLEGADO Y EN LÍNEA - Live):
  - Repositorio privado en GitHub (Fabrica_Suelas_Perez, rama main).
  - .gitignore excluye venv/, .venv/, __pycache__/, *.pyc, .env, comprobantes/.
  - requirements.txt contiene flet y psycopg2-binary.
  - Servicio web gratuito en Render (Build Command: pip install -r requirements.txt, Start Command: python main.py, variable de entorno DATABASE_URL).
  - En main.py (con import os arriba), si existe PORT o MODO_WEB == "1", arranca con ft.run(main, view=ft.AppView.WEB_BROWSER, host="0.0.0.0", port=int(puerto_env or 8550)); en local sin esas variables sigue abriendo ventana nativa.
  - Flujo para publicar cambios: git add ., git commit -m "...", git push (Render redespliega solo; cuando entra en reposo, la primera visita a la URL lo despierta automáticamente).
  - No depender del disco efímero de Render para archivos permanentes (futuros PDF deben descargarse al vuelo o subirse a Supabase Storage).

## 2. REGLAS DE TRABAJO Y ESTILO DE CÓDIGO
- Arquitectura modular aislada: Lógica y SQL en modulos/<modulo>/ e interfaz en interfaces/<modulo>/, con __init__.py en cada carpeta. Cada vista incluye if __name__ == "__main__": con datos simulados para probarse de forma independiente (python -m interfaces.<carpeta>.<archivo>).
- Evitar pérdida de corchetes al copiar: No usar índices sobre tuplas devueltas por SQL en el código compartido; desempaquetar siempre con nombres explícitos (a, b, c = fila, valor, = cursor.fetchone() o next(iter(lista), "")).
- Bloques cortos: Dividir archivos largos en 2 o 3 cuadros secuenciales para evitar cortes.
- Diseño adaptable (celular y computador): Anchos fluidos con min(ancho_pc, max(220, int(page.width or ancho_pc) - margen)), padding reducido en móvil (< 640 px), filas con wrap=True y tablas dentro de ft.Row([tabla], scroll=ft.ScrollMode.AUTO).

## 3. ESTRUCTURA ACTUAL DEL PROYECTO
Fabrica_Suelas_Perez/
├── main.py                                    # Login -> redirección por rol ('desarrollador', 'admin', 'usuario') + modo web/local
├── requirements.txt                           # flet, psycopg2-binary
├── .gitignore                                 # Excluye venv, .env, __pycache__, comprobantes
├── Database/
│   └── conexion.py                            # Lee DATABASE_URL (Session pooler) o DB_*
├── modulos/
│   ├── usuarios/usuarios.py                   # CRUD usuarios; rol CHECK ('desarrollador', 'admin', 'usuario'); 'dev' blindado
│   ├── config/configuracion.py                # configuracion_sistema, permisos_rol, clave de 'dev' y diagnóstico de tablas
│   ├── suelas/inventario_suelas.py            # Catálogo por rango y color, stock por última actualización DESC, historial con prensista
│   ├── pastas/inventario_pastas.py            # Inventario de pastas en kg y movimientos de molino
│   ├── materia_prima/materia_prima.py         # Insumos (kg/litros/unidades), fórmulas por kg de pasta y producción con descuento automático
│   ├── clientes/clientes.py                   # Clientes ('Suelas', 'Pastas', 'Ambos') y tarifas por referencia, color y rango de tallas
│   ├── pedidos/pedidos.py                     # Pedidos multi-referencia, validación de tarifa > 0, recálculo y descuento automático bloqueante
│   ├── programacion/programacion.py           # Prioridad 1: pedidos activos; Prioridad 2: stock bajo; Prioridad 3: molino/pastas
│   ├── empleados/empleados.py                 # Ficha, tarifa por par, cruce automático con movimientos_suelas.prensista y pagos
│   └── facturacion/facturacion.py             # Facturas/remisiones desde pedidos COMPLETADO, abonos y exportación TXT
└── interfaces/
    ├── login/login.py                         # Inicio de sesión
    ├── paneles/
    │   ├── vista_admin.py                     # Acceso operativo y administrativo completo
    │   └── vista_usuario.py                   # Botones filtrados dinámicamente por permisos_rol ('usuario')
    ├── desarrollador/vista_desarrollador.py   # Consola limpia con módulos bajo demanda, switches de permisos, parámetros, clave 'dev' y diagnóstico
    ├── usuarios/gestion_usuarios.py           # CRUD de cuentas ('dev' protegido en editar/eliminar; 'admin' y 'usuario' editables)
    ├── suelas/
    │   ├── vista_suelas.py                    # Inventario general (más reciente arriba), filtros, modal Añadir (específica o curva) y salto a Pastas
    │   ├── gestion_referencias.py             # Catálogo maestro: Código, Referencia, Talla Desde-Hasta, Colores horizontales
    │   └── historial_suelas.py                # Historial con filtros; edición/borrado con recálculo solo para 'admin'
    ├── pastas/vista_pastas.py                 # Inventario de pastas en kg (conectado desde vista_suelas.py)
    ├── materia_prima/vista_materia_prima.py   # Insumos y registro de bache para todos; bloque de fórmulas solo para 'admin'
    ├── clientes/
    │   ├── vista_clientes.py                  # Buscador por nombre, filtro por línea y modal de tarifas
    │   └── crear_cliente.py                   # Registro separado de cliente + constructor de tarifas
    ├── pedidos/
    │   ├── vista_pedidos.py                   # Listado con filtros por cliente y estado
    │   ├── crear_pedido.py                    # Carrito multi-referencia/talla, alerta de stock en vivo y bloqueo si falta tarifa
    │   └── detalle_pedido.py                  # Avances por ítem (descuento incremental bloqueante), Recalcular Precios y cierre
    ├── programacion/vista_programacion.py     # Tablero de producción sugerida para prensas y molino
    ├── empleados/vista_empleados.py           # Ficha de empleados, filtro de producción por fechas y pagos
    └── facturacion/vista_facturacion.py       # Emisión desde pedidos completados, abonos parciales/totales y descarga TXT
## 4. ESQUEMA DE BASE DE DATOS EN SUPABASE
- usuarios: id, nombre_completo, usuario, contrasena, rol CHECK ('desarrollador'|'admin'|'usuario'), cargo, activo. Cuentas sembradas con ON CONFLICT (usuario) DO NOTHING: admin / 1234 (editable/eliminable) y dev / 1234 (protegida contra edición/borrado desde el CRUD; permite rotar su clave desde la consola de desarrollador).
- configuracion_sistema: clave, valor, descripcion (colores_base, umbral_suelas_pares=12, umbral_pastas_kg=50, umbral_insumos=20, cargos_empleados, unidades_insumos, limite_historial=100).
- permisos_rol: rol, clave, habilitado, descripcion (permisos de usuario, acciones críticas de admin y visibilidad bajo demanda mod_* en desarrollador, arrancando en False para mantener limpia su consola).
- catalogo_referencias: id, referencia, tallas_permitidas (CSV), colores_permitidos (CSV).
- inventario_suelas: id, referencia, talla, color, cantidad_pares, ubicacion, ultima_actualizacion.
- movimientos_suelas: id, suela_id, tipo_movimiento ('AÑADIR'|'QUITAR'|'DAÑO'|'REASIGNAR'), cantidad_pares, usuario_nombre, prensista, observacion, fecha.
- inventario_pastas y movimientos_pastas: id, nombre_pasta, color, kilos_disponibles, stock_minimo_kg, ultima_actualizacion + historial en kg.
- materia_prima, movimientos_materia_prima y formulas_pastas: insumos (kg, litros, unidades), movimientos y receta por 1 kg de pasta (cantidad_por_kg) con descuento automático al registrar baches.
- clientes y precios_clientes: tipo_cliente ('Suelas'|'Pastas'|'Ambos') y tarifas por categoria ('Suela'|'Pasta'), producto_nombre, color ('TODOS' o específico), talla_desde, talla_hasta, precio.
- pedidos y detalle_pedidos: estados 'PENDIENTE', 'EN PROCESO', 'COMPLETADO'; cantidad_lista descuenta de inventario_suelas solo el delta nuevo con bloqueo estricto si falta stock (bloquear_sin_stock=True). Bloquea guardar ítems sin tarifa (precio <= 0) e incluye recalcular_precios_pedido(pedido_id).
- empleados y pagos_empleados: tarifa_por_par, consulta de pares prensados cruzando movimientos_suelas.prensista (tipo_movimiento = 'AÑADIR') y registro de pagos.
- facturas, detalle_facturas y abonos_facturas: emitidas desde pedidos COMPLETADO (REMISION o FACTURA), estados de pago 'PENDIENTE', 'PARCIAL', 'PAGADA'.

## 5. PENDIENTES DE LA FASE DE PULIDO (MÓDULO POR MÓDULO: DISEÑO + CÓDIGO)
1. Definir la identidad visual definitiva y aplicarla módulo por módulo (optimizado para celular y computador, e integrar el logo de la P alada en versión limpia/plana en assets/logo.png servido con assets_dir="assets" en ft.run(...)):
   - Módulo 1: Login, Paneles (admin, usuario, desarrollador) y Gestión de Usuarios (evaluar si mover vista_desarrollador.py a interfaces/paneles/).
   - Módulo 2: Inventario de Suelas, Referencias e Historial (conectar colores_base, limite_historial y permisos gestionar_referencias, editar_historial desde BD).
   - Módulo 3: Inventario de Pastas y Materia Prima / Fórmulas (conectar colores_base, umbral_pastas_kg, umbral_insumos, unidades_insumos y permisos crear_pastas, ver_formulas, editar_formulas).
   - Módulo 4: Clientes y Listas de Precios (datos adicionales para facturación si hacen falta).
   - Módulo 5: Pedidos y Programación Recomendada (conectar umbral_suelas_pares + borradores automáticos de pedidos en tabla borradores_pedidos para permitir dejar líneas marcadas SIN TARIFA, ir a Clientes y Precios y retomar el pedido sin perder lo digitado, manteniendo el bloqueo al confirmar).
   - Módulo 6: Empleados, Producción y Pagos (conectar cargos_empleados y mejoras de liquidación).
   - Módulo 7: Facturación y Remisiones (PDF personalizado con reportlab generado al vuelo para descarga en navegador —no depender del disco efímero de Render— con logo, NIT y datos de Fábrica de Suelas Pérez).
2. Herencia de rol desarrollador: Asegurar que en módulos internos donde se evalúa rol_usuario == "admin" se acepte rol_usuario in ("admin", "desarrollador") o se consulte permisos_rol.
3. Seguridad: Confirmar que la contraseña inicial de dev (1234) ya fue rotada por una clave fuerte en producción.

---
INSTRUCCIÓN PARA ESTE NUEVO CHAT:
Confirma brevemente que cargaste todo el contexto del proyecto y pregúntame con qué diseño/idea y módulo empezamos el pulido.

## 6. IDENTIDAD VISUAL DEFINITIVA (DUAL CLARO / OSCURO) Y PANTALLA DE CARGA
- Modo claro por defecto (Tema 03 - Contraste Petróleo):
  - Barra lateral y franja de identidad del Login: Slate Navy (#1B2A3D) con logo blanco de la P alada (assets/logo_blanco.png, servido con assets_dir="assets").
  - Espacio de trabajo y formularios: Light Canvas (#F6F7F9) con tarjetas blancas y bordes suaves.
  - Color primario (botones y estados activos): Petrol Blue (#25547B).
- Modo oscuro alternable (Tema 02 - Marino Ejecutivo):
  - Fondo y espacio de trabajo: Midnight Navy (#142030).
  - Color primario (botones y estados activos): Cerulean Blue (#3B82F6).
  - Tipografía, logo y elementos clave: Ice Silver (#E2E8F0).
- Estructura adaptable (computador y celular):
  - Escritorio (>= 640 px): barra lateral izquierda fija (Panel, Inventario, Pedidos, Producción, Configuración) y encabezado superior compacto con interruptor claro/oscuro.
  - Celular (< 640 px): encabezado compacto superior y barra de navegación inferior con hasta 4 accesos rápidos.
- Ajustes acordados antes de codificar:
  - Sin selector manual Usuario / Administrador en el Login: validar_login(usuario, contrasena) resuelve el rol desde Supabase (incluyendo 'desarrollador' sin exponerlo públicamente).
  - En el primer pase del panel principal usar 4 tarjetas de indicadores reales desde Supabase (Pares en bodega, Pedidos activos, Urgentes por prensar, Remisiones pendientes) y tabla de órdenes/referencias recientes; dejar la gráfica de rendimiento de líneas como bloque opcional posterior.
  - Filtrar los ítems de la barra lateral y de la barra inferior móvil según permisos_rol (y módulos bajo demanda mod_* en 'desarrollador').
- Pantalla de carga animada:
  - Mostrar un indicador visual animado (logo + ProgressRing + texto de estado) durante el arranque inicial, al validar credenciales en el Login y en transiciones que consulten Supabase, evitando pantallas congeladas (especialmente cuando Render despierta de reposo).
