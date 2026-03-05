import csv
import os
import logging
import time
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class UserManager:
    def __init__(self, users_file="users.csv"):
        self.users_file = users_file
        self._ensure_users_file()
        self._users_cache = {}
        self._load_users()  # 一次性加载用户到缓存

    def _ensure_users_file(self):
        if not os.path.exists(self.users_file):
            with open(self.users_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(
                    [
                        "user_id",
                        "conversation_turns",
                        "last_conversation_time",
                        "session_id",
                    ]
                )

    def _load_users(self):
        try:
            with open(self.users_file, "r", encoding="utf-8") as f:
                # 重置文件指针并重新读取
                f.seek(0)
                reader = csv.DictReader(f)

                for row in reader:
                    if "user_id" in row and row["user_id"]:
                        user_data = {
                            "user_id": row["user_id"],
                            "conversation_turns": int(
                                row.get("conversation_turns", 0) or 0
                            ),
                            "last_conversation_time": row.get("last_conversation_time")
                            or None,
                            "session_id": row.get("session_id") or None,
                        }
                        self._users_cache[row["user_id"]] = user_data

                logger.info(f"Loaded {len(self._users_cache)} authorized users")

        except Exception as e:
            print(f"Error loading users from {self.users_file}: {e}")
            self._users_cache = {}

    def is_authorized(self, user_id):
        """内存查找，O(1)复杂度"""
        return user_id in self._users_cache

    def get_user_count(self):
        """获取当前用户数量"""
        return len(self._users_cache)

    def can_add_new_user(self):
        """检查是否可以添加新用户"""
        return self.get_user_count() < 10

    def add_user(self, user_id):
        """添加新用户，如果用户数未满10个则自动添加"""
        if not self.can_add_new_user():
            return False

        if user_id in self._users_cache:
            return True

        # 添加新用户到缓存
        user_data = {
            "user_id": user_id,
            "conversation_turns": 0,
            "last_conversation_time": None,
            "session_id": None,
        }
        self._users_cache[user_id] = user_data

        # 写入文件
        try:
            with open(self.users_file, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([user_id, 0, "", ""])
            return True
        except Exception as e:
            # 如果写入失败，从缓存中移除用户
            del self._users_cache[user_id]
            logger.error(f"Failed to add user {user_id}: {e}")
            return False

    def update_conversation_stats(self, user_id, session_id=None):
        """更新用户对话统计信息"""
        if user_id not in self._users_cache:
            return False

        current_time = time.time()
        user_data = self._users_cache[user_id]

        # 更新对话轮数
        user_data["conversation_turns"] += 1
        user_data["last_conversation_time"] = current_time
        if session_id:
            user_data["session_id"] = session_id

        # 更新文件
        self._save_all_users()
        return True

    def get_conversation_turns(self, user_id):
        """获取用户对话轮数"""
        if user_id not in self._users_cache:
            return 0
        return self._users_cache[user_id].get("conversation_turns", 0)

    def reset_conversation_turns(self, user_id):
        """重置用户对话轮数"""
        if user_id not in self._users_cache:
            return False

        user_data = self._users_cache[user_id]
        user_data["conversation_turns"] = 0
        user_data["last_conversation_time"] = time.time()

        # 更新文件
        self._save_all_users()
        return True

    def _save_all_users(self):
        """保存所有用户数据到文件"""
        try:
            with open(self.users_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(
                    [
                        "user_id",
                        "conversation_turns",
                        "last_conversation_time",
                        "session_id",
                    ]
                )
                for user_data in self._users_cache.values():
                    writer.writerow(
                        [
                            user_data["user_id"],
                            user_data["conversation_turns"],
                            user_data.get("last_conversation_time", "") or "",
                            user_data.get("session_id", "") or "",
                        ]
                    )
        except Exception as e:
            logger.error(f"Failed to save users data: {e}")
