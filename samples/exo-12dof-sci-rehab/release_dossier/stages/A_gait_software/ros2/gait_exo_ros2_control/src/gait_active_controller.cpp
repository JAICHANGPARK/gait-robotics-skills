#include "gait_exo_ros2_control/gait_active_controller.hpp"
#include "hardware_interface/types/hardware_interface_type_values.hpp"
#include "pluginlib/class_list_macros.hpp"

namespace gait_exo_ros2_control {

controller_interface::CallbackReturn GaitActiveController::on_init() {
  auto_declare<std::vector<std::string>>("joints", {});
  return controller_interface::CallbackReturn::SUCCESS;
}

controller_interface::InterfaceConfiguration GaitActiveController::command_interface_configuration() const {
  controller_interface::InterfaceConfiguration cfg;
  cfg.type = controller_interface::interface_configuration_type::INDIVIDUAL;
  for (const auto& j : joint_names_) {
    cfg.names.push_back(j + "/" + hardware_interface::HW_IF_EFFORT);
  }
  return cfg;
}

controller_interface::InterfaceConfiguration GaitActiveController::state_interface_configuration() const {
  controller_interface::InterfaceConfiguration cfg;
  cfg.type = controller_interface::interface_configuration_type::INDIVIDUAL;
  for (const auto& j : joint_names_) {
    cfg.names.push_back(j + "/" + hardware_interface::HW_IF_POSITION);
    cfg.names.push_back(j + "/" + hardware_interface::HW_IF_VELOCITY);
    cfg.names.push_back(j + "/" + hardware_interface::HW_IF_EFFORT);
  }
  return cfg;
}

controller_interface::CallbackReturn GaitActiveController::on_configure(const rclcpp_lifecycle::State&) {
  joint_names_ = get_node()->get_parameter("joints").as_string_array();
  if (joint_names_.size() != 6) {
    return controller_interface::CallbackReturn::ERROR;
  }
  return controller_interface::CallbackReturn::SUCCESS;
}

controller_interface::CallbackReturn GaitActiveController::on_activate(const rclcpp_lifecycle::State&) {
  for (auto& c : cores_) c.reset();
  target_buf_.writeFromNonRT(AssistTarget{});
  return controller_interface::CallbackReturn::SUCCESS;
}

controller_interface::CallbackReturn GaitActiveController::on_deactivate(const rclcpp_lifecycle::State&) {
  for (auto& ci : command_interfaces_) ci.set_value(0.0);
  return controller_interface::CallbackReturn::SUCCESS;
}

controller_interface::return_type GaitActiveController::update(
    const rclcpp::Time& time, const rclcpp::Duration& period) {
  const auto* tgt = target_buf_.readFromRT();
  const double dt = period.seconds();
  const double cmd_age_s = (tgt->timestamp_s > 0.0) ? (time.seconds() - tgt->timestamp_s) : 0.0;
  for (size_t i = 0; i < 6; ++i) {
    const double q = state_interfaces_[i * 3 + 0].get_value();
    const double qd = state_interfaces_[i * 3 + 1].get_value();
    uint32_t flags = 0u;
    const double tau = cores_[i].step(q, qd, tgt->q_d[i], tgt->qd_d[i], tgt->tau_ff[i], dt, cmd_age_s, flags);
    command_interfaces_[i].set_value(tau);
  }
  return controller_interface::return_type::OK;
}

}  // namespace gait_exo_ros2_control

PLUGINLIB_EXPORT_CLASS(gait_exo_ros2_control::GaitActiveController, controller_interface::ControllerInterface)
