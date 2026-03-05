import requests
import logging
import time
import threading
import os
from typing import Dict, Optional
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class OpenCodeClient:
    def __init__(self, base_url: str = None, timeout: int = 600):
        self.base_url = base_url or os.getenv(
            "OPENCODE_BASE_URL", "http://localhost:8192"
        )
        self.timeout = timeout
        self.user_sessions: Dict[str, str] = {}
        self.session_ttl = int(os.getenv("SESSION_TTL", "3600"))  # 1小时默认
        self.lock = threading.Lock()
        self.session_timestamps: Dict[str, float] = {}
        self._cleanup_thread = None
        self._start_cleanup_thread()

    def _ensure_server_running(self):
        try:
            response = requests.get(f"{self.base_url}/global/health", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def _get_session_id(self, user_id: str) -> str:
        with self.lock:
            self._cleanup_expired_sessions()

            if user_id not in self.user_sessions:
                try:
                    response = requests.post(
                        f"{self.base_url}/session", json={}, timeout=10
                    )
                    if response.status_code == 200:
                        session_data = response.json()
                        self.user_sessions[user_id] = session_data.get("id")
                        self.session_timestamps[user_id] = time.time()
                        logger.info(
                            f"Created new session for user {user_id}: {self.user_sessions[user_id]}"
                        )
                    else:
                        raise Exception(
                            f"Failed to create session: {response.status_code}"
                        )
                except Exception as e:
                    logger.error(f"Error creating session for user {user_id}: {str(e)}")
                    raise

            return self.user_sessions[user_id]

    def _cleanup_expired_sessions(self):
        current_time = time.time()
        expired_users = []

        for user_id, timestamp in self.session_timestamps.items():
            if current_time - timestamp > self.session_ttl:
                expired_users.append(user_id)

        for user_id in expired_users:
            del self.user_sessions[user_id]
            del self.session_timestamps[user_id]
            logger.info(f"Cleaned up expired session for user {user_id}")

    def _start_cleanup_thread(self):
        def cleanup_loop():
            while True:
                time.sleep(300)  # 每5分钟清理一次
                with self.lock:
                    self._cleanup_expired_sessions()

        self._cleanup_thread = threading.Thread(target=cleanup_loop, daemon=True)
        self._cleanup_thread.start()

    def send_message(self, user_id: str, message: str) -> dict:
        if not self._ensure_server_running():
            return {
                "error": {
                    "code": "SERVER_UNAVAILABLE",
                    "message": "OpenCode server is not running",
                    "details": {},
                }
            }

        try:
            session_id = self._get_session_id(user_id)

            payload = {
                "agent": "explore",
                "model": {
                    "providerID": os.getenv("MODEL_PROVIDER", "vLLM"),
                    "modelID": os.getenv("MODEL_ID", "DeepSeek-V3.2"),
                },
                "parts": [{"type": "text", "text": message}],
            }

            response = requests.post(
                f"{self.base_url}/session/{session_id}/message",
                json=payload,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(
                    f"OpenCode API error: {response.status_code} - {response.text}"
                )
                return {
                    "error": {
                        "code": "OPENCODE_API_ERROR",
                        "message": f"OpenCode API error: {response.status_code}",
                        "details": {"status_code": response.status_code},
                    }
                }

        except requests.exceptions.Timeout:
            return {
                "error": {
                    "code": "REQUEST_TIMEOUT",
                    "message": "Request timeout - please try again",
                    "details": {},
                }
            }
        except Exception as e:
            logger.error(f"Error sending message to OpenCode: {str(e)}")
            return {
                "error": {
                    "code": "COMMUNICATION_ERROR",
                    "message": "Failed to communicate with OpenCode service",
                    "details": {},
                }
            }
