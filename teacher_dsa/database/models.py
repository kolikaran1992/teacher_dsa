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
    __tablename__ = "dsa_patterns"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

    description = Column(Text)  # short definition
    template = Column(Text)  # optional code template
    proficiency = Column(Float, default=0)  # single scalar score

    # List of kata names (json array of strings)
    example_katas = Column(JSON, default=list)

    # Backref: katas that use this pattern
    katas = relationship("Kata", back_populates="primary_pattern_obj")

    def __repr__(self):
        return f"<Pattern(name={self.name}, proficiency={self.proficiency})>"


# -----------------------------
# KATAS
# -----------------------------


class Kata(Base):
    __tablename__ = "dsa_katas"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    url = Column(String, nullable=False)

    difficulty = Column(String)  # e.g. "7 kyu"
    category = Column(JSON, default=list)  # extracted tags

    status = Column(String, default="pending")  # solved / revisit

    # Pattern relationship
    primary_pattern = Column(String, ForeignKey("dsa_patterns.name"))
    primary_pattern_obj = relationship("Pattern", back_populates="katas")

    # Attempts relationship
    attempts = relationship(
        "Attempt", back_populates="kata", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Kata(name={self.name}, difficulty={self.difficulty})>"


# -----------------------------
# ATTEMPTS
# -----------------------------


class Attempt(Base):
    __tablename__ = "dsa_attempts"

    id = Column(Integer, primary_key=True)
    kata_id = Column(Integer, ForeignKey("dsa_katas.id"), nullable=False)

    timestamp = Column(DateTime, default=now, nullable=False)

    code = Column(Text, nullable=False)  # your complete code snapshot
    reasoning = Column(Text)  # your thought process
    llm_feedback = Column(Text)  # reflective hints, no solutions

    # Mistake names as simple array of strings (no separate table needed)
    mistakes = Column(JSON, default=list)

    kata = relationship("Kata", back_populates="attempts")

    def __repr__(self):
        return f"<Attempt(kata_id={self.kata_id}, timestamp={self.timestamp})>"


# -----------------------------
# MISTAKE TYPE SUMMARY (OPTIONAL SMALL TABLE)
# Tracks frequencies across all attempts
# -----------------------------


class Mistake(Base):
    __tablename__ = "dsa_mistakes"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text)
    times = Column(Integer, default=0)

    # List of pattern names associated with this mistake
    related_patterns = Column(JSON, default=list)

    def __repr__(self):
        return f"<Mistake(name={self.name}, times={self.times})>"
