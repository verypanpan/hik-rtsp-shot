# hik-rtsp-shot
Hikvision NVR captures the current image of the camera through RTSP
通过RTSP实现截取海康威视当前摄像头画面(554端口需要开放)
﻿
﻿
[NVR_CONFIG]
# ====================== 配置说明 ======================
# 1. SAVE_DIR：截图保存根目录（默认：桌面\images）
# 2. RTSP_IPS：多个NVR的IP地址，用英文逗号分隔（示例：192.168.0.90,192.168.0.91）
# 3. RTSP_USER：NVR登录账号（所有NVR默认使用同一账号，若不同需手动改代码）
# 4. RTSP_PWD：NVR登录密码（所有NVR默认使用同一密码，若不同需手动改代码）
# 5. CHANNELS：每个NVR的通道号，用英文逗号分隔（示例：101,201,301）
# 6. BATCH_SIZE：每批并行抓帧数量（建议≤8，避免NVR过载）
# 7. FFMPEG_TIMEOUT：单路抓帧超时时间（单位：秒）

# ====================== 默认配置 ======================
SAVE_DIR = d:\user\Desktop\images
RTSP_IPS = 192.168.0.90,192.168.0.91,192.168.2.91
RTSP_USER = admin
RTSP_PWD = NvrPWD
CHANNELS = 101,201,301,401,501,601,701,801,901,1001,1101,1201,1301,1401,1501,1601
BATCH_SIZE = 4
FFMPEG_TIMEOUT = 10
﻿


Hikvision NVR captures the current image of the camera through RTSP
Capture the current camera image of Hikvision through RTSP (port 554 needs to be opened)

[NVR_CONFIG]
#==================Configuration Instructions======================
# 1. SAVE-DIR: Take a screenshot and save it to the root directory (default: desktop \ images)
# 2. RTSP_IPS: IP addresses of multiple NVRs, separated by commas in English (Example: 192.168.0.90,192.168.0.91)
# 3. RTSP_User: NVR login account (all NVRs use the same account by default, if different, the code needs to be manually changed)
# 4. RTSP_PWD: NVR login password (all NVRs use the same password by default, if different, the code needs to be manually changed)
# 5. CHANNELS: Channel numbers for each NVR, separated by commas in English (Example: 101,201,301)
# 6. BATCHSIZE: Number of frames captured in parallel per batch (recommended ≤ 8 to avoid NVR overload)
# 7. FFMPEG_TIMEOUT: Single channel frame capture timeout (unit: seconds)

#************************* Default Configuration======================
SAVE_DIR = d:\user\Desktop\images
RTSP_IPS = 192.168.0.90,192.168.0.91,192.168.2.91
RTSP_USER = admin
RTSP_PWD = NvrPWD
CHANNELS = 101,201,301,401,501,601,701,801,901,1001,1101,1201,1301,1401,1501,1601
BATCH_SIZE = 4
FFMPEG_TIMEOUT = 10
