#pragma once
#include <array>
#include <string>
#include <vector>
#include "controller_interface/controller_interface.hpp"
#include "gait_exo_ros2_control/core_math.hpp"
#include "realtime_tools/realtime_buffer.hpp"

namespace gait_exo_ros2_control {

struct AssistTarget {
  std::array<double, 6> q_d{};
  std::array<double, 6> qd_d{};
  std::array<double, 6> tau_ff{};
  double timestamp_s = 0.0;
};

class GaitActiveController : public controller_interface::ControllerInterface {
 public:
  controller_interface::InterfaceConfiguration command_interface_configuration() const override;
  controller_interface::InterfaceConfiguration state_interface_configuration() const override;
  controller_interface::CallbackReturn on_init() override;
  controller_interface::CallbackReturn on_configure(const rclcpp_lifecycle::State& prev) override;
  controller_interface::CallbackReturn on_activate(const rclcpp_lifecycle::State& prev) override;
  controller_interface::CallbackReturn on_deactivate(const rclcpp_lifecycle::State& prev) override;
  controller_interface::return_type update(const rclcpp::Time& time, const rclcpp::Duration& period) override;

 private:
  std::vector<std::string> joint_names_;
  std::array<gait_exo_core::JointActiveCore, 6> cores_{{}};
  realtime_tools::RealtimeBuffer<AssistTarget> target_buf_;
};

}  // namespace gait_exo_ros2_control
