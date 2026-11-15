import glob
import json
import os
from datetime import datetime

import streamlit as st
import yaml
from netmiko import ConnectHandler, NetmikoAuthenticationException, NetmikoTimeoutException

from device_collector import obtener_version, obtener_interfaces, obtener_rutas
from device_configurator import verificar_cambios, generar_reporte

# config pagina
st.set_page_config(page_title="TovARP Dashboard", layout="wide")

# concetar con credenciales
def conectar_dispositivo():
    with open("config/device.yaml", "r", encoding="utf-8") as f:
        device_config = yaml.safe_load(f)["device"]
    conexion = ConnectHandler(**device_config)
    return conexion, device_config


# log mas reciente
def obtener_ultimo_log_monitor():
    archivos = glob.glob("reports/monitor_log_*.json")
    if not archivos:
        return None
    archivo_reciente = max(archivos, key=os.path.getmtime)
    with open(archivo_reciente, "r", encoding="utf-8") as f:
        return archivo_reciente, json.load(f)


# menu sidebar
st.sidebar.title("TovARP")
st.sidebar.caption("Sistema de automatización de red")
pagina = st.sidebar.radio("Navegación", ["Estado del dispositivo", "Aplicar configuración", "Historial de monitoreo"])

# pagina del estado del disp
if pagina == "Estado del dispositivo":
    st.title("TovARP")
    st.subheader("Estado del Dispositivo")

    if st.button("Actualizar"):
        st.session_state["actualizar_estado"] = True

    if st.session_state.get("actualizar_estado"):
        with st.spinner("Conectando al dispositivo..."):
            try:
                conexion, device_config = conectar_dispositivo()
                version_info = obtener_version(conexion)
                interfaces = obtener_interfaces(conexion)
                rutas = obtener_rutas(conexion)
                conexion.disconnect()

                st.session_state["version_info"] = version_info
                st.session_state["interfaces"] = interfaces
                st.session_state["rutas"] = rutas
                st.session_state["host"] = device_config["host"]

            except NetmikoAuthenticationException:
                st.error("Fallo de autenticación. Verifica las credenciales en config/device.yaml")
            except NetmikoTimeoutException:
                st.error("Tiempo de espera agotado. El Sandbox podría estar apagado.")
            except Exception as e:
                st.error(f"Error inesperado: {e}")

    if "version_info" in st.session_state:
        info = st.session_state["version_info"]

        st.subheader(f" Host: {st.session_state['host']}")
        col1, col2, col3 = st.columns(3)
        col1.metric("Modelo", info["modelo"])
        col2.metric("IOS XE", info["version_ios"])
        col3.metric("Uptime", info["uptime"])

        st.divider()

        st.subheader("Interfaces")
        for iface in st.session_state["interfaces"]:
            estado_ok = iface["estado"] == "up" and iface["protocolo"] == "up"
            badge = ":green[ACTIVA]" if estado_ok else ":red[INACTIVA]"
            c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
            c1.write(f"**{iface['interfaz']}**")
            c2.write(iface["ip"])
            c3.write(badge)
            c4.caption(f"{iface['estado']}/{iface['protocolo']}")

        st.divider()

        st.subheader("Rutas activas")
        for ruta in st.session_state["rutas"]:
            st.write(f"**[{ruta['tipo']}]** {ruta['red']} {ruta['detalle']}")
    else:
        st.info("Presiona **Actualizar** para conectarte al dispositivo y ver su estado.")


# pagina de config
elif pagina == "Aplicar configuración":
    st.title("TovARP")
    st.subheader("Aplicar Configuración")
    st.caption("Escribe los comandos tal como los escribirias dentro del modo de configuración.")
    st.caption("No es necesario escribir 'enable', 'configure terminal' ni 'end'. El sistema los maneja automáticamente.")

    texto_comandos = st.text_area("Comandos IOS XE", value="", height=300, placeholder="Escribe aquí tus comandos, uno por línea...")

    # guia
    with st.expander("Ayuda: Estructura de los comandos"):
        st.markdown("**Hostname**")
        st.code("hostname NOMBRE", language="text")

        st.markdown("**Interfaz Loopback**")
        st.code("""interface LoopbackNUM
description TEXTO
ip address IP MASCARA
no shutdown""", language="text")

        st.markdown("**Interfaz física**")
        st.code("""interface NOMBRE_INTERFAZ
description TEXTO
ip address IP MASCARA
no shutdown""", language="text")

        st.markdown("**Ruta estática**")
        st.code("ip route RED MASCARA SIGUIENTE_SALTO", language="text")

        st.markdown("**ACL**")
        st.code("""access-list NUMERO permit ip host IP any
access-list NUMERO deny ip any any""", language="text")

        st.markdown("**OSPF**")
        st.code("""router ospf PROCESO
router-id IP
network RED WILDCARD area AREA""", language="text")

    comandos_ios = [linea.strip() for linea in texto_comandos.splitlines() if linea.strip()]

    if st.button("Aplicar configuración al dispositivo"):
        if not comandos_ios:
            st.warning("Escribe al menos un comando antes de aplicar.")
        else:
            with st.spinner("Aplicando configuración..."):
                try:
                    conexion, device_config = conectar_dispositivo()
                    conexion.send_config_set(comandos_ios)
                    resultados = verificar_cambios(conexion)
                    conexion.disconnect()

                    # reporte JSON
                    datos_reporte = {
                        "dispositivo": device_config["host"],
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "comandos_aplicados": comandos_ios,
                        "estado_final": resultados
                    }
                    archivo_generado = generar_reporte(datos_reporte)

                    st.success("Configuración aplicada correctamente.")
                    st.caption(f"Reporte guardado en: {archivo_generado}")

                except NetmikoAuthenticationException:
                    st.error("Fallo de autenticación. Verifica las credenciales.")
                except NetmikoTimeoutException:
                    st.error("Tiempo de espera agotado. El Sandbox podría estar apagado.")
                except Exception as e:
                    st.error(f"Error inesperado: {e}")


# pagina de monitoreo
elif pagina == "Historial de monitoreo":
    st.title("TovARP")
    st.subheader("Historial de Monitoreo")

    resultado = obtener_ultimo_log_monitor()

    if resultado is None:
        st.info("Aún no hay ningún log de monitoreo.")
    else:
        archivo, eventos = resultado
        st.caption(f"Mostrando logs del sistema: ")

        if not eventos:
            st.success("No se detectaron cambios en esta sesión de monitoreo.")
        else:
            for evento in reversed(eventos):
                with st.expander(f" {evento['timestamp']}  {len(evento['cambios'])} cambio(s)"):
                    for cambio in evento["cambios"]:
                        st.write(f"• {cambio}")