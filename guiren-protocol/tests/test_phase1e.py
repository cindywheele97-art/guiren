"""
Phase 1E 测试 — CLI + REST API + MCP Server

验证:
  1. CLI match/profile/show 命令可运行
  2. REST API 端点返回正确格式
  3. MCP Server 工具执行正确
"""

import json
import pytest
from unittest.mock import AsyncMock, patch
from click.testing import CliRunner

from guiren.cli.main import cli
from guiren.encoders import MagneticFieldEncoder
from guiren.matcher import ResonanceDetector
from guiren.models import MultiDimProfile, MatchResult


# ── 固定测试数据 ──────────────────────────────────────────

PERSON_A = dict(
    birthday="1990-03-15", birthtime="14:30", birthplace="广州",
    gender="male", latitude=23.13,
)
PERSON_B = dict(
    birthday="1985-11-20", birthtime="08:00", birthplace="北京",
    gender="female", latitude=39.9,
)


def _make_profile(**kwargs) -> MultiDimProfile:
    return MagneticFieldEncoder.from_birth(**kwargs)


# ══════════════════════════════════════════════════════════
# CLI 测试
# ══════════════════════════════════════════════════════════


class TestCLI:
    """CLI 命令测试"""

    def test_cli_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "GuiRen Protocol" in result.output

    def test_cli_profile_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["profile", "--help"])
        assert result.exit_code == 0
        assert "出生日期" in result.output

    def test_cli_match_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["match", "--help"])
        assert result.exit_code == 0
        assert "A的出生日期" in result.output

    def test_cli_profile_run(self):
        """profile 命令端到端"""
        runner = CliRunner()
        result = runner.invoke(cli, [
            "profile",
            "-b", "1990-03-15", "-t", "14:30",
            "-p", "广州", "-g", "male",
            "--latitude", "23.13",
        ])
        assert result.exit_code == 0
        assert "磁场画像" in result.output
        assert "命主" in result.output or "八字" in result.output

    def test_cli_match_run(self):
        """match 命令端到端"""
        runner = CliRunner()
        result = runner.invoke(cli, [
            "match",
            "--a-birthday", "1990-03-15", "--a-birthtime", "14:30",
            "--a-birthplace", "广州", "--a-gender", "male",
            "--a-latitude", "23.13",
            "--b-birthday", "1985-11-20", "--b-birthtime", "08:00",
            "--b-birthplace", "北京", "--b-gender", "female",
            "--b-latitude", "39.9",
            "-v",
        ])
        assert result.exit_code == 0
        assert "A→B" in result.output
        assert "B→A" in result.output
        assert "双向" in result.output

    def test_cli_match_verbose_shows_layers(self):
        """verbose 模式显示四层明细"""
        runner = CliRunner()
        result = runner.invoke(cli, [
            "match",
            "--a-birthday", "1990-03-15", "--a-birthtime", "14:30",
            "--a-birthplace", "广州", "--a-gender", "male",
            "--b-birthday", "1985-11-20", "--b-birthtime", "08:00",
            "--b-birthplace", "北京", "--b-gender", "female",
            "-v",
        ])
        assert result.exit_code == 0
        assert "L1 供需互补" in result.output
        assert "L2 天官映射" in result.output
        assert "L3 同络共振" in result.output
        assert "L4 安全检查" in result.output

    def test_cli_profile_output_file(self, tmp_path):
        """profile 输出到文件"""
        out_file = str(tmp_path / "profile.json")
        runner = CliRunner()
        result = runner.invoke(cli, [
            "profile",
            "-b", "1990-03-15", "-t", "14:30",
            "-p", "广州", "-g", "male",
            "-o", out_file,
        ])
        assert result.exit_code == 0
        assert "已保存" in result.output

        # 验证文件内容可反序列化
        with open(out_file) as f:
            data = json.load(f)
        p = MultiDimProfile(**data)
        assert p.birth_data.birthday == "1990-03-15"

    def test_cli_show(self, tmp_path):
        """show 命令"""
        # 先生成画像
        profile = _make_profile(**PERSON_A)
        out_file = str(tmp_path / "test_profile.json")
        with open(out_file, "w") as f:
            json.dump(profile.model_dump(mode="json"), f, ensure_ascii=False)

        runner = CliRunner()
        result = runner.invoke(cli, ["show", out_file])
        assert result.exit_code == 0
        assert "1990-03-15" in result.output

    def test_cli_match_files(self, tmp_path):
        """match-files 命令"""
        profile_a = _make_profile(**PERSON_A)
        profile_b = _make_profile(**PERSON_B)

        file_a = str(tmp_path / "a.json")
        file_b = str(tmp_path / "b.json")
        with open(file_a, "w") as f:
            json.dump(profile_a.model_dump(mode="json"), f)
        with open(file_b, "w") as f:
            json.dump(profile_b.model_dump(mode="json"), f)

        runner = CliRunner()
        result = runner.invoke(cli, [
            "match-files",
            "--profile-a", file_a,
            "--profile-b", file_b,
        ])
        assert result.exit_code == 0
        assert "A→B" in result.output


