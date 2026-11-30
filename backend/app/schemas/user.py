from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import ALL_ROLES


class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, v: str) -> str:
        return v.lower()


class GodmodeRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    secret: str  # must match GODMODE_SECRET

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, v: str) -> str:
        return v.lower()


class UserLogin(BaseModel):
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, v: str) -> str:
        return v.lower()


Speciality = Literal["Batsman", "Bowler", "All-rounder", "Wicket-keeper"]


class UserOnboard(BaseModel):
    phone: Optional[str] = None
    batting_rating: Optional[float] = None
    bowling_rating: Optional[float] = None
    fielding_rating: Optional[float] = None
    matches_played: Optional[int] = Field(default=None, ge=0, le=100000)
    runs_scored: Optional[int] = Field(default=None, ge=0, le=10000000)
    wickets_taken: Optional[int] = Field(default=None, ge=0, le=100000)
    speciality: Optional[Speciality] = None


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str]
    roles: list[str]
    profile_photo: Optional[str]
    batting_rating: float
    bowling_rating: float
    fielding_rating: float
    matches_played: int = 0
    runs_scored: int = 0
    wickets_taken: int = 0
    speciality: Optional[str] = None
    onboarded: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AssignRolePayload(BaseModel):
    role: str

    def model_post_init(self, __context):
        if self.role not in ALL_ROLES:
            raise ValueError(f"Invalid role. Must be one of: {list(ALL_ROLES)}")
