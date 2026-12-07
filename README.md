
# Trabajo Final IoT — Estacionamiento Inteligente

Sistema de monitoreo de ocupación de estacionamientos mediante visión por computadora, automatización de procesos y almacenamiento de eventos en tiempo real.

## Criterios a evaluar

| Criterio | Requisito | Detalle |
|---|---|---|
| **Problema a resolver** | Obligatorio | Describir el problema, quién lo tiene y por qué una solución IoT lo resuelve. |
| **Herramientas de automatización** | Obligatorio (mínimo 1) | Node-RED, n8n, Home Assistant, Grafana, IFTTT o Make. |
| **Base de datos** | Obligatorio | Libre: PostgreSQL, MySQL, etc. |
| **Protocolo de comunicación** | Obligatorio (mínimo 1) | HTTP (API / endpoint / webhook) o MQTT. |
| **Dispositivos y datos** | Opcional | Hardware real o simulado (ver abajo). |
| **Visualización** | Opcional | Grafana, dashboard de Node-RED o Home Assistant. |

### Dispositivos y datos (opcional)

- **Hardware real:** ESP32 / ESP8266 (ESPHome, Tasmota o código propio).
- **Simulado:** Wokwi, o un script en Python que genere datos e interactúe con el sistema.

---

## 1. Proyecto

### Nombre

Estacionamiento Inteligente mediante IoT y Visión por Computadora.

### Problema

La falta de información actualizada sobre la disponibilidad de plazas de estacionamiento genera demoras, circulación innecesaria de vehículos, consumo adicional de combustible y dificultades en la gestión de los espacios.

### Destinatarios

- Conductores.
- Administradores de estacionamientos.
- Instituciones públicas y privadas.
- Centros comerciales y establecimientos con estacionamiento.

### ¿Por qué IoT lo resuelve?

La solución permite conectar una fuente de datos que simula una cámara de vigilancia con un sistema automatizado capaz de detectar vehículos, registrar cambios de ocupación y visualizar información actualizada desde una interfaz web.

La comunicación entre componentes se realiza mediante HTTP, permitiendo integrar la detección, automatización, persistencia y visualización de los datos.

---

## 2. Objetivos

### Objetivo general

Desarrollar un sistema IoT que permita monitorear la disponibilidad de plazas de estacionamiento mediante visión por computadora y automatización de eventos.

### Objetivos específicos

- Detectar vehículos mediante YOLOv8.
- Determinar la ocupación de las plazas.
- Comunicar los cambios mediante HTTP.
- Automatizar el procesamiento de eventos con n8n.
- Almacenar estados y movimientos en PostgreSQL.
- Visualizar la disponibilidad mediante un dashboard web.
- Mantener un historial de entradas y salidas.

---

## 3. Stack tecnológico

| Componente | Tecnología |
|---|---|
| Sistema anfitrión | Windows |
| Virtualización | VirtualBox |
| Servidor | DietPi 10.3.3 |
| Contenedores | Docker |
| Automatización | n8n 2.17.5 |
| Base de datos | PostgreSQL 16 |
| Comunicación | HTTP / Webhooks |
| Lenguaje del detector | Python 3.13.15 |
| Visión por computadora | OpenCV 5.1.0.95 |
| Inteligencia artificial | YOLOv8 |
| Ultralytics | 8.4.228 |
| PyTorch | 2.15.0+cpu |
| Fuente de datos | Video MP4 |
| Visualización | Next.js 16.4.6 |
| Transmisión de video | MJPEG |
| Control de versiones | Git |

Las versiones indicadas corresponden al entorno utilizado durante las pruebas de integración.

---

## 4. Arquitectura

```mermaid
flowchart TD
    A[Video MP4 - Cámara simulada]
    B[Python + OpenCV + YOLOv8]
    C[Webhook HTTP]
    D[n8n - Automatización]
    E[(PostgreSQL)]
    F[Next.js - Dashboard]
    G[Stream MJPEG]
    H[Usuario]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    B --> G
    G --> F
    F --> H
```

