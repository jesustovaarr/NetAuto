<p align="center">
  <img src="docs/images/tovarp-pixel-logo.png" alt="TovARP, router en pixel art" width="360">
</p>

<h1 align="center">Automatización de red, desde un solo panel</h1>

<p align="center">
  Dashboard en Streamlit para consultar, configurar y monitorear routers Cisco IOS XE.
</p>

<p align="center"><strong>Python · Streamlit · Netmiko · SSH</strong></p>

---

> **Entorno recomendado:** sandbox Cisco DevNet **On demand**. TovARP puede enviar cambios reales al router; los sandboxes Always On son compartidos.

## Qué puedes hacer

|Función | Qué muestra o genera |
|---|---|
| **Consultar estado** | Modelo, versión IOS XE, uptime, interfaces y rutas |
| **Aplicar configuración** | Envía comandos IOS XE y guarda un reporte de validación |
| **Detectar cambios** | Compara snapshots de interfaces, rutas, OSPF y ACL |
| **Recolectar por consola** | Genera un reporte del equipo y sus vecinos CDP |

## Una vista del dashboard

La consulta en vivo se verificó con un Cisco C8000V e IOS XE 17.12.02. Se detectaron 7 interfaces y 4 rutas.

![Estado de un Cisco C8000V en TovARP](docs/images/estado-dispositivo.png)


## Inicio rápido

### I. Instala dependencias

Requiere Python 3 y acceso SSH al router. Instala primero el soporte de entornos virtuales:

```bash
sudo apt update
sudo apt install python3-venv
```

Si `python3 -m venv` indica que falta un paquete versionado, instala el que sugiera el sistema, por ejemplo `python3.14-venv`.

Clona el proyecto, crea un entorno virtual e instala los paquetes:

```bash
git clone <URL_DEL_REPOSITORIO>
cd TovARP
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

### II. Configura el router

Crea tu archivo local a partir de la plantilla:

```bash
cp config/device_example.yaml config/device.yaml
```

Completa `config/device.yaml` con **las credenciales SSH del router**:

```yaml
device:
  host: "IP_O_HOST_DEL_ROUTER"
  username: "USUARIO_SSH"
  password: "CONTRASEÑA_SSH"
  device_type: "cisco_xe"
  port: 22

monitor:
  intervalo_segundos: 30
```

`config/device.yaml` está excluido de Git. Conserva las credenciales solo en tu copia local.

### III. Conecta la VPN si el sandbox la necesita

En un sandbox privado On demand, conecta la VPN **en la misma computadora** donde ejecutarás Streamlit. Puedes usar OpenConnect con el endpoint y el usuario VPN indicados en la reserva:

```bash
sudo openconnect VPN_ENDPOINT:PUERTO --user VPN_USERNAME --no-dtls
```

OpenConnect pedirá la contraseña VPN. Mantén esa terminal abierta; pulsa `Ctrl+C` cuando quieras desconectar. Las credenciales VPN son distintas de las del router. Consulta las [instrucciones oficiales de Cisco](https://developer.cisco.com/docs/sandbox/connection/).

### IV. Arranca el dashboard

Con la VPN activa cuando sea necesaria:

```bash
streamlit run dashboard.py
```

Abre la URL local que indique Streamlit, normalmente `http://localhost:8501`. En **Estado del dispositivo**, pulsa **Actualizar** para cargar los datos.

## Aplicar configuración

La página **Aplicar configuración** acepta comandos IOS XE, uno por línea. No incluyas `enable`, `configure terminal` ni `end`; Netmiko gestiona el modo de configuración. Cada aplicación crea un reporte JSON.

![Formulario de TovARP para enviar comandos IOS XE](docs/images/aplicar-configuracion.png)

Para una prueba, puedes crear una loopback temporal:

```text
interface Loopback999
description TovARP
ip address 192.0.2.1 255.255.255.255
no shutdown
```

Al terminar, elimina esa interfaz desde la misma página:

```text
no interface Loopback999
```

Revisa siempre los comandos antes de aplicarlos. No ejecutes esta prueba en un equipo de producción.

## Monitorear cambios

Abre otra terminal en el proyecto y ejecuta:

```bash
source venv/bin/activate
python device_monitor.py
```

El monitor toma un snapshot inicial, espera `intervalo_segundos` y compara el estado actual con el anterior. Guarda un evento JSON cuando detecta cambios. Deténlo con `Ctrl+C`.

Los eventos se consultan desde **Historial de monitoreo**:

![Vista del historial de eventos detectados](docs/images/historial-monitoreo.png)

## Herramientas de consola

| Comando | Acción |
|---|---|
| `python device_collector.py` | Consulta el router, recoge vecinos CDP y genera un reporte JSON |
| `python device_monitor.py` | Compara periódicamente el estado y registra cambios |
| `python device_configurator.py` | Aplica `config/configuraciones.yaml` y guarda los resultados de validación |

`device_configurator.py` modifica el router. Revisa `config/configuraciones.yaml` y úsalo solo con un equipo de laboratorio.

## Archivos del proyecto

```text
.
├── config/
│   ├── configuraciones.yaml   # Configuración IOS XE
│   └── device_example.yaml    # Plantilla de conexión
├── dashboard.py               # Dashboard Streamlit
├── device_collector.py        # Recolección de información y CDP
├── device_configurator.py     # Aplicación y validación de cambios
├── device_monitor.py          # Monitoreo y comparación de snapshots
├── docs/images/               # Recursos del README
└── reports/                   # Reportes JSON
```

## Recomendaciones

- La VPN debe estar activa desde el equipo donde se ejecuta TovARP para llegar a direcciones privadas del sandbox.
- Los sandboxes Always On son compartidos: úsalos para consultas de lectura, no para aplicar configuración.
- Los sandboxes On demand son privados durante la reserva y se eliminan al terminarla; exporta lo que quieras conservar.
