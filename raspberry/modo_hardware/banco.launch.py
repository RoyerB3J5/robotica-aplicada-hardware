"""Arranque de diagnóstico en la Raspberry Pi."""

from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    puente = Path(__file__).resolve().parent.parent / "esp32_banco" / "puente.py"
    return LaunchDescription([
        DeclareLaunchArgument(
            "puerto_lidar",
            default_value="/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0",
        ),
        DeclareLaunchArgument(
            "puerto_esp32",
            default_value="/dev/serial/by-id/usb-1a86_USB_Single_Serial_5C83119453-if00",
        ),
        SetEnvironmentVariable("ROS_LOCALHOST_ONLY", "1"),
        Node(
            package="ldlidar_stl_ros2",
            executable="ldlidar_stl_ros2_node",
            parameters=[{
                "product_name": "LDLiDAR_LD19",
                "port_name": LaunchConfiguration("puerto_lidar"),
                "port_baudrate": 230400,
                "topic_name": "scan",
                "frame_id": "base_laser",
                "laser_scan_dir": True,
                "enable_angle_crop_func": False,
            }],
            output="screen",
        ),
        ExecuteProcess(
            cmd=[
                "/usr/bin/python3", "-u", str(puente), "--ros-args",
                "-p", ["puerto:=", LaunchConfiguration("puerto_esp32")],
                "-p", "aceptar_consignas:=false",
            ],
            output="screen",
        ),
    ])
