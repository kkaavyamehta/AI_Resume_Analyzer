import streamlit as st
from resume_parser import extract_text_from_pdf
from analyzer import analyze_resume, evaluate_interview_answer, generate_interview_question

st.set_page_config(page_title="AI Resume Analyzer", page_icon="📄", layout="centered")
st.title("📄 AI Resume Analyzer")

if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "resume_text" not in st.session_state:
    st.session_state.resume_text = ""
if "practice_enabled" not in st.session_state:
    st.session_state.practice_enabled = False
if "practice_position" not in st.session_state:
    st.session_state.practice_position = ""
if "qa_history" not in st.session_state:
    st.session_state.qa_history = []
if "current_question" not in st.session_state:
    st.session_state.current_question = None
if "current_feedback" not in st.session_state:
    st.session_state.current_feedback = None
if "current_answer" not in st.session_state:
    st.session_state.current_answer = ""

uploaded_file = st.file_uploader("Upload your Resume (PDF)", type=["pdf"])

if uploaded_file is not None:
    with st.spinner("Analyzing Resume..."):
        resume_text = extract_text_from_pdf(uploaded_file)
        if not resume_text.strip():
            st.warning("Couldn't extract text from this PDF. Try a text-based PDF (not scanned) or a different file.")
        else:
            try:
                result = analyze_resume(resume_text)
            except Exception as e:
                st.error(f"Analysis failed: {e}")
            else:
                st.session_state.resume_text = resume_text
                st.session_state.analysis_result = result

if st.session_state.analysis_result:
    st.success("Analysis Complete!")
    st.write(st.session_state.analysis_result)

    st.divider()
    st.subheader("Interview practice (based on your resume)")

    st.session_state.practice_enabled = st.toggle(
        "Practice interview questions from my resume",
        value=st.session_state.practice_enabled,
    )

    if st.session_state.practice_enabled:
        st.session_state.practice_position = st.text_input(
            "Which position are you applying for?",
            value=st.session_state.practice_position,
            placeholder="e.g., Software Engineer / Data Analyst / Backend Developer",
        )

        if st.session_state.qa_history:
            export_lines = [
                f"Position: {st.session_state.practice_position}",
                "",
                "Interview practice history",
                "=========================",
                "",
            ]
            for i, item in enumerate(st.session_state.qa_history, start=1):
                export_lines.append(f"Q{i}: {item.get('question','')}".strip())
                export_lines.append("")
                export_lines.append(f"A{i}: {item.get('answer','')}".strip())
                export_lines.append("")
                export_lines.append(f"Feedback{i}: {item.get('feedback','')}".strip())
                export_lines.append("")
                export_lines.append("-" * 40)
                export_lines.append("")

            export_text = "\n".join(export_lines).strip() + "\n"
            st.download_button(
                "Download practice history (.txt)",
                data=export_text,
                file_name="interview_practice_history.txt",
                mime="text/plain",
                use_container_width=True,
            )

        col_a, col_b, col_c = st.columns(3)
        start_clicked = col_a.button("Start / Restart practice", use_container_width=True)
        next_clicked = col_b.button("Next question", use_container_width=True, disabled=not bool(st.session_state.current_question))
        reset_clicked = col_c.button("Stop / Reset", use_container_width=True)

        if reset_clicked:
            st.session_state.practice_enabled = False
            st.session_state.practice_position = ""
            st.session_state.qa_history = []
            st.session_state.current_question = None
            st.session_state.current_feedback = None
            st.session_state.current_answer = ""

        if start_clicked:
            if not st.session_state.practice_position.strip():
                st.warning("Please enter the position you are applying for first.")
            else:
                st.session_state.qa_history = []
                st.session_state.current_feedback = None
                st.session_state.current_answer = ""
                st.session_state.current_question = generate_interview_question(
                    resume_text=st.session_state.resume_text,
                    position=st.session_state.practice_position,
                    index=0,
                    history=[],
                )

        if next_clicked:
            if not st.session_state.practice_position.strip():
                st.warning("Please enter the position you are applying for first.")
            else:
                st.session_state.current_feedback = None
                st.session_state.current_answer = ""
                st.session_state.current_question = generate_interview_question(
                    resume_text=st.session_state.resume_text,
                    position=st.session_state.practice_position,
                    index=len(st.session_state.qa_history),
                    history=st.session_state.qa_history,
                )

        if st.session_state.current_question:
            st.markdown("**Question**")
            st.write(st.session_state.current_question)

            st.text_area(
                "Your answer",
                height=160,
                placeholder="Type your answer here...",
                key="current_answer",
            )

            submit_clicked = st.button("Submit answer", use_container_width=True)
            if submit_clicked:
                if not st.session_state.current_answer.strip():
                    st.warning("Please type an answer first.")
                elif not st.session_state.practice_position.strip():
                    st.warning("Please enter the position you are applying for first.")
                else:
                    feedback = evaluate_interview_answer(
                        resume_text=st.session_state.resume_text,
                        position=st.session_state.practice_position,
                        question=st.session_state.current_question,
                        answer=st.session_state.current_answer,
                    )
                    st.session_state.current_feedback = feedback
                    st.session_state.qa_history.append(
                        {
                            "question": st.session_state.current_question,
                            "answer": st.session_state.current_answer,
                            "feedback": feedback,
                        }
                    )

            if st.session_state.current_feedback:
                st.markdown("**Feedback**")
                st.write(st.session_state.current_feedback)
