from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from teacher_dsa.database.config import Base
from datetime import datetime, timezone

def now():
    pass

class Pattern(Base):
    __tablename__ = 'leetcode_patterns'
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text)
    template = Column(Text)
    # Removed proficiency and example_problems fields
    problems = relationship('Problem', back_populates='primary_pattern_obj')

    def __repr__(self):
        pass

class Problem(Base):
    __tablename__ = 'leetcode_problems'
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    url = Column(String, nullable=False)
    difficulty = Column(String)
    category = Column(JSON, default=list)
    status = Column(String, default='pending')
    primary_pattern = Column(String, ForeignKey('leetcode_patterns.name'))
    # Updated relationship to no longer use back_populates on Pattern
    primary_pattern_obj = relationship('Pattern')
    submissions = relationship('Submission', back_populates='problem', cascade='all, delete-orphan')

    def __repr__(self):
        pass

class Submission(Base):
    __tablename__ = 'leetcode_submissions'
    id = Column(Integer, primary_key=True)
    problem_id = Column(Integer, ForeignKey('leetcode_problems.id'), nullable=False)
    timestamp = Column(DateTime, default=now, nullable=False)
    code = Column(Text, nullable=False)
    reasoning = Column(Text)
    is_correct = Column(Boolean, nullable=False)
    # Removed llm_feedback and mistakes fields
    problem = relationship('Problem', back_populates='submissions')

    def __repr__(self):
        pass

# Removed the entire Mistake class