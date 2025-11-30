import os
import random
from dotenv import load_dotenv
from google import genai
from google.genai.errors import APIError

# ----------------------------------------------------------------------
# A. INITIALIZATION AND SETUP
# ----------------------------------------------------------------------

# Load API Key from the .env file
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found. Check your .env file.")

# Initialize the Gemini Client
try:
    # Connects to the Gemini model using the loaded API key
    client = genai.Client(api_key=API_KEY)
    MODEL = 'gemini-2.5-flash' # Using a fast, capable model
    print(f"INFO: Gemini Client initialized successfully with model {MODEL}.")
except Exception as e:
    print(f"ERROR: Could not initialize Gemini client: {e}")
    exit()


# ----------------------------------------------------------------------
# B. CORE COMPONENTS (Long Term Memory & Custom Tool)
# ----------------------------------------------------------------------

class MemoryBank:
    """
    Stores student performance history (Long Term Memory Feature).
    This data guides the Planner Agent's decisions.
    """
    def __init__(self):
        # Key: topic (str), Value: list of scores (list[int])
        self.performance_log = {}

    def log_score(self, topic: str, score: int):
        # Logs the result of the Evaluator Agent
        self.performance_log.setdefault(topic, []).append(score)
        print(f"  [MEMORY] Logged {score}% for '{topic}'.")

    def get_past_scores(self, topic: str) -> list[int]:
        return self.performance_log.get(topic, [])


class QuizGenerationTool:
    """
    A Custom Tool for the Evaluator Agent.
    Generates quizzes structured as JSON using the LLM.
    """
    def generate_quiz(self, topic: str) -> str:
        # Prompt specifies JSON output for easy handling
        prompt = (f"Generate a 5-question multiple-choice quiz about '{topic}' for a beginner. "
                  f"Return ONLY the output as a clean JSON string, formatted like: "
                  f"{{'quiz_title': '...', 'questions': [{{'q': '...', 'options': ['...']}}]}}")

        try:
            # Calls the Gemini API
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )
            # NOTE: In a full project, you would parse and validate this JSON
            return response.text
        except APIError as e:
            print(f"  [EVALUATOR] Quiz generation failed: {e}")
            return "Error generating quiz."


# ----------------------------------------------------------------------
# C. AGENT CLASSES (Multi-Agent System)
# ----------------------------------------------------------------------

class PlannerAgent:
    """
    Handles Task Decomposition, Scheduling, and the Feedback Loop.
    (Required Features: Sequential Agent, Loop Agent)
    """
    def __init__(self, memory: MemoryBank):
        self.memory = memory
        self.schedule = [] # The learning queue

    def decompose_goal(self, goal: str) -> str:
        # Simple decomposition for demonstration. In a real project, this would use LLM.
        self.schedule = ['Variables & Types', 'Control Flow (Loops)', 'Functions']
        print(f"\n[PLANNER] Initial schedule created: {self.schedule}")
        return self.schedule.pop(0)

    def add_remedial_topic(self, failed_topic: str):
        # Loop Agent logic: insert a review session at the front of the queue
        review_topic = f"REVIEW: {failed_topic}"
        self.schedule.insert(0, review_topic)
        print(f"\n[PLANNER] === FAILURE DETECTED === Adding '{review_topic}' to the schedule.")

    def get_next_topic(self) -> str | None:
        # Retrieves the next topic, handling the end of the schedule
        return self.schedule.pop(0) if self.schedule else None


class TeacherAgent:
    """
    Provides Lesson Content using Gemini.
    (Required Feature: LLM-Powered Agent, Effective Use of Gemini)
    """
    def generate_lesson(self, topic: str) -> str:
        # Context Engineering: Prompting for conciseness
        prompt = (f"Explain '{topic}' for a beginner. Keep the explanation concise and clear, "
                  f"using a maximum of three short paragraphs and one small code example.")

        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )
            return response.text
        except APIError:
            return f"Error delivering lesson on {topic}."


class EvaluatorAgent:
    """
    Tests comprehension using the custom tool and simulates grading.
    (Required Feature: Custom Tool Usage)
    """
    def __init__(self):
        self.quiz_tool = QuizGenerationTool()

    def run_evaluation(self, topic: str) -> int:
        # 1. Generate the quiz using the Custom Tool
        quiz_json = self.quiz_tool.generate_quiz(topic)

        # 2. Simulate the result (for submission demo purposes)
        # Ensure REVIEW topics usually pass (higher chance of passing score)
        if "REVIEW" in topic:
            simulated_score = random.randint(75, 95)
        else:
            # Random score for new topics, simulating both success and failure
            simulated_score = random.randint(55, 90)

        print(f"  [EVALUATOR] Quiz JSON generated (first 50 chars): {quiz_json[:50]}...")
        print(f"  [EVALUATOR] Simulated Score: **{simulated_score}%**")
        return simulated_score


# ----------------------------------------------------------------------
# D. MAIN EXECUTION LOOP
# ----------------------------------------------------------------------

def run_edumentor(learning_goal: str):
    """
    The main orchestration function that runs the multi-agent loop.
    """
    memory_bank = MemoryBank()
    planner = PlannerAgent(memory_bank)
    teacher = TeacherAgent()
    evaluator = EvaluatorAgent()

    print("\n" + "#"*60)
    print(f"  STARTING EDU-MENTOR SESSION for: {learning_goal}")
    print("#"*60 + "\n")

    current_topic = planner.decompose_goal(learning_goal) # Sequential start

    while current_topic:
        print("\n" + "="*50)
        print(f"**PROCESSING TOPIC:** {current_topic}")

        # 1. Teach
        lesson = teacher.generate_lesson(current_topic)
        print(f"  [TEACHER] Lesson Delivered (First 80 chars): {lesson[:80]}...")

        # 2. Evaluate
        score = evaluator.run_evaluation(current_topic)

        # 3. Log Score
        memory_bank.log_score(current_topic, score)

        # 4. Feedback Loop (Loop Agent logic)
        # If the score is low AND it's not already a review session, add a review
        if score < 70 and not current_topic.startswith("REVIEW"):
            planner.add_remedial_topic(current_topic)

        # Get the next topic from the dynamically adjusted schedule
        current_topic = planner.get_next_topic()

    print("\n" + "#"*60)
    print("  EDU-MENTOR SESSION CONCLUDED! Check Memory for Results.")
    print(f"  Final Memory Log: {memory_bank.performance_log}")
    print("#"*60)


# --- RUN THE AGENT SYSTEM ---
if __name__ == "__main__":
    # Set a low seed to increase the chance of failure for the demo
    random.seed(42)
    run_edumentor("Master Python Data Structures")