from flask import Flask, request, jsonify
import logging
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from orchestrator.opencode_client import OpenCodeClient
from storage.user_manager import UserManager

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

user_manager = UserManager()
opencode_client = OpenCodeClient()


@app.route("/v1/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "No JSON data provided"}), 400

        user_id = data.get("user_id")
        message = data.get("message")

        if not user_id or not message:
            return jsonify({"error": "user_id and message are required"}), 400

        # 新用户自动添加逻辑
        is_new_user = False
        if not user_manager.is_authorized(user_id):
            if user_manager.can_add_new_user():
                if user_manager.add_user(user_id):
                    logger.info(f"Automatically added new user: {user_id}")
                    is_new_user = True
                else:
                    return jsonify({"error": "Failed to add new user"}), 500
            else:
                return (
                    jsonify({"error": "User limit reached. Maximum 10 users allowed."}),
                    403,
                )

        response = opencode_client.send_message(user_id, message, user_manager)

        # 如果是新用户，添加试用说明
        if is_new_user and isinstance(response, dict) and "response" in response:
            trial_notice = """

试用说明

欢迎参与本次分身测试，当前版本为早期原型，请知悉以下情况：

1. 响应速度：单次请求处理最长约需10分钟（也可能资源不足超时），请耐心等待结果返回
2. 数据状态：目前为删档测试，所有会话数据将在测试周期结束后清空
3. 交互体验：工作流与排版等问题仍在优化中，后续将根据实际使用反馈迭代完善

感谢您的参与，期待您的技术反馈！
"""
            response["response"] = trial_notice + response["response"]

        # 验证响应格式
        if isinstance(response, dict) and "error" in response:
            error_data = response["error"]
            if isinstance(error_data, dict) and "code" in error_data:
                # 标准化错误响应
                return jsonify(response), 503
            else:
                # 包装旧格式错误
                return (
                    jsonify(
                        {
                            "error": {
                                "code": "INTERNAL_ERROR",
                                "message": error_data,
                                "details": {},
                            }
                        }
                    ),
                    503,
                )
        return jsonify(response)

    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=16384, debug=False)