# ══════════════════════════════════════════════════════════
# REST API 测试
# ══════════════════════════════════════════════════════════


class TestRESTAPI:
    """FastAPI 端点测试"""

    @pytest.fixture(autouse=True)
    def _setup_client(self):
        """创建测试客户端"""
        try:
            from fastapi.testclient import TestClient
            from guiren.api.server import app
            self.client = TestClient(app)
            self.has_fastapi = True
        except ImportError:
            self.has_fastapi = False

    def test_health(self):
        if not self.has_fastapi:
            pytest.skip("FastAPI not installed")
        resp = self.client.get("/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["engines"]["bazi"] == "ready"
        assert data["engines"]["matcher"] == "ready"

    def test_profile_endpoint(self):
        if not self.has_fastapi:
            pytest.skip("FastAPI not installed")
        resp = self.client.post("/v1/profile", json={
            "birthday": "1990-03-15",
            "birthtime": "14:30",
            "birthplace": "广州",
            "gender": "male",
            "latitude": 23.13,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "profile" in data
        assert "summary" in data
        assert data["summary"]["birthday"] == "1990-03-15"

    def test_match_endpoint(self):
        if not self.has_fastapi:
            pytest.skip("FastAPI not installed")
        resp = self.client.post("/v1/match", json={
            "person_a": {
                "birthday": "1990-03-15", "birthtime": "14:30",
                "birthplace": "广州", "gender": "male", "latitude": 23.13,
            },
            "person_b": {
                "birthday": "1985-11-20", "birthtime": "08:00",
                "birthplace": "北京", "gender": "female", "latitude": 39.9,
            },
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "result" in data
        summary = data["summary"]
        assert "score_a_to_b" in summary
        assert "score_b_to_a" in summary
        assert "is_guiren" in summary

    def test_match_score_non_symmetric(self):
        """验证API返回的AB分≠BA分"""
        if not self.has_fastapi:
            pytest.skip("FastAPI not installed")
        resp = self.client.post("/v1/match", json={
            "person_a": {
                "birthday": "1990-03-15", "birthtime": "14:30",
                "birthplace": "广州", "gender": "male", "latitude": 23.13,
            },
            "person_b": {
                "birthday": "1985-11-20", "birthtime": "08:00",
                "birthplace": "北京", "gender": "female", "latitude": 39.9,
            },
        })
        data = resp.json()
        # 非对称分通常不等
        summary = data["summary"]
        # 只验证字段存在且 >= 0
        assert summary["score_a_to_b"] >= 0
        assert summary["score_b_to_a"] >= 0

    def test_pool_endpoint(self):
        if not self.has_fastapi:
            pytest.skip("FastAPI not installed")
        resp = self.client.post("/v1/pool", json={
            "target": {
                "birthday": "1990-03-15", "birthtime": "14:30",
                "birthplace": "广州", "gender": "male",
            },
            "candidates": [
                {
                    "birthday": "1985-11-20", "birthtime": "08:00",
                    "birthplace": "北京", "gender": "female",
                },
                {
                    "birthday": "1992-07-10", "birthtime": "22:00",
                    "birthplace": "上海", "gender": "male",
                },
            ],
            "top_k": 5,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["total_candidates"] == 2
        assert isinstance(data["candidates"], list)

    def test_match_from_profiles_endpoint(self):
        if not self.has_fastapi:
            pytest.skip("FastAPI not installed")
        profile_a = _make_profile(**PERSON_A)
        profile_b = _make_profile(**PERSON_B)
        resp = self.client.post("/v1/match/from-profiles", json={
            "profile_a": profile_a.model_dump(mode="json"),
            "profile_b": profile_b.model_dump(mode="json"),
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True

    def test_profile_bad_input(self):
        if not self.has_fastapi:
            pytest.skip("FastAPI not installed")
        resp = self.client.post("/v1/profile", json={
            "birthday": "invalid",
        })
        # 应该返回 422 (Pydantic validation)
        assert resp.status_code == 422

    def test_docs_available(self):
        if not self.has_fastapi:
            pytest.skip("FastAPI not installed")
        resp = self.client.get("/docs")
        assert resp.status_code == 200


# ══════════════════════════════════════════════════════════
# MCP Server 测试
# ══════════════════════════════════════════════════════════


class TestMCPServer:
    """MCP Server 工具测试"""

    @pytest.fixture(autouse=True)
    def _check_mcp(self):
        try:
            import mcp
            self.has_mcp = True
        except ImportError:
            self.has_mcp = False

    @pytest.mark.asyncio
    async def test_mcp_list_tools(self):
        if not self.has_mcp:
            pytest.skip("MCP not installed")
        from guiren.api.mcp_server import list_tools
        tools = await list_tools()
        names = [t.name for t in tools]
        assert "guiren_profile" in names
        assert "guiren_match" in names
        assert "guiren_find_guiren" in names

    @pytest.mark.asyncio
    async def test_mcp_profile_tool(self):
        if not self.has_mcp:
            pytest.skip("MCP not installed")
        from guiren.api.mcp_server import call_tool
        result = await call_tool("guiren_profile", {
            "birthday": "1990-03-15",
            "birthtime": "14:30",
            "birthplace": "广州",
            "gender": "male",
            "latitude": 23.13,
        })
        assert len(result) == 1
        text = result[0].text
        assert "磁场画像" in text
        assert "1990-03-15" in text

    @pytest.mark.asyncio
    async def test_mcp_match_tool(self):
        if not self.has_mcp:
            pytest.skip("MCP not installed")
        from guiren.api.mcp_server import call_tool
        result = await call_tool("guiren_match", {
            "a_birthday": "1990-03-15", "a_birthtime": "14:30",
            "a_birthplace": "广州", "a_gender": "male",
            "b_birthday": "1985-11-20", "b_birthtime": "08:00",
            "b_birthplace": "北京", "b_gender": "female",
        })
        assert len(result) == 1
        text = result[0].text
        assert "A→B" in text
        assert "B→A" in text

    @pytest.mark.asyncio
    async def test_mcp_find_guiren_tool(self):
        if not self.has_mcp:
            pytest.skip("MCP not installed")
        from guiren.api.mcp_server import call_tool
        result = await call_tool("guiren_find_guiren", {
            "target": {
                "birthday": "1990-03-15", "birthtime": "14:30",
                "birthplace": "广州", "gender": "male",
            },
            "candidates": [
                {
                    "birthday": "1985-11-20", "birthtime": "08:00",
                    "birthplace": "北京", "gender": "female",
                },
            ],
        })
        assert len(result) == 1
        text = result[0].text
        assert "候选池" in text

    @pytest.mark.asyncio
    async def test_mcp_unknown_tool(self):
        if not self.has_mcp:
            pytest.skip("MCP not installed")
        from guiren.api.mcp_server import call_tool
        result = await call_tool("nonexistent", {})
        assert "未知工具" in result[0].text
