#pragma once
#include <array>
#include <cstdint>
#include <string>
#include <vector>
#include "hardware_interface/system_interface.hpp"
#include "hardware_interface/types/hardware_interface_return_values.hpp"
#include "rclcpp_lifecycle/state.hpp"

namespace gait_exo_ros2_control {

class GaitExoHardwareInterface : public hardware_interface::SystemInterface {
 public:
  static constexpr size_t kCmdFrameBytes = 16;
  static constexpr size_t kFbFrameBytes = 24;
  static constexpr double kWatchdogTimeoutS = 0.008;

  static uint16_t crc16_ccitt(const uint8_t* data, size_t len) noexcept;
  static void pack_joint_cmd_frame(uint8_t seq, double tau_nm, double q_ref_rad, std::array<uint8_t, kCmdFrameBytes>& out) noexcept;
  static bool unpack_joint_fb_frame(const std::array<uint8_t, kFbFrameBytes>& in, uint8_t& seq_echo, double& q_rad, double& qd_rad_s, double& tau_nm) noexcept;

  hardware_interface::CallbackReturn on_init(const hardware_interface::HardwareInfo& info) override;
  std::vector<hardware_interface::StateInterface> export_state_interfaces() override;
  std::vector<hardware_interface::CommandInterface> export_command_interfaces() override;
  hardware_interface::CallbackReturn on_activate(const rclcpp_lifecycle::State& previous_state) override;
  hardware_interface::CallbackReturn on_deactivate(const rclcpp_lifecycle::State& previous_state) override;
  hardware_interface::return_type read(const rclcpp::Time& time, const rclcpp::Duration& period) override;
  hardware_interface::return_type write(const rclcpp::Time& time, const rclcpp::Duration& period) override;

 private:
  std::vector<double> hw_pos_;
  std::vector<double> hw_vel_;
  std::vector<double> hw_eff_;
  std::vector<double> hw_cmd_eff_;
  std::vector<uint8_t> last_seq_;
  std::vector<double> last_rx_s_;
  std::vector<std::array<uint8_t, kFbFrameBytes>> rx_frames_;
  std::vector<std::array<uint8_t, kCmdFrameBytes>> tx_frames_;
  uint8_t tx_seq_ = 0;
  uint32_t seq_gap_count_ = 0;
  std::string bus_type_ = "ethercat";
  std::string fallback_policy_ = "holding_brake_damped";
};

}  // namespace gait_exo_ros2_control
