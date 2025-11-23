from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import datetime
from sqlalchemy.orm.attributes import flag_modified

from teacher_dsa.database.leetcode_models import Pattern, Problem, Submission, Mistake


# ---------------------------------------------------------
# PATTERNS
# ---------------------------------------------------------


def get_or_create_pattern(
    session: Session,
    name: str,
    description: str = "",
    template: str = "",
):
    pattern = session.execute(
        select(Pattern).where(Pattern.name == name)
    ).scalar_one_or_none()

    if pattern:
        return pattern

    pattern = Pattern(
        name=name,
        description=description,
        template=template,
        proficiency=0.0,
        example_problems=[],
    )
    session.add(pattern)
    return pattern


def fetch_pattern(session: Session, pattern_name: str):
    return session.execute(
        select(Pattern).where(Pattern.name == pattern_name)
    ).scalar_one_or_none()


def fetch_all_patterns(session: Session):
    return session.execute(select(Pattern)).scalars().all()


def update_pattern_score(session: Session, pattern_name: str, delta: float):
    pattern = fetch_pattern(session, pattern_name)
    if pattern is None:
        return None

    pattern.proficiency = (pattern.proficiency or 0.0) + delta
    return pattern.proficiency


# ---------------------------------------------------------
# PROBLEMS
# ---------------------------------------------------------


def create_problem(
    session: Session,
    name: str,
    url: str,
    difficulty: str,
    primary_pattern: str,
    category: list,
):
    problem = session.execute(
        select(Problem).where(Problem.name == name)
    ).scalar_one_or_none()

    if problem is None:
        problem = Problem(
            name=name,
            url=url,
            difficulty=difficulty,
            primary_pattern=primary_pattern,
            category=category,
            status="pending",
        )
        session.add(problem)
    else:
        problem.url = url
        problem.difficulty = difficulty
        problem.primary_pattern = primary_pattern
        problem.category = category

    # Ensure the primary pattern exists and record example problem
    pattern = get_or_create_pattern(session, primary_pattern)
    problems = list(pattern.example_problems or [])
    if name not in problems:
        problems.append(name)
        pattern.example_problems = problems
        flag_modified(pattern, "example_problems")

    return problem


def fetch_problem(session: Session, problem_name: str):
    return session.execute(
        select(Problem).where(Problem.name == problem_name)
    ).scalar_one_or_none()


def fetch_problem_submissions(session: Session, problem_name: str):
    problem = fetch_problem(session, problem_name)
    if problem is None:
        return None
    return problem.submissions


# ---------------------------------------------------------
# SUBMISSIONS
# ---------------------------------------------------------


def add_submission_to_problem(
    session: Session,
    problem_name: str,
    code: str,
    reasoning: str,
    mistakes: list,
    llm_feedback: str,
    timestamp: str,
):
    problem = fetch_problem(session, problem_name)
    if problem is None:
        raise ValueError(
            f"Problem '{problem_name}' does not exist. Create it before logging submissions."
        )

    ts = datetime.fromisoformat(timestamp)

    submission = Submission(
        problem_id=problem.id,
        timestamp=ts,
        code=code,
        reasoning=reasoning,
        mistakes=mistakes,
        llm_feedback=llm_feedback,
    )

    session.add(submission)

    # Update status based on mistakes
    if len(mistakes) == 0:
        problem.status = "solved"
    else:
        problem.status = "revisit"

    return submission


# ---------------------------------------------------------
# PATTERN DETAILS
# ---------------------------------------------------------


def update_pattern_details(
    session: Session,
    name: str,
    description: str = None,
    template: str = None,
    example_problem: str = None,
):
    """
    Update fields of an existing pattern.

    Uses list copy + reassignment + flag_modified to ensure SQLAlchemy
    notices changes to the JSON column (example_problems).
    """
    pattern = session.query(Pattern).filter_by(name=name).one_or_none()
    if pattern is None:
        return None

    if description is not None:
        pattern.description = description

    if template is not None:
        pattern.template = template

    if example_problem is not None:
        problems = list(pattern.example_problems or [])
        if example_problem not in problems:
            problems.append(example_problem)
            pattern.example_problems = problems
            flag_modified(pattern, "example_problems")

    return pattern


# ---------------------------------------------------------
# MISTAKES
# ---------------------------------------------------------


def log_mistake(
    session: Session,
    name: str,
    description: str,
    related_patterns: list,
):
    mistake = session.execute(
        select(Mistake).where(Mistake.name == name)
    ).scalar_one_or_none()

    if mistake:
        mistake.times += 1
        return mistake

    mistake = Mistake(
        name=name,
        description=description,
        related_patterns=related_patterns,
        times=1,
    )
    session.add(mistake)
    return mistake