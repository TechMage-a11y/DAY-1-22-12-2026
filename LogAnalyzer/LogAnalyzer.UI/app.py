from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from core_bridge import run_cpp_analysis

st.set_page_config(page_title="LogAnalyzer", layout="wide")
st.title("Анализ логов")

sample_log = Path(__file__).resolve().parent.parent / "LogAnalyzer.Tests" / "sample_logs" / "access.log"
log_path = st.text_input("Путь к файлу логов", value=str(sample_log))
analyze = st.button("Анализировать", type="primary")

if analyze:
    if not Path(log_path).is_file():
        st.error(f"Файл не найден: {log_path}")
    else:
        try:
            with st.spinner("Анализирую файл..."):
                data = run_cpp_analysis(log_path)

            st.subheader("Результат")
            total, valid, invalid, elapsed = st.columns(4)
            total.metric("Всего строк", f"{data['total_lines']:,}".replace(",", " "))
            valid.metric("Корректных", f"{data['valid_lines']:,}".replace(",", " "))
            invalid.metric("Ошибочных", f"{data['invalid_lines']:,}".replace(",", " "))
            elapsed.metric("Время", f"{data['elapsed_ms']:.2f} мс")

            threats = data.get("threats", [])
            st.subheader("Угрозы")
            if threats:
                threats_df = pd.DataFrame(threats).rename(columns={
                    "ip": "IP-адрес",
                    "type": "Тип атаки",
                    "count": "Количество",
                })
                st.dataframe(threats_df, width="stretch", hide_index=True)
            else:
                st.success("Угроз не обнаружено.")

            status_codes = data.get("status_codes", {})
            if status_codes:
                st.subheader("HTTP-коды")
                codes_df = pd.DataFrame({
                    "HTTP-код": list(status_codes),
                    "Количество": list(status_codes.values()),
                })
                chart = alt.Chart(codes_df).mark_bar().encode(
                    x=alt.X("HTTP-код:N", sort="ascending"),
                    y=alt.Y("Количество:Q", scale=alt.Scale(domainMin=0)),
                    tooltip=["HTTP-код:N", "Количество:Q"],
                )
                st.altair_chart(chart, width="stretch")

        except Exception as error:
            st.error(f"Не удалось выполнить анализ: {error}")
