from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    pkg_share = FindPackageShare("gait_exo_ros2_control")
    world_path = PathJoinSubstitution([pkg_share, "worlds", "gait_lab.sdf"])
    robot_description = {
        "robot_description": Command([
            FindExecutable(name="xacro"), " ",
            PathJoinSubstitution([pkg_share, "urdf", "gait_exo.ros2_control.xacro"]),
            " use_gazebo:=true use_mock_hardware:=false mode:=complete_sci",
        ])
    }
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([FindPackageShare("ros_gz_sim"), "launch", "gz_sim.launch.py"])
        ]),
        launch_arguments={"gz_args": ["-r ", world_path]}.items(),
    )
    return LaunchDescription([
        gz_sim,
        Node(package="robot_state_publisher", executable="robot_state_publisher", parameters=[robot_description, {"use_sim_time": True}]),
        Node(package="ros_gz_sim", executable="create", arguments=["-topic", "robot_description", "-name", "gait_exo", "-z", "0.95"]),
        Node(package="ros_gz_bridge", executable="parameter_bridge", arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock", "/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image", "/camera/depth_image@sensor_msgs/msg/Image[gz.msgs.Image", "/camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo", ]),
        Node(package="controller_manager", executable="spawner", arguments=["joint_state_broadcaster", "--controller-manager-timeout", "30"]),
        Node(package="controller_manager", executable="spawner", arguments=["gait_active_controller", "--controller-manager-timeout", "30"]),
    ])
