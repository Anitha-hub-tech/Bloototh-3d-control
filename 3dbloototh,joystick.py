import serial
import time
import threading
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import utils.transport
import utils.session
# ----- SERIAL CONFIGURATION -----
PORT = 'COM5'       # Update as necessary
BAUD = 115200
WINDOW = 200
HEARTBEAT_INTERVAL = 2.0

ser = serial.Serial(PORT, BAUD, timeout=1)
time.sleep(2)

# ----- DATA BUFFERS -----
pitch_buf = deque(maxlen=WINDOW)
roll_buf  = deque(maxlen=WINDOW)
yaw_buf   = deque(maxlen=WINDOW)
x_idx     = deque(maxlen=WINDOW)

# ----- HEARTBEAT THREAD -----
def heartbeat():
    """Send periodic 'ping' signals to maintain Bluetooth connection."""
    while True:
        try:
            ser.write(b'ping\n')
        except:
            pass
        time.sleep(HEARTBEAT_INTERVAL)

threading.Thread(target=heartbeat, daemon=True).start()

# ----- PLOTTING SETUP -----
fig = plt.figure(figsize=(10, 6))

ax1 = fig.add_subplot(2, 1, 1)
(line_pitch,) = ax1.plot([], [], label="Pitch (°)")
(line_roll,)  = ax1.plot([], [], label="Roll (°)")
(line_yaw,)   = ax1.plot([], [], label="Yaw (°)")
ax1.set_xlim(0, WINDOW)
ax1.set_ylim(-180, 180)
ax1.set_xlabel("Samples")
ax1.set_ylabel("Angle (°)")
ax1.set_title("Joystick-Controlled Pitch, Roll, Yaw")
ax1.legend(loc="upper right")

ax2 = fig.add_subplot(2, 1, 2, projection='3d')
ax2.set_xlim([-2, 2])
ax2.set_ylim([-2, 2])
ax2.set_zlim([-2, 2])
ax2.set_title("3D Pyramid Visualization")
ax2.set_box_aspect([1, 1, 1])

# ----- DEFINE PYRAMID -----
b = 1.0
base = [
    np.array([-b, -b, 0]),
    np.array([ b, -b, 0]),
    np.array([ b,  b, 0]),
    np.array([-b,  b, 0])
]
apex = np.array([0, 0, 1.5])

faces = [
    [base[0], base[1], apex],
    [base[1], base[2], apex],
    [base[2], base[3], apex],
    [base[3], base[0], apex],
    [base[0], base[1], base[2], base[3]]
]

face_colors = ['red', 'green', 'blue', 'yellow', 'orange']
pyramid_poly = Poly3DCollection(faces, facecolors=face_colors, alpha=0.8)
ax2.add_collection3d(pyramid_poly)

# ----- ROTATION -----
def rotation_matrix(pitch, roll, yaw):
    p = np.radians(pitch)
    r = np.radians(roll)
    y = np.radians(yaw)
    Rx = np.array([[1, 0, 0], [0, np.cos(r), -np.sin(r)], [0, np.sin(r), np.cos(r)]])
    Ry = np.array([[np.cos(p), 0, np.sin(p)], [0, 1, 0], [-np.sin(p), 0, np.cos(p)]])
    Rz = np.array([[np.cos(y), -np.sin(y), 0], [np.sin(y), np.cos(y), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx

def update_pyramid(pitch, roll, yaw):
    rot = rotation_matrix(pitch, roll, yaw)
    rotated_faces = [[rot.dot(v) for v in face] for face in faces]
    pyramid_poly.set_verts(rotated_faces)

# ----- DATA PARSING -----
def parse_line(line):
    line = line.strip()
    if not line or line.lower() == 'ping':
        return None, None, None
    try:
        parts = line.split(',')
        if len(parts) != 3:
            return None, None, None
        return float(parts[0]), float(parts[1]), float(parts[2])
    except:
        return None, None, None

# ----- ANIMATION -----
def init():
    line_pitch.set_data([], [])
    line_roll.set_data([], [])
    line_yaw.set_data([], [])
    update_pyramid(0, 0, 0)
    return line_pitch, line_roll, line_yaw, pyramid_poly

def update(frame):
    try:
        while ser.in_waiting:
            raw = ser.readline().decode(errors='ignore')
            pitch, roll, yaw = parse_line(raw)
            if pitch is None:
                continue
            pitch_buf.append(pitch)
            roll_buf.append(roll)
            yaw_buf.append(yaw)
            x_idx.append(len(x_idx) + 1 if x_idx else 1)
    except:
        pass

    xs = list(range(len(x_idx)))
    line_pitch.set_data(xs, list(pitch_buf))
    line_roll.set_data(xs, list(roll_buf))
    line_yaw.set_data(xs, list(yaw_buf))
    ax1.set_xlim(max(0, len(xs) - WINDOW), max(WINDOW, len(xs)))

    if pitch_buf and roll_buf and yaw_buf:
        update_pyramid(pitch_buf[-1], roll_buf[-1], yaw_buf[-1])

    return line_pitch, line_roll, line_yaw, pyramid_poly

ani = animation.FuncAnimation(fig, update, init_func=init, interval=50, blit=False)
plt.tight_layout()
plt.show()
