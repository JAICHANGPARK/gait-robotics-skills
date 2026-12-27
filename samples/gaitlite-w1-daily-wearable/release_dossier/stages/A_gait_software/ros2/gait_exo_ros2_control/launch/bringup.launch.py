from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    use_mock = LaunchConfiguration("use_mock_hardware")
    mode = LaunchConfiguration("mode")

    pkg_share = FindPackageShare("gait_exo_ros2_control")
    robot_description = {
        "robot_description": Command([
            FindExecutable(name="xacro"), " ",
            PathJoinSubstitution([pkg_share, "urdf", "gait_exo.ros2_control.xacro"]),
            " use_mock_hardware:=", use_mock,
            " mode:=", mode,
        ])
    }
    controllers_yaml = PathJoinSubstitution([pkg_share, "config", "controllers.yaml"])

    return LaunchDescription([
        DeclareLaunchArgument("use_mock_hardware", default_value="true"),
        DeclareLaunchArgument("mode", default_value="incomplete_qdd"),
        Node(package="robot_state_publisher", executable="robot_state_publisher", parameters=[robot_description]),
        Node(package="controller_manager", executable="ros2_control_node", parameters=[robot_description, controllers_yaml]),
        Node(package="controller_manager", executable="spawner", arguments=["joint_state_broadcaster"]),
        Node(package="controller_manager", executable="spawner", arguments=["gait_active_controller"]),
    ])
