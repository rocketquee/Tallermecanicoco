-- =====================================================================
-- Apex Elite Motorsport - Bloque 18: RLS y revocación JWT
--
-- SEG-19: políticas para clientes/vehículos/órdenes confidenciales.
-- SEG-20/PEN-20: tabla de tokens revocados al cerrar sesión.
-- Idempotente. Requiere los bloques anteriores.
-- =====================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS tokens_revocados (
  jti VARCHAR(36) PRIMARY KEY,
  usuario_id INTEGER NOT NULL,
  motivo TEXT NULL,
  expires_at TIMESTAMP NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_tokens_revocados_usuario
    FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
    ON DELETE RESTRICT ON UPDATE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_tokens_revocados_usuario ON tokens_revocados (usuario_id);
CREATE INDEX IF NOT EXISTS idx_tokens_revocados_expira ON tokens_revocados (expires_at);
COMMENT ON TABLE tokens_revocados IS 'Identificadores JWT revocados antes de su expiración';

-- Las filas no confidenciales siempre son visibles. Las confidenciales solo
-- son visibles para Admin/Recepción o para el mecánico asignado a la orden.
CREATE OR REPLACE FUNCTION fn_cliente_es_confidencial(p_cliente_id INTEGER)
RETURNS BOOLEAN AS $$
  SELECT COALESCE(
    (SELECT c.confidencial FROM clientes c WHERE c.id = p_cliente_id),
    FALSE
  );
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION fn_rol_permite_confidencial()
RETURNS BOOLEAN AS $$
  SELECT current_setting('app.rol', TRUE) IN ('Administrador', 'Recepcion');
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION fn_mecanico_asignado_cliente(p_cliente_id INTEGER)
RETURNS BOOLEAN AS $$
  SELECT current_setting('app.rol', TRUE) = 'Mecanico'
    AND NULLIF(current_setting('app.mecanico_id', TRUE), '') IS NOT NULL
    AND EXISTS (
      SELECT 1
        FROM ordenes_servicio o
       WHERE o.cliente_id = p_cliente_id
         AND o.activo = TRUE
         AND (
           o.mecanico_id = NULLIF(current_setting('app.mecanico_id', TRUE), '')::INTEGER
           OR EXISTS (
             SELECT 1 FROM orden_mecanicos om
              WHERE om.orden_id = o.id
                AND om.mecanico_id = NULLIF(current_setting('app.mecanico_id', TRUE), '')::INTEGER
                AND om.activo = TRUE
           )
         )
    );
$$ LANGUAGE sql STABLE;

DROP POLICY IF EXISTS clientes_confidenciales ON clientes;
CREATE POLICY clientes_confidenciales ON clientes
  USING (
    NOT confidencial
    OR fn_rol_permite_confidencial()
    OR fn_mecanico_asignado_cliente(id)
  )
  WITH CHECK (
    NOT confidencial
    OR fn_rol_permite_confidencial()
    OR fn_mecanico_asignado_cliente(id)
  );

DROP POLICY IF EXISTS vehiculos_confidenciales ON vehiculos;
CREATE POLICY vehiculos_confidenciales ON vehiculos
  USING (
    NOT fn_cliente_es_confidencial(cliente_id)
    OR fn_rol_permite_confidencial()
    OR fn_mecanico_asignado_cliente(cliente_id)
  )
  WITH CHECK (
    NOT fn_cliente_es_confidencial(cliente_id)
    OR fn_rol_permite_confidencial()
    OR fn_mecanico_asignado_cliente(cliente_id)
  );

DROP POLICY IF EXISTS ordenes_confidenciales ON ordenes_servicio;
CREATE POLICY ordenes_confidenciales ON ordenes_servicio
  USING (
    NOT fn_cliente_es_confidencial(cliente_id)
    OR fn_rol_permite_confidencial()
    OR fn_mecanico_asignado_cliente(cliente_id)
  )
  WITH CHECK (
    NOT fn_cliente_es_confidencial(cliente_id)
    OR fn_rol_permite_confidencial()
    OR fn_mecanico_asignado_cliente(cliente_id)
  );

ALTER TABLE clientes ENABLE ROW LEVEL SECURITY;
ALTER TABLE vehiculos ENABLE ROW LEVEL SECURITY;
ALTER TABLE ordenes_servicio ENABLE ROW LEVEL SECURITY;
ALTER TABLE clientes FORCE ROW LEVEL SECURITY;
ALTER TABLE vehiculos FORCE ROW LEVEL SECURITY;
ALTER TABLE ordenes_servicio FORCE ROW LEVEL SECURITY;

COMMIT;
