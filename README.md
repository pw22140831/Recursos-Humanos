# Sistema Distribuido de Gestión de Nómina y Recursos Humanos (SOA)

## 1. Datos del alumno
- ** Nombre:** Andrea Macedo Hernández
- ** Numero de control:** 22140831

## 2. Descripción y Arquitectura del Sistema
Solución basada en ** Arquitectura Orientada a Servicios (SOA) / Microservicios** enfocada en la **Gestión de Personal y Dispersión de Nómina en Recursos Humanos**. Implementa:
- **Database-per-Service:** Bases de datos SQLite independientes por cada microservicio que requiere persistencia.
- **Orquestación Síncrona con Patrón Saga y Rollback:** El Orquestador coordina el bloqueo temporal del periodo quincenal (`DISPONIBLE` - `PROCESANDO`), valida que el colaborador no tenga un pago duplicado en ese periodo, ejecuta la dispersión bancaria SPEI y realiza la compensación automática (`liberar`) si el banco rechaza la operación.
- **Mensajería Asíncrona con RabbitMQ y DLQ:** Publicación de eventos en `rh_nomina_exchange` (`topic`) consumidos en paralelo por los workers de timbrado CFDI y bitácora de auditoría, con reintentos y enrutamiento a **Dead Letter Queues (DLQ)**.
- **Portal Web de Recursos Humanos:** Interfaz gráfica en `frontend/index.html` para administrar colaboradores (CRUD), visualizar el estatus individual de quincenas por empleado, dispersar pagos y auditar comprobantes, transferencias y bitácora en tiempo real.

