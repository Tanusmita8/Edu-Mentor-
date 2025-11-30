import streamlit as st
from main import run_edumentor, MemoryBank, PlannerAgent, TeacherAgent, EvaluatorAgent
import random

# --- Streamlit Frontend Setup ---
st.set_page_config(page_title="EduMentor: Autonomous Study Coach", layout="centered")
st.title("📚 EduMentor: Autonomous Study Coach")
st.caption("A Multi-Agent System for Adaptive Learning (Kaggle Capstone)")
st.markdown("---")


# ----------------------------------------------------------------------
# A. CORE AGENT LOGIC (Replicating main.py's run_edumentor for display)
# ----------------------------------------------------------------------

def run_session_with_ui(learning_goal: str):
    """Runs the agent system and displays output to the Streamlit interface."""

    # Initialize components
    memory_bank = MemoryBank()
    planner = PlannerAgent(memory_bank)
    teacher = TeacherAgent()
    evaluator = EvaluatorAgent()

    # Use a container to display output dynamically
    output_container = st.container()

    # START: Planner decomposes the goal
    with output_container:
        st.info(f"STARTING SESSION for: **{learning_goal}**")

    current_topic = planner.decompose_goal(learning_goal)

    # MAIN LOOP
    while current_topic:
        with output_container:
            st.header(f"🧠 Topic: {current_topic}")

        # 1. Teach
        lesson_message = f"  [TEACHER] Generating lesson for {current_topic}..."
        with output_container.status(lesson_message, expanded=True) as status_box:
            lesson = teacher.generate_lesson(current_topic)
            status_box.update(label=f"  [TEACHER] Lesson Delivered!", state="complete")
            st.subheader("Lesson Content:")
            st.markdown(lesson)


        # 2. Evaluate
        evaluation_message = f"  [EVALUATOR] Running Quiz and Grading..."
        with output_container.status(evaluation_message) as status_box:
            score = evaluator.run_evaluation(current_topic)

            # 3. Log Score
            memory_bank.log_score(current_topic, score)

            status_box.update(label=f"  [EVALUATOR] Quiz Graded!", state="complete")
            st.metric(label="Simulated Score", value=f"{score}%", delta="Failure Detected!" if score < 70 and not current_topic.startswith("REVIEW") else "Passed")


        # 4. Feedback Loop (Loop Agent logic)
        if score < 70 and not current_topic.startswith("REVIEW"):
            planner.add_remedial_topic(current_topic)
            with output_container:
                st.error("🚨 **FAILURE DETECTED**! Remedial review added to schedule.")

        # Get the next topic
        current_topic = planner.get_next_topic()

        # Small pause for visual flow
        st.divider()


    # END OF SESSION
    with output_container:
        st.balloons()
        st.success("✅ EDU-MENTOR SESSION CONCLUDED!")
        st.subheader("Final Learning Log (Memory Bank):")
        st.json(memory_bank.performance_log)


# ----------------------------------------------------------------------
# B. STREAMLIT USER INTERFACE
# ----------------------------------------------------------------------

# Input Field
goal = st.text_input(
    "Enter your learning goal:", 
    value="Master Python Data Structures"
)

# Start Button
if st.button("Start Autonomous Coaching Session", type="primary"):
    # We set the random seed here to ensure the "failure" case happens for the demo
    random.seed(42) 
    run_session_with_ui(goal)

st.markdown("---")
st.markdown("""
**Architecture Overview:** This system uses a **Planner Agent** (Sequential/Loop), 
**Teacher Agent** (LLM-Powered), and **Evaluator Agent** (Custom Tool) in a closed 
loop to provide adaptive instruction.
""")