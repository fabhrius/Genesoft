
from enum import Enum


class ProjectReferenceType(str, Enum):
    CONFIGURATION = "CONFIGURATION"
    GIT_REPOSITORY = "GIT_REPOSITORY"
    ARTIFACT_COLLECTION = "ARTIFACT_COLLECTION"


class ProjectOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class RepositoryUpdateStatus(str, Enum):
    UPDATED = "UPDATED"
    UNCHANGED = "UNCHANGED"
    NOT_FOUND = "NOT_FOUND"
    VERSION_MISMATCH = "VERSION_MISMATCH"


class ProjectSelectionUpdateStatus(str, Enum):
    UPDATED = "UPDATED"
    UNCHANGED = "UNCHANGED"
    PROJECT_NOT_FOUND = "PROJECT_NOT_FOUND"
    VERSION_MISMATCH = "VERSION_MISMATCH"
