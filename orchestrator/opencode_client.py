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
        self.max_conversation_turns = int(
            os.getenv("MAX_CONVERSATION_TURNS", "5")
        )  # 默认5轮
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
            session_id = self.user_sessions.get(user_id)
            if session_id:
                try:
                    response = requests.delete(
                        f"{self.base_url}/session/{session_id}", timeout=10
                    )
                    if response.status_code == 200:
                        logger.info(
                            f"Deleted expired session for user {user_id}: {session_id}"
                        )
                except Exception as e:
                    logger.error(
                        f"Error deleting expired session for user {user_id}: {str(e)}"
                    )
            # Always clear local cache regardless of API response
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

    def delete_session(self, user_id: str) -> bool:
        """Delete session from OpenCode service and clear local cache"""
        with self.lock:
            if user_id in self.user_sessions:
                session_id = self.user_sessions[user_id]
                if session_id:
                    try:
                        response = requests.delete(
                            f"{self.base_url}/session/{session_id}", timeout=10
                        )
                        if response.status_code == 200:
                            logger.info(
                                f"Deleted session for user {user_id}: {session_id}"
                            )
                        # Clear local cache regardless of API response
                        del self.user_sessions[user_id]
                        del self.session_timestamps[user_id]
                        return True
                    except Exception as e:
                        logger.error(
                            f"Error deleting session for user {user_id}: {str(e)}"
                        )
                        # Still clear local cache even if API call fails
                        del self.user_sessions[user_id]
                        del self.session_timestamps[user_id]
                        return False
                else:
                    # Session ID is None, just clear local cache
                    del self.user_sessions[user_id]
                    del self.session_timestamps[user_id]
                    return True
        return False

    def send_message(self, user_id: str, message: str, user_manager=None) -> dict:
        if not self._ensure_server_running():
            return {
                "error": {
                    "code": "SERVER_UNAVAILABLE",
                    "message": "OpenCode server is not running",
                    "details": {},
                }
            }

        # 检查对话轮数限制
        if user_manager:
            current_turns = user_manager.get_conversation_turns(user_id)
            if current_turns >= self.max_conversation_turns:
                # 达到轮数限制，返回提示信息并重置计数器
                user_manager.reset_conversation_turns(user_id)
                # 删除当前session
                self.delete_session(user_id)
                logger.info(
                    f"Conversation turn limit reached for user {user_id}, session deleted"
                )
                return {
                    "response": f"本次对话已达到{self.max_conversation_turns}轮限制。下一轮将是新的对话。"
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
                response_data = response.json()

                # 更新对话轮数统计
                if user_manager and "error" not in response_data:
                    user_manager.update_conversation_stats(user_id, session_id)

                return response_data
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
