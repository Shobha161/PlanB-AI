# PlanB AI – Intelligent Schedule Recovery and Rescheduling

PlanB AI is an AI-assisted scheduling application designed to help users recover their schedules when unexpected disruptions occur.

Unlike traditional scheduling tools that focus mainly on creating plans, PlanB AI focuses on what happens when those plans are disturbed. It analyses task dependencies, durations, deadlines, and unexpected changes to generate feasible revised schedules.

The system combines Natural Language Processing (NLP) with constraint-based optimization to interpret disruptions, calculate alternative schedules, and explain the changes.

## Key Features

- **Task Management:** Add, manage, and organize tasks with durations and deadlines.
- **Disruption Understanding:** Enter unexpected situations using natural language.
- **NLP-Based Interpretation:** Extract relevant information from disruption descriptions.
- **Intelligent Rescheduling:** Generate revised schedules based on changed circumstances.
- **Dependency Management:** Consider relationships and dependencies between tasks.
- **Deadline Awareness:** Attempt to preserve important deadlines while reorganizing tasks.
- **Constraint-Based Optimization:** Use Google OR-Tools to calculate feasible scheduling solutions.
- **Schedule Comparison:** Compare original and revised schedules.
- **Visual Timeline:** Display scheduling changes through interactive visualizations.
- **Explainable Results:** Present the reasons behind schedule changes and identify scheduling conflicts.

## Technologies Used

- Python
- Streamlit
- Pandas
- Google OR-Tools
- Natural Language Processing (NLP)
- Plotly
- SQLite (if enabled in the implementation)

## How It Works

1. The user enters tasks, durations, deadlines, and dependencies.
2. The system creates an initial schedule.
3. The user describes an unexpected disruption in natural language.
4. The NLP component interprets the disruption and extracts relevant information.
5. The scheduling engine considers the updated circumstances and task constraints.
6. Google OR-Tools helps generate a feasible revised schedule.
7. The application compares the original and revised schedules.
8. The user reviews the updated timeline, conflicts, and explanations.

## Project Architecture

The project follows a modular structure:

- **src:** Main application source code and implementation modules.
- **data:** Project datasets and supporting data.
- **docs:** Project documentation.
- **tests:** Test cases and testing modules.

## Installation and Setup

### Prerequisites

- Python 3.10 or later (depending on dependency compatibility)
- Git
- Visual Studio Code (recommended)

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Navigate to the project directory

```bash
cd PlanBAI
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the environment (Windows)

```bash
.venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the application

```bash
streamlit run src/app.py
```

Note: The application entry-point path may need adjustment according to the actual source file location.

## Testing

The project includes a dedicated `tests` directory for testing application components.

Run the tests using:

```bash
pytest
```

## Project Objective

The main objective of PlanB AI is to reduce the difficulty of reorganizing schedules after unexpected events.

By combining natural-language understanding and constraint-based scheduling, the system aims to provide practical alternatives instead of requiring users to rebuild their plans manually.

## Future Scope

- Improved natural-language understanding.
- More advanced scheduling optimization.
- Multiple alternative schedule generation.
- Calendar integration.
- Personalized scheduling preferences.
- Enhanced conflict detection and explanations.

## Project Status

**Near Completion – Final-year academic project.**

## Author

**Kumari Shobha**

B.Tech Computer Science and Engineering

Meerut Institute of Technology

---

*PlanB AI – When plans change, find a better way forward.*
