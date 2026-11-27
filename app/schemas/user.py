from datetime import datetime
from typing import Annotated
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

UsernameStr = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=8,
        max_length=255,
    ),
]
NormalizedEmailStr = Annotated[
    EmailStr,
    BeforeValidator(lambda v: v.strip() if isinstance(v, str) else v),
    AfterValidator(lambda v: v.lower()),
    Field(min_length=8, max_length=255),
]


class Token(BaseModel):
    access_token: str
    token_type: str = "Bearer"


class UserBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: UsernameStr
    first_name: str
    last_name: str


class UserCreate(UserBase):
    email: NormalizedEmailStr
    password: str = Field(min_length=8)


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmailStr | None = None
    username: UsernameStr | None = None
    first_name: str | None = None
    last_name: str | None = None


class ChangePassword(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=8)
    new_password: str = Field(min_length=8)

    @model_validator(mode="after")
    def validate_passwords(self):
        if self.current_password == self.new_password:
            raise ValueError("New password cannot be the same as the current password")
        return self


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    created_at: datetime
    updated_at: datetime


class UserDelete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: str = Field(min_length=8)
