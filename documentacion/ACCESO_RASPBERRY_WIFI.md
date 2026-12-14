# Acceso a la Raspberry desde otra ubicación

Para el procedimiento actualizado de la Raspberry reinstalada y la instalación del banco, consulta la [guía de conexión e instalación](GUIA_RASPBERRY_HARDWARE.md). La salida de `sudo netplan get` mencionada abajo puede incluir contraseñas: no la compartas.

La conexión utilizada fue SSH dentro de una red local. Para repetirla en otro lugar, la Raspberry y la laptop deben poder comunicarse dentro de la misma red: por ejemplo, Raspberry por Ethernet al router y laptop por Wi-Fi al mismo router, o ambas por Wi-Fi. No es necesario que ambas utilicen Wi-Fi. La dirección IP puede cambiar en cada red.

La Raspberry no conoce automáticamente las contraseñas de redes nuevas. Para usar Wi-Fi hay que configurar previamente cada red o tener monitor y teclado para configurarla allí. Una alternativa práctica es preparar antes un punto de acceso de un teléfono con nombre y contraseña conocidos, y conectar tanto la Raspberry como la laptop a él. Algunos puntos de acceso o redes de invitados aíslan los dispositivos y no permiten SSH entre ellos; probar el montaje antes de entregarlo.

## Preparación antes del traslado

1. Anotar para el equipo el usuario de la Raspberry (`robot_proy`) y entregar la contraseña de forma privada. Compartir nombre y contraseña del punto de acceso solo con quienes corresponda. No escribir contraseñas en este repositorio ni pegarlas en el chat.
2. Con la Raspberry todavía accesible por SSH, comprobar cómo se llama la interfaz inalámbrica y qué la administra:

   ```bash
   ip -br link
   ip -br addr
   command -v nmcli && nmcli device status
   ls -l /etc/netplan/
   sudo netplan get
   ```

   El nombre suele ser `wlan0`, pero hay que confirmarlo. Si Netplan muestra contraseñas, no compartir esa salida. Anotar si NetworkManager muestra la interfaz como gestionada, o si aparece como `unmanaged`. Conservar acceso por Ethernet o un monitor y teclado al cambiar red. No eliminar la configuración existente.
3. Si NetworkManager administra el Wi-Fi, una opción es ejecutar `sudo nmtui`, elegir **Activate a connection**, seleccionar el punto de acceso y escribir la contraseña directamente en el diálogo. Verificar que reconecta tras apagar y encender. Si la interfaz aparece como `unmanaged`, `nmtui` no es la solución: revisar el archivo de Netplan y su renderer antes de cambiarlo.
4. Si se usa Netplan con `networkd`, un responsable debe agregar la red a la configuración Wi-Fi existente, respetando el nombre real de la interfaz y sin duplicar ni borrar la configuración de Ethernet. Ejemplo de estructura para una red WPA personal:

   ```yaml
   network:
     version: 2
     wifis:
       wlan0:
         dhcp4: true
         access-points:
           "NOMBRE_DE_RED":
             password: "CONTRASENA_DE_RED"
   ```

   Es un ejemplo, no un archivo que deba sobrescribir la configuración actual. La red real y la contraseña se introducen localmente en el editor, no en este documento. Se requiere el soporte de Wi-Fi correspondiente en Ubuntu. Restringir los permisos del archivo con `sudo chmod 600 /etc/netplan/NOMBRE_DEL_ARCHIVO.yaml`, verificar sintaxis con `sudo netplan generate` y aplicar con `sudo netplan try`, aceptando la configuración solo después de comprobar la conectividad. Antes de editar, revisar los archivos que ya definen esa interfaz y conservar el acceso local o Ethernet. Véanse [ejemplos oficiales de Netplan](https://canonical-netplan.readthedocs-hosted.com/en/stable/examples/) y [documentación de redes de Ubuntu Server](https://ubuntu.com/server/docs/how-to/networking/).

## En el lugar de trabajo

1. Encender el router o punto de acceso preparado y la Raspberry; conectar la laptop a la misma red. Para Ethernet, conectar la Raspberry al router con cable.
2. Consultar la IP de la Raspberry en la lista de clientes del router o del punto de acceso. Con monitor y teclado en la Raspberry, `hostname -I` o `ip -br addr` muestra las direcciones; elegir la de la interfaz conectada a esa red. No asumir que será la dirección del router de Royer.
3. Desde la laptop ejecutar en PowerShell o Ubuntu:

   ```bash
   ssh robot_proy@IP_DE_LA_RASPBERRY
   ```

   Sustituir `IP_DE_LA_RASPBERRY`. El primer acceso puede solicitar verificar la huella SSH: confirmarla por un canal confiable con quien preparó el equipo. Si no conecta, comprobar la IP, que ambas máquinas estén en la misma red, la posible separación de clientes y que SSH esté activo en la Raspberry. Una red que no responde no demuestra que la tarjeta esté dañada.
4. El SSH de terminal no abre por sí mismo el panel PyQt5. Para mostrarlo en la laptop se necesita reenvío X11 funcional y un servidor de pantalla compatible, o ejecutar el panel en un monitor conectado a la Raspberry. Probar este paso con la laptop concreta antes del traslado.

El acceso descrito es **local**, no habilita control desde cualquier red de Internet. Para acceso desde otro lugar geográfico se necesita una solución adicional, como una VPN, configurada y autorizada por el equipo; no abrir SSH directamente a Internet como atajo.