### Diagrama de Arquitectura
```mermaid
flowchart LR
    Client["Portal Web RH (frontend/index.html) / Swagger"] -->|POST /nominas/procesar| S3["Servicio 3: Orquestador (:8003)"]
    Client <-->|CRUD /empleados| S2["Servicio 2: Empleados (:8002)"]
    Client -->|GET /periodos, /pagos, /recibos, /auditoria| Sincrono

    subgraph Sincrono ["Flujo Síncrono HTTP + Saga Rollback"]
        S3 <-->|"GET /empleados/{id}"| S2
        S3 <-->|"PATCH /bloquear & /liberar"| S1["Servicio 1: Periodos (:8001)"]
        S3 <-->|"GET /pagos & POST /pagos/dispersar"| S4["Servicio 4: Pagos SPEI (:8004)"]
    end

    S1 --- DB1[("servicio_1.db")]
    S2 --- DB2[("servicio_2.db")]
    S4 --- DB4[("servicio_4.db")]

    subgraph Asincrono ["Flujo Asíncrono RabbitMQ + DLQ"]
        S3 -->|"Publish: nomina.pagada"| EX{{"Exchange: rh_nomina_exchange (topic)"}}
        EX -->|"RK: nomina.pagada"| Q1["cola_recibos_nomina"]
        EX -->|"RK: nomina.pagada"| Q2["cola_auditoria_rh"]
        Q1 --> S5["Servicio 5: Worker A Recibos CFDI (:8005)"]
        Q2 --> S6["Servicio 6: Worker B Auditoría RH (:8006)"]
        Q1 -.->|"NACK / 3 Reintentos"| DLX1{{"rh_nomina_dlx"}} --> DLQ1["cola_recibos_nomina_dlq"]
        Q2 -.->|"NACK"| DLX2{{"rh_auditoria_dlx"}} --> DLQ2["cola_auditoria_rh_dlq"]
    end

    S5 --- DB5[("servicio_5.db")]
    S6 --- DB6[("servicio_6.db")]

## 3. Catálogo de Microservicios y Puertos

| Puerto  | Nombre del Servicio   | Base de Datos SQLite | Endpoints Principales | Rol en RabbitMQ |
| `:8001` | `servicio_1_catalogo` | `servicio_1.db`      | `GET /periodos`, `GET /periodos/{id}`, `POST /periodos`, `PATCH /periodos/{id}/bloquear`, `PATCH /periodos/{id}/liberar`, `PATCH /periodos/{id}/pagar` | N/A |
| `:8002` | `servicio_2_usuarios` | `servicio_2.db` | `GET /empleados`, `GET /empleados/{id}`, `POST /empleados`, `PUT /empleados/{id}`, `DELETE /empleados/{id}` | N/A |
| `:8003` | `servicio_3_orquestador` | Stateless (sin BD) | `GET /health`, `POST /nominas/procesar`, `POST /pruebas/enviar-mensaje-dlq` | Productor (`rh_nomina_exchange`, RK: `nomina.pagada`) |
| `:8004` | `servicio_4_pagos` | `servicio_4.db` | `GET /pagos`, `POST /pagos/dispersar` | N/A |
| `:8005` | `servicio_5_worker_a` | `servicio_5.db` | `GET /recibos` | Consumidor (`cola_recibos_nomina` + `cola_recibos_nomina_dlq`) |
| `:8006` | `servicio_6_worker_b` | `servicio_6.db` | `GET /auditoria` | Consumidor (`cola_auditoria_rh` + `cola_auditoria_rh_dlq`) |

## 4. Requisitos Previos e Instalación

1. **Python 3.10+** — Crear y activar el entorno virtual (`venv`):
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1

2. Instalar dependencias del proyecto:
   pip install -r requirements.txt

3. RabbitMQ Server (Instalación nativa en Windows con Erlang):
   Contar con Erlang/OTP y RabbitMQ Server instalados localmente en Windows.
   Habilitar el plugin del panel web de administración (ejecutar como Administrador en PowerShell):
   rabbitmq-plugins enable rabbitmq_management
   Verificar o iniciar el servicio de RabbitMQ en Windows:
   net start RabbitMQ

## 5. Instrucciones de ejecución

   cd servicio_1_catalogo && uvicorn main:app --port 8001 --reload
   cd servicio_2_usuarios && uvicorn main:app --port 8002 --reload
   cd servicio_3_orquestador && uvicorn main:app --port 8003 --reload
   cd servicio_4_pagos && uvicorn main:app --port 8004 --reload
   cd servicio_5_worker_a && uvicorn main:app --port 8005 --reload
   cd servicio_6_worker_b && uvicorn main:app --port 8006 --reload

   Carga de datos semilla iniciales:

El Servicio 1 (:8001) precarga automáticamente los 4 periodos quincenales iniciales al crear servicio_1.db.

Para registrar colaboradores iniciales en el Servicio 2 (:8002), abrir frontend/index.html en el navegador y usar el formulario 1. Gestión de Colaboradores, o enviar una petición POST http://127.0.0.1:8002/empleados:

JSON
{
  "nombre": "Andrea Macedo Hernández",
  "puesto": "Ingeniera de Software",
  "departamento": "Tecnología",
  "salario_diario": 950.0,
  "dias_trabajados": 15,
  "clabe": "012180001234567890",
  "activo": true
}
## 6. Guía de Pruebas y Escenarios de Validación

   1. Flujo Feliz (Happy Path) y Control Individual por Empleado
   Petición: POST http://127.0.0.1:8003/nominas/procesar

   JSON
   {
     "empleado_id": 1,
     "periodo_id": 1,
     "bono": 500.0,
     "simular_fallo_pago": false
   }

   2. Transacción Compensatoria (Rollback ante fallo de pago)
   Petición: POST http://127.0.0.1:8003/nominas/procesar

   JSON
   {
     "empleado_id": 1,
     "periodo_id": 2,
     "bono": 0.0,
     "simular_fallo_pago": true
   }

   3. Desacoplamiento Asíncrono (Consumidor apagado / encendido)
   Detener la terminal del Servicio 6 (:8006) con Ctrl + C.Ejecutar una dispersión válida en POST http://127.0.0.1:8003/nominas/procesar (201 Created):
   JSON
   {
     "empleado_id": 1,
     "periodo_id": 2,
     "bono": 0.0,
     "simular_fallo_pago": false
   }
   Ingresar a RabbitMQ (http://127.0.0.1:15672 $\rightarrow$ Queues and Streams) y verificar que cola_auditoria_rh conserva 1 mensaje en estado Ready sin afectar al Orquestador ni al Portal Web.Volver a levantar el Servicio 6 (uvicorn main:app --port 8006 --reload): al iniciar, el consumidor procesa automáticamente el mensaje retenido y lo guarda en GET http://127.0.0.1:8006/auditoria.

   4. Manejo de Fallos y Dead Letter Queue (DLQ)
   Petición: POST http://127.0.0.1:8003/pruebas/enviar-mensaje-dlq (sin cuerpo JSON).