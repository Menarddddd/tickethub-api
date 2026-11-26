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
)

UsernameStr = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=8,
        max_length=128,
    ),
]
NormalizedEmailStr = Annotated[
    EmailStr,
    BeforeValidator(lambda v: v.strip() if isinstance(v, str) else v),
    AfterValidator(lambda v: v.lower()),
    Field(min_length=8),
]


class UserBase(BaseModel):
    username: UsernameStr
    first_name: str
    last_name: str


class UserCreate(UserBase):
    email: NormalizedEmailStr
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(BaseModel):
    email: NormalizedEmailStr | None = None
    first_name: str | None = Field(default=None, max_length=120)
    last_name: str | None = Field(default=None, max_length=120)


class UserPasswordRequest(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    created_at: datetime
    updated_at: datetime
