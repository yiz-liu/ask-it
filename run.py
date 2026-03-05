#!/usr/bin/env python3
import subprocess
import time
import os
import signal
import sys
from threading import Thread
from dotenv import load_dotenv

load_dotenv()

def start_opencode_server():
    """启动opencode服务在refs目录"""
    try:
        os.chdir('refs')
        cmd = [
            'opencode', 'serve',
            '--port', '8192'
        ]
        process = subprocess.Popen(cmd)
        print(f"OpenCode server started with PID: {process.pid}")
        return process
    except Exception as e:
        print(f"Failed to start OpenCode server: {e}")
        return None

def start_flask_app():
    """启动Flask应用"""
    try:
        # 切回到项目根目录
        os.chdir('..')
        from ingress.app import app
        flask_port = int(os.getenv('FLASK_PORT', '16384'))
        app.run(host='0.0.0.0', port=flask_port, debug=False, use_reloader=False)
    except Exception as e:
        print(f"Failed to start Flask app: {e}")

if __name__ == '__main__':
    print("Starting Ask-It middleware...")
    
    # 启动opencode服务
    opencode_process = start_opencode_server()
    if not opencode_process:
        print("Failed to start OpenCode server. Exiting.")
        sys.exit(1)
    
    # 等待opencode服务启动
    print("Waiting for OpenCode server to start...")
    time.sleep(10)
    
    # 启动Flask应用
    print("Starting Flask app...")
    flask_thread = Thread(target=start_flask_app)
    flask_thread.daemon = True
    flask_thread.start()
    
    try:
        # 等待Flask线程
        flask_thread.join()
    except KeyboardInterrupt:
        print("\nShutting down...")
        opencode_process.terminate()
        opencode_process.wait()