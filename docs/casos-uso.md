# Casos de Uso — Apex Elite Motorsport

Diagrama simplificado sin `note` ni `classDef`, usando `flowchart LR` con `subgraph` y óvalos, compatible con mermaid.live.

```mermaid
flowchart LR
    %% Subgraph de actores
    subgraph Actores
        direction TB
        A[Administrador]
        R[Recepción]
        M[Mecánico]
    end

    %% Subgraph de casos de uso
    subgraph CasosUso
        direction TB
        C1[UC-01: Registrar cliente]
        C2[UC-02: Beneficios VIP]
        C3[UC-03: Buscar cliente]
        C4[UC-04: Asignar responsable VIP]
        C5[UC-05: Ver historial cliente]
        C6[ORD-09: Gestionar orden servicio]
        C7[VEH-03: Subir/ver fotos]
        C8[COR-01: Procesar pagos]
        C9[COR-02: Generar factura CFDI 4.0]
        C10[COR-03: Autorizar por monto]
        C11[FOT-01 a FOT-05: Módulo fotos]
    end

    %% Conexiones Actor → Caso de Uso
    A --> C1
    A --> C2
    A --> C3
    A --> C4
    A --> C5
    R --> C1
    R --> C2
    R --> C3
    R --> C6
    R --> C7
    M --> C6
    M --> C7

    %% Subgraph de flujo interno (óvalos simples)
    subgraph Flujo UC-02
        direction LR
        F2a[Iniciar sesión] --> F2b[Validar rol Admin/Recepcion]
        F2b --> F2c[Aplicar beneficios VIP]
        F2c --> F2d[Registrar auto de cortesía]
        F2d --> F2e[Aplicar 10% descuento]
    end

    subgraph Flujo ORD-09
        direction LR
        F9a[Crear orden] --> F9b[Asignar mecánico principal]
        F9b --> F9c[Registrar diagnóstico]
        F9c --> F9d[Subir evidencia fotográfica]
        F9d --> F9e[Avanzar etapas]
    end

    style Actores fill:#f9f9f9,stroke:#ddd,stroke-width:1px
    style CasosUso fill:#ffffff,stroke:#bbb,stroke-width:1px
    subgraph >-foreground:#202020
```

**Notas de diseño:**
- Sin `note` block ni `classDef` — solo nodos ovales implícitos por defecto en `flowchart LR`
- Los `subgraph` aíslan lógicamente actores vs. casos de uso vs. flujos internos
- Nombres consistentes con los requisitos del proyecto (CLI-, ORD-, VEH-, COR-, FOT- prefijos)
- Compatible con `mermaid.live` sin personalizaciones avanzadas