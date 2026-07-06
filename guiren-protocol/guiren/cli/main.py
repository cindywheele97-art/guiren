"""
GuiRen CLI — 开发调试与匹配工具

用法:
    guiren profile --birthday "1990-03-15" --birthtime "14:30" --birthplace "广州" --gender male
    guiren match --a-birthday "1990-03-15" --a-birthtime "14:30" --a-birthplace "广州" --a-gender male \
                 --b-birthday "1985-11-20" --b-birthtime "08:00" --b-birthplace "北京" --b-gender female
    guiren pool --target path/to/target.json --candidates path/to/candidates/
    guiren show path/to/profile.json
"""

import json
import os
from typing import Optional

import click

from guiren.encoders import MagneticFieldEncoder
from guiren.matcher import ResonanceDetector
from guiren.models import MultiDimProfile


def _make_profile(
    birthday: str,
    birthtime: str,
    birthplace: str,
    gender: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    calendar: str = "auto",
) -> MultiDimProfile:
    """内部辅助: 从出生信息生成画像"""
    return MagneticFieldEncoder.from_birth(
        birthday=birthday,
        birthtime=birthtime,
        birthplace=birthplace,
        gender=gender,
        calendar=calendar,
        latitude=latitude,
        longitude=longitude,
    )


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """🔮 GuiRen Protocol — 基于命理磁场编码的 Agent 匹配协议"""
    pass


# ── profile 命令 ───────────────────────────────────────────

