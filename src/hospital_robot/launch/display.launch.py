from pathlib import Path

import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    package_dir = Path(get_package_share_directory("hospital_robot"))
    model = package_dir / "urdf" / "hospital_robot.urdf.xacro"
    description = xacro.process_file(str(model)).toxml()

    return LaunchDescription([
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            parameters=[{"robot_description": description}],
            output="screen",
        ),
        Node(
            package="joint_state_publisher",
            executable="joint_state_publisher",
            output="screen",
        ),
        Node(
            package="rviz2",
            executable="rviz2",
            arguments=["-f", "base_footprint"],
            output="screen",
        ),
    ])
