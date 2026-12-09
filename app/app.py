import pandas as pd
import streamlit as st
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT / "src"))
sys.path.insert(0, str(_ROOT / "app"))
import ask_tab
import charts
import report_tab

st.set_page_config(page_title="Azerbaijan Credit Risk Monitor", layout="wide")

import theme_css
import tables
theme_css.apply()

DATA = "data"


@st.cache_data
def load_data():
    panel = pd.read_csv(f"{DATA}/panel_v2.csv", index_col=0, parse_dates=True)
    ewi = pd.read_csv(f"{DATA}/ewi_monthly.csv", index_col=0, parse_dates=True)
    fc_res = pd.read_csv(f"{DATA}/forecast_results.csv")
    fc_int = pd.read_csv(f"{DATA}/forecast_naive_interval.csv")
    return panel, ewi, fc_res, fc_int


panel, ewi, fc_res, fc_int = load_data()
last = panel.iloc[-1]
last_date = panel.index[-1]

# ---------------- başlıq ----------------
st.title("Azerbaijan Credit Risk Monitor")
st.caption(
    f"Mənbə: Azərbaycan Mərkəzi Bankı, Statistik Bülleten. "
    f"Dövr: {panel.index[0]:%Y-%m} – {last_date:%Y-%m} ({len(panel)} ay). "
    "Bank sektoru üzrə cəm göstəricilər (bank səviyyəsində data yoxdur)."
)

with st.sidebar:
    st.header("Haqqında")
    st.write(
        "Bu panel Azərbaycan bank sektorunun kredit riskini real CBAR datası ilə izləyir: "
        "NPL analizi, erkən xəbərdarlıq indeksi, proqnoz, stress test, AI köməkçi və aylıq hesabat."
    )
    st.warning(
        "Data qısadır (59 ay) və yalnız sektor səviyyəsindədir. "
        "Nəticələr təsviri xarakter daşıyır; səbəb-nəticə iddiası yoxdur."
    )

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(
    ["Ümumi baxış", "NPL və portfel", "Erkən xəbərdarlıq (EWI)", "Proqnoz", "Stress test", "Ask AI", "Hesabat"]
)

# ---------------- 1. ümumi baxış ----------------
with tab1:
    st.subheader(f"Son ay: {last_date:%Y-%m}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Kredit portfeli (mln AZN)", f"{last['loans_total']:,.0f}", f"{(last['loans_total'] / panel.iloc[-2]['loans_total'] - 1) * 100:+.1f}%", delta_color="off")
    c2.metric("NPL (mln AZN)", f"{last['npl_total']:,.0f}", f"{(last['npl_total'] / panel.iloc[-2]['npl_total'] - 1) * 100:+.1f}%", delta_color="inverse")
    c3.metric("NPL əmsalı", f"{last['npl_ratio'] * 100:.2f}%", f"{(last['npl_ratio'] - panel.iloc[-2]['npl_ratio']) * 100:+.2f} pp", delta_color="inverse")
    c4.metric("Ehtiyat / NPL", f"{last['provision_coverage']:.2f}x", f"{last['provision_coverage'] - panel.iloc[-2]['provision_coverage']:+.2f}x", delta_color=("off" if abs(last['provision_coverage'] - panel.iloc[-2]['provision_coverage']) < 0.02 else "normal"))
    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Kredit ehtiyatı (mln AZN)", f"{last['bs_loan_loss_provisions']:,.0f}")
    c6.metric("Bank kapitalı (mln AZN)", f"{last['bs_total_capital']:,.0f}")
    c7.metric("Aylıq xalis mənfəət (mln AZN)", f"{last['pl_net_profit_month']:,.0f}")
    c8.metric("NPL / kapital", f"{last['npl_total'] / last['bs_total_capital'] * 100:.1f}%")
    st.caption("Oxlar əvvəlki aya nisbətən dəyişməni göstərir; qırmızı = risk artımı.")

    st.subheader("NPL əmsalı (%), seqmentlər üzrə")
    seg = panel[["npl_ratio", "npl_ratio_business", "npl_ratio_consumer", "npl_ratio_mortgage"]] * 100
    seg.columns = ["Ümumi", "Biznes", "İstehlak", "İpoteka"]
    charts.line(seg)
    st.caption(
        "NPL əmsalı = NPL / kredit portfeli. Əmsalın azalması portfelin böyüməsindən də ola bilər; "
        "növbəti bölməyə baxın."
    )

# ---------------- 2. NPL və portfel ----------------
with tab2:
    st.subheader("NPL məbləği və kredit portfeli (2021-12 = 100)")
    idx = panel[["npl_total", "loans_total"]] / panel[["npl_total", "loans_total"]].iloc[0] * 100
    idx.columns = ["NPL məbləği", "Kredit portfeli"]
    charts.line(idx)
    st.caption(
        "2022–2024-də əmsalın düşməsi əsasən portfelin böyüməsi (surət təxminən 11% azalıb, məxrəc təxminən 40% artıb) hesabına olub. "
        "NPL məbləği 2024-ün sonundan yenidən artır."
    )

    st.subheader("Seqmentlər üzrə NPL məbləği (2021-12 = 100)")
    sg = panel[["npl_business", "npl_consumer", "npl_mortgage"]]
    sg = sg / sg.iloc[0] * 100
    sg.columns = ["Biznes", "İstehlak", "İpoteka"]
    charts.line(sg)
    st.info(
        "2023-ün 4-cü rübündə biznes NPL-i kəskin azalıb (~135 mln AZN). Ehtiyatlar azalmayıb, "
        "təxmini silinmə kiçikdir; səbəb bu datadan müəyyən edilə bilmir "
        "(restrukturizasiya, yenidən təsnifat və ya satış ehtimal olunur)."
    )

