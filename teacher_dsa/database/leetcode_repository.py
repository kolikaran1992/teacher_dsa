from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import datetime
# Removed: from sqlalchemy.orm.attributes import flag_modified

from teacher_dsa.database.leetcode_models import Pattern, Problem, Submission
# Removed: Mistake from imports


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
        # Removed proficiency=0.0 and example_problems=[]
    )
    session.add(pattern)
    return pattern


def fetch_pattern(session: Session, pattern_name: str):
    return session.execute(
        select(Pattern).where(Pattern.name == pattern_name)
    ).scalar_one_or_none()


def fetch_all_patterns(session: Session):
    return session.execute(select(Pattern)).scalars().all()


# Removed: update_pattern_score function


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

    # Problem-First flow: Ensure the primary pattern exists
    get_or_create_pattern(session, primary_pattern)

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
    is_correct: bool, # Replaced mistakes: list and llm_feedback: str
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
        is_correct=is_correct, # New field
    )

    session.add(submission)

    # Update status based on correctness
    if is_correct:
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
    # Removed: example_problem: str = None,
):
    """
    Update fields of an existing pattern.

    The function should only update `description` and `template`, as 
    `example_problem` logic is removed from `Pattern`.
    """
    pattern = session.query(Pattern).filter_by(name=name).one_or_none()
    if pattern is None:
        return None

    if description is not None:
        pattern.description = description

    if template is not None:
        pattern.template = template

    return pattern


# ---------------------------------------------------------
# MISTAKES
# ---------------------------------------------------------


# Removed: log_mistake function