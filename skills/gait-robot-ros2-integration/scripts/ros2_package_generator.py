#!/usr/bin/env python3
"""ROS 2 Jazzy/Humble `ros2_control` ament_cmake C++20 package generator.

Zero-dependency (Python 3 stdlib only). Generates a complete colcon-ready package
containing:
  - package.xml, CMakeLists.txt, gait_exo_plugins.xml
  - include/<pkg>/core_math.hpp (standalone zero-heap C++20 DOB + Impedance + HOCBF + Safety)
  - include/<pkg>/gait_exo_hardware.hpp & src/gait_exo_hardware.cpp (SystemInterface)
  - include/<pkg>/gait_active_controller.hpp & src/gait_active_controller.cpp (ControllerInterface)
  - urdf/gait_exo.ros2_control.xacro
  - config/controllers.yaml (update_rate: 1000)
  - launch/bringup.launch.py
  - msg/GaitTelemetry.msg & srv/SetAssistMode.srv
"""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from typing import Dict, List

JOINTS: List[str] = [
    "left_hip_pitch",
    "left_knee_pitch",
    "left_ankle_pitch",
    "right_hip_pitch",
    "right_knee_pitch",
    "right_ankle_pitch",
]


def _mode_params(mode: str) -> Dict:
    if mode == "complete_sci":
        return {
            "bus_type": "ethercat",
            "max_torque": {"hip": 70.0, "knee": 60.0, "ankle": 60.0},
            "kp": 65.0,
            "kd": 7.5,
            "safe_damping": 5.0,
            "j_nom": 0.25,
            "b_nom": 0.85,
            "fallback": "holding_brake_damped",
        }
    return {
        "bus_type": "can_fd_dual",
        "max_torque": {"hip": 35.0, "knee": 30.0, "ankle": 25.0},
        "kp": 22.0,
        "kd": 2.4,
        "safe_damping": 2.2,
        "j_nom": 0.14,
        "b_nom": 0.22,
        "fallback": "compliant_release",
    }


def _joint_max_torque(joint: str, mode_p: Dict) -> float:
    if "hip" in joint:
        return mode_p["max_torque"]["hip"]
    if "knee" in joint:
        return mode_p["max_torque"]["knee"]
    return mode_p["max_torque"]["ankle"]


def _joint_rom(joint: str) -> tuple[float, float]:
    if "hip" in joint:
        return (-0.45, 1.20)
    if "knee" in joint:
        return (-0.05, 1.65)
    return (-0.50, 0.40)