### Flujo de funcionamiento

1. Python procesa los cuadros del video.
2. YOLOv8 detecta vehículos.
3. El detector determina el estado de cada plaza.
4. Los cambios de ocupación se envían mediante HTTP.
5. n8n recibe y procesa los datos.
6. PostgreSQL actualiza el estado de la plaza.
7. Se registra un evento de entrada o salida cuando cambia el estado.
8. Next.js consulta la información almacenada.
9. El dashboard muestra indicadores, movimientos y video procesado.

---

## 5. Infraestructura

El proyecto se ejecuta mediante una arquitectura distribuida entre Windows y una máquina virtual DietPi.

```mermaid
flowchart TD
    subgraph WINDOWS[Windows]
        A[Python - Puerto 5000]
        B[Next.js - Puerto 3000]
        C[Túnel SSH]
        A -->|MJPEG| B
        A -->|HTTP 5678| C
        B -->|PostgreSQL 15432| C
    end

    subgraph VM[VirtualBox - DietPi]
        D[Servidor SSH - Puerto 22]

        subgraph DOCKER[Docker]
            E[n8n - Puerto 5678]
            F[(PostgreSQL - Puerto 5432)]
            E --> F
        end

        D --> E
        D --> F
    end

    C -->|SSH 2222| D
```

### Componentes en Windows

- Detector Python.
- Entorno virtual de Python.
- Modelo YOLOv8.
- Video de prueba.
- Dashboard Next.js.
- Cliente SSH.

### Componentes en DietPi

- Docker.
- PostgreSQL.
- n8n.
- Base de datos del estacionamiento.

### Configuración de red

| Servicio | Puerto |
|---|---|
| SSH Windows | 2222 |
| SSH DietPi | 22 |
| n8n | 5678 |
| PostgreSQL Docker | 5432 |
| PostgreSQL mediante túnel | 15432 |
| Detector Python | 5000 |
| Dashboard Next.js | 3000 |

La máquina virtual utiliza una configuración NAT de VirtualBox con reenvío del puerto SSH.

---

## 6. Estructura del repositorio

```text
IOT_INCADE_2026/
├── MATERIAL/
│   ├── estacionamiento.mp4
│   └── lugares.csv
├── n8n/
│   ├── garate-iot.json
│   └── detector_en_vivo.json
├── frontend/
│   ├── package.json
│   └── .env.example
├── salida/
├── db.sql
├── detector_en_vivo.py
├── probar_detector.py
├── .gitignore
└── README.md
```

### Archivos principales

- `detector_en_vivo.py`: procesamiento de video, detección de ocupación, comunicación HTTP y transmisión MJPEG.
- `probar_detector.py`: pruebas del detector.
- `db.sql`: creación del esquema y datos iniciales.
- `lugares.csv`: definición de las coordenadas de las plazas.
- `garate-iot.json`: workflow de registro de ocupación.
- `detector_en_vivo.json`: workflow de reinicio de datos.
- `frontend/`: aplicación web de monitoreo.

---

## 7. Instalación inicial

### 7.1. Requisitos previos

- Windows.
- Git.
- Python 3.13.
- Node.js y npm compatibles con el frontend.
- VirtualBox.
- Máquina virtual DietPi.
- Docker.
- PostgreSQL 16.
- n8n.

La instalación documentada reutiliza contenedores PostgreSQL y n8n previamente configurados en DietPi.

La creación automatizada de toda la infraestructura desde cero queda pendiente.

### 7.2. Clonar el repositorio

```bash
git clone <URL_DEL_REPOSITORIO>
cd IOT_INCADE_2026
```

### 7.3. Configurar VirtualBox

Iniciar la máquina virtual DietPi.

Configurar el adaptador de red en modo NAT con la siguiente regla de reenvío:

