"""
Chatbot NLP & Grounded Gemini LLM Assistant Page
2-Tier Hybrid Architecture:
  - Tier 1: Local NLP & Entity Engine (10 intents, TF-IDF + Cosine Similarity, 100% offline)
  - Tier 3: Grounded Gemini LLM (Python-verified context JSON + automatic fail-safe fallback)
"""

from html import escape
from typing import Dict, Any, List, Tuple
import streamlit as st
import pandas as pd

from services.analytics import aggregate_by_month
from ai.chatbot import AffiliateChatbotAssistant
from ai.llm_assistant import (
    answer_with_hybrid_ai,
    get_gemini_config,
    is_gemini_configured,
)


def _get_quick_prompts(data_source: str) -> List[Tuple[str, str]]:
    """Returns 4 adaptive quick-prompt (button_label, query_text) pairs per active Data Source."""
    if data_source == "Upload Dữ liệu Thật (Excel/CSV)":
        return [
            ("Tổng hoa hồng đã quyết toán?", "Tổng hoa hồng đã quyết toán?"),
            ("Hoàn tiền & thời gian QT?", "Tỷ lệ hoàn tiền & thời gian quyết toán?"),
            ("Top sản phẩm bán chạy?", "Top sản phẩm bán chạy nhất?"),
            ("Ước tính thuế theo file?", "Ước tính thuế theo file này?"),
        ]
    if data_source == "Live API (AccessTrade)":
        return [
            ("Trạng thái API & chiến dịch?", "Trạng thái API & số chiến dịch thật?"),
            ("Top chiến dịch nổi bật?", "Top chiến dịch hoa hồng nổi bật?"),
            ("Hoa hồng 1,2 tỷ nộp thuế?", "Nếu hoa hồng 1,2 tỷ/năm thì thuế bao nhiêu?"),
            ("Quy định thuế 2026?", "Quy định thuế Affiliate 2026?"),
        ]
    return [
        ("Doanh thu Shopee gần nhất?", "Doanh thu Shopee tháng gần nhất?"),
        ("Sản phẩm đốt tiền Ads?", "Sản phẩm nào đang đốt tiền Ads?"),
        ("Thuế TNCN & GTGT phải nộp?", "Thuế TNCN & GTGT phải nộp bao nhiêu?"),
        ("Nếu hoa hồng 1,2 tỷ/năm?", "Nếu hoa hồng 1,2 tỷ/năm thì thuế bao nhiêu?"),
    ]


def _default_welcome_message() -> Dict[str, Any]:
    return {
        "role": "assistant",
        "content": (
            "Xin chào! Tôi là **Trợ lý AI Fintech Affiliate** (hỗ trợ cả **Local NLP** và **Gemini Grounded AI**). "
            "Tôi có thể phân tích doanh thu theo sàn/tháng, tìm sản phẩm đốt tiền Ads, dự báo doanh thu, "
            "tính thuế TNCN 5% + GTGT 5% (ngưỡng 1 tỷ/năm), mô phỏng giả định What-If, "
            "thống kê quyết toán TikTok Shop và chiến dịch thực tế trên AccessTrade."
        ),
        "meta": None,
    }


def _render_transparency_badge(meta: Dict[str, Any]) -> None:
    """Renders subtle engine/intent/confidence/source transparency pill beneath an AI reply."""
    if not meta:
        return

    engine = meta.get("engine", "local_nlp")
    data_source = escape(str(meta.get("data_source", "Mô phỏng (6 tháng)")))
    intent = escape(str(meta.get("intent", "unknown")))
    confidence = float(meta.get("confidence", 0.0))
    entities = meta.get("entities") or {}

    filter_parts = []
    if entities.get("platform"):
        filter_parts.append(str(entities["platform"]))
    if entities.get("month"):
        filter_parts.append(str(entities["month"]))
    filter_note = f" • Lọc: {escape(', '.join(filter_parts))}" if filter_parts else ""

    if engine == "gemini_grounded":
        css_cls = "chat-meta-badge engine-gemini"
        model_label = escape(str(meta.get("model") or "Gemini"))
        text = (
            f"Gemini Grounded AI ({model_label}) • Dữ liệu xác thực bởi Python"
            f"{filter_note} • Nguồn: {data_source}"
        )
    elif engine == "local_fallback":
        css_cls = "chat-meta-badge engine-fallback"
        reason = escape(str(meta.get("fallback_reason") or "Tự động chuyển sang Local NLP"))
        text = (
            f"Local NLP (Fallback) • Ý định: {intent} • Độ khớp: {confidence:.0f}%"
            f"{filter_note} • Nguồn: {data_source} • {reason}"
        )
    else:
        css_cls = "chat-meta-badge"
        text = (
            f"Local NLP • Ý định: {intent} • Độ khớp: {confidence:.0f}%"
            f"{filter_note} • Nguồn: {data_source}"
        )

    st.markdown(f'<div class="{css_cls}">{text}</div>', unsafe_allow_html=True)


