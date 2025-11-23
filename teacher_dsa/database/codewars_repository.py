"""
DSA Repository
---------------
Domain-specific helper functions for interacting with the DSA Bible database.

This module contains CRUD-like utilities:
- create/fetch patterns
- update proficiency
- create katas
- add attempts
- log mistakes

It is intentionally "thin" — only business logic, no ORM/base configuration,
which is handled by DBManager and models.py.
"""

from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import datetime

from teacher_dsa.database.codewars_models import Pattern, Kata, Attempt, Mistake


# ---------------------------------------------------------
# PATTERNS
# ---------------------------------------------------------


def get_or_create_pattern(
    session: Session,
    name: str,
    description: str = "",
    template: str = "",
):
    """
    Return an existing Pattern object or create a new one.
    """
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
        example_katas=[],
    )
    session.add(pattern)
    return pattern


def fetch_pattern(session: Session, pattern_name: str):
    """Fetch a pattern by name."""
    return session.execute(
        select(Pattern).where(Pattern.name == pattern_name)
    ).scalar_one_or_none()


def fetch_all_patterns(session: Session):
    """Fetch all patterns."""
    return session.execute(select(Pattern)).scalars().all()


def update_pattern_score(session: Session, pattern_name: str, delta: float):
    """
    Adds delta to the pattern proficiency score.
    You guarantee the scoring elsewhere; this is a pure update.
    """
    pattern = fetch_pattern(session, pattern_name)
    if pattern is None:
        return None

    pattern.proficiency = (pattern.proficiency or 0.0) + delta
    return pattern.proficiency


# ---------------------------------------------------------
# KATAS
# ---------------------------------------------------------


def create_kata(
    session: Session,
    name: str,
    url: str,
    difficulty: str,
    primary_pattern: str,
    category: list,
):
    """Create or update a Kata record."""

    kata = session.execute(select(Kata).where(Kata.name == name)).scalar_one_or_none()

    if kata is None:
        kata = Kata(
            name=name,
            url=url,
            difficulty=difficulty,
            primary_pattern=primary_pattern,
            category=category,
            status="pending",
        )
        session.add(kata)
    else:
        # update metadata if changed
        kata.url = url
        kata.difficulty = difficulty
        kata.primary_pattern = primary_pattern
        kata.category = category

    # add example to pattern if needed
    pattern = get_or_create_pattern(session, primary_pattern)
    if name not in pattern.example_katas:
        pattern.example_katas.append(name)

    return kata


def fetch_kata(session: Session, kata_name: str):
    """Retrieve a kata by name."""
    return session.execute(
        select(Kata).where(Kata.name == kata_name)
    ).scalar_one_or_none()


def fetch_kata_attempts(session: Session, kata_name: str):
    """
    Return a list of Attempt objects for a kata.
    """
    kata = fetch_kata(session, kata_name)
    if kata is None:
        return None
    return kata.attempts


# ---------------------------------------------------------
# ATTEMPTS
# ---------------------------------------------------------


def add_attempt_to_kata(
    session: Session,
    kata_name: str,
    code: str,
    reasoning: str,
    mistakes: list,
    llm_feedback: str,
    timestamp: str,
):
    """
    Adds a new Attempt to a kata.
    """
    kata = fetch_kata(session, kata_name)
    if kata is None:
        raise ValueError(
            f"Kata '{kata_name}' does not exist. Create it before logging attempts."
        )

    ts = datetime.fromisoformat(timestamp)

    attempt = Attempt(
        kata_id=kata.id,
        timestamp=ts,
        code=code,
        reasoning=reasoning,
        mistakes=mistakes,
        llm_feedback=llm_feedback,
    )

    session.add(attempt)

    # Update kata status automatically
    if len(mistakes) == 0:
        kata.status = "solved"
    else:
        kata.status = "revisit"

    return attempt


def update_pattern_details(
    session: Session,
    name: str,
    description: str = None,
    template: str = None,
    example_kata: str = None,
):
    """
    Update an existing pattern with new details.

    You may update:
    - description
    - template
    - append a new example kata (safe append)

    Returns:
        pattern object if updated,
        None if the pattern does not exist.
    """

    pattern = session.query(Pattern).filter_by(name=name).one_or_none()
    if pattern is None:
        return None

    if description is not None:
        pattern.description = description

    if template is not None:
        pattern.template = template

    if example_kata is not None:
        if pattern.example_katas is None:
            pattern.example_katas = []
        if example_kata not in pattern.example_katas:
            pattern.example_katas.append(example_kata)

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
    """
    Log or increment a conceptual mistake.
    """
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