| Campo | Valor |
|---|---|
| Nombre | SSH |
| Protocolo | TCP |
| IP anfitrión | 127.0.0.1 |
| Puerto anfitrión | 2222 |
| Puerto invitado | 22 |

La IP interna utilizada durante las pruebas fue `10.0.2.15`.

### 7.4. Conectarse a DietPi

Desde PowerShell:

```powershell
ssh root@127.0.0.1 -p 2222
```

Verificar los contenedores:

```bash
docker ps -a
```

Contenedores utilizados:

- `postgres_db`
- `n8n-docker-n8n-1`
- `n8n-docker-postgres-1`

El último corresponde a la base de datos interna de n8n y no almacena los datos del estacionamiento.

### 7.5. Configurar la red Docker

Verificar las redes disponibles:

```bash
docker network ls
```

Conectar PostgreSQL a la red utilizada por n8n, si todavía no pertenece a ella:

```bash
docker network connect n8n-docker_default postgres_db
```

Verificar la conexión:

```bash
docker network inspect n8n-docker_default
```

Esta configuración permite que n8n se comunique con PostgreSQL mediante el nombre del contenedor.

Se conserva la red original de PostgreSQL para evitar afectar otros servicios.

Si se recrea el contenedor, puede ser necesario configurar nuevamente esta conexión.

### 7.6. Crear el túnel SSH

Desde una terminal independiente de PowerShell:

```powershell
ssh -N -L 5678:127.0.0.1:5678 -L 15432:127.0.0.1:5432 -p 2222 root@127.0.0.1
```

Mantener esta terminal abierta durante la ejecución del proyecto.

Servicios accesibles desde Windows:

- n8n: http://localhost:5678
- PostgreSQL: localhost:15432

---

## 8. Configuración de PostgreSQL

### 8.1. Crear la base de datos

Desde DietPi:

```bash
docker exec -it postgres_db psql -U admin -d postgres -c "CREATE DATABASE estacionamiento;"
```

### 8.2. Importar el esquema

Desde PowerShell, ubicado en la raíz del proyecto:

```powershell
Get-Content .\db.sql -Encoding UTF8 | Select-Object -Skip 5 | ssh -p 2222 root@127.0.0.1 "docker exec -i postgres_db psql -v ON_ERROR_STOP=1 -U admin -d estacionamiento"
```

Se omiten las primeras cinco líneas del script porque la base de datos se creó previamente.

Verificar el contenido de `db.sql` antes de utilizar este procedimiento si el archivo fue modificado.

La inicialización debe realizarse una sola vez. No ejecutar nuevamente el esquema sobre una base existente sin revisar sus datos.

### 8.3. Modelo de datos

| Tabla | Responsabilidad |
|---|---|
| garage | Información del estacionamiento |
| lugar | Estado y configuración de las plazas |
| evento | Historial de entradas y salidas |
| alerta | Almacenamiento de alertas |
| config | Configuraciones del sistema |

Vista disponible:

- `estado_garage`

El esquema registra inicialmente:

- 33 plazas totales.
- 14 plazas activas.
- 19 plazas inactivas.

Plazas activas:

- A2, A3, A4, A5, A6, A7 y A8.
- B1, B2, B3, B4, B5, B6 y B7.

### 8.4. Verificar la base de datos

```bash
docker exec -it postgres_db psql -U admin -d estacionamiento
```

Dentro de PostgreSQL:

```sql
\dt

SELECT * FROM estado_garage;

SELECT * FROM lugar;

SELECT * FROM evento;
```

Salir mediante:

```sql
\q
```

---

## 9. Configuración de n8n

Acceder desde Windows:

http://localhost:5678

### 9.1. Importar el workflow

1. Iniciar sesión en n8n.
2. Importar el archivo `n8n/garate-iot.json`.
3. Configurar la credencial PostgreSQL.
4. Asociar la credencial al nodo Execute Query.
5. Guardar y publicar el workflow.

Nombre utilizado:

`IoT - Registro de ocupación`