@cli.command()
@click.option("--birthday", "-b", required=True, help="出生日期 (YYYY-MM-DD)")
@click.option("--birthtime", "-t", required=True, help="出生时间 (HH:MM)")
@click.option("--birthplace", "-p", required=True, help="出生地点")
@click.option("--gender", "-g", type=click.Choice(["male", "female"]), required=True)
@click.option("--latitude", type=float, default=None, help="出生地纬度")
@click.option("--longitude", type=float, default=None, help="出生地经度")
@click.option("--calendar", "-c", type=click.Choice(["solar", "lunar", "auto"]), default="auto")
@click.option("--output", "-o", default=None, help="输出文件路径 (JSON)")
@click.option("--user-id", type=int, default=None, help="用户ID（提供则扣除积分并触发分佣）")
def profile(
    birthday: str,
    birthtime: str,
    birthplace: str,
    gender: str,
    latitude: Optional[float],
    longitude: Optional[float],
    calendar: str,
    output: str,
    user_id: Optional[int],
):
    """生成多维命理磁场画像"""
    click.echo(f"🔮 正在为 {birthday} {birthtime} 出生于 {birthplace} 的 {gender} 生成磁场画像...")

    result = _make_profile(
        birthday=birthday,
        birthtime=birthtime,
        birthplace=birthplace,
        gender=gender,
        latitude=latitude,
        longitude=longitude,
        calendar=calendar,
    )

    # 摘要输出
    click.echo()
    _print_profile_summary(result)

    # ── 经济系统：计算成功后再扣费（避免计算失败也扣费） ──
    if user_id is not None:
        from guiren.db.session import get_session
        from guiren.agent.distribution import DistributionManager
        from guiren.db.crud import save_profile as db_save_profile
        with get_session() as db:
            mgr = DistributionManager(db)
            success, spent, commission, msg = mgr.spend_and_commission(user_id, "full_reading")
            if not success:
                click.echo(f"\n❌ {msg}")
                return
            click.echo(f"\n💰 {msg}")
            # 保存画像到 DB，供 Agent Terminal Context 标签读取
            birth_data = {
                "birthday": birthday, "birthtime": birthtime,
                "birthplace": birthplace, "gender": gender,
            }
            db_save_profile(
                session=db,
                user_id=user_id,
                label="自己",
                birth_data_json=birth_data,
                profile_json=result.model_dump(mode="json"),
                summary=f"{birthday} {birthtime} {birthplace} {gender}",
            )
            click.echo(f"📦 画像已存入数据库 (user_id={user_id})")

    data = result.model_dump(mode="json")
    if output:
        with open(output, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        click.echo(f"\n✅ 画像已保存至 {output}")
    else:
        click.echo(f"\n📋 完整 JSON:")
        click.echo(json.dumps(data, ensure_ascii=False, indent=2))


# ── match 命令 ────────────────────────────────────────────

@cli.command()
@click.option("--a-birthday", required=True, help="A的出生日期")
@click.option("--a-birthtime", required=True, help="A的出生时间")
@click.option("--a-birthplace", required=True, help="A的出生地点")
@click.option("--a-gender", type=click.Choice(["male", "female"]), required=True)
@click.option("--a-latitude", type=float, default=None, help="A的出生纬度")
@click.option("--b-birthday", required=True, help="B的出生日期")
@click.option("--b-birthtime", required=True, help="B的出生时间")
@click.option("--b-birthplace", required=True, help="B的出生地点")
@click.option("--b-gender", type=click.Choice(["male", "female"]), required=True)
@click.option("--b-latitude", type=float, default=None, help="B的出生纬度")
@click.option("--output", "-o", default=None, help="输出文件路径 (JSON)")
@click.option("--verbose", "-v", is_flag=True, default=False, help="显示四层评分明细")
@click.option("--include-knowledge", is_flag=True, default=False, help="使用RAG检索古籍知识增强解读")
@click.option("--user-id", type=int, default=None, help="用户ID（提供则扣除积分并触发分佣）")
def match(
    a_birthday, a_birthtime, a_birthplace, a_gender, a_latitude,
    b_birthday, b_birthtime, b_birthplace, b_gender, b_latitude,
    output, verbose, include_knowledge, user_id,
):
    """双人贵人匹配 — 计算AB双向匹配分"""
    click.echo("🔮 正在计算双人匹配...")
    click.echo(f"   A: {a_birthday} {a_birthtime} @ {a_birthplace}")
    click.echo(f"   B: {b_birthday} {b_birthtime} @ {b_birthplace}")
    click.echo()

    profile_a = _make_profile(
        a_birthday, a_birthtime, a_birthplace, a_gender, latitude=a_latitude,
    )
    profile_b = _make_profile(
        b_birthday, b_birthtime, b_birthplace, b_gender, latitude=b_latitude,
    )

    detector = ResonanceDetector()
    result = detector.compute_bidirectional(profile_a, profile_b)

    # 结果展示
    _print_match_result(result, verbose)

    if include_knowledge:
        _print_knowledge_enrichment(result, profile_a, profile_b)

    # ── 经济系统：匹配成功后再扣费 ──
    if user_id is not None:
        from guiren.db.session import get_session
        from guiren.agent.distribution import DistributionManager
        with get_session() as db:
            mgr = DistributionManager(db)
            success, spent, commission, msg = mgr.spend_and_commission(user_id, "match")
            if not success:
                click.echo(f"\n❌ {msg}")
                return
            click.echo(f"\n💰 {msg}")

    if output:
        data = result.model_dump(mode="json")
        with open(output, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        click.echo(f"\n✅ 匹配结果已保存至 {output}")


@cli.command()
@click.option("--profile-a", "profile_a_path", required=True, help="A的画像JSON文件")
@click.option("--profile-b", "profile_b_path", required=True, help="B的画像JSON文件")
@click.option("--output", "-o", default=None, help="输出文件路径")
@click.option("--verbose", "-v", is_flag=True, default=False, help="显示四层评分明细")
@click.option("--include-knowledge", is_flag=True, default=False, help="使用RAG检索古籍知识增强解读")
def match_files(profile_a_path, profile_b_path, output, verbose, include_knowledge):
    """从已有画像文件进行匹配"""
    click.echo("🔮 正在从文件加载画像并匹配...")

    with open(profile_a_path, encoding="utf-8") as f:
        profile_a = MultiDimProfile(**json.load(f))
    with open(profile_b_path, encoding="utf-8") as f:
        profile_b = MultiDimProfile(**json.load(f))

    detector = ResonanceDetector()
    result = detector.compute_bidirectional(profile_a, profile_b)

    _print_match_result(result, verbose)

    if include_knowledge:
        _print_knowledge_enrichment(result, profile_a, profile_b)

    if output:
        data = result.model_dump(mode="json")
        with open(output, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        click.echo(f"\n✅ 匹配结果已保存至 {output}")


# ── pool 命令 ────────────────────────────────────────────

@cli.command()
@click.option("--target", required=True, help="目标人画像JSON文件")
@click.option("--candidates-dir", required=True, help="候选人画像JSON目录")
@click.option("--top-k", default=10, help="返回前K名")
@click.option("--output", "-o", default=None, help="输出文件路径")
def pool(target, candidates_dir, top_k, output):
    """候选池匹配 — 在候选人中寻找贵人"""
    click.echo(f"🔮 正在候选池中搜索贵人 (top-{top_k})...")

    with open(target, encoding="utf-8") as f:
        target_profile = MultiDimProfile(**json.load(f))

    # 加载候选人
    candidate_profiles = []
    for fname in sorted(os.listdir(candidates_dir)):
        if fname.endswith(".json"):
            fpath = os.path.join(candidates_dir, fname)
            with open(fpath, encoding="utf-8") as f:
                candidate_profiles.append(MultiDimProfile(**json.load(f)))

    click.echo(f"   目标: {target_profile.birth_data.birthday} @ {target_profile.birth_data.birthplace}")
    click.echo(f"   候选池: {len(candidate_profiles)} 人")
    click.echo()

    detector = ResonanceDetector()
    results = detector.find_guiren(target_profile, candidate_profiles, top_k=top_k)

    # 展示结果
    if not results:
        click.echo("😔 未找到匹配的贵人")
        return

    click.echo(f"🎯 找到 {len(results)} 位潜在贵人:\n")
    for i, candidate in enumerate(results, 1):
        mr = candidate.match_result
        is_guiren_icon = "🌟" if (mr and mr.is_guiren) else "  "
        score = candidate.resonance_score
        dims = ", ".join(candidate.match_dimensions) if candidate.match_dimensions else "—"
        click.echo(f"  {is_guiren_icon} #{i}  分数: {score:.1f}  维度: {dims}")
        if mr:
            click.echo(f"       A→B: {mr.score_a_to_b:.1f}  B→A: {mr.score_b_to_a:.1f}")
        if candidate.geographic_direction:
            click.echo(f"       方位: {candidate.geographic_direction}")

    if output:
        data = [c.model_dump(mode="json") for c in results]
        with open(output, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        click.echo(f"\n✅ 结果已保存至 {output}")


# ── show 命令 ────────────────────────────────────────────

@cli.command()
@click.argument("profile_path")
def show(profile_path: str):
    """查看画像摘要"""
    with open(profile_path, encoding="utf-8") as f:
        data = json.load(f)

    p = MultiDimProfile(**data)
    _print_profile_summary(p)


# ── 格式化输出辅助 ────────────────────────────────────────

def _print_profile_summary(p: MultiDimProfile):
    """格式化输出画像摘要"""
    click.echo(f"  📅 出生: {p.birth_data.birthday} {p.birth_data.birthtime} @ {p.birth_data.birthplace}")

    if p.bazi:
        pillars = p.bazi.four_pillars
        year = "".join(pillars.get("年柱", ("", "")))
        month = "".join(pillars.get("月柱", ("", "")))
        day = "".join(pillars.get("日柱", ("", "")))
        hour = "".join(pillars.get("时柱", ("", "")))
        click.echo(f"  🔖 八字: {year} {month} {day} {hour}  日主: {p.bazi.day_master}")
        click.echo(f"  ⚖️  用神: {p.bazi.yong_shen}  忌神: {p.bazi.ji_shen}")

    if p.source:
        click.echo(f"  🧬 命主: {p.source.ming_zhu_star}({p.source.ming_zhu_wuxing})  季节: {p.source.season}")
        click.echo(f"  💪 强势星: {', '.join(p.source.strong_stars) if p.source.strong_stars else '无'}")
        click.echo(f"  ☀️  朝阳星: {', '.join(p.source.chaoyang_stars) if p.source.chaoyang_stars else '无'}")
        if p.source.tongluo_groups:
            for tl in p.source.tongluo_groups:
                stars = ", ".join(tl.get("stars", []))
                click.echo(f"  🔗 同络组: [{stars}]")

    if p.target:
        click.echo(f"  🎯 用星: {', '.join(p.target.yong_xing) if p.target.yong_xing else '无'}")
        click.echo(f"  ⛔ 忌星: {', '.join(p.target.ji_xing) if p.target.ji_xing else '无'}")
        if p.target.seasonal_notes:
            click.echo(f"  📝 {p.target.seasonal_notes}")

    click.echo(f"  🧭 签名维度: {len(p.resonance_signature)}")
    if p.guiren_directions and p.guiren_directions.get("geographic"):
        geo = p.guiren_directions["geographic"]
        direction = geo.get("yong_shen_direction", "")
        if direction:
            click.echo(f"  🧭 贵人方位: {direction}")


def _print_match_result(result, verbose=False):
    """格式化输出匹配结果"""
    # 总览
    icon = "🌟 是贵人!" if result.is_guiren else "🤝 有缘分" if result.bidirectional_score >= 30 else "🔍 缘分一般"
    click.echo(f"  {icon}")
    click.echo()
    click.echo(f"  📊 A→B: {result.score_a_to_b:.1f} 分")
    click.echo(f"  📊 B→A: {result.score_b_to_a:.1f} 分")
    click.echo(f"  📊 双向: {result.bidirectional_score:.1f} 分")
    click.echo()

    if result.match_dimensions:
        click.echo(f"  🏷️  匹配维度: {', '.join(result.match_dimensions)}")
        click.echo()

    if verbose:
        click.echo("  ── A→B 四层明细 ──")
        if result.layers_a_to_b:
            layers = result.layers_a_to_b
            click.echo(f"    L1 供需互补: {layers.l1_supply_demand:.1f}")
            for d in layers.l1_details:
                click.echo(f"      {d}")
            click.echo(f"    L2 天官映射: {layers.l2_tianguan_mapping:.1f}")
            for d in layers.l2_details:
                click.echo(f"      {d}")
            click.echo(f"    L3 同络共振: {layers.l3_tongluo_resonance:.1f}")
            for d in layers.l3_details:
                click.echo(f"      {d}")
            click.echo(f"    L4 安全检查: {layers.l4_safety_check:.1f}")
            for d in layers.l4_details:
                click.echo(f"      {d}")

def _print_knowledge_enrichment(result, profile_a, profile_b):
    from guiren.knowledge.match_context import enrich_match_with_knowledge
    
    click.echo("\n  📚 正在检索古籍知识增强解读...")
    enrichment = enrich_match_with_knowledge(
        match_result=result,
        a_source=profile_a.source if profile_a else None,
        b_source=profile_b.source if profile_b else None,
        top_k=3
    )

    if "error" in enrichment:
        click.echo(f"    ⚠️ {enrichment['error']}")
        return

    queries = enrichment.get("queries_used", [])
    if queries:
        click.echo(f"    🔍 检索策略: {', '.join(queries)}")
        click.echo()

    context = enrichment.get("classical_context", [])
    if not context:
        click.echo("    无相关古籍匹配。")
        return

    click.echo("  📜 核心古籍注解:")
    for idx, c in enumerate(context, 1):
        # 简化ID如 guiren.knowledge.shishen_shensha 提取最后一部分
        source_id = c['id'].split('.')[-1]
        text_preview = c['text'][:100].replace('\n', ' ') + "..." if len(c['text']) > 100 else c['text'].replace('\n', ' ')
        click.echo(f"    {idx}. [{source_id}] {text_preview}")
        click.echo(f"       (相关度: {c['score']:.2f})")

        click.echo()
        click.echo("  ── B→A 四层明细 ──")
        if result.layers_b_to_a:
            layers = result.layers_b_to_a
            click.echo(f"    L1 供需互补: {layers.l1_supply_demand:.1f}")
            for d in layers.l1_details:
                click.echo(f"      {d}")
            click.echo(f"    L2 天官映射: {layers.l2_tianguan_mapping:.1f}")
            for d in layers.l2_details:
                click.echo(f"      {d}")
            click.echo(f"    L3 同络共振: {layers.l3_tongluo_resonance:.1f}")
            for d in layers.l3_details:
                click.echo(f"      {d}")
            click.echo(f"    L4 安全检查: {layers.l4_safety_check:.1f}")
            for d in layers.l4_details:
                click.echo(f"      {d}")


# ── agent 命令 ───────────────────────────────────────────

@cli.group()
def agent():
    """Agent与推广分销管理"""
    pass

@agent.command("register")
@click.option("--user-id", type=int, required=True, help="用户ID")
@click.option("--level", type=int, default=1, help="Agent等级(1:初级, 2:高级, ...)")
def agent_register(user_id, level):
    """注册/升级用户为分销Agent"""
    from guiren.db.session import SessionLocal
    from guiren.agent.distribution import DistributionManager
    
    with SessionLocal() as db:
        mgr = DistributionManager(db)
        user = mgr.register_agent(user_id, initial_level=level)
        if not user:
            click.echo(f"❌ 注册失败: 用户 ID {user_id} 不存在。")
            return
        click.echo(f"✅ 注册成功！用户 {user.name} (ID: {user.id}) 现在是 Level {user.is_agent} Agent。")
        click.echo(f"🎫 专属推广码 (Invite Code): {user.invite_code}")

@agent.command("bind")
@click.option("--user-id", type=int, required=True, help="要绑定的用户ID")
@click.option("--code", required=True, help="上级Agent的推广码")
def agent_bind(user_id, code):
    """绑定邀请人"""
    from guiren.db.session import SessionLocal
    from guiren.agent.distribution import DistributionManager
    
    with SessionLocal() as db:
        mgr = DistributionManager(db)
        success, msg = mgr.bind_inviter(user_id, code)
        if success:
            click.echo(f"✅ {msg}")
        else:
            click.echo(f"❌ 绑定失败: {msg}")

@agent.command("status")
@click.option("--user-id", type=int, required=True, help="Agent的用户ID")
def agent_status(user_id):
    """查看 Agent 推广收益状态"""
    from guiren.db.session import SessionLocal
    from guiren.db.crud import get_user, get_invitees
    from guiren.agent.distribution import DistributionManager
    
    with SessionLocal() as db:
        user = get_user(db, user_id)
        if not user:
            click.echo("❌ 用户不存在。")
            return
        if not user.is_agent:
            click.echo("❌ 该用户不是 Agent。")
            return
            
        mgr = DistributionManager(db)
        rate = mgr.calculate_commission_rate(user)
        invitees = get_invitees(db, user_id)
        
        click.echo(f"📊 Agent 状态 - {user.name} (ID: {user.id})")
        click.echo(f"  👑 等级: Level {user.is_agent}")
        click.echo(f"  🎫 推广码: {user.invite_code}")
        click.echo(f"  💰 账户余额/积分: {user.points_balance}")
        click.echo(f"  📈 当前提成比例: {rate * 100}%")
        click.echo(f"  👥 直接邀请人数: {len(invitees)} 人")
        for inv in invitees:
            click.echo(f"     - {inv.name} (ID: {inv.id}, 注册时间: {inv.created_at})")

@agent.command("trigger-reward")
@click.option("--user-id", type=int, required=True, help="触发消费的用户ID")
@click.option("--amount", type=int, required=True, help="消费额/基数")
@click.option("--source", default="cli_test", help="消费来源标识")
def agent_trigger_reward(user_id, amount, source):
    """手工模拟一次消费，触发向上级分发佣金（不扣除用户积分）"""
    from guiren.db.session import SessionLocal
    from guiren.agent.distribution import DistributionManager

    with SessionLocal() as db:
        mgr = DistributionManager(db)
        success, commission, msg = mgr.process_commission(user_id, amount, source)
        if success:
            click.echo(f"✅ 触发分销成功: {msg}")
        else:
            click.echo(f"⚠️  分销未触发: {msg}")


@agent.command("spend")
@click.option("--user-id", type=int, required=True, help="消费用户ID")
@click.option("--service", required=True, help="服务类型 (如: report_llm, match_deep)")
def agent_spend(user_id, service):
    """模拟完整消费流程：扣除用户积分 + 触发上级分佣"""
    from guiren.db.session import SessionLocal
    from guiren.agent.distribution import DistributionManager
    from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg

    pricing = cfg.service_pricing.get(service)
    if not pricing:
        available = ", ".join(cfg.service_pricing.keys())
        click.echo(f"❌ 未知服务类型: {service}")
        click.echo(f"   可用服务类型: {available}")
        return

    click.echo(f"🔖 服务: {pricing.label}  费用: {pricing.cost_credits} 积分")

    with SessionLocal() as db:
        mgr = DistributionManager(db)
        success, spent, commission, msg = mgr.spend_and_commission(user_id, service)
        if success:
            click.echo(f"✅ {msg}")
        else:
            click.echo(f"❌ 失败: {msg}")


@agent.command("list")
def agent_list():
    """列出所有已注册的 Agent"""
    from guiren.db.session import SessionLocal
    from guiren.db.models import User
    from guiren.db.crud import get_invitees

    with SessionLocal() as db:
        agents = db.query(User).filter(User.is_agent > 0).all()
        if not agents:
            click.echo("暂无已注册的 Agent。")
            return
        click.echo(f"{'ID':<6} {'姓名':<15} {'等级':^5} {'推广码':^10} {'余额':>8} {'邀请人数':>8}")
        click.echo("-" * 60)
        for a in agents:
            invitees = get_invitees(db, a.id)
            click.echo(
                f"{a.id:<6} {a.name:<15} L{a.is_agent:^4} "
                f"{a.invite_code or '—':^10} {a.points_balance:>8} {len(invitees):>8}"
            )


# ── wallet 命令 ──────────────────────────────────────────

@cli.group()
def wallet():
    """💰 积分钱包管理"""
    pass


@wallet.command("balance")
@click.option("--user-id", type=int, required=True, help="用户ID")
def wallet_balance(user_id):
    """查看积分余额"""
    from guiren.db.session import get_session
    from guiren.db.crud import get_user

    with get_session() as db:
        user = get_user(db, user_id)
        if not user:
            click.echo("❌ 用户不存在。")
            return
        click.echo(f"💰 积分钱包 — {user.name} (ID: {user.id})")
        click.echo(f"   当前余额: {user.points_balance} Credits")
        tier = "普通用户"
        if user.is_agent:
            tier_map = {1: "🌱 新苗", 2: "🌿 节点", 3: "🌳 核心节点", 4: "⭐ 超级节点"}
            tier = tier_map.get(user.is_agent, f"Level {user.is_agent}")
        click.echo(f"   节点等级: {tier}")
        if user.invite_code:
            click.echo(f"   推广码:   {user.invite_code}")


@wallet.command("checkin")
@click.option("--user-id", type=int, required=True, help="用户ID")
def wallet_checkin(user_id):
    """每日签到领取积分"""
    from guiren.db.session import get_session
    from guiren.agent.distribution import DistributionManager

    with get_session() as db:
        mgr = DistributionManager(db)
        ok, reward, msg = mgr.do_checkin(user_id)
        if ok:
            click.echo(f"✅ {msg}")
        else:
            click.echo(f"⚠️ {msg}")


@wallet.command("history")
@click.option("--user-id", type=int, required=True, help="用户ID")
@click.option("--limit", type=int, default=20, help="显示条数")
def wallet_history(user_id, limit):
    """查看佣金/消费流水"""
    from guiren.db.session import get_session
    from guiren.db.models import CommissionRecord

    with get_session() as db:
        records = (
            db.query(CommissionRecord)
            .filter(
                (CommissionRecord.agent_id == user_id)
                | (CommissionRecord.trigger_user_id == user_id)
            )
            .order_by(CommissionRecord.created_at.desc())
            .limit(limit)
            .all()
        )
        if not records:
            click.echo("暂无流水记录。")
            return
        click.echo(f"{'时间':<20} {'方向':^6} {'金额':>8} {'来源':<20}")
        click.echo("-" * 60)
        for r in records:
            direction = "收入" if r.agent_id == user_id else "触发"
            icon = "💚" if direction == "收入" else "🔸"
            time_str = r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "—"
            click.echo(
                f"{time_str:<20} {icon} {direction:^4} "
                f"{r.amount:>6} C  {r.source_type:<20}"
            )


@wallet.command("topup")
@click.option("--user-id", type=int, required=True, help="用户ID")
@click.option("--amount", type=int, required=True, help="充值积分数")
def wallet_topup(user_id, amount):
    """手动充值积分（运营/测试用）"""
    from guiren.db.session import get_session
    from guiren.db.crud import get_user

    if amount <= 0:
        click.echo("❌ 充值金额必须大于 0")
        return
    with get_session() as db:
        user = get_user(db, user_id)
        if not user:
            click.echo("❌ 用户不存在。")
            return
        user.points_balance += amount
        click.echo(f"✅ 已为 {user.name} 充值 +{amount} Credits")
        click.echo(f"   当前余额: {user.points_balance} Credits")


if __name__ == "__main__":
    cli()
