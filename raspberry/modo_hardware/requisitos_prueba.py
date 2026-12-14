"""Revisión informativa de datos pendientes. Nunca autoriza ni envía movimiento."""
import math

RUEDAS = {"Rueda DI": "DI", "Rueda TI": "TI", "Rueda DD": "DD", "Rueda TD": "TD"}
ARTICULACIONES = {"Servo q1", "Servo q2", "Servo q3", "Servo q4", "Garra"}


def _positivo(valor):
    return (isinstance(valor, (int, float)) and not isinstance(valor, bool)
            and math.isfinite(valor) and valor > 0)


def _no_negativo(valor):
    return (isinstance(valor, (int, float)) and not isinstance(valor, bool)
            and math.isfinite(valor) and valor >= 0)


def pendientes(actuador, datos):
    """Enumera campos de la plantilla; una lista vacía no concede autorización."""
    if not isinstance(datos, dict):
        return ["plantilla de datos no disponible"]
    placa = datos.get("placa") if isinstance(datos.get("placa"), dict) else {}
    seguridad = datos.get("seguridad") if isinstance(datos.get("seguridad"), dict) else {}
    base = datos.get("base") if isinstance(datos.get("base"), dict) else {}
    brazo = datos.get("brazo") if isinstance(datos.get("brazo"), dict) else {}
    falta = []
    if placa.get("variante_y_pines_verificados") is not True:
        falta.append("variante de placa y pines verificados")
    if seguridad.get("parada_fisica_cableado_y_efecto_verificados") is not True:
        falta.append("parada física y efecto comprobados")
    if seguridad.get("niveles_arranque_verificados") is not True:
        falta.append("niveles eléctricos durante arranque y fallo comprobados")
    if actuador in RUEDAS:
        if not isinstance(base.get("driver_modelo_confirmado"), str) or not base["driver_modelo_confirmado"].strip():
            falta.append("modelo y cableado de driver confirmados")
        for clave, descripcion in (("radio_efectivo_m", "radio efectivo"),
                                    ("cuentas_cuadratura_x4_por_vuelta_rueda", "cuentas por vuelta de rueda"),
                                    ("periodo_control_s", "periodo de control"),
                                    ("limite_velocidad_rad_s", "límite de velocidad")):
            if not _positivo(base.get(clave)):
                falta.append(descripcion)
        ruedas = base.get("ruedas") if isinstance(base.get("ruedas"), dict) else {}
        rueda = ruedas.get(RUEDAS[actuador]) if isinstance(ruedas.get(RUEDAS[actuador]), dict) else {}
        if type(rueda.get("signo_encoder")) is not int or rueda["signo_encoder"] not in (-1, 1):
            falta.append("signo de encoder")
        if not _no_negativo(rueda.get("kp")) or not _no_negativo(rueda.get("ki")):
            falta.append("ganancias PI")
    elif actuador in ARTICULACIONES:
        if brazo.get("canales_pca_y_limites_confirmados") is not True:
            falta.append("canales PCA9685 y límites calibrados por actuador")
        if brazo.get("comportamiento_fallo_verificado") is not True:
            falta.append("comportamiento del brazo y garra ante pérdida de enlace y potencia")
    else:
        falta.append("actuador desconocido")
    falta.append("protocolo y firmware de actuación pendientes de integrar y validar")
    return falta
