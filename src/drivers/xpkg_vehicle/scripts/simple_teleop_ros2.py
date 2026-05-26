#!/usr/bin/python3

import select
import sys
import termios
import time
import tty

import rclpy
from geometry_msgs.msg import Twist


HELP = """\
Simple ECHO keyboard control
----------------------------
  w / up       set forward
  s / down     set backward
  a / left     set turn left
  d / right    set turn right
  x            stop forward/backward
  g            stop turning
  space        stop all
  + / -        adjust linear speed
  [ / ]        adjust turn speed
  q            quit

Press w then a/d for forward turning. Press s then a/d for backward turning.
The robot stops automatically shortly after keyboard input stops.
"""

KEY_BINDINGS = {
    "w": ("linear", 1.0),
    "s": ("linear", -1.0),
    "a": ("angular", 1.0),
    "d": ("angular", -1.0),
    "\x1b[A": ("linear", 1.0),
    "\x1b[B": ("linear", -1.0),
    "\x1b[D": ("angular", 1.0),
    "\x1b[C": ("angular", -1.0),
}


def read_key(timeout):
    tty.setraw(sys.stdin.fileno())
    ready, _, _ = select.select([sys.stdin], [], [], timeout)
    key = ""
    if ready:
        key = sys.stdin.read(1)
        if key == "\x1b":
            ready, _, _ = select.select([sys.stdin], [], [], 0.01)
            if ready:
                key += sys.stdin.read(2)
    return key


def publish_twist(pub, linear, angular):
    msg = Twist()
    msg.linear.x = linear
    msg.angular.z = angular
    pub.publish(msg)


def main():
    settings = termios.tcgetattr(sys.stdin)

    rclpy.init()
    node = rclpy.create_node("simple_teleop_ros2")
    pub = node.create_publisher(Twist, "/cmd_vel", 10)

    linear_speed = float(node.declare_parameter("linear_speed", 0.05).value)
    turn_speed = float(node.declare_parameter("turn_speed", 0.25).value)
    repeat_rate = float(node.declare_parameter("repeat_rate", 10.0).value)
    key_timeout = float(node.declare_parameter("key_timeout", 0.3).value)
    hold_timeout = float(node.declare_parameter("hold_timeout", 0.6).value)

    timeout = min(key_timeout, 1.0 / repeat_rate)
    x = 0.0
    th = 0.0
    last_motion_key_time = 0.0

    try:
        print(HELP)
        print(f"linear_speed={linear_speed:.3f} m/s, turn_speed={turn_speed:.3f} rad/s")
        print(f"hold_timeout={hold_timeout:.3f} s")
        while rclpy.ok():
            key = read_key(timeout)

            if key in KEY_BINDINGS:
                axis, value = KEY_BINDINGS[key]
                if axis == "linear":
                    x = value
                else:
                    th = value
                last_motion_key_time = time.monotonic()
            elif key == "x":
                x = 0.0
                last_motion_key_time = time.monotonic()
            elif key == "g":
                th = 0.0
                last_motion_key_time = time.monotonic()
            elif key == " ":
                x, th = 0.0, 0.0
                last_motion_key_time = time.monotonic()
            elif key == "+" or key == "=":
                linear_speed *= 1.1
                print(f"linear_speed={linear_speed:.3f} m/s")
            elif key == "-":
                linear_speed *= 0.9
                print(f"linear_speed={linear_speed:.3f} m/s")
            elif key == "]":
                turn_speed *= 1.1
                print(f"turn_speed={turn_speed:.3f} rad/s")
            elif key == "[":
                turn_speed *= 0.9
                print(f"turn_speed={turn_speed:.3f} rad/s")
            elif key == "q" or key == "\x03":
                break
            elif key == "":
                if time.monotonic() - last_motion_key_time > hold_timeout:
                    x, th = 0.0, 0.0
            else:
                x, th = 0.0, 0.0

            publish_twist(pub, x * linear_speed, th * turn_speed)
            rclpy.spin_once(node, timeout_sec=0.0)
    finally:
        publish_twist(pub, 0.0, 0.0)
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