def get_chatbot_instance() -> AffiliateChatbotAssistant:
    """Caches Tier 1 Local NLP vectorizer in session_state to stay synced with upgrades."""
    if "_chatbot_v2_instance" not in st.session_state:
        st.session_state["_chatbot_v2_instance"] = AffiliateChatbotAssistant()
    return st.session_state["_chatbot_v2_instance"]


def render_chatbot_page(df: pd.DataFrame, filters: dict):
    """Renders the interactive 2-Tier Hybrid AI Assistant conversational interface."""
    st.markdown("## Trợ Lý AI Phân Tích Dữ Liệu")

    filters = filters or {}
    data_source = filters.get("data_source", "Mô phỏng (6 tháng)")
    extra_context = {
        "upload_summary": filters.get("upload_summary"),
        "live_accesstrade": filters.get("live_accesstrade"),
    }

    chatbot = get_chatbot_instance()
    month_summary = aggregate_by_month(df) if df is not None and not df.empty else pd.DataFrame()

    has_gemini_key = is_gemini_configured()
    _, gemini_model = get_gemini_config()

    # Initialize chat history in session state
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [_default_welcome_message()]

    # Compact Control Bar (Gemini Toggle + Key Status + Clear Chat Button)
    with st.container(key="card_chat_controls"):
        ctrl_left, ctrl_right = st.columns([4, 1])
        with ctrl_left:
            use_gemini = st.toggle(
                "Chế độ AI nâng cao (Gemini Grounded)",
                value=has_gemini_key,
                key="chatbot_use_gemini",
                help="Bật để dùng Gemini trả lời tự nhiên dựa trên 100% số liệu do Python xác thực; tự động chuyển về Local NLP nếu mất mạng hoặc chưa có API Key.",
            )
            if has_gemini_key:
                st.caption(
                    f"Trạng thái khóa: **Đã sẵn sàng** (`{gemini_model}`) · "
                    f"Nguồn đang phân tích: **{data_source}**"
                )
            else:
                st.caption(
                    f"Trạng thái khóa: **Chưa cấu hình GEMINI_API_KEY — đang dùng Local NLP** · "
                    f"Nguồn đang phân tích: **{data_source}**"
                )
        with ctrl_right:
            if st.button("Xóa lịch sử chat", key="btn_clear_chat", use_container_width=True):
                st.session_state.chat_messages = [_default_welcome_message()]
                st.rerun()

    st.markdown('<div class="kpi-row-spacer"></div>', unsafe_allow_html=True)

    # Adaptive Quick Prompt Buttons
    st.markdown("**Gợi ý câu hỏi nhanh:**")
    quick_prompts = _get_quick_prompts(data_source)
    q_cols = st.columns(4)
    prompt_to_send = None
    for idx, (btn_label, prompt_text) in enumerate(quick_prompts):
        with q_cols[idx]:
            if st.button(btn_label, key=f"btn_q_{idx}", use_container_width=True):
                prompt_to_send = prompt_text

    # Display existing chat messages + transparency badges
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("meta"):
                _render_transparency_badge(msg["meta"])

    # Handle user text input
    user_input = st.chat_input("Nhập câu hỏi về doanh thu, sản phẩm, thuế, giả định What-If...")
    query = prompt_to_send or user_input

    if query:
        prior_history = list(st.session_state.chat_messages)

        st.session_state.chat_messages.append({"role": "user", "content": query, "meta": None})
        with st.chat_message("user"):
            st.markdown(query)

        with st.spinner("Đang phân tích dữ liệu..."):
            response = answer_with_hybrid_ai(
                query=query,
                df=df,
                month_summary=month_summary,
                data_source=data_source,
                extra_context=extra_context,
                chat_history=prior_history,
                use_llm=use_gemini,
                chatbot=chatbot,
            )

        answer_text = response["answer"]
        msg_meta = {
            "engine": response.get("engine"),
            "model": response.get("model"),
            "intent": response.get("intent"),
            "confidence": response.get("confidence", 0.0),
            "entities": response.get("entities"),
            "data_source": response.get("data_source", data_source),
            "fallback_reason": response.get("fallback_reason"),
        }

        st.session_state.chat_messages.append(
            {"role": "assistant", "content": answer_text, "meta": msg_meta}
        )
        with st.chat_message("assistant"):
            st.markdown(answer_text)
            _render_transparency_badge(msg_meta)
