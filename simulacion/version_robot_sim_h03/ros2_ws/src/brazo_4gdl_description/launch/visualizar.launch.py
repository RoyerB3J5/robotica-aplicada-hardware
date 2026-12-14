"""Publica el modelo y permite visualizar sus articulaciones en RViz."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = Path(get_package_share_directory('brazo_4gdl_description'))
    description = (share / 'urdf' / 'brazo_4gdl.urdf').read_text(encoding='utf-8-sig')
    gui = LaunchConfiguration('gui')
    rviz = LaunchConfiguration('rviz')

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true',
                              description='Usar controles gráficos para las articulaciones'),
        DeclareLaunchArgument('rviz', default_value='true',
                              description='Abrir RViz'),
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': description}], output='screen'),
        Node(package='joint_state_publisher_gui', executable='joint_state_publisher_gui',
             condition=IfCondition(gui), output='screen'),
        Node(package='joint_state_publisher', executable='joint_state_publisher',
             condition=UnlessCondition(gui), output='screen'),
        Node(package='rviz2', executable='rviz2',
             arguments=['-d', str(share / 'rviz' / 'brazo.rviz')],
             condition=IfCondition(rviz), output='screen'),
    ])
