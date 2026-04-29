import os
import sys
import configparser
import subprocess
import time
from datetime import datetime
from multiprocessing import Process, freeze_support, cpu_count

# ====================== 核心：适配PyInstaller单文件的临时目录 ======================
def get_resource_path(relative_path):
    """
    获取打包后/源码运行时的文件路径（适配PyInstaller单文件）
    """
    if getattr(sys, 'frozen', False):
        # 打包成单EXE时，文件会解压到临时目录
        base_path = sys._MEIPASS
    else:
        # 源码运行时，使用当前目录
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ====================== 获取真实桌面路径（兼容D盘/自定义桌面） ======================
def get_desktop_path():
    """获取当前用户真实的桌面路径（无论在C盘/D盘，Windows通用）"""
    if sys.platform == "win32":
        try:
            # 方案1：使用ctypes调用Windows Shell API（最可靠，无需额外库）
            from ctypes import windll, create_unicode_buffer
            buf = create_unicode_buffer(512)
            # CSIDL_DESKTOP = 0x0000，获取真实桌面路径
            windll.shell32.SHGetFolderPathW(None, 0x0000, None, 0, buf)
            real_desktop = buf.value
            # 兼容中文/特殊字符路径
            real_desktop = os.path.normpath(real_desktop)
        except Exception:
            # 方案2：备用（读取注册表，获取桌面路径）
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders")
                real_desktop = winreg.QueryValueEx(key, "Desktop")[0]
                winreg.CloseKey(key)
                real_desktop = os.path.normpath(real_desktop)
            except Exception:
                # 方案3：最终兜底（兼容旧系统）
                real_desktop = os.path.expanduser("~/Desktop")
    else:
        # 非Windows系统（备用）
        real_desktop = os.path.expanduser("~/Desktop")
    return real_desktop

# ====================== 自动生成默认配置文件（带详细注释） ======================
def create_default_config(config_path):
    """首次运行时自动生成带默认参数+详细注释的config.ini"""
    # 获取桌面路径，拼接默认保存目录
    desktop_dir = get_desktop_path()
    default_save_dir = os.path.join(desktop_dir, "images")
    
    # 配置文件内容（带详细注释说明）
    config_content = f"""[NVR_CONFIG]
# ====================== 配置说明 ======================
# 1. SAVE_DIR：截图保存根目录（默认：桌面\\images）
# 2. RTSP_IPS：多个NVR的IP地址，用英文逗号分隔（示例：192.168.0.90,192.168.0.91）
# 3. RTSP_USER：NVR登录账号（所有NVR默认使用同一账号，若不同需手动改代码）
# 4. RTSP_PWD：NVR登录密码（所有NVR默认使用同一密码，若不同需手动改代码）
# 5. CHANNELS：每个NVR的通道号，用英文逗号分隔（示例：101,201,301）
# 6. BATCH_SIZE：每批并行抓帧数量（建议≤8，避免NVR过载）
# 7. FFMPEG_TIMEOUT：单路抓帧超时时间（单位：秒）
# ====================== 默认配置 ======================
SAVE_DIR = {default_save_dir}
RTSP_IPS = 192.168.0.90,192.168.0.91
RTSP_USER = admin
RTSP_PWD = NvrPWD
CHANNELS = 101,201,301,401,501,601,701,801,901,1001,1101,1201,1301,1401,1501,1601
BATCH_SIZE = 4
FFMPEG_TIMEOUT = 10
"""
    # 写入配置文件（确保编码为utf-8，兼容中文路径+注释）
    with open(config_path, "w", encoding="utf-8") as f:
        f.write(config_content)
    
    print(f"✅ 首次运行，已自动生成默认配置文件：{config_path}")
    print(f"📌 默认配置说明：")
    print(f"   - 截图保存根路径：{default_save_dir}（每个NVR会在该目录下创建独立子文件夹）")
    print(f"   - 默认NVR IP：192.168.0.90（支持多个IP，用英文逗号分隔）")
    print(f"   - 登录账号：admin | 登录密码：NvrPWD")
    print(f"   - 通道号：101-1601（共16路）")
    print(f"   - 每批抓帧数：4 | ffmpeg超时时间：10秒")

