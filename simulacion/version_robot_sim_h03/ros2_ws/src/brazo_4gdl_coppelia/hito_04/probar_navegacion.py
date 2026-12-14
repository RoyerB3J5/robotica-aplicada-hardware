#!/usr/bin/env python3
"""Prueba integrada del recorrido, parada y telemetría detenida en CoppeliaSim."""
import csv
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.environ["COPPELIASIM_DIR"],
                                "programming/zmqRemoteApi/clients/python/src"))
from coppeliasim_zmqremoteapi_client import RemoteAPIClient
import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from std_msgs.msg import String


class Verificador(Node):
    def __init__(self):
        super().__init__("ra_verificar_navegacion_h03")
        self.nav_pub = self.create_publisher(String, "/ra_sim/navegacion_cmd", 10)
        self.qpub = [self.create_publisher(String, f"/ra_sim/q{i}_cmd", 10)
                     for i in range(1, 5)]
        self.grip_pub = self.create_publisher(String, "/ra_sim/garra_cmd", 10)
        self.take_pub = self.create_publisher(String, "/ra_sim/toma_cmd", 10)
        self.transfer_pub = self.create_publisher(String, "/ra_sim/tubo_movimiento_cmd", 10)
        self.create_subscription(String, "/ra_sim/navegacion_estado", self.on_nav, 10)
        self.create_subscription(String, "/ra_sim/q1_estado", lambda m: self.on_joint(0, m), 10)
        self.create_subscription(String, "/ra_sim/q2_estado", lambda m: self.on_joint(1, m), 10)
        self.create_subscription(String, "/ra_sim/q3_estado", lambda m: self.on_joint(2, m), 10)
        self.create_subscription(String, "/ra_sim/q4_estado", lambda m: self.on_joint(3, m), 10)
        self.create_subscription(String, "/ra_sim/garra_estado", self.on_grip, 10)
        self.create_subscription(String, "/ra_sim/toma_estado", self.on_take, 10)
        self.create_subscription(String, "/ra_sim/tubo_movimiento_estado", self.on_transfer, 10)
        self.create_subscription(String, "/ra_sim/tubo_pose", self.on_tube, 10)
        self.create_subscription(Odometry, "/ra_sim/odom", self.on_odom, 10)
        self.nav = None
        self.joints = [None] * 4
        self.grip = self.take = self.transfer = self.tube = self.odom = None
        self.rows = []

    def on_nav(self, msg):
        self.nav = msg.data.split(",")
        self.rows.append((time.monotonic(), *self.nav))

    def on_joint(self, idx, msg):
        try:
            vals = [float(v) for v in msg.data.split(",")]
            if len(vals) == 5:
                self.joints[idx] = vals[2:]
        except ValueError:
            pass

    def on_grip(self, msg):
        self.grip = msg.data.split(",")

    def on_take(self, msg):
        self.take = msg.data.split(",")

    def on_transfer(self, msg):
        self.transfer = msg.data.split(",")

    def on_tube(self, msg):
        try:
            self.tube = [float(v) for v in msg.data.split(",")[2:]]
        except ValueError:
            pass

    def on_odom(self, msg):
        self.odom = msg

    def spin_for(self, duration):
        end = time.monotonic() + duration
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.04)

    def wait_for(self, condition, duration, description):
        end = time.monotonic() + duration
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.04)
            if condition():
                print(f"OK {description}", flush=True)
                return
        raise RuntimeError(f"timeout: {description}; estado_nav={self.nav}; "
                           f"pinza={self.grip}; toma={self.take}; transferencia={self.transfer}")

    @staticmethod
    def publish(pub, value):
        pub.publish(String(data=value))

    def command(self, action):
        self.publish(self.nav_pub, action)
        self.spin_for(0.25)

    def wait_nav(self, state, reason=None, duration=70):
        self.wait_for(lambda: self.nav is not None and self.nav[0] == state and
                      (reason is None or self.nav[1] == reason), duration,
                      f"navegación {state} {reason or ''}")

    def set_travel_posture(self):
        targets = (0.0, math.radians(35.435898), math.radians(70.361774),
                   math.radians(74.202327))
        end = time.monotonic() + 25
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.04)
            for pub, value in zip(self.qpub, targets):
                self.publish(pub, f"{value:.9f}")
            if all(q is not None and abs(q[0]-target) <= 0.03 and abs(q[1]) <= 0.05
                   for q, target in zip(self.joints, targets)):
                self.spin_for(0.35)
                if all(q is not None and abs(q[0]-target) <= 0.03 and abs(q[1]) <= 0.05
                       for q, target in zip(self.joints, targets)):
                    print("OK brazo estable en postura de viaje", flush=True)
                    return
        raise RuntimeError(f"brazo no alcanzó postura de viaje: {self.joints}")

    def prepare_tube(self):
        self.wait_for(lambda: self.grip is not None and self.take is not None and
                      self.transfer is not None and self.tube is not None,
                      30, "telemetría H03 completa")
        self.publish(self.grip_pub, "abrir")
        self.wait_for(lambda: self.grip and self.grip[3] == "abierta" and self.grip[4] == "libre",
                      15, "pinza abierta y tubo libre")
        self.publish(self.take_pub, "preparar")
        self.wait_for(lambda: self.take and self.take[2] in ("listo", "error"),
                      40, "preparación de toma concluida")
        if self.take[2] != "listo":
            raise RuntimeError(f"preparación de toma rechazada: {self.take[3]}")
        self.publish(self.grip_pub, "cerrar")
        self.wait_for(lambda: self.grip and self.grip[3] == "cerrada" and self.grip[4] == "sujeto",
                      15, "tubo sujeto por la pinza")
        z_start = self.tube[2]
        self.publish(self.transfer_pub, "elevar")
        self.wait_for(lambda: self.transfer and self.transfer[2] == "viaje",
                      30, "tubo elevado en postura de viaje")
        self.wait_for(lambda: self.tube is not None and self.tube[2] - z_start > 0.010 and
                      self.tube[3] > math.cos(math.radians(8)), 3,
                      "tubo elevado y vertical")
        print(f"OK condición previa al traslado: pinza={self.grip[3:5]}, "
              f"movimiento_tubo={self.transfer[2:]}, pose_tubo={self.tube}", flush=True)

    def wait_nav_accepted(self, goal):
        self.wait_for(lambda: self.nav is not None and
                      (self.nav[0] in ("despejar", "alinear_trayecto", "avanzar", "ajustar_pose", "llegado")
                       or self.nav[1] not in ("ninguna", "detenido_por_operador")),
                      5, f"respuesta a orden {goal} recibida")
        if self.nav[0] not in ("despejar", "alinear_trayecto", "avanzar", "ajustar_pose", "llegado"):
            raise RuntimeError(f"orden {goal} rechazada: navegacion={self.nav}; "
                               f"pinza={self.grip}; tubo={self.transfer}; pose={self.tube}")
        if self.nav[2] != goal:
            raise RuntimeError(f"el navegador no confirmó destino {goal}: {self.nav}")

    def verify_arrival(self, goal):
        goal_name = "B" if goal.startswith("B") else "A"
        end = time.monotonic() + 130
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.04)
            if self.nav is None or self.nav[2] != goal_name:
                continue
            if self.nav[0] == "error":
                raise RuntimeError(f"la navegación falló en {goal_name}: {self.nav}")
            if self.nav[0] == "llegado":
                break
        else:
            raise RuntimeError(f"timeout: parada {goal_name}; estado_nav={self.nav}")
        x, y, yaw = map(float, self.nav[3:6])
        err_p, err_yaw = map(float, self.nav[6:8])
        if err_p > 0.0201 or abs(err_yaw) > math.radians(5.1):
            raise RuntimeError(f"llegada {goal} fuera de tolerancia: {self.nav}")
        if (math.hypot(float(self.nav[10]), float(self.nav[11])) > 0.02
                or abs(float(self.nav[12])) > 0.06):
            raise RuntimeError(f"base aún en movimiento al informar llegada: {self.nav}")
        print(f"OK parada {goal}: x={x:.3f}, y={y:.3f}, yaw={math.degrees(yaw):.1f}°; "
              f"error={err_p*1000:.1f} mm/{math.degrees(err_yaw):.1f}°; "
              f"factor de simulación={self.nav[14]}", flush=True)


