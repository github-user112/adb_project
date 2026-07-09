#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
手机模拟点击工具
支持通过ADB连接手机，设置点击坐标、点击次数、开始时间和结束时间
支持模拟人类点击行为，包括随机延迟和坐标偏移
支持WebView内的操作
"""

import time
import random
import schedule
import subprocess
from datetime import datetime

# ==================== 配置参数 ====================
# 以下参数可以提前定义，未定义（设为None）时会在运行时询问用户
# 特殊值说明：
#   CLICK_COUNT: -1 表示一直点击（不限制次数），None表示运行时输入，其他数字表示点击次数
#   START_TIME: -1 表示立即开始，None表示运行时输入，其他为时间字符串（格式: HH:MM 或 HH:MM:SS）
CONFIG = {
    'CLICK_X': 555,           # 点击坐标X，设为None则运行时输入
    'CLICK_Y': 715,           # 点击坐标Y，设为None则运行时输入
    'CLICK_COUNT': -1,       # 点击次数，-1表示一直点击，None表示运行时输入（留空表示按时间执行）
    'START_TIME': '9:59:58',        # 开始时间，-1表示立即开始，格式: HH:MM 或 HH:MM:SS，设为None则运行时输入
    'END_TIME': '10:23',          # 结束时间，格式: HH:MM 或 HH:MM:SS，设为None则运行时输入（留空表示按点击次数执行）
    'ENABLE_WEBVIEW': False,   # 是否启用WebView支持
    'MIN_DELAY': 0.04,          # 最小延迟（秒）
    'MAX_DELAY': 0.15,          # 最大延迟（秒）
}
# ==================== 配置参数结束 ====================

class PhoneClicker:
    def __init__(self):
        self.device = None
        self.use_uiautomator = False
    
    def check_adb_connection(self):
        """检查ADB连接状态"""
        try:
            result = subprocess.run(['adb', 'devices'], capture_output=True, text=True, timeout=10)
            if 'device' in result.stdout and not 'unauthorized' in result.stdout:
                print("ADB连接正常")
                return True
            else:
                print("ADB连接异常，请检查设备连接")
                return False
        except Exception as e:
            print(f"检查ADB连接时出错: {e}")
            return False
    
    def init_uiautomator(self):
        """初始化uiautomator2"""
        try:
            from uiautomator2 import connect
            self.device = connect()
            self.use_uiautomator = True
            print("uiautomator2初始化成功")
            return True
        except ImportError:
            print("uiautomator2未安装，尝试使用ADB命令")
            return False
        except Exception as e:
            print(f"uiautomator2初始化失败: {e}")
            return False
    
    def simulate_click(self, x, y):
        """模拟点击，带防检测"""
        # 随机偏移坐标，模拟人类点击
        offset_x = random.randint(-5, 5)
        offset_y = random.randint(-5, 5)
        final_x = x + offset_x
        final_y = y + offset_y
        
        try:
            if self.use_uiautomator and self.device:
                # 使用uiautomator2模拟点击
                self.device.click(final_x, final_y)
                print(f"点击坐标: ({final_x}, {final_y}) (偏移: {offset_x}, {offset_y})")
                return True
            else:
                # 使用ADB命令模拟点击
                cmd = f"adb shell input tap {final_x} {final_y}"
                subprocess.run(cmd, shell=True, check=True, timeout=5)
                print(f"点击坐标: ({final_x}, {final_y}) (偏移: {offset_x}, {offset_y})")
                return True
        except subprocess.CalledProcessError as e:
            print(f"ADB命令执行失败，尝试使用sendevent方式...")
            return self.sendevent_click(final_x, final_y)
        except Exception as e:
            print(f"uiautomator2点击失败，尝试使用sendevent方式...")
            return self.sendevent_click(final_x, final_y)
    
    def find_touch_device(self):
        """查找触摸设备路径"""
        try:
            result = subprocess.run(['adb', 'shell', 'getevent', '-l'], capture_output=True, text=True, timeout=5)
            lines = result.stdout.split('\n')
            for line in lines:
                if 'ABS_MT_POSITION_X' in line or 'INPUT_DEVICE' in line:
                    parts = line.split(':')[0].strip()
                    if '/dev/input/event' in parts:
                        return parts.split()[0]
            # 默认返回常见的触摸设备路径
            return '/dev/input/event0'
        except Exception as e:
            print(f"查找触摸设备失败，使用默认路径: {e}")
            return '/dev/input/event0'
    
    def sendevent_click(self, x, y):
        """使用sendevent命令模拟点击"""
        device = self.find_touch_device()
        
        # 获取屏幕分辨率
        try:
            result = subprocess.run(['adb', 'shell', 'wm', 'size'], capture_output=True, text=True, timeout=5)
            size_str = result.stdout.strip()
            if 'Physical size:' in size_str:
                size = size_str.split(':')[1].strip()
                width, height = map(int, size.split('x'))
            else:
                width, height = 1080, 2340
        except:
            width, height = 1080, 2340
        
        # 将坐标转换为sendevent格式
        x_raw = int(x * 65535 / width)
        y_raw = int(y * 65535 / height)
        
        try:
            # 发送触摸按下事件
            subprocess.run(['adb', 'shell', 'sendevent', device, '3', '57', '1'], check=True, timeout=5)
            subprocess.run(['adb', 'shell', 'sendevent', device, '3', '53', str(x_raw)], check=True, timeout=5)
            subprocess.run(['adb', 'shell', 'sendevent', device, '3', '54', str(y_raw)], check=True, timeout=5)
            subprocess.run(['adb', 'shell', 'sendevent', device, '3', '58', '50'], check=True, timeout=5)
            subprocess.run(['adb', 'shell', 'sendevent', device, '0', '0', '0'], check=True, timeout=5)
            
            # 等待一小段时间
            time.sleep(0.05)
            
            # 发送触摸抬起事件
            subprocess.run(['adb', 'shell', 'sendevent', device, '3', '57', '-1'], check=True, timeout=5)
            subprocess.run(['adb', 'shell', 'sendevent', device, '0', '0', '0'], check=True, timeout=5)
            
            print(f"点击坐标: ({x}, {y}) (sendevent方式)")
            return True
        except Exception as e:
            print(f"sendevent点击失败: {e}")
            print("尝试使用monkey命令方式...")
            return self.monkey_click(x, y)
    
    def monkey_click(self, x, y):
        """使用monkey命令模拟点击"""
        try:
            # 使用input swipe模拟点击（短距离滑动）
            cmd = f"adb shell input swipe {x} {y} {x+1} {y+1} 50"
            subprocess.run(cmd, shell=True, check=True, timeout=5)
            print(f"点击坐标: ({x}, {y}) (swipe方式)")
            return True
        except Exception as e:
            print(f"swipe点击失败: {e}")
            print("尝试使用root权限方式...")
            return self.root_click(x, y)
    
    def root_click(self, x, y):
        """使用root权限模拟点击"""
        try:
            # 检查是否有root权限
            result = subprocess.run(['adb', 'shell', 'su', '-c', 'id'], capture_output=True, text=True, timeout=5)
            if 'uid=0' not in result.stdout:
                print("设备未root，无法使用root方式")
                print("尝试使用getevent录制方式...")
                return self.getevent_click(x, y)
            
            # 使用su权限执行input tap命令
            cmd = f"adb shell su -c 'input tap {x} {y}'"
            subprocess.run(cmd, shell=True, check=True, timeout=5)
            print(f"点击坐标: ({x}, {y}) (root方式)")
            return True
        except Exception as e:
            print(f"root点击失败: {e}")
            print("尝试使用getevent录制方式...")
            return self.getevent_click(x, y)
    
    def getevent_click(self, x, y):
        """使用getevent录制的事件模拟点击"""
        try:
            # 这是一个更底层的方法，需要先录制点击事件
            # 这里使用预定义的事件序列
            cmd = f"""adb shell sh -c "echo '0003 0039 00000001' > /dev/input/event0 && echo '0003 0035 {self.int_to_hex(x)}' > /dev/input/event0 && echo '0003 0036 {self.int_to_hex(y)}' > /dev/input/event0 && echo '0003 003a 00000032' > /dev/input/event0 && echo '0000 0000 00000000' > /dev/input/event0 && sleep 0.05 && echo '0003 0039 ffffffff' > /dev/input/event0 && echo '0000 0000 00000000' > /dev/input/event0" """
            subprocess.run(cmd, shell=True, check=True, timeout=10)
            print(f"点击坐标: ({x}, {y}) (getevent方式)")
            return True
        except Exception as e:
            print(f"getevent点击失败: {e}")
            return False
    
    def int_to_hex(self, value):
        """将整数转换为十六进制字符串"""
        hex_str = hex(value)[2:].upper()
        return '0' * (8 - len(hex_str)) + hex_str
    
    def random_delay(self, min_delay=0.1, max_delay=0.3):
        """随机延迟，模拟人类操作间隔"""
        delay = random.uniform(min_delay, max_delay)
        print(f"等待 {delay:.3f} 秒...")
        time.sleep(delay)
    
    def execute_click_task(self, x, y, click_count, end_time, min_delay=0.1, max_delay=0.3):
        """执行点击任务"""
        clicked = 0
        max_retries = 3
        
        while True:
            # 检查是否达到点击次数限制
            if click_count is not None and clicked >= click_count:
                break
            
            # 检查是否达到结束时间限制
            if end_time is not None and datetime.now().time() >= end_time:
                break
            
            for i in range(max_retries):
                try:
                    if self.simulate_click(x, y):
                        clicked += 1
                        break
                except Exception as e:
                    print(f"尝试点击失败 ({i+1}/{max_retries}): {e}")
                time.sleep(1)
            
            # 检查是否需要继续点击
            if (click_count is not None and clicked >= click_count) or \
               (end_time is not None and datetime.now().time() >= end_time):
                break
            
            self.random_delay(min_delay, max_delay)
        
        print(f"点击任务完成，共点击 {clicked} 次")
    
    def schedule_task(self, x, y, click_count, start_time, end_time, min_delay=0.1, max_delay=0.3):
        """安排点击任务"""
        if click_count is not None and end_time is not None:
            print(f"任务已安排: 在 {start_time} 开始点击坐标 ({x}, {y})，共点击 {click_count} 次，在 {end_time} 结束")
        elif click_count is not None:
            print(f"任务已安排: 在 {start_time} 开始点击坐标 ({x}, {y})，共点击 {click_count} 次")
        else:
            print(f"任务已安排: 在 {start_time} 开始点击坐标 ({x}, {y})，在 {end_time} 结束")
        
        # 解析开始时间
        start_parts = start_time.split(':')
        if len(start_parts) == 2:
            start_hour, start_minute = map(int, start_parts)
            start_second = 0
        elif len(start_parts) == 3:
            start_hour, start_minute, start_second = map(int, start_parts)
        else:
            print("开始时间格式无效")
            return
        
        # 设置任务
        def job():
            print("\n=== 开始执行点击任务 ===")
            end_time_obj = None
            if end_time:
                # 解析结束时间
                end_parts = end_time.split(':')
                if len(end_parts) == 2:
                    end_hour, end_minute = map(int, end_parts)
                    end_second = 0
                elif len(end_parts) == 3:
                    end_hour, end_minute, end_second = map(int, end_parts)
                else:
                    print("结束时间格式无效")
                    return
                end_time_obj = datetime.now().replace(hour=end_hour, minute=end_minute, second=end_second, microsecond=0).time()
            self.execute_click_task(x, y, click_count, end_time_obj, min_delay, max_delay)
            print("=== 点击任务已结束 ===")
        
        # 安排任务
        # 构造schedule库支持的时间格式 (HH:MM:SS)
        schedule_time = f"{start_hour:02d}:{start_minute:02d}:{start_second:02d}"
        schedule.every().day.at(schedule_time).do(job)
        
        print("任务已成功安排，程序将在后台运行...")
        print("按 Ctrl+C 退出程序")
        
        # 运行调度器
        while True:
            schedule.run_pending()
            time.sleep(1)
    
    def setup_webview_debugging(self):
        """设置WebView调试模式"""
        try:
            # 启用WebView调试
            cmd = "adb shell settings put global webview_devtools_enabled 1"
            subprocess.run(cmd, shell=True, check=True, timeout=5)
            print("WebView调试模式已启用")
            return True
        except Exception as e:
            print(f"启用WebView调试模式失败: {e}")
            return False
    
    def get_webview_processes(self):
        """获取WebView进程列表"""
        try:
            cmd = "adb shell ps | grep webview"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
            print("WebView进程列表:")
            print(result.stdout)
            return result.stdout
        except Exception as e:
            print(f"获取WebView进程列表失败: {e}")
            return ""

def main():
    print("=== 手机模拟点击工具 ===\n")
    
    # 从配置中获取参数
    x = CONFIG['CLICK_X']
    y = CONFIG['CLICK_Y']
    click_count_input = CONFIG['CLICK_COUNT']
    start_time = CONFIG['START_TIME']
    end_time_input = CONFIG['END_TIME']
    webview_support = CONFIG['ENABLE_WEBVIEW']
    min_delay = CONFIG['MIN_DELAY']
    max_delay = CONFIG['MAX_DELAY']
    
    # 创建点击器实例
    clicker = PhoneClicker()
    
    # 检查ADB连接
    if not clicker.check_adb_connection():
        return
    
    # 尝试初始化uiautomator2（解决权限问题）
    clicker.init_uiautomator()
    
    # WebView支持
    if webview_support:
        clicker.setup_webview_debugging()
        clicker.get_webview_processes()
    
    # 获取用户输入（未在配置中定义时）
    if x is None:
        x = int(input("请输入点击坐标X: "))
    
    if y is None:
        y = int(input("请输入点击坐标Y: "))
    
    # 点击次数（可选）
    # -1 表示一直点击（不限制次数）
    if click_count_input is None:
        click_count_input = input("请输入点击次数（留空则按时间执行，-1表示一直点击）: ")
    
    if click_count_input == -1:
        click_count = -1  # 特殊值，表示一直点击
    elif click_count_input is None or click_count_input == '':
        click_count = None  # 按时间执行
    else:
        try:
            click_count = int(click_count_input)
        except ValueError:
            click_count = None
    
    # 开始时间（必须）
    # -1 表示立即开始
    if start_time is None:
        start_time = input("请输入开始时间 (格式: HH:MM 或 HH:MM:SS，-1表示立即开始): ")
    
    # 检查是否立即开始
    is_immediate_start = (start_time == -1 or start_time == '-1')
    
    # 结束时间（可选）
    if end_time_input is None:
        end_time_input = input("请输入结束时间 (格式: HH:MM 或 HH:MM:SS)（留空则按点击次数执行）: ")
    end_time = end_time_input if end_time_input else None
    
    # 如果不是立即开始，验证时间格式
    if not is_immediate_start:
        try:
            # 验证开始时间
            start_parts = start_time.split(':')
            if len(start_parts) == 2:
                start_hour, start_minute = map(int, start_parts)
                start_second = 0
            elif len(start_parts) == 3:
                start_hour, start_minute, start_second = map(int, start_parts)
            else:
                raise ValueError("开始时间格式无效")
            
            if not (0 <= start_hour < 24 and 0 <= start_minute < 60 and 0 <= start_second < 60):
                raise ValueError("开始时间格式无效")
            
            # 验证结束时间
            if end_time:
                end_parts = end_time.split(':')
                if len(end_parts) == 2:
                    end_hour, end_minute = map(int, end_parts)
                    end_second = 0
                elif len(end_parts) == 3:
                    end_hour, end_minute, end_second = map(int, end_parts)
                else:
                    raise ValueError("结束时间格式无效")
                
                if not (0 <= end_hour < 24 and 0 <= end_minute < 60 and 0 <= end_second < 60):
                    raise ValueError("结束时间格式无效")
        except Exception as e:
            print(f"时间格式无效: {e}")
            return
        
        # 检查时间有效性
        now = datetime.now()
        start_time_obj = now.replace(hour=start_hour, minute=start_minute, second=start_second, microsecond=0)
        
        if end_time:
            end_time_obj = now.replace(hour=end_hour, minute=end_minute, second=end_second, microsecond=0)
            if end_time_obj <= start_time_obj:
                print("结束时间必须晚于开始时间")
                return
        
        # 开始时间已过则立即执行
        if start_time_obj <= now:
            print(f"开始时间 {start_time} 已过，立即开始执行")
            is_immediate_start = True
    
    # 检查至少有一个结束条件（特殊情况：click_count=-1表示一直点击）
    if click_count is None and end_time is None and click_count != -1:
        print("请至少输入点击次数或结束时间")
        return
    
    # 开始任务
    if is_immediate_start:
        # 立即执行点击任务
        print("\n=== 开始执行点击任务 ===")
        end_time_obj = None
        if end_time:
            end_parts = end_time.split(':')
            if len(end_parts) == 2:
                end_hour, end_minute = map(int, end_parts)
                end_second = 0
            elif len(end_parts) == 3:
                end_hour, end_minute, end_second = map(int, end_parts)
            end_time_obj = datetime.now().replace(hour=end_hour, minute=end_minute, second=end_second, microsecond=0).time()
        
        # 如果 click_count 是 -1，设置为 None 表示不限制次数
        actual_click_count = None if click_count == -1 else click_count
        clicker.execute_click_task(x, y, actual_click_count, end_time_obj, min_delay, max_delay)
        print("=== 点击任务已结束 ===")
    else:
        # 安排定时任务
        # 如果 click_count 是 -1，设置为 None 表示不限制次数
        actual_click_count = None if click_count == -1 else click_count
        clicker.schedule_task(x, y, actual_click_count, start_time, end_time, min_delay, max_delay)

if __name__ == "__main__":
    main()