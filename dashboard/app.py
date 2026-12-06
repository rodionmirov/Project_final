"""Дашборд News Pulse: динамика публикаций по темам из mart-слоя."""

import os
from datetime import timedelta

import clickhouse_connect
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="News Pulse", page_icon="📰", layout="wide")


@st.cache_resource
def get_client():
    return clickhouse_connect.get_client(
        host=os.getenv("CLICKHOUSE_HOST", "localhost"),
        port=int(os.getenv("CLICKHOUSE_PORT_HTTP", "8123")),
        username=os.getenv("CLICKHOUSE_USER", "news"),
        password=os.getenv("CLICKHOUSE_PASSWORD", ""),
        database="mart",
    )


@st.cache_data(ttl=300)
def load_trend() -> pd.DataFrame:
    client = get_client()
    return client.query_df(
        "SELECT published_date, topic, articles, unique_urls, "
        "avg_points, total_comments FROM mart.mart_daily_topic_trend "
        "ORDER BY published_date"
    )


@st.cache_data(ttl=300)
def load_top_domains(limit: int = 15) -> pd.DataFrame:
    client = get_client()
    return client.query_df(
        "SELECT domain, count() AS articles, avg(points) AS avg_points "
        "FROM core.fct_article "
        "WHERE domain IS NOT NULL AND domain != '' "
        "GROUP BY domain ORDER BY articles DESC "
        f"LIMIT {limit}"
    )


@st.cache_data(ttl=300)
def load_top_articles(limit: int = 20) -> pd.DataFrame:
    client = get_client()
    return client.query_df(
        "SELECT topic, title, url, domain, points, comments, published_date "
        "FROM core.fct_article "
        "ORDER BY points DESC NULLS LAST, comments DESC "
        f"LIMIT {limit}"
    )


def main() -> None:
    st.title("📰 News Pulse")
    st.caption("Публикации по темам AI, EV и Climate: динамика, домены, топ материалов")

    trend = load_trend()
    if trend.empty:
        st.warning("В mart.mart_daily_topic_trend нет данных. Запусти dbt run.")
        return

    topics = sorted(trend["topic"].unique())
    min_date = trend["published_date"].min()
    max_date = trend["published_date"].max()

    with st.sidebar:
        st.header("Фильтры")
        picked = st.multiselect("Темы", topics, default=topics)
        period = st.date_input(
            "Период",
            value=(max(max_date - timedelta(days=90), min_date), max_date),
            min_value=min_date,
            max_value=max_date,
        )
        if st.button("Обновить данные"):
            st.cache_data.clear()
            st.rerun()

    if not picked:
        st.info("Выбери хотя бы одну тему.")
        return

    if isinstance(period, (tuple, list)):
        start, end = period[0], period[-1]
    else:
        start = end = period

    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end) + pd.Timedelta(days=1)

    view = trend[
        trend["topic"].isin(picked)
        & (trend["published_date"] >= start_ts)
        & (trend["published_date"] < end_ts)
    ]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Статей", int(view["articles"].sum()))
    c2.metric("Уникальных ссылок", int(view["unique_urls"].sum()))
    c3.metric("Комментариев", int(view["total_comments"].fillna(0).sum()))
    c4.metric("Тем в выборке", view["topic"].nunique())

    st.subheader("Динамика публикаций по дням")
    pivot = (
        view.pivot_table(
            index="published_date", columns="topic", values="articles",
            aggfunc="sum", fill_value=0,
        )
        .sort_index()
    )
    st.line_chart(pivot)

    left, right = st.columns(2)

    with left:
        st.subheader("Сумма по темам за период")
        st.bar_chart(view.groupby("topic")["articles"].sum())

    with right:
        st.subheader("Топ доменов")
        domains = load_top_domains()
        if domains.empty:
            st.info("Нет данных о доменах.")
        else:
            st.bar_chart(domains.set_index("domain")["articles"])

    st.subheader("Топ материалов по очкам")
    articles = load_top_articles()
    st.dataframe(
        articles,
        use_container_width=True,
        column_config={
            "url": st.column_config.LinkColumn("ссылка"),
            "published_date": st.column_config.DateColumn("дата"),
        },
        hide_index=True,
    )

    with st.expander("Сырые данные витрины"):
        st.dataframe(view, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()