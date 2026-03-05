import csv
import os
import logging

logger = logging.getLogger(__name__)


class UserManager:
    def __init__(self, users_file="users.csv"):
        self.users_file = users_file
        self._ensure_users_file()
        self._users_cache = None
        self._load_users()  # 一次性加载用户到缓存

    def _ensure_users_file(self):
        if not os.path.exists(self.users_file):
            with open(self.users_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["user_id"])

    def _load_users(self):
        try:
            with open(self.users_file, "r", encoding="utf-8") as f:
                # 重置文件指针并重新读取
                f.seek(0)
                reader = csv.DictReader(f)

                users = []
                for row in reader:
                    if "user_id" in row and row["user_id"]:
                        users.append(row["user_id"])

                self._users_cache = set(users)
                logger.info(f"Loaded {len(self._users_cache)} authorized users")

        except Exception as e:
            print(f"Error loading users from {self.users_file}: {e}")
            self._users_cache = set()

    def is_authorized(self, user_id):
        """内存查找，O(1)复杂度"""
        return self._users_cache is not None and user_id in self._users_cache

    def add_user(self, user_id):
        users = []
        try:
            with open(self.users_file, "r") as f:
                reader = csv.DictReader(f)
                users = [row["user_id"] for row in reader]
        except Exception:
            pass

        if len(users) >= 10:
            return False

        if user_id not in users:
            with open(self.users_file, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([user_id])
            return True

        return True