### 9.2. Credenciales PostgreSQL

| Campo | Valor |
|---|---|
| Host | postgres_db |
| Puerto | 5432 |
| Database | estacionamiento |
| User | admin |
| Password | Contraseña configurada localmente |
| SSL | Deshabilitado en el entorno de desarrollo |

No almacenar contraseñas reales en el repositorio.

### 9.3. Webhook de producción

Método HTTP: `POST`

```text
http://localhost:5678/webhook/garage-iot
```

Ejemplo de datos:

```json
{
  "lugar": "A2",
  "ocupado": true,
  "ts": "2026-12-07T12:00:00"
}
```

El workflow actualiza la plaza y registra un evento cuando se produce un cambio de estado.

Si recibe consecutivamente el mismo estado, no genera un nuevo evento.

### 9.4. Webhook de prueba

n8n proporciona una URL de prueba mediante `/webhook-test/`.

Esta requiere que el workflow esté escuchando eventos de prueba.

Para la ejecución normal se utiliza `/webhook/`, con el workflow publicado.

Una respuesta HTTP exitosa no garantiza por sí sola la persistencia de los datos. Para comprobarla se debe revisar la ejecución del workflow y PostgreSQL.

### 9.5. Workflow de reinicio

El archivo `n8n/detector_en_vivo.json` corresponde al flujo de reinicio de datos.

No utilizarlo durante la ejecución habitual, dado que puede eliminar el historial de eventos.

---

## 10. Configuración del detector Python

Ejecutar los siguientes comandos desde PowerShell, ubicado en la raíz del repositorio.

### 10.1. Crear el entorno virtual

```powershell
py -3.13 -m venv .venv
```

### 10.2. Activar el entorno virtual

```powershell
.\.venv\Scripts\Activate.ps1
```

### 10.3. Instalar dependencias

```powershell
python -m pip install --upgrade pip

python -m pip install "ultralytics==8.4.228" "opencv-python==5.1.0.95"
```

Durante las pruebas se utilizó procesamiento mediante CPU.

El modelo utilizado es `yolov8n.pt`. Ultralytics puede descargarlo automáticamente si no está disponible localmente.

### 10.4. Ejecutar el detector

```powershell
python .\detector_en_vivo.py `
  --video .\MATERIAL\estacionamiento.mp4 `
  --lugares .\MATERIAL\lugares.csv `
  --modelo .\yolov8n.pt `
  --webhook "http://localhost:5678/webhook/garage-iot" `
  --host "127.0.0.1" `
  --puerto 5000
```

### 10.5. Modos de reproducción

**Reproducción continua:**

El video se reproduce nuevamente al finalizar.

Es el modo recomendado para la demostración del sistema.

**Reproducción única:**

Agregar el argumento:

```text
--sin-bucle
```

Este modo procesa el video una sola vez.

Las reproducciones sucesivas pueden generar nuevos eventos simulados y afectar las estadísticas históricas.

No utilizar `--reset-webhook` durante la ejecución habitual.

### 10.6. Endpoints disponibles

| Endpoint | Función |
|---|---|
| http://localhost:5000/video | Video procesado mediante MJPEG |
| http://localhost:5000/estado | Estado del detector en formato JSON |

---

## 11. Configuración del frontend

Desde PowerShell:

```powershell
cd frontend
```

Crear el archivo de configuración local:

```powershell
Copy-Item .env.example .env.local
```

Configurar `.env.local`:

```dotenv
DATABASE_URL=postgres://admin:TU_PASSWORD@127.0.0.1:15432/estacionamiento
NEXT_PUBLIC_STREAM_URL=http://localhost:5000/video
```

Reemplazar `TU_PASSWORD` por la contraseña local de PostgreSQL.

Si la contraseña contiene caracteres especiales, codificarlos correctamente para su uso en una URL.

No subir `.env.local` al repositorio.

Instalar las dependencias:

```powershell
npm install
```

Ejecutar el servidor de desarrollo:

