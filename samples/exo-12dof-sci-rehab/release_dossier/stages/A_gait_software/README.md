# 정상 보행 교정 로봇 소프트웨어 — 완전마비 척수손상 (SCI AIS A/B) (Complete Spinal Cord Injury (AIS A/B))

- **타깃 관절:** `hip`
- **권장 구동기:** High-ratio Harmonic / Planetary (60:1) + NC Holding Brake
- **합성 제어 법칙:** HZD/CTC Full Trajectory + Velocity-Form DOB + Ames HOCBF
- **안전 폴백:** `holding_brake_damped`
- **규제 트랙:** IEC 80601-2-78:2019+AMD1:2024 / IEC 60601-1 / ISO 14971
- **근거:** Miller et al. (2016): 76% unassisted ambulation post-training.

## 실행 방법

```bash
# 1. 정상 보행 교정 전/후(Unassisted vs Assisted) 시뮬레이션 검증
uv run python python/normal_gait_controller.py --simulate

# 2. 생성된 C++20 / C99 헤더 사용 위치
#    cpp/active_joint_controller.hpp  (ros2_control 1 kHz loop, noexcept, zero-heap)
#    c/stm32_joint_controller.h       (STM32 1 kHz ISR)
# 3. ROS 2 워크스페이스 빌드: colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release
```

> **주의:** 본 생성 코드는 연구·교육·시뮬레이션·프로토타이핑 용도입니다. 실제 인체 적용 전 HIL 시험, **IEC 80601-2-78 / ISO 13482** 적합성 검증 및 규제 인허가가 필수입니다.
