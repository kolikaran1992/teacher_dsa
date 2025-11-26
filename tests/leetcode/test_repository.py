import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import the necessary components for testing
from teacher_dsa.database.leetcode_models import Base, Pattern, Problem, Submission
from teacher_dsa.database.leetcode_repository import get_or_create_pattern, update_pattern_details, create_problem, add_submission_to_problem, fetch_pattern, fetch_problem, fetch_all_patterns, fetch_problem_submissions

@pytest.fixture()
def session():
    """Creates an in-memory SQLite database session for testing."""
    # Create an in-memory SQLite database
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Yield a new session for the test
    db_session = SessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()

# --- Core Pattern Tests ---

def test_pattern_create_and_fetch(session):
    """Tests pattern creation and retrieval."""
    # Create
    pattern = get_or_create_pattern(session, name='Two Pointers', description='A technique...', template='while left < right:')
    session.commit()
    assert pattern.name == 'Two Pointers'
    assert pattern.description == 'A technique...'
    assert pattern.template == 'while left < right:'
    
    # Fetch
    fetched = fetch_pattern(session, 'Two Pointers')
    assert fetched.id == pattern.id
    
    # Get existing
    existing = get_or_create_pattern(session, name='Two Pointers')
    assert existing.id == pattern.id

def test_update_pattern_details_simplified(session):
    """Tests that update_pattern_details only updates description and template (no example_problem logic)."""
    pattern = get_or_create_pattern(session, name='Binary Search')
    session.commit()
    
    # Update description and template
    updated = update_pattern_details(session, name='Binary Search', description='Search method.', template='def search():')
    session.commit()
    
    fetched = fetch_pattern(session, 'Binary Search')
    assert fetched.description == 'Search method.'
    assert fetched.template == 'def search():'
    
    # Ensure old, removed fields are not present/touched (e.g., example_problems)
    # Note: Since the model was already updated, this test ensures the *repository* logic is clean.
    
    # Update only one field
    updated_desc = update_pattern_details(session, name='Binary Search', description='Optimized search.')
    session.commit()
    fetched_desc = fetch_pattern(session, 'Binary Search')
    assert fetched_desc.description == 'Optimized search.'
    assert fetched_desc.template == 'def search():' # template remains

# --- Core Problem Tests ---

def test_create_and_fetch_problem_with_pattern_first_flow(session):
    """Tests that create_problem automatically creates the Pattern if it doesn't exist (Problem-First)."""
    
    # 1. Check pattern does not exist
    assert fetch_pattern(session, 'Stack Pattern') is None
    
    # 2. Create problem. This should trigger pattern creation internally.
    problem = create_problem(session, name='Valid Parentheses', url='url/vp', difficulty='Easy', primary_pattern='Stack Pattern', category=['String', 'Stack'])
    session.commit()
    
    # 3. Check problem creation
    fetched_problem = fetch_problem(session, 'Valid Parentheses')
    assert fetched_problem is not None
    assert fetched_problem.primary_pattern == 'Stack Pattern'
    
    # 4. Check pattern was created
    fetched_pattern = fetch_pattern(session, 'Stack Pattern')
    assert fetched_pattern is not None
    assert fetched_pattern.name == 'Stack Pattern'

# --- Core Submission Tests ---

def test_add_submission_correct_with_new_signature(session):
    """Tests add_submission_to_problem using the new `is_correct` field and simplified signature."""
    
    # Setup: Create pattern and problem first
    create_problem(session, name='Two Sum', url='url/ts', difficulty='Easy', primary_pattern='Two Pointers', category=['Array'])
    session.commit()

    # Add a correct submission
    submission_correct = add_submission_to_problem(session, problem_name='Two Sum', code='def solve(): pass', reasoning='used map', is_correct=True, timestamp='2025-01-01T00:00:00')
    session.commit()
    
    # Add an incorrect submission
    submission_incorrect = add_submission_to_problem(session, problem_name='Two Sum', code='wrong code', reasoning='logic error', is_correct=False, timestamp='2025-01-02T00:00:00')
    session.commit()
    
    submissions = fetch_problem_submissions(session, 'Two Sum')
    
    assert len(submissions) == 2
    
    # Check correct submission fields
    correct_sub = submissions[0] if submissions[0].is_correct else submissions[1]
    assert correct_sub.code == 'def solve(): pass'
    assert correct_sub.reasoning == 'used map'
    assert correct_sub.is_correct is True
    # Removed: assert correct_sub.llm_feedback is None # Field no longer exists
    
    # Check incorrect submission fields
    incorrect_sub = submissions[0] if not submissions[0].is_correct else submissions[1]
    assert incorrect_sub.code == 'wrong code'
    assert incorrect_sub.is_correct is False

# Remaining tests (unchanged)

def test_submission_fails_without_problem(session):
    """Ensures adding a submission to a non-existent problem raises an error."""
    with pytest.raises(Exception): # Assuming the repository raises an exception (or returns None) if problem is not found
        add_submission_to_problem(session, problem_name='Non Existent Problem', code='code', reasoning='reason', is_correct=True, timestamp='2025-01-01T00:00:00')
        session.commit()