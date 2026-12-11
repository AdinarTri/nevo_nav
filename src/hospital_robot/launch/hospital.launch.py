from pathlib import Path

import os
import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, SetEnvironmentVariable
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    package_dir = Path(get_package_share_directory("hospital_robot"))
    gazebo_dir = Path(get_package_share_directory("ros_gz_sim"))

    model = package_dir / "urdf" / "hospital_robot.urdf.xacro"
    assets = Path.home() / "simulation_assets"
    repo = assets / "aws-robomaker-hospital-world"
    world = assets / "aws_hospital_harmonic/hospital.sdf"
    if not world.is_file():
        raise FileNotFoundError(f"World tidak ditemukan: {world}")
    resource_path = os.pathsep.join(filter(None, [
        str(repo / "models"),
        str(repo / "fuel_models"),
        str(repo),
        os.environ.get("GZ_SIM_RESOURCE_PATH", ""),
    ]))
    description = xacro.process_file(str(model)).toxml()

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            str(gazebo_dir / "launch" / "gz_sim.launch.py")
        ),
        launch_arguments={
            "gz_args": f"-r -v 3 {world}",
        }.items(),
    )

    state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{
            "robot_description": description,
            "use_sim_time": True,
        }],
        output="screen",
    )

    spawn = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=[
            "-world", "aws_hospital",
            "-name", "hospital_robot",
            "-topic", "/robot_description",
            "-x", "0.2126", "-y", "16.4436", "-z", "0",
            "-Y", "-1.5",
        ],
        output="screen",
    )

    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist",
            "/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry",
            "/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V",
            "/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model",
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
            "/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image",
            "/camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo",
            "/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
            "/imu/data@sensor_msgs/msg/Imu[gz.msgs.IMU",
        ],
        output="screen",
    )

    rviz_config = package_dir / "config" / "display.rviz"
    rviz_arguments = ["-f", "odom"]
    if rviz_config.exists():
        rviz_arguments = ["-d", str(rviz_config), "-f", "odom"]

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        condition=IfCondition(LaunchConfiguration("rviz")),
        arguments=rviz_arguments,
        parameters=[{"use_sim_time": True}],
        output="screen",
    )

    return LaunchDescription([
        DeclareLaunchArgument("rviz", default_value="false"),
        SetEnvironmentVariable("GZ_SIM_RESOURCE_PATH", resource_path),
        gazebo,
        state_publisher,
        spawn,
        bridge,
        rviz,
    ])
