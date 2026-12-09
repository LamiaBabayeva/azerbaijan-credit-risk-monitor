"""Ask tab: natural-language questions answered by the tool-calling agent."""
import time

import streamlit as st

import agent

EXAMPLES = [
    "Son ayda ümumi NPL nisbəti neçə faizdir?",
    "NPL nisbəti ən yüksək hansı ayda olub?",
    "2024-cü ilin dekabrından indiyə qədər NPL nisbəti necə dəyişib?",
    "Hansı kredit seqmentində problemli kreditlərin payı ən yüksəkdir?",
    "NPL nisbəti 2022-ci ildən 2024-cü ilə qədər niyə azalıb?",
]

_CACHE = {}
CACHE_SECONDS = 3600


@st.cache_resource
def _warm_up():
    """Create the LLM client and load the data once, so the first real question is not slower."""
    import llm
    import tools

    tools.get_metric("npl_ratio")
    llm._get_client()
    return True


def _ask(question):
    key = question.strip().lower()
    hit = _CACHE.get(key)
    if hit and time.time() - hit["time"] < CACHE_SECONDS:
        result = dict(hit["result"])
        result["cached"] = True
    else:
        with st.spinner("Cavab hazırlanır (adətən 3-6 saniyə)..."):
            start = time.perf_counter()
            result = agent.ask(question)
            result["seconds"] = round(time.perf_counter() - start, 1)
        result["cached"] = False
        if not result.get("error"):
            _CACHE[key] = {"time": time.time(), "result": dict(result)}
    result["question"] = question
    st.session_state["ask_result"] = result


def render():
    _warm_up()
    st.subheader("Suala cavab (AI köməkçi)")
    st.caption(
        "Sualı Azərbaycan dilində yazın. Rəqəmləri LLM özü hesablamır: alətlər onları "
        "CBAR məlumatından çıxarır, LLM yalnız sualı başa düşür və cavabı yazır."
    )

    st.write("Nümunə suallar:")
    for i, example in enumerate(EXAMPLES):
        if st.button(example, key="ex_%d" % i):
            _ask(example)

    with st.form("ask_form"):
        q = st.text_input("Sualınız", placeholder="Məsələn: 2025-ci ilin sonunda istehlak NPL nisbəti neçə faiz idi?")
        submitted = st.form_submit_button("Soruş")
    if submitted and q.strip():
        _ask(q.strip())

    res = st.session_state.get("ask_result")
    if res:
        st.markdown("**Sual:** " + res["question"])
        st.success(res["answer"])
        if res.get("cached"):
            st.caption("Cavab yaddaşdan gətirildi (eyni sual son 1 saat ərzində verilib).")
        else:
            st.caption("Cavab müddəti: %s san" % res.get("seconds", "?"))
        calls = res.get("tool_calls", [])
        with st.expander("Rəqəm haradan gəldi? (çağırılan alətlər: %d)" % len(calls)):
            if not calls:
                st.write("Bu cavab üçün alət çağırılmayıb.")
            for c in calls:
                st.markdown("**" + c["tool"] + "**")
                st.json({"arqumentlər": c["args"], "nəticə": c["result"]})
        if res.get("error"):
            st.warning("Texniki xəta: " + res["error"])

    st.caption(
        "Məhdudiyyətlər: yalnız CBAR Statistik Bülletenindəki aylıq bank sektoru göstəriciləri. "
        "Konkret banklar, proqnoz və səbəb təhlili yoxdur. NPL datası 2021-12-dən başlayır."
    )
