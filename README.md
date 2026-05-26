# Hexmove Chassis Control

ROS2 Humble workspace for controlling a Hexmove/ECHO differential chassis over the USB serial communication interface.

This workspace contains:

- `xpkg_msgs`: custom ROS messages used by the chassis communication protocol
- `xpkg_comm`: USB serial/TCP communication bridge
- `xpkg_vehicle`: chassis driver node and keyboard teleop tool
- `xpkg_demo`: demo launch files for bringup and RViz
- `xpkg_urdf_echo`: ECHO chassis URDF and RViz configuration

## Environment

Tested with:

- Ubuntu 22.04
- ROS2 Humble
- Python 3.10 from the system ROS installation
- USB connection to the chassis communication board

Avoid running ROS2 Python nodes inside Anaconda/conda environments. If your shell shows `(base)`, deactivate it first:

```bash
conda deactivate
```

Then source ROS2:

```bash
source /opt/ros/humble/setup.bash
```

## Build

From the workspace root:

```bash
cd ~/tmp/2/sdk_echo_ws
source /opt/ros/humble/setup.bash
colcon build --cmake-args -DPYTHON_EXECUTABLE=/usr/bin/python3
source install/setup.bash
```

The ROS2 message definition uses `builtin_interfaces/Time` in `xpkg_msgs/msg/XmsgCommData.msg`, which is required by ROS2 Humble.

## USB Setup

Connect the chassis by USB and check that a serial device appears:

```bash
ls /dev/ttyUSB*
```

If the driver cannot access the USB device, install the udev rule from `xpkg_comm`:

```bash
sudo cp src/base/xpkg_comm/scripts/CAN_COM_HUB.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger
```

Reconnect the USB cable after updating udev rules.

## Bringup

Start the demo launch:

```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch src/demo/demo/demo_general_chassis/demo_vehicle/ROS2/launch/bringup_basic_ctrl.launch.py
```

The launch starts:

- `xnode_comm`
- `xnode_vehicle`
- `rviz2`

Expected successful log messages:

```text
xnode_vehicle: Vehicle online
xnode_vehicle: Vehicle enable
xnode_vehicle: Device type = ECHO
xnode_vehicle: ### Vehicle init finish ###
xnode_vehicle: =========== VEHICLE READY TO GO ===========
xnode_vehicle: mode change to 2
```

`mode change to 2` means the chassis is in CAN control mode.

## Manual Velocity Test

In another terminal:

```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.05, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}" -r 10
```

Stop the chassis:

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

Use very small speeds for the first test.

## Simple Keyboard Control

This repository includes a simplified ROS2 keyboard teleop node:

```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 run xpkg_vehicle simple_teleop_ros2 --ros-args \
  -p linear_speed:=0.03 \
  -p turn_speed:=0.15 \
  -p hold_timeout:=0.25
```

Controls:

```text
w / up       forward
s / down     backward
a / left     turn left
d / right    turn right
x            stop forward/backward
g            stop turning
space        stop all
+ / -        adjust linear speed
[ / ]        adjust turn speed
q            quit
```

The node publishes only:

- `linear.x`
- `angular.z`

It does not publish lateral movement. If no key input is received for `hold_timeout` seconds, it automatically publishes zero velocity.

## Troubleshooting

### Vehicle offline

If you see:

```text
xnode_vehicle: Vehicle offline,please check cable connection
```

Check:

- USB cable and chassis power
- `/dev/ttyUSB*` exists
- udev rule is installed
- `xnode_comm` is running with `com_enable: True` and `com_channel_xstd: True`

### Python rclpy import error

If you see an error involving `rclpy._rclpy_pybind11` and Python 3.12, deactivate conda:

```bash
conda deactivate
source /opt/ros/humble/setup.bash
source install/setup.bash
```

The included `simple_teleop_ros2` script uses `/usr/bin/python3` to avoid conda Python conflicts.

### Cannot move but `/cmd_vel` publishes

Check the vehicle state:

```bash
ros2 topic echo /xtopic_vehicle/device_state_json
```

The chassis should be enabled and in `work_mode` 2 for CAN control.
