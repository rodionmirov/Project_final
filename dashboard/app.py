"""Дашборд News Pulse: динамика публикаций по темам из mart-слоя."""

import os
from datetime import date, timedelta

import clickhouse_connect
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="News Pulse", page_icon="📰", layout="wide")

CACHE_TTL = 300


@st.cache_resource
def get_client():
    """Одно соединение с ClickHouse на всё время жизни приложения."""
    return clickhouse_connect.get_client(
        host=os.getenv("CLICKHOUSE_HOST", "localhost"),
        port=int(os.getenv("CLICKHOUSE_PORT_HTTP", "8123")),
        username=os.getenv("CLICKHOUSE_USER", "news"),
        password=os.getenv("CLICKHOUSE_PASSWORD", ""),
        database="mart",
    )


@st.cache_data(ttl=CACHE_TTL)
def load_trend() -> pd.DataFrame:
    """Динамика по дням и темам из витрины."""
    df = get_client().query_df(
        "SELECT published_date, topic, articles, unique_urls, "
        "avg_points, total_comments "
        "FROM mart.mart_daily_topic_trend "
        "ORDER BY published_date"
    )
    df["published_date"] = pd.to_datetime(df["published_date"])
    return df


@st.cache_data(ttl=CACHE_TTL)
def load_top_domains(limit: int = 15) -> pd.DataFrame:
    """Домены с наибольшим числом статей."""
    return get_client().query_df(
        "SELECT domain, count() AS articles, avg(points) AS avg_points "
        "FROM core.fct_article "
        "WHERE domain IS NOT NULL AND domain != '' "
        "GROUP BY domain "
        "ORDER BY articles DESC "
        "LIMIT {limit:UInt32}",
        parameters={"limit": limit},
    )


@st.cache_data(ttl=CACHE_TTL)
def load_top_articles(start: date, end: date, limit: int = 20) -> pd.DataFrame:
    """Самые обсуждаемые материалы внутри выбранного периода."""
    return get_client().query_df(
        "SELECT topic, title, url, domain, points, comments, published_date "
        "FROM core.fct_article "
        "WHERE published_date >= {start:Date} "
        "AND published_date <= {end:Date} "
        "ORDER BY points DESC NULLS LAST, comments DESC "
        "LIMIT {limit:UInt32}",
        parameters={"start": start, "end": end, "limit": limit},
    )


def main() -> None:
    st.title("📰 News Pulse")
    st.caption("Публикации по темам AI, EV и Climate: динамика, домены, топ материалов")

    trend = load_trend()
    if trend.empty:
        st.warning("В mart.mart_daily_topic_trend нет данных. Выполни make pipeline.")
        return

    topics = sorted(trend["topic"].unique())
    min_date = trend["published_date"].min().date()
    max_date = trend["published_date"].max().date()
    default_start = max(max_date - timedelta(days=90), min_date)

    with st.sidebar:
        st.header("Фильтры")
        picked = st.multiselect("Темы", topics, default=topics)
        period = st.date_input(
            "Период",
            value=(default_start, max_date),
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

    if start > end:
        st.warning("Начало периода позже конца. Поменяй даты местами.")
        return

    view = trend[
        trend["topic"].isin(picked)
        & (trend["published_date"] >= pd.Timestamp(start))
        & (trend["published_date"] < pd.Timestamp(end) + pd.Timedelta(days=1))
    ]

    if view.empty:
        st.info("В выбранном периоде нет публикаций. Расширь диапазон дат.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Статей", int(view["articles"].sum()))
    c2.metric("Уникальных ссылок", int(view["unique_urls"].sum()))
    c3.metric("Комментариев", int(view["total_comments"].fillna(0).sum()))
    c4.metric("Тем в выборке", int(view["topic"].nunique()))

    st.subheader("Динамика публикаций по дням")
    pivot = view.pivot_table(
        index="published_date",
        columns="topic",
        values="articles",
        aggfunc="sum",
        fill_value=0,
    ).sort_index()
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
    articles = load_top_articles(start, end)
    if articles.empty:
        st.info("Нет материалов за выбранный период.")
    else:
        st.dataframe(
            articles,
            width="stretch",
            hide_index=True,
            column_config={
                "topic": st.column_config.TextColumn("тема"),
                "title": st.column_config.TextColumn("заголовок", width="large"),
                "url": st.column_config.LinkColumn("ссылка"),
                "domain": st.column_config.TextColumn("домен"),
                "points": st.column_config.NumberColumn("очки"),
                "comments": st.column_config.NumberColumn("комменты"),
                "published_date": st.column_config.DateColumn("дата"),
            },
        )

    with st.expander("Сырые данные витрины"):
        st.dataframe(view, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()