# ====================== 加载配置文件（强制依赖，无则自动生成） ======================
def load_config():
    """加载配置文件，无则自动生成，强制依赖配置文件运行"""
    # 确定配置文件路径（和EXE同目录）
    if getattr(sys, 'frozen', False):
        config_path = os.path.join(os.path.dirname(sys.executable), "config.ini")
    else:
        config_path = "config.ini"
    
    # 核心逻辑：无配置文件则自动生成
    if not os.path.exists(config_path):
        create_default_config(config_path)
    
    # 读取配置文件（强制依赖，读取失败则退出程序）
    config = configparser.ConfigParser(comment_prefixes='#', allow_no_value=True)  # 支持#注释
    try:
        config.read(config_path, encoding="utf-8")
        # 检查是否有NVR_CONFIG分段，无则报错
        if "NVR_CONFIG" not in config.sections():
            raise Exception("配置文件缺少[NVR_CONFIG]分段")
        
        # 读取配置参数（强制校验关键参数，缺失则退出）
        config_dict = {
            "SAVE_DIR": config.get("NVR_CONFIG", "SAVE_DIR"),
            "RTSP_IPS": config.get("NVR_CONFIG", "RTSP_IPS"),
            "RTSP_USER": config.get("NVR_CONFIG", "RTSP_USER"),
            "RTSP_PWD": config.get("NVR_CONFIG", "RTSP_PWD"),
            "CHANNELS": config.get("NVR_CONFIG", "CHANNELS"),
            "BATCH_SIZE": int(config.get("NVR_CONFIG", "BATCH_SIZE")),
            "FFMPEG_TIMEOUT": int(config.get("NVR_CONFIG", "FFMPEG_TIMEOUT"))
        }
        
        # 处理多个NVR IP（去空格、过滤空值）
        config_dict["RTSP_IPS_LIST"] = [ip.strip() for ip in config_dict["RTSP_IPS"].split(",") if ip.strip()]
        if not config_dict["RTSP_IPS_LIST"]:
            raise Exception("配置文件中RTSP_IPS参数为空（至少填写1个NVR IP）")
        
        # 处理通道号（去空格、过滤空值）
        config_dict["CHANNELS_LIST"] = [ch.strip() for ch in config_dict["CHANNELS"].split(",") if ch.strip()]
        if not config_dict["CHANNELS_LIST"]:
            raise Exception("配置文件中CHANNELS参数为空")
        
        print(f"📄 成功加载配置文件：{config_path}")
        print(f"🔌 待抓帧的NVR列表：{','.join(config_dict['RTSP_IPS_LIST'])}")
        return config_dict
    
    except Exception as e:
        print(f"❌ 配置文件读取失败！错误原因：{str(e)}")
        print(f"📌 请检查{config_path}文件是否存在且格式正确，或删除该文件后重新运行程序（会自动生成默认配置）")
        input("按回车键退出...")
        sys.exit(1)  # 读取失败则强制退出程序

# ====================== 单NVR抓帧函数（新增：按NVR IP分目录+命名） ======================
def capture_single_nvr(nvr_ip, channels_list, ffmpeg_path, root_save_dir, rtsp_user, rtsp_pwd, ffmpeg_timeout, batch_size):
    """单个NVR的所有通道抓帧（按NVR IP创建子目录，截图命名含NVR IP）"""
    print(f"\n📡 开始处理NVR：{nvr_ip}")
    # 为每个NVR创建独立保存目录（根目录\NVR_IP）
    nvr_save_dir = os.path.join(root_save_dir, nvr_ip)
    os.makedirs(nvr_save_dir, exist_ok=True)
    print(f"📂 NVR {nvr_ip} 截图保存路径：{nvr_save_dir}")
    
    # 分批次处理当前NVR的通道
    batch_size = min(batch_size, 8)
    batches = [channels_list[i:i+batch_size] for i in range(0, len(channels_list), batch_size)]
    
    for batch_idx, batch in enumerate(batches, 1):
        print(f"\n===== NVR {nvr_ip} - 执行第{batch_idx}批抓帧（通道：{','.join(batch)}） =====")
        processes = []
        for channel in batch:
            # 子进程：单通道抓帧（传递NVR IP用于命名）
            p = Process(
                target=capture_single_camera,
                args=(nvr_ip, channel, ffmpeg_path, nvr_save_dir, rtsp_user, rtsp_pwd, ffmpeg_timeout)
            )
            processes.append(p)
            p.start()
        # 等待当前批次完成
        for p in processes:
            p.join()
        # 批间隔，降低NVR压力
        if batch_idx < len(batches):
            time.sleep(2)

