cmake_minimum_required(VERSION 3.16)
project(gait_exo_ros2_control)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(controller_interface REQUIRED)
find_package(hardware_interface REQUIRED)
find_package(pluginlib REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_lifecycle REQUIRED)
find_package(realtime_tools REQUIRED)
find_package(std_msgs REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/GaitTelemetry.msg"
  "srv/SetAssistMode.srv"
  DEPENDENCIES std_msgs
)

add_library(${PROJECT_NAME} SHARED
  src/gait_exo_hardware.cpp
  src/gait_active_controller.cpp
)
target_include_directories(${PROJECT_NAME} PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>
)
ament_target_dependencies(${PROJECT_NAME}
  controller_interface
  hardware_interface
  pluginlib
  rclcpp
  rclcpp_lifecycle
  realtime_tools
  std_msgs
)
pluginlib_export_plugin_description_file(hardware_interface gait_exo_plugins.xml)
pluginlib_export_plugin_description_file(controller_interface gait_exo_plugins.xml)

install(TARGETS ${PROJECT_NAME} DESTINATION lib)
install(DIRECTORY include/ DESTINATION include)
install(DIRECTORY urdf config launch worlds DESTINATION share/${PROJECT_NAME})
install(FILES gait_exo_plugins.xml DESTINATION share/${PROJECT_NAME})

ament_package()