```powershell
npm run dev
```

Acceder al dashboard:

http://localhost:3000

### Funcionalidades disponibles

- Total de plazas activas.
- Plazas ocupadas.
- Plazas disponibles.
- Porcentaje de ocupación.
- Plano de ocupación.
- Historial de movimientos.
- Gráfico de movimientos por hora.
- Video procesado mediante YOLOv8.

---

## 12. Ejecución cotidiana

Después de apagar o reiniciar la computadora, no es necesario reinstalar el proyecto.

### Paso 1. Iniciar DietPi

Encender la máquina virtual desde VirtualBox.

### Paso 2. Verificar los contenedores

Desde PowerShell:

```powershell
ssh root@127.0.0.1 -p 2222
```

Desde DietPi:

```bash
docker ps -a
```

Si alguno de los servicios requeridos está detenido, iniciarlo:

```bash
docker start postgres_db
docker start n8n-docker-postgres-1
docker start n8n-docker-n8n-1
```

### Paso 3. Abrir el túnel SSH

En otra terminal PowerShell:

```powershell
ssh -N -L 5678:127.0.0.1:5678 -L 15432:127.0.0.1:5432 -p 2222 root@127.0.0.1
```

Mantener la terminal abierta.

### Paso 4. Verificar n8n

Acceder a:

http://localhost:5678

Comprobar que el workflow de registro de ocupación esté publicado.

### Paso 5. Iniciar Python

Desde la raíz del proyecto:

```powershell
.\.venv\Scripts\Activate.ps1

python .\detector_en_vivo.py `
  --video .\MATERIAL\estacionamiento.mp4 `
  --lugares .\MATERIAL\lugares.csv `
  --modelo .\yolov8n.pt `
  --webhook "http://localhost:5678/webhook/garage-iot" `
  --host "127.0.0.1" `
  --puerto 5000
```

### Paso 6. Iniciar Next.js

En otra terminal:

```powershell
cd frontend
npm run dev
```

### Paso 7. Acceder al sistema

http://localhost:3000

Mantener abiertas las terminales del túnel SSH, detector Python y servidor Next.js.

---

## 13. Pruebas funcionales

| Prueba | Resultado |
|---|---|
| Conexión SSH con DietPi | PASS |
| Conexión n8n con PostgreSQL | PASS |
| Persistencia de datos | PASS |
| Comunicación mediante webhook HTTP | PASS |
| Registro de entrada | PASS |
| Registro de salida | PASS |
| Prevención de eventos duplicados ante estados consecutivos iguales | PASS |
| Ejecución automática del workflow | PASS |
| Carga del modelo YOLOv8 | PASS |
| Procesamiento de video | PASS |
| Monitoreo de las 14 plazas activas | PASS |
| Consistencia entre Python y PostgreSQL | PASS |
| Visualización de indicadores | PASS |
| Visualización del plano de ocupación | PASS |
| Codificación de imágenes JPEG | PASS |
| Visualización MJPEG en Next.js | PASS |
| Retransmisión del último cuadro después de finalizar el video | Pendiente de validación específica |
| Generación automática de alertas | Pendiente |

### Resultados obtenidos

En una de las muestras verificadas se obtuvieron los siguientes valores:

| Indicador | Resultado |
|---|---|
| Plazas activas | 14 |
| Plazas ocupadas | 6 |
| Plazas disponibles | 8 |
| Porcentaje de ocupación | 43 % |
| Consistencia Python/PostgreSQL | 14 de 14 estados coincidentes |

La consistencia entre componentes no representa una medición de la precisión estadística del modelo de inteligencia artificial.

---

## 14. Correcciones implementadas

### Visualización del stream MJPEG

Durante la integración se identificó que el dashboard no mostraba correctamente la imagen del detector cuando el video había finalizado.

El servidor MJPEG enviaba una imagen y esperaba que se generara un nuevo cuadro.

