#!/usr/bin/env python3
"""Seguimiento nominal de las paradas A/B usando odometría de CoppeliaSim."""
import math
import os
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from std_msgs.msg import String


def limitar(valor, minimo, maximo):
    return max(minimo, min(maximo, valor))


def error_angular(destino, actual):
    return math.atan2(math.sin(destino - actual), math.cos(destino - actual))


class Navegador(Node):
    # Poses nominales de parada del Hito 03, aún provisionales.
    # Desplazar la parada B 15 mm hacia la estación deja margen para el
    # diámetro del tubo frente al borde, dentro de la zona de entrega actual.
    POSES = {"A": (0.0, 0.0, 0.0), "B": (0.015, -0.650, 0.0)}
    POSTURA_VIAJE = (math.radians(35.435898), math.radians(70.361774),
                     math.radians(74.202327))
    # Propuesta inicial del plan; se confirmará con la geometría final del paso 1.
    TOL_POS = 0.020
    TOL_YAW = math.radians(5.0)
    WAYPOINT_X = -0.065
    V_MAX = 0.060
    W_MAX = 0.35
    ODOM_MAX_EDAD = 0.50
    TELEMETRIA_MAX_EDAD = 0.60

    def __init__(self):
        super().__init__("ra_navegacion_h03")
        self.cmd_topic = "/ra_sim/auto/cmd_vel" if os.getenv("RA_MISION_H03") == "1" else "/ra_sim/cmd_vel"
        self.cmd_pub = self.create_publisher(Twist, self.cmd_topic, 10)
        self.estado_pub = self.create_publisher(String, "/ra_sim/navegacion_estado", 10)
        self.create_subscription(String, "/ra_sim/navegacion_cmd", self.on_command, 10)
        self.create_subscription(Odometry, "/ra_sim/odom", self.on_odom, 10)
        self.create_subscription(String, "/ra_sim/sim_time", self.on_sim_time, 10)
        self.create_subscription(String, "/ra_sim/q1_estado", lambda m: self.on_joint(m, 0), 10)
        self.create_subscription(String, "/ra_sim/q2_estado", lambda m: self.on_joint(m, 1), 10)
        self.create_subscription(String, "/ra_sim/q3_estado", lambda m: self.on_joint(m, 2), 10)
        self.create_subscription(String, "/ra_sim/q4_estado", lambda m: self.on_joint(m, 3), 10)
        self.create_subscription(String, "/ra_sim/garra_estado", self.on_gripper, 10)
        self.create_subscription(String, "/ra_sim/tubo_movimiento_estado", self.on_tube_state, 10)
        self.create_subscription(String, "/ra_sim/tubo_pose", self.on_tube_pose, 10)

        self.odom = None
        self.odom_at = 0.0
        self.odom_seq = 0
        self.last_stable_seq = -1
        self.base_stable_samples = 0
        self.sim_time = None
        self.sim_time_at = 0.0
        self.sim_speed_factor = 1.0
        self.sim_factor_samples = 0
        self.joints = [None] * 4
        self.joint_stable_samples = [0] * 4
        self.gripper = None
        self.gripper_at = 0.0
        self.tube_phase = None
        self.tube_phase_at = 0.0
        self.tube_cos = None
        self.tube_pose_at = 0.0
        self.commanded = (0.0, 0.0)
        self.state = "inactivo"
        self.reason = "esperando_telemetria"
        self.goal_name = "-"
        self.segment = None
        self.start_name = None
        self.goal = None
        self.leg_goal = None
        self.staging = False
        self.transit_yaw = None
        self.deadline = 0.0
        self.tube_phase_wait_until = 0.0
        self.joint_unstable_since = 0.0
        self.stable = 0
        self.publisher_unique_count = 0
        self.publisher_unique_since = 0.0
        self.last_reason_time = 0.0
        self.timer = self.create_timer(0.05, self.tick)

    def on_odom(self, msg):
        p = msg.pose.pose.position
        q = msg.pose.pose.orientation
        values = (p.x, p.y, q.x, q.y, q.z, q.w,
                  msg.twist.twist.linear.x, msg.twist.twist.linear.y,
                  msg.twist.twist.angular.z)
        if not all(math.isfinite(v) for v in values):
            self.fail("odometria_no_finita")
            return
        norm = math.sqrt(q.x*q.x + q.y*q.y + q.z*q.z + q.w*q.w)
        if norm < 0.5:
            self.fail("cuaternion_invalido")
            return
        x, y, z, w = q.x/norm, q.y/norm, q.z/norm, q.w/norm
        yaw = math.atan2(2.0*(w*z + x*y), 1.0 - 2.0*(y*y + z*z))
        self.odom = (p.x, p.y, yaw, msg.twist.twist.linear.x,
                     msg.twist.twist.linear.y, msg.twist.twist.angular.z)
        self.odom_at = time.monotonic()
        self.odom_seq += 1
        if math.hypot(self.odom[3], self.odom[4]) <= 0.015 and abs(self.odom[5]) <= 0.05:
            self.base_stable_samples += 1
        else:
            self.base_stable_samples = 0

    def on_sim_time(self, msg):
        try:
            current = float(msg.data)
        except ValueError:
            return
        if not math.isfinite(current):
            return
        now = time.monotonic()
        if self.sim_time is not None:
            sim_delta = current - self.sim_time
            wall_delta = now - self.sim_time_at
            if 0.001 < wall_delta < 0.50 and sim_delta > 0.0:
                ratio = limitar(sim_delta / wall_delta, 0.5, 8.0)
                self.sim_speed_factor = (ratio if self.sim_factor_samples == 0 else
                                          0.75*self.sim_speed_factor + 0.25*ratio)
                self.sim_factor_samples += 1
            elif wall_delta >= 0.50:
                self.sim_speed_factor = 1.0
                self.sim_factor_samples = 0
                self.fail("reloj_sim_interrumpido")
        self.sim_time = current
        self.sim_time_at = now

    def on_joint(self, msg, index):
        try:
            vals = [float(v) for v in msg.data.split(",")]
            if len(vals) != 5 or not all(math.isfinite(v) for v in vals):
                return
            self.joints[index] = (vals[2], vals[3], vals[4], time.monotonic())
            if abs(vals[3]) <= 0.05 and abs(vals[2] - vals[4]) <= 0.03:
                self.joint_stable_samples[index] += 1
            else:
                self.joint_stable_samples[index] = 0
        except (ValueError, TypeError):
            return

    def on_gripper(self, msg):
        try:
            fields = msg.data.split(",")
            if len(fields) < 6:
                return
            self.gripper = (fields[3], fields[4], fields[5])
            self.gripper_at = time.monotonic()
        except (ValueError, TypeError):
            return

    def on_tube_state(self, msg):
        fields = msg.data.split(",")
        if len(fields) >= 4:
            self.tube_phase = (fields[2], fields[3])
            self.tube_phase_at = time.monotonic()

    def on_tube_pose(self, msg):
        fields = msg.data.split(",")
        try:
            if len(fields) != 6:
                return
            self.tube_cos = float(fields[5])
            self.tube_pose_at = time.monotonic()
        except ValueError:
            return

    def publishers_unique(self):
        # Durante este paso se prueba navegación aislada; el mux compartido es del paso 5.
        count = sum(1 for item in self.get_publishers_info_by_topic(self.cmd_topic)
                    if item.node_name != "")
        return count == 1, count

    def telemetry_ok(self, require_base_stopped=False):
        now = time.monotonic()
        if self.odom is None or now - self.odom_at > self.ODOM_MAX_EDAD:
            return False, "odometria_ausente"
        if self.sim_time is None or now - self.sim_time_at > self.TELEMETRIA_MAX_EDAD:
            return False, "reloj_sim_ausente"
        for index, joint in enumerate(self.joints):
            if joint is None or now - joint[3] > self.TELEMETRIA_MAX_EDAD:
                return False, f"q{index+1}_ausente"
            if (abs(joint[1]) > 0.05 or abs(joint[0] - joint[2]) > 0.03
                    or self.joint_stable_samples[index] < 5):
                return False, f"brazo_no_estable_q{index+1}"
        if require_base_stopped and self.base_stable_samples < 5:
            return False, "base_no_estable_5_muestras"
        if any(abs(self.joints[index+1][0] - target) > 0.08
               for index, target in enumerate(self.POSTURA_VIAJE)):
            return False, "brazo_fuera_postura_viaje"
        if os.getenv("RA_NAV_H03", "1") == "1":
            if self.gripper is None or now - self.gripper_at > self.TELEMETRIA_MAX_EDAD:
                return False, "estado_pinza_ausente"
            if self.gripper[1] == "sujeto":
                if self.gripper[0] != "cerrada":
                    return False, "tubo_sujeto_pinza_no_cerrada"
                if self.tube_phase is None or now - self.tube_phase_at > self.TELEMETRIA_MAX_EDAD:
                    return False, "estado_tubo_ausente"
                if self.tube_phase[0] != "viaje":
                    return False, "tubo_no_en_postura_viaje"
                if self.tube_cos is None or now - self.tube_pose_at > self.TELEMETRIA_MAX_EDAD:
                    return False, "pose_tubo_ausente"
                if self.tube_cos < math.cos(math.radians(8.0)):
                    return False, "tubo_inclinado"
        return True, "ninguna"

    def on_command(self, msg):
        action = msg.data.strip().upper()
        if action == "PARAR":
            self.cancel("detenido_por_operador")
            return
        if action not in self.POSES:
            if self.state in ("corregir_inicio", "despejar", "alinear_trayecto", "avanzar", "ajustar_pose"):
                self.fail("comando_invalido")
            else:
                self.reason = "comando_invalido_use_A_B_PARAR"
            return
        if self.state in ("corregir_inicio", "despejar", "alinear_trayecto", "avanzar", "ajustar_pose"):
            self.reason = "navegacion_ya_activa"
            return
        def rechazar(motivo):
            # Asociar el rechazo al destino solicitado para que el coordinador
            # no espere todo el plazo creyendo que la orden fue aceptada.
            self.segment = None
            self.goal = None
            self.goal_name = action
            self.state = "error"
            self.reason = motivo
            self.publish_twist(0.0, 0.0)
        ok, why = self.telemetry_ok(require_base_stopped=True)
        wait_for_tube_phase = not ok and why == "tubo_no_en_postura_viaje"
        if not ok and not wait_for_tube_phase:
            rechazar(why)
            return
        unique, count = self.publishers_unique()
        if not unique:
            rechazar(f"cmd_vel_compartido_{count}_publicadores_cierre_panel")
            return
        x, y, yaw = self.odom[:3]
        corregir_inicio = (action == 'A' and 0.02 < x <= 0.08
                           and abs(y) <= 0.015 and abs(yaw) <= math.radians(8))
        if (x < -0.08 or x > 0.04 or y < -0.70 or y > 0.05) and not corregir_inicio:
            rechazar("inicio_fuera_del_corredor_nominal_A_B")
            return
        gx, gy, gyaw = self.POSES[action]
        distance = math.hypot(gx-x, gy-y)
        if distance <= self.TOL_POS and abs(error_angular(gyaw, yaw)) <= self.TOL_YAW:
            self.segment = None
            self.state, self.reason = "llegado", "ya_en_destino"
            self.goal_name, self.goal = action, self.POSES[action]
            return
        self.start_name, self.goal_name = "actual", action
        self.goal = self.POSES[action]
        self.staging = abs(gy-y) > 0.12
        self.leg_goal = (self.WAYPOINT_X, gy, gyaw) if self.staging else self.goal
        lx, ly, _ = self.leg_goal
        leg_distance = math.hypot(lx-x, ly-y)
        if leg_distance > self.TOL_POS:
            self.transit_yaw = math.atan2(ly-y, lx-x)
        else:
            self.transit_yaw = gyaw
        if corregir_inicio:
            self.segment = 'corregir_inicio'
        elif self.staging and x > self.WAYPOINT_X + 0.01:
            if abs(error_angular(gyaw, yaw)) > math.radians(10):
                rechazar('orientacion_inicial_sin_despeje')
                return
            self.segment = "despejar"
        else:
            self.segment = "alinear_trayecto" if leg_distance > self.TOL_POS else "ajustar_pose"
        self.state = self.segment
        self.reason = "ninguna"
        self.deadline = time.monotonic() + 120.0
        self.tube_phase_wait_until = (time.monotonic() + 2.0
                                      if wait_for_tube_phase else 0.0)
        self.stable = 0
        self.joint_unstable_since = 0.0
        self.last_stable_seq = self.odom_seq

    def cancel(self, reason):
        self.goal_name = self.goal_name if self.goal is not None else "-"
        self.segment = None
        self.goal = None
        self.leg_goal = None
        self.staging = False
        self.commanded = (0.0, 0.0)
        self.state = "detenido"
        self.reason = reason
        self.stable = 0
        self.tube_phase_wait_until = 0.0
        self.joint_unstable_since = 0.0
        self.publish_twist(0.0, 0.0)

    def fail(self, reason):
        if self.state in ("corregir_inicio", "despejar", "alinear_trayecto", "avanzar", "ajustar_pose"):
            self.segment = None
            self.goal = None
            self.leg_goal = None
            self.staging = False
            self.commanded = (0.0, 0.0)
            self.state = "error"
            self.reason = reason
            self.stable = 0
            self.tube_phase_wait_until = 0.0
            self.joint_unstable_since = 0.0
            self.publish_twist(0.0, 0.0)

    def publish_twist(self, v, w):
        # Coppelia puede avanzar varios pasos entre dos callbacks ROS, sobre todo sin GUI.
        # Compensa esa relación para no sostener una consigna durante demasiados pasos.
        scale = 1.0 / max(1.0, self.sim_speed_factor)
        v *= scale
        w *= scale
        msg = Twist()
        msg.linear.x = v
        msg.angular.z = w
        self.commanded = (v, w)
        self.cmd_pub.publish(msg)

    def tick(self):
        now = time.monotonic()
        unique, count = self.publishers_unique()
        if unique:
            self.publisher_unique_count += 1
        else:
            self.publisher_unique_count = 0
        if self.state in ("corregir_inicio", "despejar", "alinear_trayecto", "avanzar", "ajustar_pose"):
            if not unique:
                self.fail(f"cmd_vel_compartido_{count}_publicadores")
            else:
                ok, why = self.telemetry_ok()
                if not ok:
                    if why == "tubo_no_en_postura_viaje" and now < self.tube_phase_wait_until:
                        self.publish_twist(0.0, 0.0)
                    elif why.startswith("brazo_no_estable_q"):
                        if not self.joint_unstable_since:
                            self.joint_unstable_since = now
                        if now - self.joint_unstable_since > 1.5:
                            self.fail(why)
                        else:
                            self.reason = "esperando_" + why
                            self.publish_twist(0.0, 0.0)
                    else:
                        self.fail(why)
                elif now > self.deadline:
                    self.fail("timeout_recorrido")
                else:
                    self.tube_phase_wait_until = 0.0
                    self.joint_unstable_since = 0.0
                    self.reason = "ninguna"
                    self.update_motion()
        elif unique:
            self.publish_twist(0.0, 0.0)
        elif self.state not in ("error", "detenido"):
            self.reason = f"cmd_vel_compartido_{count}_publicadores"

        self.publish_status()

    def update_motion(self):
        x, y, yaw, vx, vy, wz = self.odom
        gx, gy, gyaw = self.leg_goal
        position_error = math.hypot(gx - x, gy - y)
        if self.segment == 'corregir_inicio':
            # Retroceso corto, sin girar junto a la estación, solo desde A.
            if abs(y) > 0.025 or abs(yaw) > math.radians(10) or x < -0.02 or x > 0.085:
                self.fail('correccion_inicio_fuera_de_zona')
            elif x <= 0.008:
                self.publish_twist(0.0, 0.0)
                if math.hypot(vx, vy) <= 0.015 and abs(wz) <= 0.05:
                    self.segment = 'ajustar_pose'
                    self.state = self.segment
                    self.stable = 0
                    self.last_stable_seq = self.odom_seq
            else:
                self.publish_twist(-min(0.025, max(0.012, 0.7*x)),
                                   limitar(-1.2*yaw, -0.12, 0.12))
        elif self.segment == "despejar":
            if x <= self.WAYPOINT_X + 0.005:
                if math.hypot(vx, vy) <= 0.015 and abs(wz) <= 0.05:
                    self.transit_yaw = math.atan2(gy-y, gx-x)
                    self.segment = "alinear_trayecto"
                    self.state = self.segment
                self.publish_twist(0.0, 0.0)
            else:
                self.publish_twist(-min(0.035, max(0.012, 0.8*(x-self.WAYPOINT_X))),
                                   limitar(-1.2*yaw, -0.2, 0.2))
        elif self.segment == "alinear_trayecto":
            e = error_angular(self.transit_yaw, yaw)
            if abs(e) <= self.TOL_YAW:
                self.segment = "avanzar"
                self.state = self.segment
                self.stable = 0
                self.last_stable_seq = self.odom_seq
                self.publish_twist(0.0, 0.0)
            else:
                self.publish_twist(0.0, limitar(1.4*e, -self.W_MAX, self.W_MAX))
        elif self.segment == "avanzar":
            speed = math.hypot(vx, vy)
            if position_error <= 0.08:
                self.segment = "ajustar_pose"
                self.state = self.segment
                self.stable = 0
                self.last_stable_seq = self.odom_seq
                self.publish_twist(0.0, 0.0)
                return
            bearing = math.atan2(gy-y, gx-x)
            e = error_angular(bearing, yaw)
            if abs(e) > math.radians(15):
                self.publish_twist(0.0, limitar(1.4*e, -self.W_MAX, self.W_MAX))
                return
            progress_speed = vx
            progress_command = limitar(0.8*position_error - 0.4*progress_speed,
                                       0.0, self.V_MAX)
            v = progress_command
            w = limitar(1.2*e, -self.W_MAX, self.W_MAX)
            self.publish_twist(v, w)
        elif self.segment == "ajustar_pose":
            yaw_error = error_angular(gyaw, yaw)
            arrived = (position_error <= self.TOL_POS and abs(yaw_error) <= self.TOL_YAW
                       and math.hypot(vx, vy) <= 0.015 and abs(wz) <= 0.05)
            if self.odom_seq != self.last_stable_seq:
                self.stable = self.stable + 1 if arrived else 0
                self.last_stable_seq = self.odom_seq
            if self.stable >= 5:
                if self.staging:
                    self.staging = False
                    self.leg_goal = self.goal
                    self.transit_yaw = math.atan2(self.goal[1]-y, self.goal[0]-x)
                    self.segment = "alinear_trayecto"
                    self.state = self.segment
                    self.stable = 0
                    self.last_stable_seq = self.odom_seq
                    self.publish_twist(0.0, 0.0)
                    return
                self.segment = None
                self.state = "llegado"
                self.reason = "dentro_tolerancia_5_muestras"
                self.publish_twist(0.0, 0.0)
                return
            if position_error <= self.TOL_POS:
                # La posición ya está dentro de tolerancia: no perseguir el
                # rumbo hacia un punto casi coincidente, que cambia con ruido.
                if abs(yaw_error) > self.TOL_YAW:
                    angular = limitar(1.2*yaw_error - 0.15*wz, -self.W_MAX, self.W_MAX)
                    if abs(angular) < 0.18:
                        angular = math.copysign(0.18, yaw_error)
                    self.publish_twist(0.0, angular)
                else:
                    self.publish_twist(0.0, 0.0)
                return
            bearing = math.atan2(gy-y, gx-x)
            bearing_error = error_angular(bearing, yaw)
            if abs(bearing_error) > math.radians(15):
                # Corregir primero el rumbo hacia el punto. Combinar este error
                # con el de orientación final puede anular ambos y dejar el
                # robot inmóvil fuera de tolerancia.
                self.publish_twist(0.0, limitar(1.2*bearing_error - 0.15*wz,
                                                 -self.W_MAX, self.W_MAX))
                return
            progress_speed = vx
            speed = limitar(0.8*position_error - 0.4*progress_speed, 0.0, self.V_MAX)
            v = speed * max(0.0, math.cos(bearing_error))
            w = limitar(1.0*bearing_error - 0.15*wz,
                        -self.W_MAX, self.W_MAX)
            self.publish_twist(v, w)

    def publish_status(self):
        x = y = yaw = vx = vy = wz = float("nan")
        pos_error = yaw_error = float("nan")
        if self.odom is not None:
            x, y, yaw, vx, vy, wz = self.odom
        if self.goal is not None and self.odom is not None:
            pos_error = math.hypot(self.goal[0]-x, self.goal[1]-y)
            yaw_error = error_angular(self.goal[2], yaw)
        vcmd, wcmd = self.commanded
        payload = (f"{self.state},{self.reason},{self.goal_name},"
                   f"{x:.5f},{y:.5f},{yaw:.5f},{pos_error:.5f},{yaw_error:.5f},"
                   f"{vcmd:.4f},{wcmd:.4f},{vx:.4f},{vy:.4f},{wz:.4f},{self.stable}")
        payload += f",{self.sim_speed_factor:.3f}"
        self.estado_pub.publish(String(data=payload))


def main():
    rclpy.init()
    node = Navegador()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if rclpy.ok():
            node.publish_twist(0.0, 0.0)
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
