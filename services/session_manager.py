"""
会话管理器 - 负责创建、管理、清理用户会话
"""
import uuid
import os
import shutil
from datetime import datetime
from typing import Optional
from threading import Lock


class SessionManager:
    """会话管理器 - 负责创建、管理、清理用户会话"""

    def __init__(self, base_upload_folder: str):
        self.base_folder = base_upload_folder
        self.sessions = {}  # 内存中保存会话信息
        self.lock = Lock()
        self.session_ttl = 3600  # 会话有效期1小时
        self.session_counter = 0  # 会话计数器

    def create_session(self) -> dict:
        """
        创建新会话 - 使用可读的文件夹名

        Returns:
            {
                'session_id': str,
                'session_folder': str,
                'folder_name': str,  # 可读的文件夹名
                'created_at': datetime
            }
        """
        with self.lock:
            self.session_counter += 1
            # 使用可读的文件夹名：user1, user2, user3...
            folder_name = f"user{self.session_counter}"

            # session_id仍然用UUID（用于Flask session）
            session_id = str(uuid.uuid4())
            session_folder = os.path.join(self.base_folder, folder_name)

            os.makedirs(session_folder, exist_ok=True)

            session_info = {
                'session_id': session_id,
                'session_folder': session_folder,
                'folder_name': folder_name,
                'created_at': datetime.now()
            }

            self.sessions[session_id] = session_info
            return session_info

    def get_session(self, session_id: str) -> Optional[dict]:
        """获取会话信息"""
        with self.lock:
            return self.sessions.get(session_id)

    def cleanup_session(self, session_id: str):
        """清理会话文件和缓存"""
        with self.lock:
            session = self.sessions.get(session_id)
            if session and os.path.exists(session['session_folder']):
                try:
                    shutil.rmtree(session['session_folder'])
                except Exception as e:
                    print(f"清理会话目录失败: {e}")

            if session_id in self.sessions:
                del self.sessions[session_id]

    def cleanup_old_sessions(self, max_age_seconds: int = 3600):
        """清理超过1小时的旧会话"""
        with self.lock:
            now = datetime.now()
            to_delete = []

            for sid, info in self.sessions.items():
                age = (now - info['created_at']).total_seconds()
                if age > max_age_seconds:
                    to_delete.append(sid)

            for sid in to_delete:
                self.cleanup_session(sid)
