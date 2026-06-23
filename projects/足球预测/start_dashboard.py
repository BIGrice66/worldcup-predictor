"""赔率监控 Dashboard — 一键启动

用法:
    python start_dashboard.py              # 生成数据 + 启动服务器
    python start_dashboard.py --watch      # 持续监控（每1小时自动拉新数据）
    python start_dashboard.py --watch --interval 1800  # 每30分钟刷新
"""

import subprocess
import sys
import os
import time
import threading
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))


def build_data():
    """生成 dashboard_data.json（一次性）"""
    build_script = os.path.join(HERE, "build_dashboard_json.py")
    return subprocess.run([sys.executable, build_script], cwd=HERE)


def watch_loop(interval):
    """持续刷新数据"""
    build_script = os.path.join(HERE, "build_dashboard_json.py")
    while True:
        subprocess.run(
            [sys.executable, build_script, "--watch", "--interval", str(interval)],
            cwd=HERE,
        )
        # --watch 内部自己循环，这里只处理异常退出后重启
        time.sleep(10)


def main():
    watch = "--watch" in sys.argv
    interval = 3600
    for i, arg in enumerate(sys.argv):
        if arg == "--interval" and i + 1 < len(sys.argv):
            interval = int(sys.argv[i + 1])

    print("=" * 50)
    print("  赔率监控 Arbitrage Scanner Dashboard")
    print("=" * 50)
    print(f"  目录: {HERE}")
    if watch:
        print(f"  模式: 持续监控（每 {interval}s 刷新）")
    print()

    # 1. 生成初始数据
    print("[1/2] 拉取赔率数据...")
    result = build_data()
    if result.returncode != 0:
        print("  [FAIL] 数据生成失败，检查 odds_cache.json 是否可用")
        sys.exit(1)

    # 2. 启动 HTTP 服务器（后台线程）
    os.chdir(HERE)
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", "8080"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    url = "http://localhost:8080/dashboard.html"
    print(f"[2/2] HTTP 服务器已启动 → {url}")

    # 3. 尝试打开浏览器
    try:
        webbrowser.open(url)
    except Exception:
        pass

    print()
    print("=" * 50)
    print("  Dashboard 运行中")
    print(f"  浏览器打开: {url}")
    print("  按 Ctrl+C 停止")
    print("=" * 50)

    try:
        if watch:
            watch_loop(interval)
        else:
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        print("\n停止...")
        server.terminate()
        server.wait()


if __name__ == "__main__":
    main()
