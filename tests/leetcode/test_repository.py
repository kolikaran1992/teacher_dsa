import pytest
from teacher_dsa.database.manager import DBManager
from teacher_dsa.database.leetcode_repository import (
    get_or_create_pattern,
    update_pattern_details,
    update_pattern_score,
    create_problem,
    add_submission_to_problem,
    log_mistake,
    fetch_pattern,
    fetch_problem,
    fetch_all_patterns,
    fetch_problem_submissions,
)

# ---------------------------------------------------------
# FIXTURE: fresh in-memory DB
# ---------------------------------------------------------
@pytest.fixture()
def db():
    db = DBManager(db_path=":memory:")
    db.create_db()
    yield db
    db.close()

# ---------------------------------------------------------
# PATTERN TESTS
# ---------------------------------------------------------
def test_pattern_create_and_fetch(db):
    p = get_or_create_pattern(db.session, "Two Pointers", "desc", "template")
    db.session.commit()

    fetched = fetch_pattern(db.session, "Two Pointers")
    assert fetched is not None
    assert fetched.name == "Two Pointers"
    assert fetched.description == "desc"


def test_pattern_score_update(db):
    get_or_create_pattern(db.session, "DP")
    db.session.commit()

    score1 = update_pattern_score(db.session, "DP", 1.5)
    db.session.commit()

    score2 = update_pattern_score(db.session, "DP", -0.5)
    db.session.commit()

    assert score1 == 1.5
    assert score2 == 1.0


def test_update_pattern_details(db):
    get_or_create_pattern(db.session, "Tree", "Old", "T1")
    db.session.commit()

    update_pattern_details(db.session, "Tree", description="New", template="T2", example_problem="LC100")
    db.session.commit()

    p = fetch_pattern(db.session, "Tree")
    assert p.description == "New"
    assert p.template == "T2"
    assert "LC100" in p.example_problems


# ---------------------------------------------------------
# PROBLEM TESTS
# ---------------------------------------------------------

def test_create_and_fetch_problem(db):
    create_problem(
        db.session,
        name="Two Sum",
        url="https://leetcode.com/problems/two-sum",
        difficulty="Easy",
        primary_pattern="HashMap",
        category=["Array"],
    )
    db.session.commit()

    prob = fetch_problem(db.session, "Two Sum")

    assert prob is not None
    assert prob.difficulty == "Easy"
    assert prob.primary_pattern == "HashMap"

    # pattern should auto-append example
    pat = fetch_pattern(db.session, "HashMap")
    assert "Two Sum" in pat.example_problems


# ---------------------------------------------------------
# SUBMISSION TESTS
# ---------------------------------------------------------

def test_add_submission_updates_status(db):
    create_problem(
        db.session,
        name="Palindrome",
        url="url",
        difficulty="Easy",
        primary_pattern="Two Pointers",
        category=["String"],
    )
    db.session.commit()

    # submission with no mistakes -> solved
    add_submission_to_problem(
        db.session,
        problem_name="Palindrome",
        code="print('x')",
        reasoning="ok",
        mistakes=[],
        llm_feedback="good",
        timestamp="2025-01-01T00:00:00+00:00",
    )
    db.session.commit()

    p = fetch_problem(db.session, "Palindrome")
    assert p.status == "solved"

    # submission with mistake -> revisit
    add_submission_to_problem(
        db.session,
        problem_name="Palindrome",
        code="print('y')",
        reasoning="bad",
        mistakes=["logic"],
        llm_feedback="fix",
        timestamp="2025-01-02T00:00:00+00:00",
    )
    db.session.commit()

    p = fetch_problem(db.session, "Palindrome")
    assert p.status == "revisit"


# ---------------------------------------------------------
# INVALID SEQUENCES
# ---------------------------------------------------------

def test_submission_fails_without_problem(db):
    with pytest.raises(ValueError):
        add_submission_to_problem(
            db.session,
            problem_name="Ghost Problem",
            code="code",
            reasoning="r",
            mistakes=[],
            llm_feedback="fb",
            timestamp="2025-01-01T00:00:00+00:00",
        )


# ---------------------------------------------------------
# MISTAKE TESTS
# ---------------------------------------------------------

def test_log_mistake(db):
    m1 = log_mistake(db.session, "Off-by-one", "desc", ["Array"])
    db.session.commit()
    assert m1.times == 1

    m2 = log_mistake(db.session, "Off-by-one", "desc", ["Array"])
    db.session.commit()
    assert m2.times == 2