def generate_ros2_package(
    out_dir: str | pathlib.Path,
    mode: str = "incomplete_qdd",
    package_name: str = "gait_exo_ros2_control",
    include_vision: bool = False,
    patient_mass_kg: float = 75.0,
    thigh_len_m: float = 0.429,
    shank_len_m: float = 0.431,
    foot_len_m: float = 0.255,
    foot_width_m: float = 0.095,
    ankle_height_m: float = 0.070,
    pelvis_width_m: float = 0.240,
) -> Dict:
    """Emit all ROS 2 package files into out_dir and return summary metadata."""
    if mode not in ("incomplete_qdd", "complete_sci"):
        raise ValueError("mode must be 'incomplete_qdd' or 'complete_sci'")
    mp = _mode_params(mode)
    root = pathlib.Path(out_dir)
    inc = root / "include" / package_name
    src = root / "src"
    urdf = root / "urdf"
    cfg = root / "config"
    launch = root / "launch"
    worlds = root / "worlds"
    msg = root / "msg"
    srv = root / "srv"
    for d in (inc, src, urdf, cfg, launch, worlds, msg, srv):
        d.mkdir(parents=True, exist_ok=True)

    package_xml = f"""<?xml version="1.0"?>
<?xml-model href="http://download.ros.org/schema/package_format3.xsd" schematypens="http://www.w3.org/2001/XMLSchema"?>
<package format="3">
  <name>{package_name}</name>
  <version>1.11.0</version>
  <description>ROS 2 Jazzy/Humble ros2_control hardware and active controller package for {mode} lower-limb gait robots.</description>
  <maintainer email="maintainer@example.org">Gait Robotics Maintainers</maintainer>
  <license>MIT</license>

  <buildtool_depend>ament_cmake</buildtool_depend>
  <buildtool_depend>rosidl_default_generators</buildtool_depend>

  <depend>controller_interface</depend>
  <depend>hardware_interface</depend>
  <depend>pluginlib</depend>
  <depend>rclcpp</depend>
  <depend>rclcpp_lifecycle</depend>
  <depend>realtime_tools</depend>
  <depend>std_msgs</depend>
{('  <depend>sensor_msgs</depend>' + chr(10)) if include_vision else ''}
  <exec_depend>rosidl_default_runtime</exec_depend>
  <exec_depend>controller_manager</exec_depend>
  <exec_depend>joint_state_broadcaster</exec_depend>
  <exec_depend>robot_state_publisher</exec_depend>
  <exec_depend>xacro</exec_depend>
  <exec_depend>ros_gz_sim</exec_depend>
  <exec_depend>gz_ros2_control</exec_depend>
{('  <exec_depend>image_transport</exec_depend>' + chr(10)) if include_vision else ''}

  <member_of_group>rosidl_interface_packages</member_of_group>

  <export>
    <build_type>ament_cmake</build_type>
  </export>
</package>
"""

    cmake = f"""cmake_minimum_required(VERSION 3.16)
project({package_name})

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

rosidl_generate_interfaces(${{PROJECT_NAME}}
  "msg/GaitTelemetry.msg"
  "srv/SetAssistMode.srv"
  DEPENDENCIES std_msgs
)

add_library(${{PROJECT_NAME}} SHARED
  src/gait_exo_hardware.cpp
  src/gait_active_controller.cpp
)
target_include_directories(${{PROJECT_NAME}} PUBLIC
  $<BUILD_INTERFACE:${{CMAKE_CURRENT_SOURCE_DIR}}/include>
  $<INSTALL_INTERFACE:include>
)
ament_target_dependencies(${{PROJECT_NAME}}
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

install(TARGETS ${{PROJECT_NAME}} DESTINATION lib)
install(DIRECTORY include/ DESTINATION include)
install(DIRECTORY urdf config launch worlds DESTINATION share/${{PROJECT_NAME}})
install(FILES gait_exo_plugins.xml DESTINATION share/${{PROJECT_NAME}})

ament_package()
"""

    plugins_xml = f"""<library path="{package_name}">
  <class name="{package_name}/GaitExoHardwareInterface"
         type="{package_name}::GaitExoHardwareInterface"
         base_class_type="hardware_interface::SystemInterface">
    <description>Hardware SystemInterface for lower-limb gait robot ({mode}, {mp['bus_type']}).</description>
  </class>
  <class name="{package_name}/GaitActiveController"
         type="{package_name}::GaitActiveController"
         base_class_type="controller_interface::ControllerInterface">
    <description>Real-time 1 kHz active controller with DOB, impedance, Ames HOCBF, and IEC 80601-2-78 safety.</description>
  </class>
</library>
"""

    core_math_hpp = """// Standalone zero-heap C++20 active control core (no ROS dependencies).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace gait_exo_core {

struct JointParams {
  double j_nom = 0.14;
  double b_nom = 0.22;
  double m_l_g = 5.0;
  double coulomb_nm = 0.18;
  double omega_q = 94.2477796;  // 2*pi*15 Hz
  double kp = 22.0;
  double kd = 2.4;
  double rom_min_rad = -0.45;
  double rom_max_rad = 1.20;
  double max_torque_nm = 35.0;
  double max_rate_nm_s = 250.0;
  double safe_damping = 2.2;
  double watchdog_s = 0.008;
  double cbf_a1 = 12.0;
  double cbf_a2 = 8.0;
};

struct SafetyFlags {
  static constexpr uint32_t kWatchdog = (1u << 0);
  static constexpr uint32_t kCbf      = (1u << 1);
  static constexpr uint32_t kSlew     = (1u << 2);
  static constexpr uint32_t kClamp    = (1u << 3);
};

class JointActiveCore {
 public:
  explicit JointActiveCore(const JointParams& p = JointParams{}) noexcept : p_(p) {}

  void reset() noexcept {
    dob_z_ = 0.0;
    prev_tau_ = 0.0;
    last_d_hat_ = 0.0;
  }

  double step(double q, double q_dot, double q_d, double q_d_dot,
              double tau_ff, double dt, double cmd_age_s,
              uint32_t& flags) noexcept {
    flags = 0u;
    if (cmd_age_s > p_.watchdog_s) {
      flags |= SafetyFlags::kWatchdog;
      return finalize(-p_.safe_damping * q_dot, dt, flags);
    }

    const double dz = -p_.omega_q * dob_z_ +
                      p_.omega_q * (prev_tau_ + p_.omega_q * p_.j_nom * q_dot - p_.b_nom * q_dot);
    dob_z_ += dz * dt;
    last_d_hat_ = p_.omega_q * p_.j_nom * q_dot - dob_z_;

    const double g_ff = p_.m_l_g * std::sin(q);
    const double f_ff = p_.b_nom * q_dot + p_.coulomb_nm * std::tanh(q_dot / 0.05);
    double u = p_.kp * (q_d - q) + p_.kd * (q_d_dot - q_dot) + tau_ff + g_ff + f_ff - 0.5 * last_d_hat_;

    const double u_max_cbf = p_.j_nom * (p_.cbf_a1 * p_.cbf_a2 * (p_.rom_max_rad - q) - (p_.cbf_a1 + p_.cbf_a2) * q_dot);
    const double u_min_cbf = p_.j_nom * (-(p_.cbf_a1 + p_.cbf_a2) * q_dot - p_.cbf_a1 * p_.cbf_a2 * (q - p_.rom_min_rad));
    const double u_cbf = std::clamp(u, u_min_cbf, u_max_cbf);
    if (std::abs(u_cbf - u) > 1e-9) {
      flags |= SafetyFlags::kCbf;
    }
    return finalize(u_cbf, dt, flags);
  }

 private:
  double finalize(double tau, double dt, uint32_t& flags) noexcept {
    const double max_step = p_.max_rate_nm_s * dt;
    const double delta = tau - prev_tau_;
    if (std::abs(delta) > max_step) {
      flags |= SafetyFlags::kSlew;
      tau = prev_tau_ + std::copysign(max_step, delta);
    }
    const double clamped = std::clamp(tau, -p_.max_torque_nm, p_.max_torque_nm);
    if (clamped != tau) {
      flags |= SafetyFlags::kClamp;
    }
    prev_tau_ = clamped;
    return clamped;
  }

  JointParams p_;
  double dob_z_ = 0.0;
  double prev_tau_ = 0.0;
  double last_d_hat_ = 0.0;
};

}  // namespace gait_exo_core
"""

    hw_hpp = f"""#pragma once
#include <array>
#include <cstdint>
#include <string>
#include <vector>
#include "hardware_interface/system_interface.hpp"
#include "hardware_interface/types/hardware_interface_return_values.hpp"
#include "rclcpp_lifecycle/state.hpp"

namespace {package_name} {{

class GaitExoHardwareInterface : public hardware_interface::SystemInterface {{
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
  std::string bus_type_ = "{mp['bus_type']}";
  std::string fallback_policy_ = "{mp['fallback']}";
}};

}}  // namespace {package_name}
"""

    hw_cpp = f"""#include "{package_name}/gait_exo_hardware.hpp"
#include <algorithm>
#include "hardware_interface/types/hardware_interface_type_values.hpp"
#include "pluginlib/class_list_macros.hpp"

namespace {package_name} {{

hardware_interface::CallbackReturn GaitExoHardwareInterface::on_init(
    const hardware_interface::HardwareInfo& info) {{
  if (hardware_interface::SystemInterface::on_init(info) !=
      hardware_interface::CallbackReturn::SUCCESS) {{
    return hardware_interface::CallbackReturn::ERROR;
  }}
  const auto n = info_.joints.size();
  hw_pos_.assign(n, 0.0);
  hw_vel_.assign(n, 0.0);
  hw_eff_.assign(n, 0.0);
  hw_cmd_eff_.assign(n, 0.0);
  last_seq_.assign(n, 0U);
  last_rx_s_.assign(n, 0.0);
  rx_frames_.assign(n, {{}});
  tx_frames_.assign(n, {{}});
  return hardware_interface::CallbackReturn::SUCCESS;
}}

uint16_t GaitExoHardwareInterface::crc16_ccitt(const uint8_t* data, size_t len) noexcept {{
  uint16_t crc = 0xFFFFU;
  for (size_t i = 0; i < len; ++i) {{
    crc ^= static_cast<uint16_t>(static_cast<uint16_t>(data[i]) << 8U);
    for (int b = 0; b < 8; ++b) {{
      crc = (crc & 0x8000U) ? static_cast<uint16_t>((crc << 1U) ^ 0x1021U) : static_cast<uint16_t>(crc << 1U);
    }}
  }}
  return crc;
}}

void GaitExoHardwareInterface::pack_joint_cmd_frame(
    uint8_t seq, double tau_nm, double q_ref_rad, std::array<uint8_t, kCmdFrameBytes>& out) noexcept {{
  const auto q_mrad = static_cast<int32_t>(q_ref_rad * 1000.0);
  const auto tau_mnm = static_cast<int32_t>(tau_nm * 1000.0);
  out[0] = 2U;  // GAIT_JMODE_TORQUE
  out[1] = seq;
  out[2] = 0U; out[3] = 0U;  // kp_q8_8
  out[4] = 0U; out[5] = 0U;  // kd_q8_8
  const auto qu = static_cast<uint32_t>(q_mrad);
  const auto tu = static_cast<uint32_t>(tau_mnm);
  for (size_t k = 0; k < 4; ++k) {{
    out[6 + k] = static_cast<uint8_t>((qu >> (8U * k)) & 0xFFU);
    out[10 + k] = static_cast<uint8_t>((tu >> (8U * k)) & 0xFFU);
  }}
  const uint16_t crc = crc16_ccitt(out.data(), 14U);
  out[14] = static_cast<uint8_t>(crc & 0xFFU);
  out[15] = static_cast<uint8_t>((crc >> 8U) & 0xFFU);
}}

bool GaitExoHardwareInterface::unpack_joint_fb_frame(
    const std::array<uint8_t, kFbFrameBytes>& in, uint8_t& seq_echo, double& q_rad, double& qd_rad_s, double& tau_nm) noexcept {{
  const uint16_t rx_crc = static_cast<uint16_t>(in[22] | (static_cast<uint16_t>(in[23]) << 8U));
  if (rx_crc != crc16_ccitt(in.data(), 22U)) {{
    return false;
  }}
  auto get_i32 = [&](size_t off) -> int32_t {{
    return static_cast<int32_t>(
        static_cast<uint32_t>(in[off]) | (static_cast<uint32_t>(in[off + 1]) << 8U) |
        (static_cast<uint32_t>(in[off + 2]) << 16U) | (static_cast<uint32_t>(in[off + 3]) << 24U));
  }};
  seq_echo = in[2];
  q_rad = static_cast<double>(get_i32(4)) * 1e-3;
  qd_rad_s = static_cast<double>(get_i32(8)) * 1e-3;
  tau_nm = static_cast<double>(get_i32(12)) * 1e-3;
  return true;
}}

std::vector<hardware_interface::StateInterface> GaitExoHardwareInterface::export_state_interfaces() {{
  std::vector<hardware_interface::StateInterface> out;
  for (size_t i = 0; i < info_.joints.size(); ++i) {{
    out.emplace_back(info_.joints[i].name, hardware_interface::HW_IF_POSITION, &hw_pos_[i]);
    out.emplace_back(info_.joints[i].name, hardware_interface::HW_IF_VELOCITY, &hw_vel_[i]);
    out.emplace_back(info_.joints[i].name, hardware_interface::HW_IF_EFFORT, &hw_eff_[i]);
  }}
  return out;
}}

std::vector<hardware_interface::CommandInterface> GaitExoHardwareInterface::export_command_interfaces() {{
  std::vector<hardware_interface::CommandInterface> out;
  for (size_t i = 0; i < info_.joints.size(); ++i) {{
    out.emplace_back(info_.joints[i].name, hardware_interface::HW_IF_EFFORT, &hw_cmd_eff_[i]);
  }}
  return out;
}}

hardware_interface::CallbackReturn GaitExoHardwareInterface::on_activate(
    const rclcpp_lifecycle::State&) {{
  std::fill(hw_cmd_eff_.begin(), hw_cmd_eff_.end(), 0.0);
  return hardware_interface::CallbackReturn::SUCCESS;
}}

hardware_interface::CallbackReturn GaitExoHardwareInterface::on_deactivate(
    const rclcpp_lifecycle::State&) {{
  // Fallback policy: {mp['fallback']} (wire holding brake coil / damped ramp here)
  std::fill(hw_cmd_eff_.begin(), hw_cmd_eff_.end(), 0.0);
  return hardware_interface::CallbackReturn::SUCCESS;
}}

hardware_interface::return_type GaitExoHardwareInterface::read(
    const rclcpp::Time& time, const rclcpp::Duration&) {{
  const double now_s = time.seconds();
  for (size_t i = 0; i < hw_pos_.size(); ++i) {{
    uint8_t seq_echo = 0U;
    double q = hw_pos_[i], qd = hw_vel_[i], tau = hw_eff_[i];
    if (unpack_joint_fb_frame(rx_frames_[i], seq_echo, q, qd, tau)) {{
      if (last_rx_s_[i] > 0.0 && seq_echo != static_cast<uint8_t>(last_seq_[i] + 1U)) {{
        ++seq_gap_count_;
      }}
      hw_pos_[i] = q;
      hw_vel_[i] = qd;
      hw_eff_[i] = tau;
      last_seq_[i] = seq_echo;
      last_rx_s_[i] = now_s;
    }} else if (last_rx_s_[i] > 0.0 && (now_s - last_rx_s_[i]) > kWatchdogTimeoutS) {{
      hw_cmd_eff_[i] = 0.0;  // Safe local fallback on stale feedback
    }}
  }}
  return hardware_interface::return_type::OK;
}}

hardware_interface::return_type GaitExoHardwareInterface::write(
    const rclcpp::Time&, const rclcpp::Duration&) {{
  ++tx_seq_;
  for (size_t i = 0; i < hw_cmd_eff_.size(); ++i) {{
    pack_joint_cmd_frame(tx_seq_, hw_cmd_eff_[i], hw_pos_[i], tx_frames_[i]);
  }}
  return hardware_interface::return_type::OK;
}}

}}  // namespace {package_name}

PLUGINLIB_EXPORT_CLASS({package_name}::GaitExoHardwareInterface, hardware_interface::SystemInterface)
"""

    ctrl_hpp = f"""#pragma once
#include <array>
#include <string>
#include <vector>
#include "controller_interface/controller_interface.hpp"
#include "{package_name}/core_math.hpp"
#include "realtime_tools/realtime_buffer.hpp"

namespace {package_name} {{

struct AssistTarget {{
  std::array<double, 6> q_d{{}};
  std::array<double, 6> qd_d{{}};
  std::array<double, 6> tau_ff{{}};
  double timestamp_s = 0.0;
}};

class GaitActiveController : public controller_interface::ControllerInterface {{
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
  std::array<gait_exo_core::JointActiveCore, 6> cores_{{{{}}}};
  realtime_tools::RealtimeBuffer<AssistTarget> target_buf_;
}};

}}  // namespace {package_name}
"""

    ctrl_cpp = f"""#include "{package_name}/gait_active_controller.hpp"
#include "hardware_interface/types/hardware_interface_type_values.hpp"
#include "pluginlib/class_list_macros.hpp"

namespace {package_name} {{

controller_interface::CallbackReturn GaitActiveController::on_init() {{
  auto_declare<std::vector<std::string>>("joints", {{}});
  return controller_interface::CallbackReturn::SUCCESS;
}}

controller_interface::InterfaceConfiguration GaitActiveController::command_interface_configuration() const {{
  controller_interface::InterfaceConfiguration cfg;
  cfg.type = controller_interface::interface_configuration_type::INDIVIDUAL;
  for (const auto& j : joint_names_) {{
    cfg.names.push_back(j + "/" + hardware_interface::HW_IF_EFFORT);
  }}
  return cfg;
}}

controller_interface::InterfaceConfiguration GaitActiveController::state_interface_configuration() const {{
  controller_interface::InterfaceConfiguration cfg;
  cfg.type = controller_interface::interface_configuration_type::INDIVIDUAL;
  for (const auto& j : joint_names_) {{
    cfg.names.push_back(j + "/" + hardware_interface::HW_IF_POSITION);
    cfg.names.push_back(j + "/" + hardware_interface::HW_IF_VELOCITY);
    cfg.names.push_back(j + "/" + hardware_interface::HW_IF_EFFORT);
  }}
  return cfg;
}}

controller_interface::CallbackReturn GaitActiveController::on_configure(const rclcpp_lifecycle::State&) {{
  joint_names_ = get_node()->get_parameter("joints").as_string_array();
  if (joint_names_.size() != 6) {{
    return controller_interface::CallbackReturn::ERROR;
  }}
  return controller_interface::CallbackReturn::SUCCESS;
}}

controller_interface::CallbackReturn GaitActiveController::on_activate(const rclcpp_lifecycle::State&) {{
  for (auto& c : cores_) c.reset();
  target_buf_.writeFromNonRT(AssistTarget{{}});
  return controller_interface::CallbackReturn::SUCCESS;
}}

controller_interface::CallbackReturn GaitActiveController::on_deactivate(const rclcpp_lifecycle::State&) {{
  for (auto& ci : command_interfaces_) ci.set_value(0.0);
  return controller_interface::CallbackReturn::SUCCESS;
}}

controller_interface::return_type GaitActiveController::update(
    const rclcpp::Time& time, const rclcpp::Duration& period) {{
  const auto* tgt = target_buf_.readFromRT();
  const double dt = period.seconds();
  const double cmd_age_s = (tgt->timestamp_s > 0.0) ? (time.seconds() - tgt->timestamp_s) : 0.0;
  for (size_t i = 0; i < 6; ++i) {{
    const double q = state_interfaces_[i * 3 + 0].get_value();
    const double qd = state_interfaces_[i * 3 + 1].get_value();
    uint32_t flags = 0u;
    const double tau = cores_[i].step(q, qd, tgt->q_d[i], tgt->qd_d[i], tgt->tau_ff[i], dt, cmd_age_s, flags);
    command_interfaces_[i].set_value(tau);
  }}
  return controller_interface::return_type::OK;
}}

}}  // namespace {package_name}

PLUGINLIB_EXPORT_CLASS({package_name}::GaitActiveController, controller_interface::ControllerInterface)
"""

    joint_xml_blocks = []
    for j in JOINTS:
        mt = _joint_max_torque(j, mp)
        joint_xml_blocks.append(f"""    <joint name="{j}">
      <command_interface name="effort">
        <param name="min">{-mt}</param>
        <param name="max">{mt}</param>
      </command_interface>
      <state_interface name="position"/>
      <state_interface name="velocity"/>
      <state_interface name="effort"/>
    </joint>""")

    xacro_xml = f"""<?xml version="1.0"?>
<robot xmlns:xacro="http://www.ros.org/wiki/xacro" name="gait_exo_{mode}">
  <xacro:arg name="use_mock_hardware" default="true"/>
  <xacro:arg name="use_gazebo" default="false"/>
  <xacro:arg name="mode" default="{mode}"/>
  <ros2_control name="GaitExoSystem" type="system">
    <hardware>
      <xacro:if value="$(arg use_gazebo)">
        <plugin>gz_ros2_control/GazeboSimSystem</plugin>
      </xacro:if>
      <xacro:unless value="$(arg use_gazebo)">
        <xacro:if value="$(arg use_mock_hardware)">
          <plugin>mock_components/GenericSystem</plugin>
        </xacro:if>
        <xacro:unless value="$(arg use_mock_hardware)">
          <plugin>{package_name}/GaitExoHardwareInterface</plugin>
          <param name="mode">$(arg mode)</param>
          <param name="bus_type">{mp['bus_type']}</param>
        </xacro:unless>
      </xacro:unless>
    </hardware>
{chr(10).join(joint_xml_blocks)}
  </ros2_control>
  <xacro:if value="$(arg use_gazebo)">
    <gazebo>
      <plugin filename="gz_ros2_control-system" name="gz_ros2_control::GazeboSimROS2ControlPlugin">
        <parameters>$(find {package_name})/config/controllers.yaml</parameters>
      </plugin>
    </gazebo>
  </xacro:if>
</robot>
"""

    yaml_joints = "\n".join(f"      - {j}" for j in JOINTS)
    yaml_max_t = "\n".join(f"      {j}: {_joint_max_torque(j, mp)}" for j in JOINTS)
    yaml_rom_min = "\n".join(f"      {j}: {_joint_rom(j)[0]}" for j in JOINTS)
    yaml_rom_max = "\n".join(f"      {j}: {_joint_rom(j)[1]}" for j in JOINTS)
    controllers_yaml = f"""controller_manager:
  ros__parameters:
    update_rate: 1000  # Hz

    joint_state_broadcaster:
      type: joint_state_broadcaster/JointStateBroadcaster

    gait_active_controller:
      type: {package_name}/GaitActiveController

gait_active_controller:
  ros__parameters:
    mode: "{mode}"
    bus_type: "{mp['bus_type']}"
    fallback_policy: "{mp['fallback']}"
    joints:
{yaml_joints}
    kp_base: {mp['kp']}
    kd_base: {mp['kd']}
    safe_damping: {mp['safe_damping']}
    max_torque_nm:
{yaml_max_t}
    rom_min_rad:
{yaml_rom_min}
    rom_max_rad:
{yaml_rom_max}
    anthropometry:
      patient_mass_kg: {patient_mass_kg:.3f}
      thigh_len_m: {thigh_len_m:.4f}
      shank_len_m: {shank_len_m:.4f}
      foot_len_m: {foot_len_m:.4f}
      foot_width_m: {foot_width_m:.4f}
      ankle_height_m: {ankle_height_m:.4f}
      pelvis_width_m: {pelvis_width_m:.4f}
"""

    launch_py = f"""from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    use_mock = LaunchConfiguration("use_mock_hardware")
    mode = LaunchConfiguration("mode")

    pkg_share = FindPackageShare("{package_name}")
    robot_description = {{
        "robot_description": Command([
            FindExecutable(name="xacro"), " ",
            PathJoinSubstitution([pkg_share, "urdf", "gait_exo.ros2_control.xacro"]),
            " use_mock_hardware:=", use_mock,
            " mode:=", mode,
        ])
    }}
    controllers_yaml = PathJoinSubstitution([pkg_share, "config", "controllers.yaml"])

    return LaunchDescription([
        DeclareLaunchArgument("use_mock_hardware", default_value="true"),
        DeclareLaunchArgument("mode", default_value="{mode}"),
        Node(package="robot_state_publisher", executable="robot_state_publisher", parameters=[robot_description]),
        Node(package="controller_manager", executable="ros2_control_node", parameters=[robot_description, controllers_yaml]),
        Node(package="controller_manager", executable="spawner", arguments=["joint_state_broadcaster"]),
        Node(package="controller_manager", executable="spawner", arguments=["gait_active_controller"]),
    ])
"""

    telemetry_msg = """std_msgs/Header header
float32 gait_phase_0_1
uint8 rancho_phase
float64[6] joint_pos_rad
float64[6] joint_vel_rad_s
float64[6] joint_torque_cmd_nm
float64[6] joint_torque_meas_nm
float64[6] est_human_torque_nm
float32 mtc_cm
float32 freeze_index
uint32 safety_flags
"""

    assist_srv = """# Modes: 0=OFF, 1=TRANSPARENT, 2=AAN, 3=FULL_TRAJECTORY, 4=EXERCISE
uint8 mode
uint8 assist_level
bool clear_fault
---
bool accepted
string message
"""

    gait_lab_sdf = """<?xml version="1.0" ?>
<sdf version="1.9">
  <world name="gait_rehab_lab">
    <physics name="1khz_ode" type="ode">
      <max_step_size>0.001</max_step_size>
      <real_time_factor>1.0</real_time_factor>
      <real_time_update_rate>1000</real_time_update_rate>
    </physics>
    <gravity>0 0 -9.81</gravity>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>

    <model name="ground_plane">
      <static>true</static>
      <link name="link">
        <collision name="collision">
          <geometry><plane><normal>0 0 1</normal><size>20 20</size></plane></geometry>
          <surface><friction><ode><mu>1.0</mu><mu2>1.0</mu2></ode></friction></surface>
        </collision>
        <visual name="visual">
          <geometry><plane><normal>0 0 1</normal><size>20 20</size></plane></geometry>
        </visual>
      </link>
    </model>

    <model name="rehab_ramp_5deg">
      <static>true</static>
      <pose>1.8 0 0.07 0 -0.087266 0</pose>
      <link name="ramp_link">
        <collision name="collision"><geometry><box><size>1.6 1.2 0.04</size></box></geometry></collision>
        <visual name="visual"><geometry><box><size>1.6 1.2 0.04</size></box></geometry></visual>
      </link>
    </model>
  </world>
</sdf>
"""

    vision_bridge_args = (
        '"/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image", '
        '"/camera/depth_image@sensor_msgs/msg/Image[gz.msgs.Image", '
        '"/camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo", '
        if include_vision else ""
    )
    gazebo_launch_py = f"""from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    pkg_share = FindPackageShare("{package_name}")
    world_path = PathJoinSubstitution([pkg_share, "worlds", "gait_lab.sdf"])
    robot_description = {{
        "robot_description": Command([
            FindExecutable(name="xacro"), " ",
            PathJoinSubstitution([pkg_share, "urdf", "gait_exo.ros2_control.xacro"]),
            " use_gazebo:=true use_mock_hardware:=false mode:={mode}",
        ])
    }}
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([FindPackageShare("ros_gz_sim"), "launch", "gz_sim.launch.py"])
        ]),
        launch_arguments={{"gz_args": ["-r ", world_path]}}.items(),
    )
    return LaunchDescription([
        gz_sim,
        Node(package="robot_state_publisher", executable="robot_state_publisher", parameters=[robot_description, {{"use_sim_time": True}}]),
        Node(package="ros_gz_sim", executable="create", arguments=["-topic", "robot_description", "-name", "gait_exo", "-z", "0.95"]),
        Node(package="ros_gz_bridge", executable="parameter_bridge", arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock", {vision_bridge_args}]),
        Node(package="controller_manager", executable="spawner", arguments=["joint_state_broadcaster", "--controller-manager-timeout", "30"]),
        Node(package="controller_manager", executable="spawner", arguments=["gait_active_controller", "--controller-manager-timeout", "30"]),
    ])
"""

    files = {
        root / "package.xml": package_xml,
        root / "CMakeLists.txt": cmake,
        root / "gait_exo_plugins.xml": plugins_xml,
        inc / "core_math.hpp": core_math_hpp,
        inc / "gait_exo_hardware.hpp": hw_hpp,
        src / "gait_exo_hardware.cpp": hw_cpp,
        inc / "gait_active_controller.hpp": ctrl_hpp,
        src / "gait_active_controller.cpp": ctrl_cpp,
        urdf / "gait_exo.ros2_control.xacro": xacro_xml,
        cfg / "controllers.yaml": controllers_yaml,
        launch / "bringup.launch.py": launch_py,
        launch / "gazebo_sim.launch.py": gazebo_launch_py,
        worlds / "gait_lab.sdf": gait_lab_sdf,
        msg / "GaitTelemetry.msg": telemetry_msg,
        srv / "SetAssistMode.srv": assist_srv,
    }
    if include_vision:
        files[cfg / "vision_perception.yaml"] = f"""# Layer 1 Onboard RGB-D Vision Perception Config ({mode})
# Safety invariant: NEVER outputs raw motor torques; > 200 ms falls back to Layer 0 IMU + FSR.
vision_perception:
  ros__parameters:
    camera_frame: ego_rgbd_cam_optical_frame
    mount: pelvis_front
    pitch_deg: -35.0
    rate_hz: 30.0
    qos_reliability: best_effort
    qos_depth: 1
    min_confidence: 0.80
    hysteresis_frames: 3
    watchdog_timeout_ms: 200.0
    obstacle_stop_dist_m: 0.70
    require_confirm_for_stairs: {"true" if mode == "complete_sci" else "false"}
    fallback_source: imu_fsr_nominal
    privacy_save_raw_video: false
"""
    for path, content in files.items():
        path.write_text(content, encoding="utf-8")

    return {
        "package_name": package_name,
        "mode": mode,
        "bus_type": mp["bus_type"],
        "out_dir": str(root),
        "files_generated": len(files),
        "file_list": sorted(str(p.relative_to(root)) for p in files),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate ROS 2 ros2_control C++20 package")
    parser.add_argument("--mode", choices=["incomplete_qdd", "complete_sci"], default="incomplete_qdd")
    parser.add_argument("--package-name", type=str, default="gait_exo_ros2_control")
    parser.add_argument("--include-vision", action="store_true", help="Include RGB-D vision config, deps & ros_gz_bridge topics")
    parser.add_argument("--mass", type=float, default=75.0, help="Patient mass in kg")
    parser.add_argument("--thigh-len", type=float, default=0.429, help="Thigh length in meters")
    parser.add_argument("--shank-len", type=float, default=0.431, help="Shank length in meters")
    parser.add_argument("--foot-len", type=float, default=0.255, help="Foot length in meters")
    parser.add_argument("--foot-width", type=float, default=0.095, help="Foot width in meters")
    parser.add_argument("--ankle-height", type=float, default=0.070, help="Ankle height in meters")
    parser.add_argument("--pelvis-width", type=float, default=0.240, help="Pelvis width in meters")
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    anthro = dict(
        patient_mass_kg=args.mass,
        thigh_len_m=args.thigh_len,
        shank_len_m=args.shank_len,
        foot_len_m=args.foot_len,
        foot_width_m=args.foot_width,
        ankle_height_m=args.ankle_height,
        pelvis_width_m=args.pelvis_width,
    )
    if args.out_dir:
        res = generate_ros2_package(args.out_dir, args.mode, args.package_name, include_vision=args.include_vision, **anthro)
        print(json.dumps(res, indent=2))
    elif args.demo:
        with tempfile.TemporaryDirectory() as tmp:
            res = generate_ros2_package(pathlib.Path(tmp) / args.package_name, args.mode, args.package_name, include_vision=args.include_vision, **anthro)
            res["out_dir"] = "<tempdir>"
            print(json.dumps(res, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