# ====================== 抓帧核心函数（修改：文件名含NVR IP+时间） ======================
def capture_single_camera(nvr_ip, channel, ffmpeg_path, save_dir, rtsp_user, rtsp_pwd, ffmpeg_timeout):
    """单路摄像头抓帧函数（文件名格式：NVR_IP_通道_时间.jpg）"""
    print(f"📸 NVR {nvr_ip} - 开始抓帧：通道{channel}")
    max_retry = 2
    retry_count = 0
    success = False

    # 检查ffmpeg路径（核心：使用传递的临时目录路径）
    if not os.path.exists(ffmpeg_path):
        print(f"❌ NVR {nvr_ip} - 通道{channel}：ffmpeg.exe不存在！路径：{ffmpeg_path}")
        print(f"📌 提示：临时目录路径为 {os.path.dirname(ffmpeg_path)}")
        return

    while retry_count < max_retry and not success:
        time.sleep(0.3)
        try:
            # 生成唯一文件名（格式：NVR_IP_通道_年月日_时分秒_毫秒.jpg）
            now = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            save_path = os.path.join(save_dir, f"{nvr_ip}_camera_{channel}_{now}.jpg")

            # 拼接当前NVR的RTSP地址
            rtsp_url = f"rtsp://{rtsp_user}:{rtsp_pwd}@{nvr_ip}:554/Streaming/Channels/{channel}"
            # 修正后的ffmpeg命令（加-update 1）
            cmd = [
                ffmpeg_path,  # 使用传递的ffmpeg路径
                "-rtsp_transport", "tcp",
                "-i", f'"{rtsp_url}"',
                "-t", str(ffmpeg_timeout),
                "-vframes", "1",
                "-q:v", "1",
                "-pix_fmt", "yuvj420p",
                "-update", "1",  # 保存单张图片必须
                "-y",
                save_path
            ]
            cmd_str = " ".join(cmd)

            # 执行ffmpeg命令
            result = subprocess.run(
                cmd_str,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                shell=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                encoding="utf-8",
                errors="ignore"
            )

            # 验证截图
            if os.path.exists(save_path) and os.path.getsize(save_path) > 500:
                file_size = os.path.getsize(save_path) / 1024
                print(f"✅ NVR {nvr_ip} - 通道{channel} 抓帧成功！文件：{save_path} 大小：{file_size:.1f}KB")
                success = True
            else:
                if os.path.exists(save_path):
                    os.remove(save_path)
                retry_count += 1
                print(f"⚠️ NVR {nvr_ip} - 通道{channel} 第{retry_count}次重试（截图为空/过小）")
        except Exception as e:
            retry_count += 1
            print(f"⚠️ NVR {nvr_ip} - 通道{channel} 第{retry_count}次重试（异常：{str(e)}）")

    if not success:
        print(f"❌ NVR {nvr_ip} - 通道{channel} 抓帧失败（已重试{max_retry}次）")

# ====================== 多NVR批量抓帧入口 ======================
def capture_all_nvrs_parallel(config):
    """多NVR批量抓帧（按NVR逐个处理，每个NVR内部分批并行）"""
    # 获取内置的ffmpeg路径（核心：从临时目录读取）
    ffmpeg_path = get_resource_path("ffmpeg.exe")
    print(f"🔍 内置ffmpeg路径：{ffmpeg_path}")
    
    print(f"\n🚀 启动多NVR抓帧任务（共{len(config['RTSP_IPS_LIST'])}个NVR，每批{config['BATCH_SIZE']}路通道）...")
    print(f"📂 截图保存根路径：{config['SAVE_DIR']}")
    start_time = time.time()

    # 逐个处理每个NVR（避免多NVR同时抓帧导致网络过载）
    for nvr_ip in config['RTSP_IPS_LIST']:
        capture_single_nvr(
            nvr_ip=nvr_ip,
            channels_list=config['CHANNELS_LIST'],
            ffmpeg_path=ffmpeg_path,
            root_save_dir=config['SAVE_DIR'],
            rtsp_user=config['RTSP_USER'],
            rtsp_pwd=config['RTSP_PWD'],
            ffmpeg_timeout=config['FFMPEG_TIMEOUT'],
            batch_size=config['BATCH_SIZE']
        )
        # NVR之间间隔3秒，降低整体网络压力
        if nvr_ip != config['RTSP_IPS_LIST'][-1]:
            print(f"\n⏳ 等待3秒后处理下一个NVR...")
            time.sleep(3)

    # 总耗时
    total_time = time.time() - start_time
    print(f"\n🎉 所有NVR抓帧完成！总耗时：{total_time:.2f}秒")
    print(f"📁 所有截图已保存至：{config['SAVE_DIR']}（每个NVR有独立子文件夹）")
    
    # 适配隐藏窗口/控制台
    if getattr(sys, 'frozen', False) and sys.stdout is None:
        time.sleep(5)
    else:
        input("\n按回车键退出...")

if __name__ == "__main__":
    freeze_support()  # 多进程必须
    # 限制CPU核心
    os.environ["OMP_NUM_THREADS"] = str(min(cpu_count(), 8))
    # 加载配置（强制依赖，无则自动生成）
    CONFIG = load_config()
    # 启动多NVR抓帧
    capture_all_nvrs_parallel(CONFIG)