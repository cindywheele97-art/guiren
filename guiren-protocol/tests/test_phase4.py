"""
Phase 4 测试: 数据库 CRUD + 报告生成

使用内存 SQLite 运行，不依赖外部服务。
"""

import os
import pytest

# 强制使用内存 SQLite
os.environ["GUIREN_DATABASE_URL"] = "sqlite:///:memory:"
os.environ["GUIREN_LLM_PROVIDER"] = "offline"


class TestDatabaseCRUD:
    """数据库 CRUD 操作测试"""

    @pytest.fixture(autouse=True)
    def setup_db(self):
        """每个测试用例前重置数据库"""
        from guiren.db.session import reset_engine, init_db
        reset_engine()
        os.environ["GUIREN_DATABASE_URL"] = "sqlite:///:memory:"
        init_db()
        yield

    def test_create_user(self):
        from guiren.db.session import get_session
        from guiren.db.crud import create_user, get_user

        with get_session() as session:
            user = create_user(session, name="测试用户", email="test@guiren.com")
            assert user.id is not None
            assert user.name == "测试用户"
            assert user.email == "test@guiren.com"

    def test_get_or_create_user(self):
        from guiren.db.session import get_session
        from guiren.db.crud import get_or_create_user

        with get_session() as session:
            u1 = get_or_create_user(session, name="A", email="a@test.com")
            u2 = get_or_create_user(session, name="B", email="a@test.com")
            assert u1.id == u2.id  # 同 email 返回同一用户

    def test_save_and_get_profile(self):
        from guiren.db.session import get_session
        from guiren.db.crud import create_user, save_profile, get_profiles_by_user

        with get_session() as session:
            user = create_user(session, name="命理师")
            p = save_profile(
                session,
                user_id=user.id,
                label="自己",
                birth_data_json={"birthday": "1990-03-15", "birthtime": "14:30"},
                summary="日主甲木",
            )
            assert p.id is not None

            profiles = get_profiles_by_user(session, user.id)
            assert len(profiles) == 1
            assert profiles[0].label == "自己"

    def test_save_and_get_report(self):
        from guiren.db.session import get_session
        from guiren.db.crud import create_user, save_report, get_reports_by_user

        with get_session() as session:
            user = create_user(session, name="客户")
            r = save_report(
                session,
                user_id=user.id,
                report_type="profile",
                title="命盘解读 - 1990-03-15",
                input_json={"birthday": "1990-03-15"},
                report_markdown="# 命盘报告\n\n这是一份测试报告。",
                llm_provider="offline",
            )
            assert r.id is not None

            reports = get_reports_by_user(session, user.id)
            assert len(reports) == 1
            assert reports[0].report_type == "profile"
            assert "测试报告" in reports[0].report_markdown

    def test_report_type_filter(self):
        from guiren.db.session import get_session
        from guiren.db.crud import create_user, save_report, get_reports_by_user

        with get_session() as session:
            user = create_user(session, name="客户B")
            save_report(session, user.id, "profile", "报告1")
            save_report(session, user.id, "match", "报告2")
            save_report(session, user.id, "profile", "报告3")

            all_reports = get_reports_by_user(session, user.id)
            assert len(all_reports) == 3

            profile_reports = get_reports_by_user(session, user.id, "profile")
            assert len(profile_reports) == 2


class TestReportGenerator:
    """报告生成器测试 (离线模式)"""

    def test_offline_generator(self):
        from guiren.report.generator import get_report_generator, OfflineReportGenerator

        gen = get_report_generator()
        assert isinstance(gen, OfflineReportGenerator)

    def test_profile_report_generation(self):
        """测试命盘报告的 Prompt 生成"""
        from guiren.encoders import MagneticFieldEncoder
        from guiren.report.generator import get_report_generator

        profile = MagneticFieldEncoder.from_birth(
            birthday="1990-03-15",
            birthtime="14:30",
            birthplace="广州",
            gender="male",
        )

        gen = get_report_generator()
        report = gen.generate_profile_report(profile)

        # 离线模式应返回原始数据
        assert "命理分析报告" in report
        assert "出生日期" in report
        assert "1990-03-15" in report

    def test_match_report_generation(self):
        """测试匹配报告的 Prompt 生成"""
        from guiren.encoders import MagneticFieldEncoder
        from guiren.matcher import ResonanceDetector
        from guiren.report.generator import get_report_generator

        a = MagneticFieldEncoder.from_birth("1990-03-15", "14:30", "广州", "male")
        b = MagneticFieldEncoder.from_birth("1992-08-20", "08:00", "上海", "female")

        detector = ResonanceDetector()
        result = detector.compute_bidirectional(a, b)

        gen = get_report_generator()
        report = gen.generate_match_report(result, a, b)

        assert "命理分析报告" in report
        assert "贵人分" in report


class TestAPIv2Endpoints:
    """API v2 端点测试"""

    def _get_client(self):
        """获取配置好的 TestClient"""
        import guiren.db.session as db_session
        db_session._engine = None
        db_session._SessionFactory = None
        os.environ["GUIREN_DATABASE_URL"] = "sqlite:///test_api_v2.db"
        # Explicitly init so startup event finding existing engine is fine
        db_session.init_db()

        from guiren.api.server import app
        from fastapi.testclient import TestClient
        return TestClient(app)

    @pytest.fixture(autouse=True)
    def cleanup(self):
        yield
        import guiren.db.session as db_session
        db_session._engine = None
        db_session._SessionFactory = None
        import os as _os
        if _os.path.exists("test_api_v2.db"):
            _os.remove("test_api_v2.db")

    def test_report_profile_endpoint(self):
        client = self._get_client()
        resp = client.post("/v1/report/profile", json={
            "target": {
                "birthday": "1990-03-15",
                "birthtime": "14:30",
                "birthplace": "广州",
                "gender": "male",
            }
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "report_markdown" in data
        assert len(data["report_markdown"]) > 0

    def test_create_user_endpoint(self):
        client = self._get_client()
        resp = client.post("/v1/user", json={"name": "测试", "email": "t@t.com"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["user"]["name"] == "测试"
        assert data["user"]["id"] is not None

    def test_save_and_list_profiles(self):
        client = self._get_client()

        # 创建用户
        user_resp = client.post("/v1/user", json={"name": "用户A"})
        assert user_resp.status_code == 200
        user_id = user_resp.json()["user"]["id"]

        # 保存画像
        save_resp = client.post(f"/v1/user/{user_id}/profiles", json={
            "label": "自己",
            "birth": {
                "birthday": "1990-03-15",
                "birthtime": "14:30",
                "birthplace": "广州",
                "gender": "male",
            }
        })
        assert save_resp.status_code == 200

        # 获取画像列表
        list_resp = client.get(f"/v1/user/{user_id}/profiles")
        assert list_resp.status_code == 200
        assert len(list_resp.json()["profiles"]) == 1
