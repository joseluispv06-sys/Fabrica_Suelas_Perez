
Mapa Técnico y Estado Actual de Módulos

Tu proyecto está construido en Python + Flet (1.0) con base de datos en PostgreSQL (Supabase) bajo una arquitectura modular aislada (lógica en modulos/ e interfaz en interfaces/).

A. Acceso, Roles y Usuarios (100% Funcional)

• Archivos: main.py, interfaces/login/login.py, modulos/usuarios/usuarios.py, interfaces/usuarios/gestion_usuarios.py, interfaces/paneles/vista_admin.py y vista_usuario.py.
• Funcionamiento: Controla el inicio de sesión (admin / 1234 protegido por sistema). El Administrador tiene acceso total; el Usuario de planta solo ve operaciones (Inventario de Suelas, Pedidos y Programación Recomendada).

B. Inventario de Suelas y Catálogo Maestro (100% Funcional — Esqueleto Completo)

• Archivos: modulos/suelas/inventario_suelas.py, interfaces/suelas/vista_suelas.py, gestion_referencias.py, historial_suelas.py.
• Funcionamiento:
	• Catálogo (catalogo_referencias): Define Código, Referencia, rango numérico de tallas (Desde - Hasta) y subreferencias por color (Negra, Goma, Salpicón, Color, Multicolor + personalizados).
	• Existencias (inventario_suelas): Muestra el stock en pares ordenado por última actualización (lo más reciente arriba), con filtros independientes por Código, Referencia, Talla, Color y Fecha. Permite ingresar por talla específica o por curva (cantidades individuales por talla) asignando al Prensista.
	• Historial (movimientos_suelas): Registro permanente de acciones (AÑADIR, QUITAR, DAÑO, REASIGNAR) con usuario y prensista; solo el admin puede editar o eliminar movimientos históricos recalculando el inventario.

C. Clientes y Listas de Precios (100% Funcional — Esqueleto Completo)

• Archivos: modulos/clientes/clientes.py, interfaces/clientes/vista_clientes.py, crear_cliente.py.
• Funcionamiento: Exclusivo para admin. Clasifica clientes en Suelas, Pastas o Ambos, y guarda tarifas personalizadas por Referencia, Color y Rango de Tallas (precios_clientes).

D. Gestión de Pedidos (100% Funcional — Esqueleto Completo)

• Archivos: modulos/pedidos/pedidos.py, interfaces/pedidos/vista_pedidos.py, crear_pedido.py, detalle_pedido.py.
• Funcionamiento: Permite armar pedidos con múltiples referencias y tallas, consulta automáticamente la tarifa del cliente y verifica en vivo contra inventario_suelas si hay disponibilidad o cuántos pares faltan por producir. Maneja estados (PENDIENTE, EN PROCESO, COMPLETADO) y permite actualizar entregas parciales por ítem.

E. Programación Recomendada (100% Funcional — Esqueleto Completo)

• Archivos: modulos/programacion/programacion.py, interfaces/programacion/vista_programacion.py.
• Funcionamiento: Cruza los pedidos activos contra el inventario para listar primero lo urgente por pedido, luego la reposición preventiva por bajo stock, y finalmente las recomendaciones para el molino.



Orden recomendado para terminar el esqueleto antes de pulir

1. Crear el Inventario de Pastas (ya tienes el diseño definido, toma 5 minutos).
2. Crear Empleados y Pagos (aprovecha el dato de prensista que ya capturas en Suelas).
3. Crear Facturación (cierra el ciclo comercial de Clientes -> Pedidos -> Cobro).
4. Crear Materia Prima y Fórmulas (cierra el ciclo productivo del Molino).
5. Fase de Pulido: Revisar módulo por módulo con uso real en planta para ajustar detalles visuales, validaciones y reportes.

## 7. CONFIGURACIÓN DINÁMICA, PERMISOS Y PERFIL `desarrollador` (FASE DE PULIDO)

### A. Valores y reglas fijas en código que pasarán a tabla `configuracion_sistema` (Supabase)
- **Colores base de subreferencias:** Unificar `["Negra", "Goma", "Salpicón", "Color", "Multicolor"]` (hoy repetidos en `gestion_referencias.py`, `vista_pastas.py` y `vista_programacion.py`).
- **Umbrales de stock mínimo por defecto:** Pares de suelas (`12` en `vista_programacion.py`), kilos de pastas (`50` en `inventario_pastas.py`) e insumos de materia prima (`20` en `materia_prima.py`).
- **Catálogos operativos:** Cargos de empleados (`Prensista`, `Molinero`, `Mezclador`, `Empaque / Bodega`, `Otro` en `vista_empleados.py`) y unidades de materia prima (`kg`, `litros`, `unidades` en `vista_materia_prima.py`).
- **Límites de consulta:** `limite=100` en `listar_movimientos_suelas()` y cualquier otro historial.
- **Permisos por rol (reemplazar comparaciones fijas `rol_usuario == "admin"`):** Controlar desde BD quién puede gestionar referencias (`vista_suelas.py`), editar/eliminar historial (`historial_suelas.py`), crear pastas (`vista_pastas.py`) y ver/editar fórmulas (`vista_materia_prima.py`).

### B. Separación de paneles: `admin` vs. `desarrollador`
- **Panel `admin` (operación del negocio):**
  - Interruptores de qué módulos y acciones puede ver el perfil `usuario`.
  - Edición de umbrales de stock mínimo y catálogos operativos (colores, cargos, unidades).
- **Panel `desarrollador` (mantenimiento y supervisión):**
  - Todo lo configurable en `admin`, más permisos del propio rol `admin` (por ejemplo, restringir borrados de historial o referencias).
  - Interruptores de módulos en prueba (*feature flags*) y parámetros técnicos (límites de filas, diagnóstico de conexión y conteo de registros en Supabase).
  - Hereda acceso interno mediante `rol_usuario in ("admin", "desarrollador")` cuando abra cualquier módulo operativo.
  - **Visibilidad bajo demanda en su propio menú:** El panel `desarrollador` arranca limpio mostrando solo sus herramientas técnicas y un botón/panel de interruptores (**Módulos visibles**) guardado en Supabase. Así puede encender o apagar al instante qué módulos operativos (`Suelas`, `Pastas`, `Materia Prima y Fórmulas`, `Pedidos`, `Programación`, `Clientes`, `Empleados`, `Facturación`, `Usuarios`) aparecen en su pantalla únicamente cuando necesite revisarlos o probarlos.
