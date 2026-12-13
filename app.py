
import streamlit as st
import json
import os
import re
from groq import Groq

# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="AI-QUIZ Generator",
    page_icon="🧠",
    layout="wide"
)

# ---------------------------------
# CUSTOM CSS
# ---------------------------------

st.markdown("""
<style>
    .main-title {
        text-align: center;
        font-size: 42px;
        font-weight: bold;
        color: #6C63FF;
    }

    .subtitle {
        text-align: center;
        font-size: 17px;
        color: #888888;
        margin-bottom: 30px;
    }

    .question-box {
        padding: 18px;
        border-radius: 12px;
        background-color: rgba(128,128,128,0.08);
        margin-bottom: 15px;
    }

    .stButton > button {
        border-radius: 8px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------
# GROQ CONFIGURATION
# ---------------------------------

MODEL_NAME = "openai/gpt-oss-20b"

def get_groq_client():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        try:
            api_key = st.secrets["GROQ_API_KEY"]
        except Exception:
            api_key = None

    if not api_key:
        st.error(
            "Groq API key not found. "
            "Please configure GROQ_API_KEY in Streamlit secrets."
        )
        st.stop()

    return Groq(api_key=api_key)


# ---------------------------------
# GENERATE QUIZ USING GROQ
# ---------------------------------

def generate_quiz(topic, difficulty, number, quiz_type):

    client = get_groq_client()

    prompt = f"""
    You are an expert educational quiz generator.

    Generate a high-quality quiz using these details:

    Topic: {topic}
    Difficulty: {difficulty}
    Number of questions: {number}
    Question type: {quiz_type}

    RULES:

    1. Generate exactly {number} questions.
    2. Questions must be relevant to the given topic.
    3. Avoid repeating questions.
    4. Make questions suitable for the selected difficulty.
    5. For MCQ questions, provide exactly four options.
    6. For True/False questions, provide exactly two options:
       True and False.
    7. Mixed means a combination of MCQ and True/False.
    8. Provide the correct answer.
    9. Provide a short explanation for every answer.
    10. Do not include answers inside the question text.

    Return ONLY valid JSON in this exact structure:

    {{
        "quiz_title": "Quiz title",
        "questions": [
            {{
                "question": "Question text",
                "type": "MCQ",
                "options": [
                    "Option A",
                    "Option B",
                    "Option C",
                    "Option D"
                ],
                "correct_answer": "Option A",
                "explanation": "Explanation of the answer"
            }},
            {{
                "question": "Question text",
                "type": "True/False",
                "options": ["True", "False"],
                "correct_answer": "True",
                "explanation": "Explanation of the answer"
            }}
        ]
    }}

    IMPORTANT:
    - For MCQs, correct_answer must exactly match one option.
    - For True/False, correct_answer must be True or False.
    - Return JSON only. No markdown or extra text.
    """

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "You generate accurate educational quizzes. Return valid JSON only."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.6,
        max_completion_tokens=6000
    )

    response_text = response.choices[0].message.content

    quiz_data = json.loads(response_text)

    # Validate the generated quiz
    questions = quiz_data.get("questions", [])

    if len(questions) != number:
        raise ValueError("AI did not generate the requested number of questions.")

    for q in questions:

        if not q.get("question") or not q.get("explanation"):
            raise ValueError("A question is missing required information.")

        options = q.get("options", [])
        answer = q.get("correct_answer")
        q_type = q.get("type", "").lower()

        if q_type == "mcq":
            if len(options) != 4 or answer not in options:
                raise ValueError("Invalid MCQ format generated.")

        elif q_type in ["true/false", "true_false"]:
            if set(options) != {"True", "False"}:
                raise ValueError("Invalid True/False options generated.")

            if answer not in ["True", "False"]:
                raise ValueError("Invalid True/False answer generated.")

        else:
            raise ValueError("Unsupported question type generated.")

    return quiz_data


# ---------------------------------
# SESSION STATE
# ---------------------------------

if "quiz" not in st.session_state:
    st.session_state.quiz = None

if "submitted" not in st.session_state:
    st.session_state.submitted = False


# ---------------------------------
# APPLICATION HEADER
# ---------------------------------

st.markdown(
    '<div class="main-title">🧠 AI-QUIZ Generator</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Generate personalized quizzes with Artificial Intelligence'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ---------------------------------
# SIDEBAR
# ---------------------------------

with st.sidebar:

    st.title("⚙️ Quiz Settings")

    topic = st.text_input(
        "Enter your topic",
        placeholder="e.g. Python, Machine Learning, Biology"
    )

    difficulty = st.selectbox(
        "Select difficulty",
        ["Easy", "Medium", "Hard"]
    )

    number = st.slider(
        "Number of questions",
        min_value=1,
        max_value=15,
        value=5
    )

    quiz_type = st.selectbox(
        "Question type",
        ["MCQ", "True/False", "Mixed"]
    )

    generate_button = st.button(
        "✨ Generate Quiz",
        use_container_width=True
    )

    st.divider()

    st.caption("Powered by Groq AI")


# ---------------------------------
# QUIZ GENERATION
# ---------------------------------

if generate_button:

    if not topic.strip():

        st.warning("Please enter a topic first.")

    else:

        try:

            with st.spinner("🧠 AI is preparing your quiz..."):

                quiz_data = generate_quiz(
                    topic,
                    difficulty,
                    number,
                    quiz_type
                )

                st.session_state.quiz = quiz_data
                st.session_state.submitted = False
                st.session_state.answers = {}

                st.rerun()

        except Exception as e:

            st.error(f"Quiz generation failed: {str(e)}")


# ---------------------------------
# DISPLAY QUIZ
# ---------------------------------

if st.session_state.quiz:

    quiz = st.session_state.quiz

    st.success("Your quiz is ready!")

    st.header(f"📚 {quiz['quiz_title']}")

    st.write(
        f"Total Questions: {len(quiz['questions'])}"
    )

    st.divider()

    # Quiz form
    with st.form("quiz_form"):

        for i, question in enumerate(quiz["questions"]):

            st.markdown(
                f"### Question {i + 1}"
            )

            st.markdown(
                f"**{question['question']}**"
            )

            selected_answer = st.radio(
                "Choose your answer:",
                question["options"],
                index=None,
                key=f"question_{i}",
                disabled=st.session_state.submitted
            )

            st.divider()

        submit_button = st.form_submit_button(
            "📝 Submit Quiz",
            disabled=st.session_state.submitted,
            use_container_width=True
        )

    # ---------------------------------
    # CHECK ANSWERS
    # ---------------------------------

    if submit_button:

        answers = {}

        for i, question in enumerate(quiz["questions"]):

            answers[i] = st.session_state.get(
                f"question_{i}"
            )

        st.session_state.answers = answers
        st.session_state.submitted = True

        st.rerun()

    # ---------------------------------
    # SHOW RESULTS
    # ---------------------------------

    if st.session_state.submitted:

        questions = quiz["questions"]
        answers = st.session_state.answers

        score = 0

        for i, question in enumerate(questions):

            if answers.get(i) == question["correct_answer"]:
                score += 1

        total = len(questions)
        percentage = (score / total) * 100

        st.divider()

        st.header("🏆 Quiz Results")

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Questions", total)
        col2.metric("Correct Answers", score)
        col3.metric("Your Score", f"{percentage:.1f}%")

        st.progress(percentage / 100)

        if percentage >= 80:
            st.success("Excellent work! 🎉")

        elif percentage >= 50:
            st.info("Good effort! Keep learning. 👍")

        else:
            st.warning("Keep practicing. You can improve! 💪")

        st.divider()

        st.header("📖 Answer Review")

        for i, question in enumerate(questions):

            user_answer = answers.get(i)
            correct_answer = question["correct_answer"]

            st.markdown(f"### Question {i + 1}")

            st.write(question["question"])

            if user_answer == correct_answer:

                st.success(f"Your answer: {user_answer} ✓")

            else:

                st.error(
                    f"Your answer: {user_answer or 'Not answered'}"
                )

                st.info(f"Correct answer: {correct_answer}")

            st.info(
                f"💡 Explanation: {question['explanation']}"
            )

            st.divider()

        # Restart
        if st.button("🔄 Generate Another Quiz", use_container_width=True):

            st.session_state.quiz = None
            st.session_state.submitted = False
            st.session_state.answers = {}

            st.rerun()


# ---------------------------------
# EMPTY STATE
# ---------------------------------

else:

    st.info(
        "👈 Enter a topic in the sidebar and click "
        "'Generate Quiz' to get started."
    )

    st.markdown("### ✨ What can you do with this app?")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.write("📚 **Learn**")
        st.caption("Generate quizzes on any educational topic.")

    with col2:
        st.write("🧠 **Practice**")
        st.caption("Test your knowledge with AI-generated questions.")

    with col3:
        st.write("🏆 **Improve**")
        st.caption("Check your score and understand your mistakes.")
