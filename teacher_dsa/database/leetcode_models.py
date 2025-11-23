from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Float,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship

from teacher_dsa.database.config import Base
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc)


# -----------------------------
# PATTERNS
# -----------------------------


class Pattern(Base):
    __tablename__ = "leetcode_patterns"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

    description = Column(Text)
    template = Column(Text)
    proficiency = Column(Float, default=0)

    example_problems = Column(JSON, default=list)

    problems = relationship("Problem", back_populates="primary_pattern_obj")

    def __repr__(self):
        return f"<Pattern(name={self.name}, proficiency={self.proficiency})>"


# -----------------------------
# PROBLEMS
# -----------------------------


class Problem(Base):
    __tablename__ = "leetcode_problems"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    url = Column(String, nullable=False)

    difficulty = Column(String)
    category = Column(JSON, default=list)

    status = Column(String, default="pending")

    primary_pattern = Column(String, ForeignKey("leetcode_patterns.name"))
    primary_pattern_obj = relationship("Pattern", back_populates="problems")

    submissions = relationship(
        "Submission", back_populates="problem", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Problem(name={self.name}, difficulty={self.difficulty})>"


# -----------------------------
# SUBMISSIONS
# -----------------------------


class Submission(Base):
    __tablename__ = "leetcode_submissions"

    id = Column(Integer, primary_key=True)
    problem_id = Column(Integer, ForeignKey("leetcode_problems.id"), nullable=False)

    timestamp = Column(DateTime, default=now, nullable=False)

    code = Column(Text, nullable=False)
    reasoning = Column(Text)
    llm_feedback = Column(Text)

    mistakes = Column(JSON, default=list)

    problem = relationship("Problem", back_populates="submissions")

    def __repr__(self):
        return f"<Submission(problem_id={self.problem_id}, timestamp={self.timestamp})>"


# -----------------------------
# MISTAKES
# -----------------------------


class Mistake(Base):
    __tablename__ = "leetcode_mistakes"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text)
    times = Column(Integer, default=0)

    related_patterns = Column(JSON, default=list)

    def __repr__(self):
        return f"<Mistake(name={self.name}, times={self.times})>"