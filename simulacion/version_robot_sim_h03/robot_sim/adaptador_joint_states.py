#!/usr/bin/env python3
"""Agrupa q de robot_sim con control de edad, reloj y reinicio de simulacion."""
import math
import time
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import String

NAMES = tuple(f'robot_sim_q{i}' for i in range(1, 5))
MAX_AGE = 0.5                 # edad maxima en reloj ROS (segundos)
MAX_FUTURE = 0.1              # tolerancia de reloj ROS adelantado en origen
CLOCK_STEP = 0.25             # diferencia entre saltos ROS y monotono
MAX_PENDING = 64
SIM_FRESH = 0.6

class Agrupador:
    """Recibe explicitamente ambos relojes; nunca inventa o interpola datos."""
    def __init__(self):
        self.pending = {}; self.rejected = {}; self.last_stamp = 0
        self.barrier = 0; self.last_clock = None; self.sim_time = None; self.sim_at = None
    def clocks(self, monotono, ros_ns):
        if self.last_clock is not None:
            old_m, old_ros = self.last_clock
            if monotono < old_m or abs((ros_ns-old_ros)/1e9 - (monotono-old_m)) > CLOCK_STEP:
                self.pending.clear(); self.rejected.clear()
                self.barrier = max(self.last_stamp, ros_ns)
        self.last_clock = (monotono, ros_ns)
    def simulation(self, text, monotono, ros_ns):
        self.clocks(monotono, ros_ns)
        try: t = float(text)
        except (ValueError, TypeError): return
        if not math.isfinite(t) or t < 0: return
        if self.sim_time is not None and t < self.sim_time:
            self.pending.clear(); self.rejected.clear()
            self.barrier = max(self.last_stamp, ros_ns)
        self.sim_time = t; self.sim_at = monotono
    def receive(self, index, text, monotono, ros_ns):
        self.clocks(monotono, ros_ns)
        self.pending = {k:v for k,v in self.pending.items() if 0 <= monotono-v[0] <= MAX_AGE}
        self.rejected = {k:v for k,v in self.rejected.items() if 0 <= monotono-v <= MAX_AGE+MAX_FUTURE+CLOCK_STEP}
        if self.sim_at is None or not 0 <= monotono-self.sim_at <= SIM_FRESH: return None
        try:
            fields = text.split(',')
            if len(fields) != 5: return None
            sec, nsec = int(fields[0]), int(fields[1])
            q, dq, target = (float(x) for x in fields[2:])
            if not (0 < sec <= 2147483647 and 0 <= nsec < 1000000000
                    and all(math.isfinite(x) for x in (q,dq,target))): return None
        except (ValueError, TypeError, OverflowError): return None
        stamp = sec*1000000000+nsec
        age = (ros_ns-stamp)/1e9
        if stamp <= max(self.last_stamp, self.barrier) or not -MAX_FUTURE <= age <= MAX_AGE:
            return None
        if stamp in self.rejected: return None
        if stamp not in self.pending:
            if len(self.pending) >= MAX_PENDING:
                del self.pending[min(self.pending, key=lambda k:self.pending[k][0])]
            self.pending[stamp] = (monotono, {})
        parts = self.pending[stamp][1]
        if index in parts:
            del self.pending[stamp]; self.rejected[stamp] = monotono; return None
        parts[index] = (q,dq)
        if len(parts) != 4: return None
        out = JointState(); out.header.stamp.sec=sec; out.header.stamp.nanosec=nsec
        out.name=list(NAMES); out.position=[parts[i][0] for i in range(4)]
        out.velocity=[parts[i][1] for i in range(4)]; out.effort=[]
        self.last_stamp = stamp
        # Ya no son publicables muestras anteriores o iguales.
        self.pending = {k:v for k,v in self.pending.items() if k > stamp}
        return out

class Adaptador(Node):
    def __init__(self):
        super().__init__('robot_sim_joint_states')
        self.agrupador = Agrupador()
        self.pub = self.create_publisher(JointState, '/joint_states', 10)
        self.subs = [self.create_subscription(String, f'/ra_sim/q{i+1}_estado',
                     lambda m, k=i: self.receive(k, m), 10) for i in range(4)]
        self.sim_sub = self.create_subscription(String, '/ra_sim/sim_time', self.simulation, 10)
    def clocks(self):
        # La planta sella con simROS2.getTime() de sistema, no /clock.
        # Rehusar mezclar dominios de tiempo si alguien cambia use_sim_time.
        if self.get_parameter('use_sim_time').value:
            raise RuntimeError('robot_sim_joint_states requiere reloj ROS de sistema')
        return time.monotonic(), self.get_clock().now().nanoseconds
    def simulation(self, msg):
        mono, ros_ns = self.clocks(); self.agrupador.simulation(msg.data, mono, ros_ns)
    def receive(self, index, msg):
        mono, ros_ns = self.clocks()
        out = self.agrupador.receive(index, msg.data, mono, ros_ns)
        if out is not None: self.pub.publish(out)

def main():
    rclpy.init(); node=Adaptador()
    try: rclpy.spin(node)
    except KeyboardInterrupt: pass
    finally:
        node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()
if __name__ == '__main__': main()