Se modificó la condición de retransmisión en `detector_en_vivo.py`.

Condición anterior:

```python
if comp.jpeg is None or comp.version == version:
```

Condición corregida:

```python
if comp.jpeg is None:
```

La modificación permite retransmitir el último JPEG disponible cuando no existen cuadros nuevos, utilizando el tiempo de espera configurado.

Se validó la sintaxis del archivo Python y posteriormente se comprobó la visualización de la cámara integrada en Next.js.

La validación específica de la retransmisión después de finalizar el video y la ausencia de eventos adicionales durante esa retransmisión quedan pendientes.

---

## 15. Resolución de problemas

### No se puede acceder a n8n

Verificar:

- Máquina virtual encendida.
- Contenedor n8n iniciado.
- Túnel SSH activo.
- Puerto local 5678 disponible.

### n8n no puede conectarse a PostgreSQL

Verificar:

- Contenedor postgres_db iniciado.
- Red Docker compartida.
- Credenciales correctas.
- Base de datos estacionamiento creada.

### El dashboard no muestra datos

Verificar:

- PostgreSQL activo.
- Túnel SSH en el puerto 15432.
- Configuración de DATABASE_URL.
- Servidor Next.js iniciado.

### El detector no registra eventos

Verificar:

- Workflow n8n publicado.
- URL del webhook correcta.
- Credencial PostgreSQL configurada.
- Historial de ejecuciones de n8n.

### La cámara no se visualiza

Verificar:

- Detector Python iniciado.
- Endpoint http://localhost:5000/video.
- Variable NEXT_PUBLIC_STREAM_URL.
- Actualizar el navegador.

### Git no está disponible en PowerShell

En el entorno de desarrollo se utilizó Git desde WSL.

Ingresar mediante:

```powershell
wsl
```

Acceder al repositorio:

```bash
cd "/mnt/c/Users/usuario/Desktop/proyecto IOT/IOT_INCADE_2026"
```

Verificar:

```bash
git status
```

---

## 16. Seguridad y mantenimiento

- No publicar contraseñas ni tokens.
- Mantener los archivos de entorno fuera del repositorio.
- Utilizar `.env.example` como plantilla de configuración.
- Excluir dependencias y entornos virtuales.
- Excluir archivos temporales y bytecode Python.
- No ejecutar workflows destructivos sin autorización.
- No exponer directamente los servicios de desarrollo a Internet.
- Revisar las dependencias antes de un despliegue productivo.
- Realizar copias de seguridad de la base de datos.

El archivo `.gitignore` de la raíz protege los principales archivos generados durante el desarrollo.

---

## 17. Limitaciones y mejoras futuras

El proyecto corresponde a un MVP funcional de carácter académico.

Aspectos pendientes:

- Implementar la generación automática de alertas.
- Unificar los criterios de alertas entre PostgreSQL, n8n y frontend.
- Integrar cámaras físicas.
- Evaluar la precisión del modelo de detección.
- Incorporar autenticación de los webhooks.
- Automatizar el despliegue de la infraestructura.
- Incorporar pruebas automatizadas.
- Resolver inconsistencias entre fechas simuladas y fechas reales de prueba.
- Revisar las vulnerabilidades de dependencias npm detectadas durante la instalación: una baja y una alta.
- Validar completamente la retransmisión MJPEG al finalizar el video.

---

## 18. Cumplimiento académico

| Requisito | Implementación | Estado |
|---|---|---|
| Problema a resolver | Disponibilidad de estacionamiento | Cumplido |
| Automatización | n8n | Cumplido |
| Base de datos | PostgreSQL | Cumplido |
| Protocolo de comunicación | HTTP | Cumplido |
| Dispositivos o datos simulados | Video MP4 y Python | Cumplido |
| Visualización | Dashboard Next.js | Cumplido |

El proyecto integra los componentes obligatorios y opcionales mediante una solución IoT funcional basada en visión por computadora.

---

## Autora

Fiorela Cristaldo
