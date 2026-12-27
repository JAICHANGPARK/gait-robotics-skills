#include "gait_exo_ros2_control/gait_exo_hardware.hpp"
#include <algorithm>
#include "hardware_interface/types/hardware_interface_type_values.hpp"
#include "pluginlib/class_list_macros.hpp"

namespace gait_exo_ros2_control {

hardware_interface::CallbackReturn GaitExoHardwareInterface::on_init(
    const hardware_interface::HardwareInfo& info) {
  if (hardware_interface::SystemInterface::on_init(info) !=
      hardware_interface::CallbackReturn::SUCCESS) {
    return hardware_interface::CallbackReturn::ERROR;
  }
  const auto n = info_.joints.size();
  hw_pos_.assign(n, 0.0);
  hw_vel_.assign(n, 0.0);
  hw_eff_.assign(n, 0.0);
  hw_cmd_eff_.assign(n, 0.0);
  return hardware_interface::CallbackReturn::SUCCESS;
}

std::vector<hardware_interface::StateInterface> GaitExoHardwareInterface::export_state_interfaces() {
  std::vector<hardware_interface::StateInterface> out;
  for (size_t i = 0; i < info_.joints.size(); ++i) {
    out.emplace_back(info_.joints[i].name, hardware_interface::HW_IF_POSITION, &hw_pos_[i]);
    out.emplace_back(info_.joints[i].name, hardware_interface::HW_IF_VELOCITY, &hw_vel_[i]);
    out.emplace_back(info_.joints[i].name, hardware_interface::HW_IF_EFFORT, &hw_eff_[i]);
  }
  return out;
}

std::vector<hardware_interface::CommandInterface> GaitExoHardwareInterface::export_command_interfaces() {
  std::vector<hardware_interface::CommandInterface> out;
  for (size_t i = 0; i < info_.joints.size(); ++i) {
    out.emplace_back(info_.joints[i].name, hardware_interface::HW_IF_EFFORT, &hw_cmd_eff_[i]);
  }
  return out;
}

hardware_interface::CallbackReturn GaitExoHardwareInterface::on_activate(
    const rclcpp_lifecycle::State&) {
  std::fill(hw_cmd_eff_.begin(), hw_cmd_eff_.end(), 0.0);
  return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::CallbackReturn GaitExoHardwareInterface::on_deactivate(
    const rclcpp_lifecycle::State&) {
  // Fallback policy: holding_brake_damped (wire holding brake coil / damped ramp here)
  std::fill(hw_cmd_eff_.begin(), hw_cmd_eff_.end(), 0.0);
  return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::return_type GaitExoHardwareInterface::read(
    const rclcpp::Time&, const rclcpp::Duration&) {
  // Hook: decode ethercat feedback frames (CRC16 + seq check) into hw_pos_/hw_vel_/hw_eff_.
  return hardware_interface::return_type::OK;
}

hardware_interface::return_type GaitExoHardwareInterface::write(
    const rclcpp::Time&, const rclcpp::Duration&) {
  // Hook: pack hw_cmd_eff_ into ethercat torque frames and transmit deterministically.
  return hardware_interface::return_type::OK;
}

}  // namespace gait_exo_ros2_control

PLUGINLIB_EXPORT_CLASS(gait_exo_ros2_control::GaitExoHardwareInterface, hardware_interface::SystemInterface)
