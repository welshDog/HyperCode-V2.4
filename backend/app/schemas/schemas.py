from typing import Annotated
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from datetime import datetime
from enum import Enum

# --- ENUMS ---
class UserRole(str, Enum):
    ADMIN = "admin"
    DEVELOPER = "developer"
    VIEWER = "viewer"

class ProjectStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    DRAFT = "draft"

class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    DONE = "done"

# --- USER SCHEMAS ---
class UserBase(BaseModel):
    email: EmailStr
    full_name: str | None = None
    discord_id: str | None = None
    is_active: bool | None = True
    role: UserRole | None = UserRole.DEVELOPER

class UserCreate(UserBase):
    password: Annotated[str, Field(min_length=12, max_length=128)]

class UserUpdate(UserBase):
    password: str | None = None

class UserInDBBase(UserBase):
    id: int
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)

class User(UserInDBBase):
    pass

class UserInDB(UserInDBBase):
    hashed_password: str

# --- PROJECT SCHEMAS ---
class ProjectBase(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=120)]
    description: Annotated[str, Field(max_length=5000)] | None = None
    status: ProjectStatus | None = ProjectStatus.DRAFT

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(ProjectBase):
    pass

class Project(ProjectBase):
    id: int
    owner_id: int
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)

# --- TASK SCHEMAS ---
class TaskBase(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=200)]
    description: Annotated[str, Field(max_length=20000)] | None = None
    output: Annotated[str, Field(max_length=200000)] | None = None
    status: TaskStatus | None = TaskStatus.TODO
    priority: Annotated[str, Field(max_length=32)] | None = "medium"

class TaskCreate(TaskBase):
    project_id: int
    assignee_id: int | None = None
    type: Annotated[str, Field(max_length=32)] | None = "general"
    generate_plan: bool | None = False  # 🗺️ When True, run planning pipeline before dispatch

class TaskUpdate(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    description: Annotated[str, Field(max_length=20000)] | None = None
    output: Annotated[str, Field(max_length=200000)] | None = None
    status: TaskStatus | None = None
    priority: Annotated[str, Field(max_length=32)] | None = None
    project_id: int | None = None
    assignee_id: int | None = None
    type: Annotated[str, Field(max_length=32)] | None = None

class Task(TaskBase):
    id: int
    project_id: int
    assignee_id: int | None = None
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)

# --- AUTH SCHEMAS ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    sub: str | None = None
