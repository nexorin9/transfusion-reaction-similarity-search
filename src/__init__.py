"""
Transfusion Reaction Similarity Search - Core Package
输血反应病例相似性搜索系统
"""

from .symptom_types import SymptomType, SeverityLevel, ReactionType
from .models import ReactionCase, CurrentPatient, SearchResult, SearchResponse, MatchedSymptom
from .symptom_vector_engine import SymptomVectorEngine
from .cbr_engine import CBREngine
from .reaction_classifier import ReactionClassifier
from .match_explainer import MatchExplainer, MatchExplanation
from .result_ranker import ResultRanker
from .search_service import TransfusionSearchService
from .data_adapter import DataAdapter
from .config_manager import ConfigManager, ConfigError, ConfigLoadError, ConfigValidationError
from .data_validator import DataValidator, ValidationError, PatientValidationError, CaseValidationError
from .logger import Logger
from .error_handler import (
    TransfusionSearchError,
    DataError,
    SearchError,
    DataLoadError,
    DataParseError,
    VectorBuildError,
    RetrievalError,
    ClassifierError,
    error_handler,
)
from .report_formatter import ReportFormatter
from .report_generator import HTMLReportGenerator

__all__ = [
    # Enums
    "SymptomType",
    "SeverityLevel",
    "ReactionType",
    # Models
    "ReactionCase",
    "CurrentPatient",
    "SearchResult",
    "SearchResponse",
    "MatchedSymptom",
    # Core engines
    "SymptomVectorEngine",
    "CBREngine",
    "ReactionClassifier",
    "MatchExplainer",
    "MatchExplanation",
    "ResultRanker",
    "TransfusionSearchService",
    # Data
    "DataAdapter",
    "ConfigManager",
    "DataValidator",
    # Logging
    "Logger",
    # Error handling
    "TransfusionSearchError",
    "ConfigError",
    "DataError",
    "ValidationError",
    "SearchError",
    "ConfigLoadError",
    "ConfigValidationError",
    "DataLoadError",
    "DataParseError",
    "PatientValidationError",
    "CaseValidationError",
    "VectorBuildError",
    "RetrievalError",
    "ClassifierError",
    "error_handler",
    # Output
    "ReportFormatter",
    "HTMLReportGenerator",
]