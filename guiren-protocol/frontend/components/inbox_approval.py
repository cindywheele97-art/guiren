"""
批奏折 (Approval Inbox) — 真实 DB 数据驱动

展示逻辑:
1. 从 commission_records 读取最近的分佣收入作为"系统事件"
2. Agent 可以在此看到推广链上发生的真实消费和分佣
3. 同时保留 Agent 推送的"共振事件"概念（mock → 未来接 LLM 生成）
4. Approve 动作触发真实的 spend_and_commission
"""
import streamlit as st
import time
from guiren.db.session import get_session
from guiren.db.crud import get_user
from guiren.db.models import CommissionRecord, User
from guiren.agent.distribution import DistributionManager
from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg


def _load_real_events(user_id: int) -> list:
    """从 DB 加载真实的佣金事件和系统通知"""
    events = []
    with get_session() as db:
        user = get_user(db, user_id)
        if not user:
            return events

        # 1. 佣金收入事件
        commissions = (
            db.query(CommissionRecord)
            .filter(CommissionRecord.agent_id == user_id)
            .order_by(CommissionRecord.created_at.desc())
            .limit(10)
            .all()
        )
        for c in commissions:
            trigger = get_user(db, c.trigger_user_id)
            trigger_name = trigger.name if trigger else f"User#{c.trigger_user_id}"
            source_parts = c.source_type.split(":")
            service = source_parts[0] if source_parts else c.source_type
            tier = source_parts[1] if len(source_parts) > 1 else "?"
            pricing = cfg.service_pricing.get(service)
            label = pricing.label if pricing else service
            time_str = c.created_at.strftime("%m-%d %H:%M") if c.created_at else ""

            events.append({
                "id": f"comm_{c.id}",
                "type": "💰 分佣收入",
                "content": f"下级节点 **{trigger_name}** 消费了 [{label}] 服务，你作为 {tier.upper()} 层获得 **{c.amount} Credits** 佣金。",
                "meta": time_str,
                "is_real": True,
                "approved": True,  # 佣金已自动结算，只需展示
            })

        # 2. 下级绑定事件
        from guiren.db.crud import get_invitees
        invitees = get_invitees(db, user_id)
        for inv in invitees:
            inv_time = inv.created_at.strftime("%m-%d %H:%M") if inv.created_at else ""
            events.append({
                "id": f"bind_{inv.id}",
                "type": "🤝 新节点接入",
                "content": f"**{inv.name}** 通过你的推广码加入了网络。你的星系拓扑已更新。",
                "meta": inv_time,
                "is_real": True,
                "approved": True,
            })

    return events


def _get_pending_actions(user_id: int) -> list:
    """生成待处理的 Agent 推送事件（未来接 LLM 生成，当前为智能 mock）"""
    with get_session() as db:
        user = get_user(db, user_id)
        if not user:
            return []

        credits = user.points_balance
        level = user.is_agent or 0

    actions = []

    # 根据用户实际状态生成推送
    if credits >= cfg.service_pricing["daily_fortune"].cost_credits:
        actions.append({
            "id": "action_daily",
            "type": "🔮 每日洞察",
            "content": "Agent 已完成今日天象扫描。批准后将消耗积分，为你生成今日运程与方位建议。",
            "cost": cfg.service_pricing["daily_fortune"].cost_credits,
            "service": "daily_fortune",
            "approved": False,
        })

    if credits >= cfg.service_pricing["match"].cost_credits:
        actions.append({
            "id": "action_match",
            "type": "🌐 共振扫描",
            "content": "Agent 在全网扫描到 3 个与你磁场高度匹配的陌生节点。批准后将消耗积分，启动深度匹配分析。",
            "cost": cfg.service_pricing["match"].cost_credits,
            "service": "match",
            "approved": False,
        })

    if level < 4 and credits < 50:
        actions.append({
            "id": "action_topup",
            "type": "⚡ 能量预警",
            "content": f"当前能量仅剩 **{credits} Credits**。建议通过签到、分享推广码或完成深度对话来补充能量。",
            "cost": 0,
            "service": None,
            "approved": False,
        })

    return actions