def main():
    rclpy.init()
    node = Verificador()
    sim = RemoteAPIClient().require("sim")
    try:
        node.wait_for(lambda: node.nav is not None and node.odom is not None and
                      all(q is not None for q in node.joints), 35,
                      "navegador y telemetría activos")
        node.set_travel_posture()
        node.command("B")
        node.wait_for(lambda: node.nav and node.nav[0] == "avanzar" and
                      float(node.nav[4]) < -0.03, 20,
                      "base en movimiento para prueba de parada")
        node.command("PARAR")
        node.wait_nav("detenido", "detenido_por_operador", 3)
        node.spin_for(0.7)
        if node.nav[0] != "detenido" or abs(float(node.nav[8])) > 1e-9 or abs(float(node.nav[9])) > 1e-9:
            raise RuntimeError(f"la parada no quedó enclavada: {node.nav}")
        print("OK parada manual; no se reanudó sola", flush=True)

        node.command("B")
        node.wait_for(lambda: node.nav and node.nav[0] in
                      ("despejar", "alinear_trayecto", "avanzar") and node.nav[2] == "B",
                      20, "base en movimiento para prueba de comando inválido")
        node.command("X")
        node.wait_nav("error", "comando_invalido", 3)
        node.spin_for(0.5)
        if (node.nav[0] != "error" or
                abs(float(node.nav[8])) > 1e-9 or abs(float(node.nav[9])) > 1e-9):
            raise RuntimeError(f"el comando inválido no dejó la base detenida: {node.nav}")
        node.wait_for(lambda: node.odom is not None and
                      math.hypot(node.odom.twist.twist.linear.x,
                                 node.odom.twist.twist.linear.y) <= 0.015 and
                      abs(node.odom.twist.twist.angular.z) <= 0.05,
                      5, "base físicamente detenida tras comando inválido")
        print("OK orden inválida detiene y enclava la navegación", flush=True)

        node.command("B")
        node.wait_for(lambda: node.nav and node.nav[0] == "avanzar" and
                      float(node.nav[4]) < -0.06, 20,
                      "base en movimiento para prueba de odometría")
        sim.pauseSimulation()
        node.wait_nav("error", "odometria_ausente", 4)
        sim.startSimulation()
        node.spin_for(0.8)
        if node.nav[0] != "error" or node.nav[1] != "odometria_ausente":
            raise RuntimeError(f"la navegación se reanudó sola tras recuperar odometría: {node.nav}")
        print("OK pérdida de odometría detiene y exige orden explícita", flush=True)

        node.command("B")
        node.wait_for(lambda: node.nav and node.nav[0] in
                      ("despejar", "alinear_trayecto", "avanzar", "ajustar_pose") and node.nav[2] == "B",
                      20, "orden explícita rearma la navegación")
        node.command("PARAR")
        node.wait_nav("detenido", "detenido_por_operador", 3)

        node.command("PARAR")
        sim.stopSimulation()
        deadline = time.monotonic() + 10
        while sim.getSimulationState() != sim.simulation_stopped and time.monotonic() < deadline:
            time.sleep(0.05)
        if sim.getSimulationState() != sim.simulation_stopped:
            raise RuntimeError("no se pudo reiniciar la escena de la prueba")
        node.odom = None
        node.joints = [None] * 4
        node.grip = node.take = node.transfer = node.tube = node.nav = None
        sim.startSimulation()
        node.wait_for(lambda: node.odom is not None and all(q is not None for q in node.joints)
                      and node.grip is not None and node.take is not None
                      and node.transfer is not None and node.tube is not None,
                      35, "telemetría restablecida en escena inicial")
        node.set_travel_posture()

        node.prepare_tube()
        node.command("B")
        node.wait_nav_accepted("B")
        node.verify_arrival("B con tubo sujeto")
        if not node.grip or node.grip[4] != "sujeto" or not node.transfer or node.transfer[2] != "viaje":
            raise RuntimeError("el tubo perdió la sujeción durante A→B")
        if node.tube is None or node.tube[3] < math.cos(math.radians(8)) or node.tube[1] > -0.60:
            raise RuntimeError(f"el tubo no acompañó el traslado hasta B: {node.tube}")
        print("OK traslado A→B con tubo sujeto y vertical", flush=True)
    finally:
        output = sys.argv[1] if len(sys.argv) > 1 else None
        if output:
            with open(output, "w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["monotono"] + ["estado", "motivo", "destino", "x", "y", "yaw",
                    "error_m", "error_rad", "v_cmd", "w_cmd", "v_med", "vy_med", "w_med", "muestras",
                    "factor_simulacion"])
                writer.writerows(node.rows)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