# ---------------- 3. EWI ----------------
with tab3:
    st.subheader("Erkən xəbərdarlıq indeksi (EWI)")
    st.write(
        "0 = 2022-12 – 2026-10 ortalaması. Yuxarı = daha riskli. "
        "İki alt-indeks: kredit keyfiyyəti və böyümə/maliyyələşmə. Ümumi EWI 6 göstəricinin bərabər çəkili ortalamasıdır (4 kredit keyfiyyəti, 2 böyümə/maliyyələşmə), ona görə iki alt-indeksin sadə ortalaması deyil."
    )
    sub = ewi[["kredit_keyfiyyəti", "böyümə_maliyyələşmə", "ewi_B"]].copy()
    sub.columns = ["Kredit keyfiyyəti", "Böyümə / maliyyələşmə", "Ümumi EWI"]
    charts.line(sub)

    m1, m2, m3 = st.columns(3)
    m1.metric("Ümumi EWI (son ay)", f"{sub.iloc[-1, 2]:.2f}")
    m2.metric("Kredit keyfiyyəti", f"{sub.iloc[-1, 0]:.2f}")
    m3.metric("Böyümə / maliyyələşmə", f"{sub.iloc[-1, 1]:.2f}")

    st.subheader("EWI-nin tərkibi (hər göstəricinin payı), son 24 ay")
    names = {
        "consumer_npl_ratio": "İstehlak NPL əmsalı",
        "npl_growth_yoy": "NPL illik artımı",
        "loan_growth_yoy": "Kredit illik artımı",
        "provision_coverage": "Ehtiyat əhatəsi (tərsinə)",
        "npl_to_capital": "NPL / kapital",
        "loans_to_deposits": "Kredit / depozit",
    }
    contrib = ewi[list(names)].rename(columns=names).iloc[-24:]
    contrib.index = contrib.index.strftime("%Y-%m")
    charts.bars(contrib)

    st.caption(
        "İndeksin səviyyəsi baza dövrdən asılıdır və yalnız öz tarixinə nisbətən oxunmalıdır. "
        "Nümunədə ciddi böhran yoxdur; hansısa həddin 'xəbərdarlıq' olduğu təsdiqlənməyib."
    )

# ---------------- 4. proqnoz ----------------
with tab4:
    st.subheader("Proqnoz: walk-forward nəticələri (test: son 23 ay)")
    tables.show(fc_res, hide_index=True)
    st.write(
        "Heç bir model naive bazanı (son dəyər) üstələmədi. Aylıq NPL əmsalı bu nümunədə "
        "təsadüfi gəzintiyə yaxındır."
    )
    st.subheader("Naive proqnoz və tarixi xətalara əsaslanan interval (10%–90%)")
    tables.show(fc_int, hide_index=True)
    st.subheader("NPL əmsalı: tarixçə və naive proqnoz aralığı")
    charts.fan(panel["npl_ratio"] * 100, fc_int)
    st.caption("İnterval naive xətalarının tarixi paylanmasına əsaslanır, model etibarlılığı iddiası deyil.")

# ---------------- 5. stress test ----------------
with tab5:
    st.subheader("Stress test (sadə, sektor səviyyəsində)")
    st.write(
        "NPL artır → yeni NPL-in LGD payı itirilir → əvvəlcə ehtiyatlar, sonra kapital udur. "
        "Ssenarilər fərziyyədir, proqnoz deyil."
    )

    L = float(last["loans_total"])
    N = float(last["npl_total"])
    P = float(last["bs_loan_loss_provisions"])
    K = float(last["bs_total_capital"])

    s1, s2, s3 = st.columns(3)
    mult = s1.slider("NPL artımı (dəfə)", 1.0, 5.0, 2.0, 0.1)
    lgd = s2.slider("LGD (itki payı)", 0.25, 1.0, 0.75, 0.05)
    usable = s3.slider("Ehtiyatın mövcud payı", 0.25, 1.0, 1.0, 0.05)

    new_npl = N * mult
    need = new_npl * lgd
    available = P * usable
    shortfall = max(0.0, need - available)

    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Yeni NPL əmsalı", f"{new_npl / L * 100:.1f}%", f"{(new_npl - N) / L * 100:+.1f} pp", delta_color="inverse")
    r2.metric("Tələb olunan ehtiyat (mln AZN)", f"{need:,.0f}")
    r3.metric("Mövcud ehtiyat (mln AZN)", f"{available:,.0f}")
    r4.metric("Kapitala zərbə", f"{shortfall / K * 100:.1f}%", (f"{shortfall:,.0f} mln AZN" if shortfall > 0 else None), delta_color="inverse")

    if shortfall == 0:
        st.success("Bu fərziyyələrdə ehtiyatlar itkini ödəyir, kapitala toxunulmur.")
    else:
        st.error("Ehtiyatlar kifayət etmir; çatışmazlıq kapitaldan ödənir.")

    st.caption(
        f"Baza ({last_date:%Y-%m}): portfel {L:,.0f}, NPL {N:,.0f}, ehtiyat {P:,.0f}, kapital {K:,.0f} mln AZN. "
        "Girov, vergi, mənfəət, risk çəkili aktivlər və sağlam kreditlərin pisləşməsi nəzərə alınmır; "
        "ehtiyatlara sağlam kreditlər üzrə ümumi ehtiyatlar da daxildir."
    )

    st.subheader("Həssaslıq cədvəli")
    try:
        sens = pd.read_csv(f"{DATA}/stress_test_sensitivity.csv")
        tables.show(sens, hide_index=True)
    except FileNotFoundError:
        st.info("stress_test_sensitivity.csv tapılmadı.")


with tab6:
    ask_tab.render()

with tab7:
    report_tab.render()
