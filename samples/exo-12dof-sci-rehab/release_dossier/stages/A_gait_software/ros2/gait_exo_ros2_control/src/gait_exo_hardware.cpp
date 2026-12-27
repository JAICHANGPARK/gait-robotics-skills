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
  last_seq_.assign(n, 0U);
  last_rx_s_.assign(n, 0.0);
  rx_frames_.assign(n, {});
  tx_frames_.assign(n, {});
  return hardware_interface::CallbackReturn::SUCCESS;
}

uint16_t GaitExoHardwareInterface::crc16_ccitt(const uint8_t* data, size_t len) noexcept {
  uint16_t crc = 0xFFFFU;
  for (size_t i = 0; i < len; ++i) {
    crc ^= static_cast<uint16_t>(static_cast<uint16_t>(data[i]) << 8U);
    for (int b = 0; b < 8; ++b) {
      crc = (crc & 0x8000U) ? static_cast<uint16_t>((crc << 1U) ^ 0x1021U) : static_cast<uint16_t>(crc << 1U);
    }
  }
  return crc;
}

void GaitExoHardwareInterface::pack_joint_cmd_frame(
    uint8_t seq, double tau_nm, double q_ref_rad, std::array<uint8_t, kCmdFrameBytes>& out) noexcept {
  const auto q_mrad = static_cast<int32_t>(q_ref_rad * 1000.0);
  const auto tau_mnm = static_cast<int32_t>(tau_nm * 1000.0);
  out[0] = 2U;  // GAIT_JMODE_TORQUE
  out[1] = seq;
  out[2] = 0U; out[3] = 0U;  // kp_q8_8
  out[4] = 0U; out[5] = 0U;  // kd_q8_8
  const auto qu = static_cast<uint32_t>(q_mrad);
  const auto tu = static_cast<uint32_t>(tau_mnm);
  for (size_t k = 0; k < 4; ++k) {
    out[6 + k] = static_cast<uint8_t>((qu >> (8U * k)) & 0xFFU);
    out[10 + k] = static_cast<uint8_t>((tu >> (8U * k)) & 0xFFU);
  }
  const uint16_t crc = crc16_ccitt(out.data(), 14U);
  out[14] = static_cast<uint8_t>(crc & 0xFFU);
  out[15] = static_cast<uint8_t>((crc >> 8U) & 0xFFU);
}

bool GaitExoHardwareInterface::unpack_joint_fb_frame(
    const std::array<uint8_t, kFbFrameBytes>& in, uint8_t& seq_echo, double& q_rad, double& qd_rad_s, double& tau_nm) noexcept {
  const uint16_t rx_crc = static_cast<uint16_t>(in[22] | (static_cast<uint16_t>(in[23]) << 8U));
  if (rx_crc != crc16_ccitt(in.data(), 22U)) {
    return false;
  }
  auto get_i32 = [&](size_t off) -> int32_t {
    return static_cast<int32_t>(
        static_cast<uint32_t>(in[off]) | (static_cast<uint32_t>(in[off + 1]) << 8U) |
        (static_cast<uint32_t>(in[off + 2]) << 16U) | (static_cast<uint32_t>(in[off + 3]) << 24U));
  };
  seq_echo = in[2];
  q_rad = static_cast<double>(get_i32(4)) * 1e-3;
  qd_rad_s = static_cast<double>(get_i32(8)) * 1e-3;
  tau_nm = static_cast<double>(get_i32(12)) * 1e-3;
  return true;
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
    const rclcpp::Time& time, const rclcpp::Duration&) {
  const double now_s = time.seconds();
  for (size_t i = 0; i < hw_pos_.size(); ++i) {
    uint8_t seq_echo = 0U;
    double q = hw_pos_[i], qd = hw_vel_[i], tau = hw_eff_[i];
    if (unpack_joint_fb_frame(rx_frames_[i], seq_echo, q, qd, tau)) {
      if (last_rx_s_[i] > 0.0 && seq_echo != static_cast<uint8_t>(last_seq_[i] + 1U)) {
        ++seq_gap_count_;
      }
      hw_pos_[i] = q;
      hw_vel_[i] = qd;
      hw_eff_[i] = tau;
      last_seq_[i] = seq_echo;
      last_rx_s_[i] = now_s;
    } else if (last_rx_s_[i] > 0.0 && (now_s - last_rx_s_[i]) > kWatchdogTimeoutS) {
      hw_cmd_eff_[i] = 0.0;  // Safe local fallback on stale feedback
    }
  }
  return hardware_interface::return_type::OK;
}

hardware_interface::return_type GaitExoHardwareInterface::write(
    const rclcpp::Time&, const rclcpp::Duration&) {
  ++tx_seq_;
  for (size_t i = 0; i < hw_cmd_eff_.size(); ++i) {
    pack_joint_cmd_frame(tx_seq_, hw_cmd_eff_[i], hw_pos_[i], tx_frames_[i]);
  }
  return hardware_interface::return_type::OK;
}

}  // namespace gait_exo_ros2_control

PLUGINLIB_EXPORT_CLASS(gait_exo_ros2_control::GaitExoHardwareInterface, hardware_interface::SystemInterface)