def render_approval_inbox(user_id: int = None):
    """渲染 '批奏折' 交互流 — 真实数据 + Agent 推送"""
    st.markdown("### 📜 Agent 推送流 (Approval Inbox)")
    st.markdown("<p style='color:var(--text-dim); font-size:14px; margin-bottom:20px;'>你的 Agent 在黑盒中用百万 Token 和网络碰撞。这些是为你捕获的高频共振事件，请「认可 (Approve)」以执行。</p>", unsafe_allow_html=True)

    if user_id is None:
        st.warning("请先登录。")
        return

    # ── 待处理事件 ──
    st.markdown("#### 🔔 待处理")
    actions = _get_pending_actions(user_id)

    if not actions:
        st.success("✅ 没有待处理的推送。Agent 正在外层空间巡航中...")
    else:
        for item in actions:
            with st.container():
                cost_text = f"消耗: {item['cost']} Credits" if item['cost'] > 0 else "免费提醒"
                st.markdown(f"""
                <div style="
                    background: rgba(26, 32, 44, 0.6);
                    border: 1px solid var(--glass-border-color);
                    border-left: 4px solid var(--neon-cyan);
                    border-radius: 8px;
                    padding: 20px;
                    margin-bottom: 15px;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                ">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 10px;">
                        <span style="background:var(--glass-bg); color:var(--neon-cyan); padding:4px 8px; border-radius:4px; font-size:12px; font-weight:bold;">{item['type']}</span>
                        <span style="color:var(--text-dim); font-size:12px; font-family:monospace;">{cost_text}</span>
                    </div>
                    <p style="color:var(--text-main); font-size:15px; line-height:1.6;">{item['content']}</p>
                </div>
                """, unsafe_allow_html=True)

                if item['cost'] > 0 and item['service']:
                    col1, col2, col3 = st.columns([1, 1, 4])
                    with col1:
                        if st.button("✨ 批准执行", key=f"approve_{item['id']}", use_container_width=True):
                            with get_session() as db:
                                mgr = DistributionManager(db)
                                success, spent, commission, msg = mgr.spend_and_commission(user_id, item['service'])
                                if success:
                                    st.toast(f"已执行。{msg}", icon="🌌")
                                else:
                                    st.toast(f"执行失败：{msg}", icon="❌")
                            time.sleep(0.3)
                            st.rerun()
                    with col2:
                        if st.button("❌ 忽略", key=f"reject_{item['id']}", use_container_width=True):
                            st.toast("已忽略，系统将减少此类推送。", icon="🗑️")
                            time.sleep(0.3)
                            st.rerun()

                st.markdown("<br/>", unsafe_allow_html=True)

    # ── 历史事件流 ──
    st.markdown("---")
    st.markdown("#### 📋 历史事件")

    real_events = _load_real_events(user_id)
    if not real_events:
        st.caption("暂无历史事件。你的 Agent 刚刚启动，开始构建你的网络吧。")
    else:
        for event in real_events[:10]:
            st.markdown(f"""
            <div style="
                background: rgba(26, 32, 44, 0.3);
                border: 1px solid rgba(74, 85, 104, 0.3);
                border-left: 3px solid {'#48bb78' if '分佣' in event['type'] else '#4299e1'};
                border-radius: 6px;
                padding: 12px 16px;
                margin-bottom: 8px;
            ">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 4px;">
                    <span style="font-size:12px; font-weight:bold; color:var(--neon-cyan);">{event['type']}</span>
                    <span style="font-size:11px; color:var(--text-dim); font-family:monospace;">{event.get('meta', '')}</span>
                </div>
                <p style="color:var(--text-main); font-size:13px; line-height:1.5; margin:0;">{event['content']}</p>
            </div>
            """, unsafe_allow_html=True)
